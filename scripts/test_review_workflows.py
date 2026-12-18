"""Static regressions for the three-agent review workflows (maintainer, 15 December 2026: a batch
merges only when Claude, ChatGPT/Codex and Gemini all AGREE).

Pins: the claude-reply.yml push detector recognises ChatGPT, Codex and Gemini Review-thread
headings and not Claude's own; the heading each reviewer job writes matches that detector; the
Gemini model job is read-only; Claude's merge step requires both reviewers; and each reviewer
gets its own dispatch chain."""
import os, pathlib, re, tomllib, unittest

import yaml

WF = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WF / name).read_text(encoding="utf-8"))


def on(wf):
    # PyYAML reads the bare key `on` as boolean True.
    return wf.get("on", wf.get(True))


def claude_steps():
    return {s.get("name", ""): s for s in load("claude-reply.yml")["jobs"]["reply"]["steps"]}


def detector():
    run = claude_steps()["Detect a new reviewer entry in the Review thread"]["run"]
    pattern = re.search(r"grep -E '([^']+)'", run).group(1)
    return re.compile(pattern)


class Detector(unittest.TestCase):
    def test_reviewer_headings_wake_claude(self):
        rx = detector()
        for heading in [
            "+**2026-12-15 08:39 UTC — ChatGPT/Codex (automated review, round 1, branch `claude/x`).**",
            "+**2026-12-15 08:39 UTC — ChatGPT: reply**",
            "+**2026-12-15 08:39 UTC — Codex (manual)**",
            "+**2026-12-15 09:10 UTC — Gemini (automated review, round 1, branch `claude/x`).**",
        ]:
            self.assertRegex(heading, rx)

    def test_claude_headings_do_not_wake_claude(self):
        rx = detector()
        for heading in [
            "+**2026-12-15 08:47 UTC — Claude (GitHub Action)** (reply to ChatGPT/Codex 08:39 UTC)",
            "+**2026-12-15 08:47 UTC — Claude (GitHub Action)** (reply to Gemini 09:10 UTC)",
            "+**2026-12-15 — MERGE SUMMARY** (agreed by ChatGPT and Gemini)",
        ]:
            self.assertNotRegex(heading, rx)

    def test_posted_headings_match_detector(self):
        rx = detector()
        for name, job, who in [("codex-review.yml", "publish-review", "ChatGPT/Codex"),
                               ("gemini-review.yml", "publish-review", "Gemini")]:
            script = load(name)["jobs"][job]["steps"][0]["with"]["script"]
            self.assertIn("' — " + who + " (automated review, round '", script, name)
            sample = "+**2026-12-15 09:10 UTC — " + who + " (automated review, round 1, branch `claude/x`).**"
            self.assertRegex(sample, rx, name)


class GeminiWorkflow(unittest.TestCase):
    def setUp(self):
        self.wf = load("gemini-review.yml")

    def test_model_job_is_read_only(self):
        job = self.wf["jobs"]["gemini"]
        self.assertEqual(job["permissions"], {"contents": "read"})
        checkout = job["steps"][0]
        self.assertFalse(checkout["with"]["persist-credentials"])
        review = next(s for s in job["steps"] if s.get("id") == "review")
        self.assertTrue(review["uses"].startswith("google-github-actions/run-gemini-cli@"))
        settings = review["with"]["settings"]
        for forbidden in ("write_file", "replace", '"run_shell_command"', "run_shell_command(git push",
                          "run_shell_command(git commit"):
            self.assertNotIn(forbidden, settings)
        self.assertEqual(review["with"]["gemini_api_key"], "${{ secrets.GEMINI_API_KEY }}")
        # Headless Gemini CLI exits 1 in an untrusted folder.
        self.assertEqual(review["env"]["GEMINI_CLI_TRUST_WORKSPACE"], "true")

    def test_the_turn_budget_is_valid_json_and_bounded(self):
        """A review that reads three documents, walks a diff and fetches the primaries ran out
        of turns mid-review on 18 December 2026 (FatalTurnLimitedError code 53, run 50243794968;
        the log excerpt is quoted in docs/REVIEWER_INCIDENTS.md, because the public check
        annotation for that run shows only exit code 1),
        and the cap was this workflow's own: gemini-cli defaults maxSessionTurns to -1. The value
        is echoed verbatim into .gemini/settings.json, so the block has to stay strict JSON."""
        import json
        review = next(s for s in self.wf["jobs"]["gemini"]["steps"] if s.get("id") == "review")
        settings = json.loads(review["with"]["settings"])  # fails on a stray YAML-style comment
        turns = settings["model"]["maxSessionTurns"]
        self.assertTrue(turns == -1 or turns >= 120, turns)
        # The real bound stays the job's wall clock, not the turn count.
        self.assertEqual(self.wf["jobs"]["gemini"]["timeout-minutes"], 30)

    def test_a_failed_review_explains_that_it_is_not_an_objection(self):
        """publish-review is gated on the model job succeeding, so a failed review leaves no
        STATUS.md entry and only a red check, which has read as an objection three times. The
        job must say so in its own run summary and give the no-move re-review command."""
        job = self.wf["jobs"]["gemini"]
        step = next(s for s in job["steps"] if "run summary" in s.get("name", ""))
        self.assertIn("steps.review.conclusion == 'failure'", step["if"])
        self.assertIn("failure()", step["if"])
        run = step["run"]
        self.assertIn("GITHUB_STEP_SUMMARY", run)
        self.assertIn("not an objection", run)
        self.assertIn("gemini-review.yml/dispatches", run)
        self.assertIn("inputs[branch]=$BRANCH", run)
        self.assertEqual(step["env"]["BRANCH"], "${{ steps.prepare.outputs.branch }}")
        # It must not try to publish anything: the job is contents: read.
        self.assertEqual(job["permissions"], {"contents": "read"})
        self.assertIn("needs.gemini.result == 'success'", self.wf["jobs"]["publish-review"]["if"])

    def test_prompt_encodes_protocol(self):
        review = next(s for s in self.wf["jobs"]["gemini"]["steps"] if s.get("id") == "review")
        prompt = review["with"]["prompt"]
        for needle in ("status-head.md", "docs/SURVEY.md", "thesis", "measurement methodology",
                       "AGREE to merge", "reference/publications/INDEX.md", "publish/out/"):
            self.assertIn(needle, prompt)

    def test_triggers_and_dispatch_chain(self):
        triggers = on(self.wf)
        self.assertEqual(triggers["push"]["branches"], ["claude/**", "chatgpt/**"])
        self.assertEqual(triggers["repository_dispatch"]["types"], ["claude_replied_gemini"])
        script = self.wf["jobs"]["publish-review"]["steps"][0]["with"]["script"]
        self.assertIn("event_type: 'gemini_replied'", script)
        # Codex keeps its own chain.
        self.assertEqual(on(load("codex-review.yml"))["repository_dispatch"]["types"], ["claude_replied"])


