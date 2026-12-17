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
            full = dict(os.environ, EVENT_NAME="repository_dispatch", GITHUB_OUTPUT=out.name, **env)
            subprocess.run(["bash", "-c", run], env=full, check=True, capture_output=True)
            return dict(l.split("=", 1) for l in out.read().splitlines() if "=" in l)

    def test_detect_rejects_malformed_payloads(self):
        good = {"EVENT_ACTION": "gemini_replied", "P_BRANCH": "claude/x", "P_SHA": "a" * 40, "P_ROUND": "1",
                "P_STATUS": "b" * 40}
        out = self._detect(good)
        self.assertEqual(out["found"], "true")
        self.assertEqual(out["marker"], "<!-- reply-to reviewer=gemini branch=claude/x round=1 sha=" + "a" * 40 + " -->")
        for bad in ({"P_SHA": "abc"}, {"P_ROUND": "4"}, {"P_BRANCH": "main"}, {"P_BRANCH": "claude/x;rm"},
                    {"EVENT_ACTION": "other_event"}, {"P_STATUS": ""}, {"P_STATUS": "B" * 40},
                    {"EVENT_ACTION": "chatgpt_replied", "P_BRANCH": "chatgpt/x"}):
            self.assertNotIn("found", self._detect(dict(good, **bad)), bad)
        self.assertIn("reviewer=codex", self._detect(dict(good, EVENT_ACTION="chatgpt_replied"))["marker"])
        self.assertEqual(self._detect(dict(good, P_BRANCH="chatgpt/x"))["found"], "true")

    def _continue(self, now, old, env, boundary=True):
        import json, shutil, subprocess, base64
        if not shutil.which("node"):
            self.skipTest("node not installed")
        if boundary and "## Current state" not in now and "## Change log" not in now:
            now += "\n## Current state\n\n"  # real STATUS.md always has it
        script = claude_steps()["Wake the reviewer that dispatched Claude for another round"]["with"]["script"]
        harness = """
const [script, now, old, env] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
Object.assign(process.env, env);
const sent = [];
const github = {
  request: async () => ({data: now}),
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
        out = subprocess.run(["node", "-e", harness], input=json.dumps([script, now, old, env]),
                             capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def test_next_round_needs_a_new_reply_to_that_exact_review(self):
        sha = "a" * 40
        def marker(key, branch="claude/x", rnd=1):
            return "<!-- reply-to reviewer=%s branch=%s round=%d sha=%s -->" % (key, branch, rnd, sha)
        def env(key, event):
            return {"REVIEWER_EVENT": event, "DEBATE_BRANCH": "claude/x", "DEBATE_ROUND": "1",
                    "REVIEWED_SHA": sha, "STATUS_BEFORE": "b" * 40, "REPLY_MARKER": marker(key)}
        gem, cod = env("gemini", "gemini_replied"), env("codex", "chatgpt_replied")
        thread = "# Survey status\n\n## Review thread\n\n"
        reviews = ("**… — Gemini (automated review, round 1, branch `claude/x`).**\n\nReviewed branch commit `%s`.\n\n"
                   "**… — ChatGPT/Codex (automated review, round 1, branch `claude/x`).**\n\nReviewed branch commit `%s`.\n\n") % (sha, sha)
        reply = lambda m: "**2026-12-15 09:20 UTC — Claude (GitHub Action)** (reply on `claude/x`)\n" + m + "\n\n"
        old = thread + reviews
        # Both reviewers reviewed the same SHA; Claude answered only Gemini.
        now = thread + reply(marker("gemini")) + reviews
        self.assertEqual(self._continue(now, old, gem), ["claude_replied_gemini"])
        self.assertEqual(self._continue(now, old, cod), [])
        # Reverse: Claude answered only Codex.
        now = thread + reply(marker("codex")) + reviews
        self.assertEqual(self._continue(now, old, cod), ["claude_replied"])
        self.assertEqual(self._continue(now, old, gem), [])
        # A reply that already existed when the reviewer published does not count.
        stale = thread + reply(marker("gemini")) + reviews
        self.assertEqual(self._continue(stale, stale, gem), [])
        # A reply for a branch whose name extends this one, or for another round, does not count.
        for m in (marker("gemini", branch="claude/x-2"), marker("gemini", rnd=2)):
            self.assertEqual(self._continue(thread + reply(m) + reviews, old, gem), [])
        # The marker counts only directly under a dated Claude heading inside the Review thread
        # (Codex 09:04-09:12). Decoys: quoted in a reviewer entry, in Claude body text, under a
        # Claude heading in Open batch, and in a later section.
        m = marker("gemini")
        quoted = thread.replace("## Review thread\n\n", "## Review thread\n\n**… — ChatGPT/Codex (manual)**\n" + m + "\n\n")
        body = thread + "**2026-12-15 09:20 UTC — Claude (GitHub Action)** (reply)\n\nsome text\n" + m + "\n\n"
        openbatch = "# Survey status\n\n## Open batch\n\n**2026-12-15 — Claude**\n" + m + "\n\n## Review thread\n\n"
        decoys = [quoted + reviews, body + reviews, openbatch + reviews,
                  thread + reviews + "## Change log\n\n**2026-12-15 — Claude**\n" + m + "\n"]
        for d in decoys:
            self.assertEqual(self._continue(d, old, gem), [], d[:120])
        # A genuine reply above all of the decoys dispatches exactly the one chain.
        genuine = thread + reply(m) + "**… — ChatGPT/Codex (manual)**\n" + m + "\n\n" + reviews
        self.assertEqual(self._continue(genuine, old, gem), ["claude_replied_gemini"])
        self.assertEqual(self._continue(genuine, old, cod), [])
        # Reviewer entries contain their own level-two headings; a genuine reply below one (a
        # reviewer posted above Claude before this check ran) still counts (Codex 09:25).
        sub = thread + "**… — ChatGPT/Codex (automated review, round 2, branch `claude/x`).**\n\n## Thesis verdict — unchanged\n\n## Specific findings\n\n" + reply(m) + reviews
        self.assertEqual(self._continue(sub, old, gem), ["claude_replied_gemini"])
        self.assertEqual(self._continue(sub, old, cod), [])
        # Other order: Claude's reply above a reviewer entry with internal headings.
        top = thread + reply(m) + "**… — ChatGPT/Codex (automated review, round 2, branch `claude/x`).**\n\n## Thesis verdict — unchanged\n\n" + reviews
        self.assertEqual(self._continue(top, old, gem), ["claude_replied_gemini"])
        self.assertEqual(self._continue(top, old, cod), [])
        # The real sections after the thread still end it.
        for section in ("## Current state", "## Change log"):
            self.assertEqual(self._continue(thread + reviews + section + "\n\n" + reply(m), old, gem), [], section)
        # A complete heading-marker pair inside a fenced example is not a reply (Codex 03:47),
        # for ``` and ~~~~ fences; a genuine reply below the example still counts once.
        example = lambda f: "**… — Gemini (manual)**\n\n" + f + "\n" + reply(m) + f + "\n\n"
        for f in ("```", "~~~~"):
            self.assertEqual(self._continue(thread + example(f) + reviews, old, gem), [], f)
            self.assertEqual(self._continue(thread + example(f) + reply(m) + reviews, old, gem), ["claude_replied_gemini"], f)
            self.assertEqual(self._continue(thread + example(f) + reply(m) + reviews, old, cod), [], f)
        # A ~~~ line does not close a ``` fence, so the pair stays hidden.
        mismatched = thread + "```\n" + reply(m) + "~~~\n\n" + reviews
        self.assertEqual(self._continue(mismatched, old, gem), [])
        # Fail closed: with neither known section after the thread (one renamed, say), a reply
        # is not proven, even a genuine one, and an unknown section is never searched.
        self.assertEqual(self._continue(thread + reply(m) + reviews, old, gem, boundary=False), [])
        self.assertEqual(self._continue(thread + reviews + "## New Architecture\n\n" + reply(m), old, gem, boundary=False), [])
        # No originating blob: stop rather than guess.
        self.assertEqual(self._continue(thread + reply(marker("gemini")) + reviews, old, dict(gem, STATUS_BEFORE="")), [])
        # Round 3 ends the chain even with a valid reply.
        m3 = marker("gemini", rnd=3)
        self.assertEqual(self._continue(thread + reply(m3) + reviews, old, dict(gem, DEBATE_ROUND="3", REPLY_MARKER=m3)), [])

    def test_merge_squashes_the_approved_sha(self):
        prompt = " ".join(claude_steps()["Claude reviews and replies"]["with"]["prompt"].split())
        for needle in ("`git merge --squash APPROVED`", "require `git rev-parse FETCH_HEAD` == APPROVED",
                       "Immediately before `git push origin HEAD:main`", "if it is not APPROVED, do not push"):
            self.assertIn(needle, prompt)
        self.assertNotIn("git merge --squash <branch>", prompt)

    def test_prompt_carries_the_reply_marker(self):
        prompt = claude_steps()["Claude reviews and replies"]["with"]["prompt"]
        self.assertIn("steps.detect.outputs.marker", prompt)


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
