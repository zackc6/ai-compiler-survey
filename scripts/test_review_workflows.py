"""Static regressions for the three-agent review workflows (maintainer, 15 December 2026: a batch
merges only when Claude, ChatGPT/Codex and Gemini all AGREE).

Pins: the claude-reply.yml push detector recognises ChatGPT, Codex and Gemini Review-thread
headings and not Claude's own; the heading each reviewer job writes matches that detector; the
Gemini model job is read-only; Claude's merge step requires both reviewers; and each reviewer
gets its own dispatch chain."""
import pathlib, re, unittest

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
        for needle in ("equals the branch's current head", "is stale once the branch has moved",
                       "git ls-remote origin refs/heads/<branch>", "Record both SHAs in the MERGE SUMMARY"):
            self.assertIn(needle, prompt)

    def test_reply_is_bound_to_one_review_entry(self):
        st = claude_steps()
        detect = st["Detect a new reviewer entry in the Review thread"]
        self.assertEqual(detect["env"]["P_SHA"], "${{ github.event.client_payload.branch_sha }}")
        self.assertIn("Reviewed branch commit", detect["run"])
        prompt = st["Claude reviews and replies"]["with"]["prompt"]
        self.assertIn("${{ steps.detect.outputs.target }}", prompt)
        self.assertNotIn("github.event.client_payload", prompt, "payload must reach the prompt only after validation")

    def test_next_round_needs_a_matching_claude_reply(self):
        """Run the wake step's script against stub STATUS.md texts (needs node)."""
        import json, shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("node not installed")
        step = claude_steps()["Wake the reviewer that dispatched Claude for another round"]
        script = step["with"]["script"]
        sha = "a" * 40
        review = "**2026-12-15 09:00 UTC — Gemini (automated review, round 1, branch `claude/x`).**\n\nReviewed branch commit `" + sha + "`.\n\nOBJECT ...\n"
        cases = {
            "replied": "**2026-12-15 09:20 UTC — Claude (GitHub Action)** (reply to Gemini 09:00 UTC on `claude/x`)\n\n" + review,
            "other_branch": "**2026-12-15 09:20 UTC — Claude (GitHub Action)** (reply on `claude/y`)\n\n" + review,
            "codex_only": "**2026-12-15 09:10 UTC — ChatGPT/Codex (automated review, round 1, branch `claude/x`).**\n\n" + review,
        }
        harness = """
const [script, text, env] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
Object.assign(process.env, env);
const sent = [];
const github = {
  request: async () => ({data: text}),
  rest: {repos: {
    getBranch: async () => ({}),
    createDispatchEvent: async (a) => { sent.push(a.event_type); },
  }},
};
const core = {warning: () => {}, notice: () => {}};
const context = {repo: {owner: 'o', repo: 'r'}};
(async () => { await (new Function('github', 'core', 'context', 'return (async () => {' + script + '})()'))(github, core, context);
  console.log(JSON.stringify(sent)); })();
"""
        env = {"REVIEWER_EVENT": "gemini_replied", "DEBATE_BRANCH": "claude/x", "DEBATE_ROUND": "1", "REVIEWED_SHA": sha}
        got = {}
        for name, body in cases.items():
            text = "# Survey status\n\n## Review thread\n\n" + body
            out = subprocess.run(["node", "-e", harness], input=json.dumps([script, text, env]),
                                 capture_output=True, text=True, check=True).stdout
            got[name] = json.loads(out)
        self.assertEqual(got, {"replied": ["claude_replied_gemini"], "other_branch": [], "codex_only": []})

if __name__ == "__main__":
    unittest.main()