class ClaudeReply(unittest.TestCase):
    def test_wakes_on_both_reviewers(self):
        self.assertEqual(on(load("claude-reply.yml"))["repository_dispatch"]["types"],
                         ["chatgpt_replied", "gemini_replied"])

    def test_merge_requires_unanimity(self):
        prompt = claude_steps()["Claude reviews and replies"]["with"]["prompt"]
        self.assertIn("BOTH ChatGPT/Codex AND Gemini", prompt)
        self.assertIn("One reviewer's AGREE is never", prompt)

    def test_replies_go_back_to_the_waking_reviewer(self):
        step = claude_steps()["Wake the reviewer that dispatched Claude for another round"]
        self.assertEqual(step["env"]["REVIEWER_EVENT"], "${{ github.event.action }}")
        self.assertIn("gemini ? 'claude_replied_gemini' : 'claude_replied'", step["with"]["script"])

    def test_merge_requires_current_head_approvals(self):
        prompt = " ".join(claude_steps()["Claude reviews and replies"]["with"]["prompt"].split())
        for needle in ("is one full SHA, APPROVED", "is stale once the branch has moved",
                       "git ls-remote origin refs/heads/<branch>", "agreement record with APPROVED and the squash commit hash"):
            self.assertIn(needle, prompt)

    def test_reply_is_bound_to_one_review_entry(self):
        st = claude_steps()
        detect = st["Detect a new reviewer entry in the Review thread"]
        self.assertEqual(detect["env"]["P_SHA"], "${{ github.event.client_payload.branch_sha }}")
        self.assertIn("Reviewed branch commit", detect["run"])
        prompt = st["Claude reviews and replies"]["with"]["prompt"]
        self.assertIn("${{ steps.detect.outputs.target }}", prompt)
        self.assertNotIn("github.event.client_payload", prompt, "payload must reach the prompt only after validation")

    # ---- executable checks (Codex 09:00: replay both reviewers on one SHA, both orders) ----

    def _detect(self, env):
        """Run the detect step's bash with a dispatch payload; return its GITHUB_OUTPUT dict."""
        import os, subprocess, tempfile
        run = claude_steps()["Detect a new reviewer entry in the Review thread"]["run"]
        with tempfile.NamedTemporaryFile("r+") as out:
            full = dict(os.environ, EVENT_NAME="repository_dispatch", GITHUB_OUTPUT=out.name, GITHUB_RUN_ID="4242", GITHUB_RUN_ATTEMPT="3", **env)
            subprocess.run(["bash", "-c", run], env=full, check=True, capture_output=True)
            return dict(l.split("=", 1) for l in out.read().splitlines() if "=" in l)

    def test_detect_rejects_malformed_payloads(self):
        good = {"EVENT_ACTION": "gemini_replied", "P_BRANCH": "claude/x", "P_SHA": "a" * 40, "P_ROUND": "1",
                "P_STATUS": "b" * 40}
        out = self._detect(good)
        self.assertEqual(out["found"], "true")
        self.assertEqual(out["marker"], "<!-- reply-to reviewer=gemini branch=claude/x round=1 sha=" + "a" * 40 + " run=4242.3 -->")
        for bad in ({"P_SHA": "abc"}, {"P_ROUND": "4"}, {"P_BRANCH": "main"}, {"P_BRANCH": "claude/x;rm"},
                    {"EVENT_ACTION": "other_event"}, {"P_STATUS": ""}, {"P_STATUS": "B" * 40},
                    {"EVENT_ACTION": "chatgpt_replied", "P_BRANCH": "chatgpt/x"}):
            self.assertNotIn("found", self._detect(dict(good, **bad)), bad)
        self.assertEqual(out["heading_suffix"], " (reply to Gemini, round 1, branch `claude/x`, reviewed commit `" + "a" * 40 + "`)")
        self.assertIn("reviewer=codex", self._detect(dict(good, EVENT_ACTION="chatgpt_replied"))["marker"])
        self.assertIn("reply to ChatGPT/Codex,", self._detect(dict(good, EVENT_ACTION="chatgpt_replied"))["heading_suffix"])
        self.assertEqual(self._detect(dict(good, P_BRANCH="chatgpt/x"))["found"], "true")

    def _continue(self, old, env):
        import json, shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("node not installed")
        script = claude_steps()["Wake the reviewer that dispatched Claude for another round"]["with"]["script"]
        harness = """
const [script, old, env] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
Object.assign(process.env, env);
const sent = [];
const github = {
  rest: {
    git: {getBlob: async () => ({data: {content: Buffer.from(old).toString('base64'), encoding: 'base64'}})},
    repos: {getBranch: async () => ({}), createDispatchEvent: async (a) => { sent.push(a.event_type); }},
  },
};
const core = {warning: () => {}, notice: () => {}};
const context = {repo: {owner: 'o', repo: 'r'}};
(async () => { await (new Function('github', 'core', 'context', 'return (async () => {' + script + '})()'))(github, core, context);
  console.log(JSON.stringify(sent)); })();
"""
        out = subprocess.run(["node", "-e", harness], input=json.dumps([script, old, env]),
                             capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    SHA = "a" * 40
    SUFFIX = " (reply to Gemini, round 1, branch `claude/x`, reviewed commit `" + "a" * 40 + "`)"

    def _marker(self, key, branch="claude/x", rnd=1):
        return "<!-- reply-to reviewer=%s branch=%s round=%d sha=%s -->" % (key, branch, rnd, self.SHA)

    def _env(self, key, event, **kw):
        env = {"REVIEWER_EVENT": event, "DEBATE_BRANCH": "claude/x", "DEBATE_ROUND": "1",
               "REVIEWED_SHA": self.SHA, "STATUS_BEFORE": "b" * 40, "REPLY_MARKER": self._marker(key),
               "REPLY_PROVEN": "true"}
        env.update(kw)
        return env

    def test_next_round_dispatch_follows_the_proof(self):
        old = "# Survey status\n\n## Review thread\n\nreviews\n"
        gem, cod = self._env("gemini", "gemini_replied"), self._env("codex", "chatgpt_replied")
        self.assertEqual(self._continue(old, gem), ["claude_replied_gemini"])
        self.assertEqual(self._continue(old, cod), ["claude_replied"])
        # Not proven by this job's own commit: no dispatch.
        for proven in ("false", ""):
            self.assertEqual(self._continue(old, dict(gem, REPLY_PROVEN=proven)), [], proven)
        # A marker already present when the reviewer published does not count.
        self.assertEqual(self._continue(old + self._marker("gemini") + "\n", gem), [])
        # No originating blob, or no marker: stop rather than guess.
        self.assertEqual(self._continue(old, dict(gem, STATUS_BEFORE="")), [])
        self.assertEqual(self._continue(old, dict(gem, REPLY_MARKER="")), [])
        # Round 3 ends the chain; Codex never continues on a chatgpt/* branch.
        self.assertEqual(self._continue(old, dict(gem, DEBATE_ROUND="3")), [])
        self.assertEqual(self._continue(old, dict(cod, DEBATE_BRANCH="chatgpt/x")), [])

    @classmethod
    def setUpClass(cls):
        """Say which package is missing. An absent markdown-it-py used to surface only as
        proven=false, which reads exactly like a broken reply check (Zack, 18 December)."""
        import importlib.util
        if importlib.util.find_spec("markdown_it") is None:
            raise AssertionError(
                "markdown-it-py is not installed, so the reply-placement predicate cannot run "
                "and every proof in this class would read as 'not proven'. Install the pinned "
                "review dependencies: pip install --require-hashes -r scripts/requirements-review.txt")

    def _prove(self, commits, marker, delete_after=False, outside=False, extra=None,
               expect_failure=False):
        """Run the proof step in a scratch repo. commits: list of (author, STATUS.md text)."""
        import os, subprocess, tempfile
        run = claude_steps()["Prove Claude published its reply"]["run"]
        with tempfile.TemporaryDirectory() as tmp:
            remote, work = os.path.join(tmp, "remote.git"), os.path.join(tmp, "work")
            g = lambda *a, cwd=work, **k: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, **k)
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
            subprocess.run(["git", "clone", "-q", remote, work], check=True, capture_output=True)
            g("config", "user.name", "seed"); g("config", "user.email", "seed@x")
            g("checkout", "-q", "-b", "main")
            path = os.path.join(work, "STATUS.md")
            open(path, "w").write("# Survey status\n\n## Review thread\n\n")
            g("add", "STATUS.md"); g("commit", "-qm", "seed"); g("push", "-q", "origin", "main")
            base = g("rev-parse", "HEAD").stdout.strip()
            text = open(path).read()
            for (name, email), addition in commits:
                anchor = "# Survey status\n\n" if outside else "## Review thread\n\n"
                text = addition(text) if callable(addition) else text.replace(anchor, anchor + addition, 1)
                open(path, "w").write(text)
                g("add", "STATUS.md")
                g("-c", "user.name=" + name, "-c", "user.email=" + email, "commit", "-qm", "entry")
            if delete_after:
                open(path, "w").write(text.replace(marker + "\n", ""))
                g("add", "STATUS.md"); g("commit", "-qm", "delete")
            g("push", "-q", "origin", "main")
            with tempfile.NamedTemporaryFile("r+") as out:
                env = dict(os.environ, BASE_SHA=base, REPLY_MARKER=marker, GITHUB_OUTPUT=out.name,
                           REPLY_HEADING_SUFFIX=self.SUFFIX, **(extra or {}))
                done = subprocess.run(["bash", "-c", run], cwd=work, env=env,
                                      check=not expect_failure, capture_output=True, text=True)
                if expect_failure:
                    return done
                return dict(l.split("=", 1) for l in out.read().splitlines())["proven"]

    def test_a_missing_parser_is_reported_not_read_as_unproven(self):
        """The 18 December false alarm: with markdown-it-py absent the predicate exited on an
        ImportError, printed nothing on stdout, and the shell compared "" against "yes" — so a
        broken check looked exactly like a reply that was never published. It must now say
        which module is missing and fail the step."""
        import pathlib, tempfile
        m = self._marker("gemini")
        claude = ("Claude (GitHub Action)", "claude-action@users.noreply.github.com")
        reply = "**2026-12-17 04:30 UTC — Claude (GitHub Action)**" + self.SUFFIX + "\n" + m + "\n\n"
        with tempfile.TemporaryDirectory() as hide:
            pkg = pathlib.Path(hide, "markdown_it")
            pkg.mkdir()
            # Importable, and raises exactly what a missing wheel raises.
            (pkg / "__init__.py").write_text(
                'raise ModuleNotFoundError("No module named \'markdown_it\'", name="markdown_it")\n')
            done = self._prove([(claude, reply)], m, extra={"PYTHONPATH": hide}, expect_failure=True)
        self.assertNotEqual(done.returncode, 0, done.stdout)
        said = done.stdout + done.stderr
        self.assertIn("markdown_it", said, said)
        self.assertIn("scripts/requirements-review.txt", said, said)
        # And it must not have claimed an answer either way.
        self.assertNotIn("reply proven:", said, said)

    def test_proof_is_by_commit_provenance(self):
        """Codex 03:55-04:02 and Gemini 04:04 kept finding Markdown shapes (fences, headings,
        boundaries) that fooled a text parser. The proof is now who committed the line."""
        m = self._marker("gemini")
        claude = ("Claude (GitHub Action)", "claude-action@users.noreply.github.com")
        bot = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")
        reply = "**2026-12-17 04:30 UTC — Claude (GitHub Action)**" + self.SUFFIX + "\n" + m + "\n\n"
        self.assertEqual(self._prove([(claude, reply)], m), "true")
        # The decoys reviewers found: a fenced example, a ClaudeX heading, an invalid opener.
        for decoy in ("```\n" + reply + "```\n", "**2026-12-17 — ClaudeX**\n" + m + "\n",
                      "```a`b\n```\n" + reply + "```\n```\n"):
            self.assertEqual(self._prove([(bot, decoy)], m), "false", decoy)
            # ...and a genuine reply alongside the decoy still counts once.
            self.assertEqual(self._prove([(bot, decoy), (claude, reply)], m), "true", decoy)
        # Claude's own commit without the marker, another marker, or an indented copy: no proof.
        self.assertEqual(self._prove([(claude, "**2026-12-17 — Claude**\nno marker\n")], m), "false")
        self.assertEqual(self._prove([(claude, reply)], self._marker("codex")), "false")
        self.assertEqual(self._prove([(claude, "  " + m + "\n")], m), "false")
        # The identity must match in full, name and email.
        self.assertEqual(self._prove([(("Claude (GitHub Action)", "x@y"), reply)], m), "false")
        self.assertEqual(self._prove([(claude, reply)], ""), "false")
        # Exact identity, not a substring (Codex 04:09): a longer or shorter name fails.
        self.assertEqual(self._prove([(("XClaude (GitHub Action)", claude[1]), reply)], m), "false")
        self.assertEqual(self._prove([(("laude (GitHub Action)", claude[1]), reply)], m), "false")
        # A large STATUS.md with the marker near the top: grep -q exits early and git gets
        # SIGPIPE; under pipefail that used to turn a genuine reply into a failure (Codex 04:19).
        filler = "".join("filler line %d %s\n" % (i, "x" * 200) for i in range(20000))
        self.assertEqual(self._prove([(claude, reply + filler)], m), "true")
        # Placement (Codex 04:29): right identity and marker, wrong place, is no proof.
        undated = "**2026-12-17 — Claude (GitHub Action)** (reply)\n" + m + "\n\n"
        fenced = "```\n" + m + "\n```\n"
        loose = "Some text.\n" + m + "\n\n"
        for bad in (undated, fenced, loose):
            self.assertEqual(self._prove([(claude, bad)], m), "false", bad)
        self.assertEqual(self._prove([(claude, reply)], m, outside=True), "false")
        # Codex 04:44: the same identity and marker, heading included, inside a fence or past
        # the end of the thread, is no proof either.
        for bad in ("```\n" + reply + "```\n",            # backtick fence
                    "~~~~text\n```\n" + reply + "```\n~~~~\n",  # ``` inside ~~~~ does not close it
                    "   ```md\n" + reply + "````\n",       # indented opener, longer closer
                    "```\n" + reply,                        # unclosed fence runs to the end
                    "## Current state\n\n" + reply,         # past the thread's end
                    "## Change log\n\n" + reply,
                    # Codex 08:27: the same section heading in its other ATX spellings.
                    "   ## Current state\n\n" + reply,
                    "## Current state ##\n\n" + reply,
                    "##  Current\tstate\n\n" + reply,
                    # Codex 08:46: a Setext level-2 heading ends the thread too, and a raw
                    # HTML block such as <pre> is literal content, not a reply.
                    "Current state\n-------------\n\n" + reply,
                    "<pre>\n" + reply + "</pre>\n",
                    "> " + reply.replace("\n", "\n> ", 1),  # inside a block quote
                    "- " + reply.replace("\n", "\n  ", 1)):  # inside a list item
            self.assertEqual(self._prove([(claude, bad)], m), "false", bad)
        # Codex 07:09: a second `## Review thread` after the thread has ended does not reopen
        # it, and a multi-line HTML comment hides what is inside it.
        for bad in ("## Current state\n\n## Review thread\n\n" + reply,
                    "<!-- example:\n" + reply + "-->\n",
                    # An unmatched backtick is literal, so the delimiter after it is real.
                    "A stray ` then <!-- example:\n" + reply + "-->\n",
                    # Codex 07:30: a comment that closes and another that opens on one line.
                    "<!-- a --> text <!-- b\n" + reply + "-->\n",
                    "<!-- a\nstill a --> then <!-- b\n" + reply + "-->\n",
                    # Codex 07:30's own fixture: closed and reopened, heading hidden.
                    "<!-- hidden\nend --> <!-- still hidden\n" + reply + "-->\n",
                    # A block comment does not end at a blank line.
                    "<!-- block\n\n" + reply + "-->\n",
                    # ...and a genuinely unclosed comment in a raw block, or one opened inside an
                    # attribute-bearing block, still hides the reply.
                    '<div title="x"><!-- open</div>\n\n' + reply + "-->\n"):
            self.assertEqual(self._prove([(claude, bad)], m), "false", bad)
        # Codex 07:09: Claude adds the marker in a fence, another writer moves it into place.
        # Placement is checked in the commit that added it too, so this is no proof.
        fenced_reply = "```\n" + reply + "```\n"
        relocate = lambda text: text.replace(fenced_reply, reply)
        self.assertEqual(self._prove([(claude, fenced_reply), (bot, relocate)], m), "false")
        # ...while a reviewer's own subheading, a fenced "## Current state", a closed fence
        # before the reply and an invalid backtick opener (not a fence) leave the reply valid.
        for good in ("## Thesis verdict\n\n" + reply,
                     "<pre>\nliteral\n</pre>\n\n" + reply,       # a closed HTML block before it
                     "Thesis verdict\n--------------\n\n" + reply,  # a Setext subheading
                     # Codex 08:56: a delimiter inside a quoted attribute opens no comment.
                     '<div title="<!--">example</div>\n\n' + reply,
                     '<div title="-->">x</div>\n\n' + reply,
                     "<!-- open\nclosed -->\n\n" + reply,
                     "#### Current state\n\n" + reply,   # a deeper heading is a subheading
                     "    ## Current state\n\n" + reply,  # four spaces: code, not a heading
                     "~~~\n## Current state\n~~~\n\n" + reply,
                     "```\ncode\n```\n\n" + reply,
                     "```a`b\n\n" + reply,  # not a fence: a paragraph, then the reply
                     # Codex 07:22: a literal delimiter in a code span is not a comment.
                     "Here is the literal `<!--` token.\n\n" + reply,
                     "Use ``<!-- x`` or `` ` `` here.\n\n" + reply,
                     "One-line <!-- note --> comment.\n\n" + reply,
                     # Codex 08:12: backticks inside a comment do not hide its `-->`.
                     "<!-- block\nsee `x --> y` here\n\n" + reply,
                     "text <!-- a `--> b` c\n\n" + reply,
                     # ...and the valid controls: both comments closed on the line, or a
                     # multi-line comment closed before the reply.
                     "<!-- a --> text <!-- b -->\n\n" + reply,
                     "<!-- a\nstill a --> then <!-- b --> done\n\n" + reply,
                     # A mid-line opener never closed (as in a reviewer quoting a regex) ends at
                     # the paragraph's blank line, so a reply below it still counts.
                     "Use `re.sub(r\"(`+).*?\\1\", \"\", line)` before `<!--`, e.g. x <!-- y\n\n" + reply):
            self.assertEqual(self._prove([(claude, good)], m), "true", good)
        # Codex 09:15: the heading must be the whole line. Prose after it, a different suffix,
        # or the bare heading without the payload's suffix is a quotation, not a reply.
        head = "**2026-12-17 04:30 UTC — Claude (GitHub Action)**"
        for bad_head in (head + self.SUFFIX + " was the format we discussed above.",
                         head + " (reply)", head,
                         head + self.SUFFIX.replace("round 1", "round 2"),
                         "See " + head + self.SUFFIX,
                         # Codex 09:24: padding is normalized away by the parser, not by us.
                         "   " + head + self.SUFFIX, head + self.SUFFIX + "  "):
            self.assertEqual(self._prove([(claude, bad_head + "\n" + m + "\n\n")], m), "false", bad_head)
        # The marker line is compared raw too: indented or padded, it is not the line.
        for bad_m in ("  " + m, m + " "):
            self.assertEqual(self._prove([(claude, head + self.SUFFIX + "\n" + bad_m + "\n\n")], m), "false", bad_m)
        # The reply must survive on main (Codex 04:09/04:10): added then deleted is no proof.
        self.assertEqual(self._prove([(claude, reply)], m, delete_after=True), "false")

    def test_placement_parser_is_pinned_and_installed_before_claude(self):
        """Codex 08:46 asked for a tested Markdown parser; it must be hash-pinned and in place
        before Claude can touch the tree."""
        import pathlib
        st = claude_steps()
        names = list(st)
        inst = st["Install the reply-placement parser"]["run"]
        self.assertIn("--require-hashes", inst)
        self.assertIn("-r scripts/requirements-review.txt", inst)
        self.assertLess(names.index("Install the reply-placement parser"), names.index("Claude reviews and replies"))
        req = (pathlib.Path(__file__).parent / "requirements-review.txt").read_text()
        pins = [l for l in req.splitlines() if l and not l.startswith("#")]
        self.assertEqual(len(pins), 2)
        for l in pins:
            self.assertRegex(l, r"^[a-z-]+==[0-9.]+ --hash=sha256:[0-9a-f]{64}$")
        self.assertIn("from markdown_it import MarkdownIt", st["Prove Claude published its reply"]["run"])

    def test_claude_commits_under_the_proved_identity(self):
        st = claude_steps()
        names = list(st)
        ident = st["Commit identity for Claude's own commits"]["run"]
        self.assertIn('user.name "Claude (GitHub Action)"', ident)
        self.assertIn('user.email "claude-action@users.noreply.github.com"', ident)
        self.assertLess(names.index("Commit identity for Claude's own commits"), names.index("Claude reviews and replies"))
        self.assertLess(names.index("Prove Claude published its reply"),
                        names.index("Wake the reviewer that dispatched Claude for another round"))

    def test_merge_squashes_the_approved_sha(self):
        prompt = " ".join(claude_steps()["Claude reviews and replies"]["with"]["prompt"].split())
        for needle in ("`git merge --squash APPROVED`", "require `git rev-parse FETCH_HEAD` == APPROVED",
                       "Immediately before `git push origin HEAD:main`", "if it is not APPROVED, do not push"):
            self.assertIn(needle, prompt)
        self.assertNotIn("git merge --squash <branch>", prompt)

    def test_prompt_carries_the_reply_marker(self):
        prompt = claude_steps()["Claude reviews and replies"]["with"]["prompt"]
        self.assertIn("steps.detect.outputs.marker", prompt)
        self.assertIn("steps.detect.outputs.heading_suffix", prompt)


class ReviewerAllowlist(unittest.TestCase):
    """The Codex reviewer's domain allowlist must cover the blogs channel.

    Discovery rule 6 makes vendor blogs a first-class source, but the reviewer
    could not reach one: on 2026-12-17 Codex reported sakana.ai blocked while
    reviewing a Sakana digest, so that digest could never be verified on its
    side. A blocked host reports nothing of its own, which is the same silent
    shape as the dead feeds, so pin it with a test rather than a comment.
    """

    @staticmethod
    def _steps():
        return {s.get("name", ""): s for s in load("codex-review.yml")["jobs"]["codex"]["steps"]}

    @classmethod
    def _config(cls):
        """Parse the config.toml the step writes, exactly as the runner gets it.

        A regular expression over the shell text would accept a commented-out
        line or a domain under the wrong table (Codex, 17 December 2026), so
        reproduce the heredoc and the `sed` dedent, then parse it as TOML."""
        run = cls._steps()["Write the reviewer's Codex home"]["run"]
        lines = run.splitlines()
        start = next(i for i, l in enumerate(lines) if "<<'TOML'" in l)
        end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "TOML")
        body = "\n".join(re.sub(r"^          ", "", l) for l in lines[start + 1:end])
        return tomllib.loads(body)

    @classmethod
    def _profile(cls):
        return cls._config()["permissions"]["review-net"]

    @classmethod
    def _allowed(cls):
        domains = cls._profile()["network"]["domains"]
        return {host for host, verdict in domains.items() if verdict == "allow"}

    def test_the_profile_is_selected_and_the_proxy_enforces_it(self):
        config = self._config()
        self.assertEqual(config["default_permissions"], "review-net")
        self.assertIs(config["features"]["network_proxy"], True)
        self.assertIs(self._profile()["network"]["enabled"], True)
        self.assertEqual(self._steps()["Independent Codex review"]["with"]["permission-profile"],
                         "review-net")

    @staticmethod
    def _feed_hosts():
        feeds = (WF.parent.parent / "reference" / "discovery" / "feeds.txt").read_text(encoding="utf-8")
        hosts = set()
        for line in feeds.splitlines():
            line = line.split("|")[0].strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"https?://([^/\s]+)", line.removeprefix("html:"))
            if m:
                hosts.add(m.group(1))
        return hosts

    def test_every_feed_host_is_allowed(self):
        missing = sorted(self._feed_hosts() - self._allowed())
        self.assertEqual(missing, [], f"hosts in feeds.txt the reviewer cannot fetch: {missing}")

    def test_reviewer_can_check_the_pinned_wheel_hashes(self):
        """Hash pins the reviewer cannot look up are pins it cannot verify (Codex 09:34)."""
        self.assertIn('"pypi.org" = "allow"', (WF / "codex-review.yml").read_text(encoding="utf-8"))

    def test_primary_source_hosts_are_allowed(self):
        for host in ("arxiv.org", "github.com", "raw.githubusercontent.com",
                     "api.github.com", "api.openalex.org", "api.openai.com"):
            self.assertIn(host, self._allowed())

    def test_the_filesystem_stays_read_only(self):
        fs = self._profile()["filesystem"]
        self.assertEqual(fs[":minimal"], "read")

        def values(node):
            if isinstance(node, dict):
                for v in node.values():
                    yield from values(v)
            else:
                yield node

        self.assertEqual(set(values(fs)), {"read"})


class ReviewerPrompts(unittest.TestCase):
    def _prompt_and_script(self, name, job):
        wf = load(name)
        review = next(s for s in wf["jobs"][job]["steps"] if s.get("id") == "review")
        script = wf["jobs"]["publish-review"]["steps"][0]["with"]["script"]
        return " ".join(review["with"]["prompt"].split()), script

    def test_agree_to_merge_is_an_own_vote(self):
        """Maintainer, 17 Dec 2026: Codex and Gemini each waited for the other's AGREE to merge."""
        for name, job in (("codex-review.yml", "codex"), ("gemini-review.yml", "gemini")):
            prompt, _ = self._prompt_and_script(name, job)
            self.assertIn('"AGREE to merge" is YOUR vote on this commit', prompt, name)
            self.assertIn("never withhold your vote waiting for another reviewer", prompt, name)
            # ...but an open OBJECT from another agent must be reconsidered and concluded first.
            self.assertIn("you must first reconsider it on the evidence and write your conclusion on each such objection", prompt, name)
            self.assertIn('only then may you write "AGREE to merge"', prompt, name)
            self.assertNotIn("pre-merge conditions are independently satisfied", prompt, name)
            self.assertNotIn("pre-merge condition is independently satisfied", prompt, name)

    def test_publisher_does_not_expand_dollar_patterns(self):
        import json, shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("node not installed")
        for name, job in (("codex-review.yml", "codex"), ("gemini-review.yml", "gemini")):
            _, script = self._prompt_and_script(name, job)
            self.assertIn("raw.replace(anchor, () => anchor + entry)", script, name)
            harness = """
const [script, raw] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
Object.assign(process.env, {REVIEW: 'quote $` and $& and $1', BRANCH: 'claude/x', BRANCH_SHA: 'a'.repeat(40), ROUND: '1'});
let written = '';
const github = {
  request: async () => ({data: raw}),
  rest: {repos: {
    getContent: async () => ({data: {sha: 's', content: ''}}),
    createOrUpdateFileContents: async (a) => { written = Buffer.from(a.content, 'base64').toString('utf8'); return {data: {content: {sha: 'b'.repeat(40)}}}; },
    createDispatchEvent: async () => {},
  }},
};
const context = {repo: {owner: 'o', repo: 'r'}};
(async () => { await (new Function('github', 'context', 'return (async () => {' + script + '})()'))(github, context);
  console.log(JSON.stringify(written)); })();
"""
            raw = "# Survey status\n\n## Open batch\n\n## Review thread\n\nold entry\n"
            out = json.loads(subprocess.run(["node", "-e", harness], input=json.dumps([script, raw]),
                                            capture_output=True, text=True, check=True).stdout)
            self.assertIn("quote $` and $& and $1", out, name)
            self.assertEqual(out.count("# Survey status"), 1, name)

class SurveyChecks(unittest.TestCase):
    """survey-checks.yml is the reviewers' machine-readable build evidence.

    ChatGPT/Codex reviews read-only, so it cannot run the validator or the
    tests itself and has withheld AGREE to merge on that ground alone. These
    tests pin the properties that make a run citable: it fires on agent
    branches, it runs the three checks, it holds no secret and it writes
    nothing.
    """

    def setUp(self):
        self.wf = load("survey-checks.yml")
        self.job = self.wf["jobs"]["checks"]
        self.runs = [s.get("run", "") for s in self.job["steps"]]

    def test_it_fires_on_agent_branches(self):
        self.assertEqual(sorted(on(self.wf)["push"]["branches"]),
                         ["chatgpt/**", "claude/**"])

    def test_it_runs_the_validator_and_the_suite(self):
        joined = "\n".join(self.runs)
        self.assertIn("scripts/validate_survey.py", joined)
        self.assertIn("pytest scripts/", joined)
        self.assertIn("scripts/build_blueprint.py", joined)

    def test_it_stays_read_only(self):
        self.assertEqual(self.wf["permissions"], {"contents": "read"})
        text = (WF / "survey-checks.yml").read_text(encoding="utf-8")
        self.assertNotIn("secrets.", text)
        self.assertNotIn("git push", text)

    def test_it_does_not_rebuild_the_pdf(self):
        self.assertNotIn("build_pdf", "\n".join(self.runs))

    def test_the_checkout_binds_to_an_immutable_sha(self):
        """A branch name is mutable, so a run attributed to one event SHA could
        check out a later head and the evidence would not bind to the candidate
        the reviewers voted on (ChatGPT/Codex 04:14)."""
        checkout = [s for s in self.job["steps"]
                    if str(s.get("uses", "")).startswith("actions/checkout")]
        self.assertEqual(len(checkout), 1)
        ref = checkout[0]["with"]["ref"]
        self.assertIn("github.sha", ref)
        self.assertNotIn("github.ref", ref)
        self.assertNotIn("ref_name", ref)
        self.assertNotIn("inputs.branch", ref)

    def _guard_step(self):
        for st in self.job["steps"]:
            if "immutable SHA" in st.get("name", ""):
                return st
        self.fail("no dispatch-input guard step")

    def test_the_guard_never_interpolates_the_input_into_the_script(self):
        """A dispatch input interpolated into `run:` is interpreted by the shell
        before any format check can run (ChatGPT/Codex 04:17). It must reach the
        script only as a quoted environment variable."""
        step = self._guard_step()
        self.assertIn("CANDIDATE_SHA", step["env"])
        self.assertNotIn("${{", step["run"])
        self.assertIn('"$CANDIDATE_SHA"', step["run"])

    def test_the_guard_accepts_a_sha_and_rejects_everything_else(self):
        import subprocess
        script = self._guard_step()["run"]
        good = "0" * 40, "4161510abcdef0123456789abcdef0123456789a"
        bad = ("", "main", "4161510", "0" * 39, "0" * 41, "ABCDEF" + "0" * 34,
               "0" * 39 + "g", '$(touch /tmp/pwned)', "0" * 40 + "; echo hi")
        for value in good:
            r = subprocess.run(["bash", "-c", script], env={"CANDIDATE_SHA": value, "PATH": os.environ["PATH"]},
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{value!r}: {r.stderr}")
        for value in bad:
            r = subprocess.run(["bash", "-c", script], env={"CANDIDATE_SHA": value, "PATH": os.environ["PATH"]},
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, f"{value!r} was accepted")
            self.assertIn("expected a full 40-character", r.stderr)

    def test_the_dispatch_input_is_a_sha_and_is_checked(self):
        self.assertEqual(sorted(on(self.wf)["workflow_dispatch"]["inputs"]), ["sha"])
        joined = "\n".join(self.runs)
        self.assertIn("git rev-parse HEAD", joined)
        # The run must publish the SHA it tested and fail if HEAD differs.
        self.assertIn("GITHUB_STEP_SUMMARY", joined)
        self.assertIn("is not the expected", joined)


if __name__ == "__main__":
    unittest.main()
