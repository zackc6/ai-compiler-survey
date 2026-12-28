"""Runs scripts/delete_merged_branches.py against a real local remote."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import delete_merged_branches as dmb  # noqa: E402

SCRIPT = SCRIPTS / "delete_merged_branches.py"


def git(cwd, *args):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, stderr=subprocess.STDOUT).strip()


class DeleteMergedBranches(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        git(root, "init", "-q", "--bare", "-b", "main", "remote.git")
        git(root, "init", "-q", "-b", "main", "work")
        self.repo = root / "work"
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.invalid")
        git(self.repo, "remote", "add", "origin", str(root / "remote.git"))
        self.commit("base")
        git(self.repo, "push", "-q", "origin", "main")

    def commit(self, name, message=None):
        (self.repo / name).write_text(name)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", message or name)
        return git(self.repo, "rev-parse", "HEAD")

    def branch(self, name, *files, start="main"):
        git(self.repo, "checkout", "-q", "-b", name, start)
        for f in files:
            self.commit(f)
        git(self.repo, "push", "-q", "origin", name)
        head = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "checkout", "-q", "main")
        return head

    def squash(self, message):
        git(self.repo, "commit", "-q", "--allow-empty", "-m", message)
        git(self.repo, "push", "-q", "origin", "main")

    def run_script(self, *args, expect=0, pulls=None):
        """Run against the local remote; `pulls` is what a stub `gh` returns, if given."""
        env = {"PATH": __import__("os").environ["PATH"], "HOME": str(self.repo)}
        if pulls is not None:
            stub = self.repo.parent / "bin"
            stub.mkdir(exist_ok=True)
            (stub / "pulls.json").write_text(json.dumps(pulls))
            (stub / "gh").write_text(f"#!/bin/sh\ncat {stub}/pulls.json\n")
            (stub / "gh").chmod(0o755)
            env.update(PATH=f"{stub}:{env['PATH']}", GITHUB_REPOSITORY="o/r")
        out = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.repo, env=env,
                             text=True, capture_output=True)
        self.assertEqual(out.returncode, expect, out.stdout + out.stderr)
        return out.stdout

    def remaining(self):
        return {line.split("refs/heads/")[1]
                for line in git(self.repo, "ls-remote", "--heads", "origin").splitlines()}

    def hook(self, name, body):
        path = self.repo.parent / "remote.git" / "hooks" / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    def test_squashed_branch_is_deleted_and_absence_is_confirmed(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        out = self.run_script()
        self.assertIn("remote ref confirmed absent", out)
        self.assertEqual(self.remaining(), {"main"})

    def test_unmerged_fresh_and_other_branches_are_kept(self):
        self.branch("claude/open", "a")
        self.branch("claude/fresh")
        self.branch("release/x", "b")
        self.run_script()
        self.assertEqual(self.remaining(), {"main", "claude/open", "claude/fresh", "release/x"})

    def test_branch_that_moved_after_the_squash_is_kept(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        git(self.repo, "checkout", "-q", "claude/batch")
        self.commit("later")
        git(self.repo, "push", "-q", "origin", "claude/batch")
        self.run_script()
        self.assertIn("claude/batch", self.remaining())

    def test_branch_the_batch_was_built_on_needs_its_own_supersedes_trailer(self):
        ledger = self.branch("claude/discovery", "ledger")
        head = self.branch("claude/sweep", "triage", start=ledger)
        self.squash(f"survey: sweep\n\nSquashed-From: claude/sweep@{head}")
        self.run_script()
        self.assertEqual(self.remaining(), {"main", "claude/discovery"})
        self.squash(f"status: cleanup\n\nSupersedes: claude/discovery@{ledger}")
        self.run_script()
        self.assertEqual(self.remaining(), {"main"})

    def test_unrelated_branch_sharing_an_ancestor_is_kept(self):
        shared = self.branch("claude/shared", "s")
        other = self.branch("chatgpt/other", start=shared)  # same head, never named
        head = self.branch("claude/batch", "a", start=shared)
        self.assertEqual(other, shared)
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        self.run_script()
        self.assertEqual(self.remaining(), {"main", "claude/shared", "chatgpt/other"})

    def test_prose_proposed_rejected_and_abbreviated_records_delete_nothing(self):
        head = self.branch("claude/batch", "a")
        for message in (
                f"status: proposed squash of claude/batch @ {head}; merge waits for Gemini",
                f"status: rejected\n\nSquashed from claude/batch at {head[:7]} was not agreed",
                f"status: x\n\nSquashed-From: claude/batch@{head[:12]}",
                f"status: x\n\nSquashed-From: claude/batch@{head}\n\nThe trailer above is quoted, not ours.",
                f"status: x\n\nExample follows\nSupersedes: claude/batch@{head}",
                f"Squashed-From: claude/batch@{head}",
                f"status: x\n\nSquashed-From: claude/other@{head}"):
            self.squash(message)
        out = self.run_script()
        self.assertIn("advisory only", out)
        self.assertIn("claude/batch", self.remaining())

    def test_trailer_inherited_through_a_merged_side_branch_is_not_a_record(self):
        head = self.branch("claude/batch", "a")
        git(self.repo, "checkout", "-q", "-b", "side")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", f"x\n\nSquashed-From: claude/batch@{head}")
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
        git(self.repo, "push", "-q", "origin", "main")
        self.run_script()
        self.assertIn("claude/batch", self.remaining())

    def test_trailer_beside_other_trailers_is_a_record(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: x\n\nbody\n\nSquashed-From: claude/batch@{head}\n"
                    "Co-Authored-By: Claude <noreply@anthropic.com>\nClaude-Session: https://x")
        self.run_script()
        self.assertEqual(self.remaining(), {"main"})

    def test_refused_deletion_is_reported_and_fails(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        self.hook("pre-receive", "exit 1\n")
        out = self.run_script(expect=1)
        self.assertIn("still exists on origin", out)
        self.assertNotIn("confirmed absent", out)
        self.assertIn("claude/batch", self.remaining())

    def test_recreated_branch_is_not_reported_deleted(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        self.hook("post-receive", f"git update-ref refs/heads/claude/batch {head}\n")
        out = self.run_script(expect=1)
        self.assertIn("surviving or recreated", out)
        self.assertIn("claude/batch", self.remaining())

    def test_pull_request_api_response_is_checked_for_merge_head_and_fork(self):
        head = self.branch("claude/pr", "a")

        def pull(sha, merged_at, repo="o/r"):
            return [{"merged_at": merged_at,
                     "head": {"ref": "claude/pr", "sha": sha, "repo": {"full_name": repo}}}]
        for kept in (pull(head, None), pull("a" * 40, "2026-12-28"), pull(head, "2026-12-28", "fork/r")):
            self.run_script(pulls=kept)
            self.assertIn("claude/pr", self.remaining())
        self.run_script(pulls=pull(head, "2026-12-28"))
        self.assertEqual(self.remaining(), {"main"})

    def test_dry_run_deletes_nothing(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        self.assertIn("would delete claude/batch", self.run_script("--dry-run"))
        self.assertIn("claude/batch", self.remaining())

    def test_merged_pull_request_counts_only_for_its_exact_head(self):
        merged = {("claude/pr", "a" * 40)}
        self.assertTrue(dmb.reason_merged("claude/pr", "a" * 40, "main", [], merged))
        head = self.branch("claude/pr", "a")
        cwd = pathlib.Path.cwd()
        self.addCleanup(__import__("os").chdir, cwd)
        __import__("os").chdir(self.repo)
        self.assertIsNone(dmb.reason_merged("claude/pr", head, "main", [], merged))


class AdvisoryRecords(unittest.TestCase):
    def test_prose_is_advisory(self):
        self.assertEqual(dmb.advisory_records("Squashed from claude/sweep-2026-12-21 at 38bf451 after"),
                         [("claude/sweep-2026-12-21", "38bf451")])


if __name__ == "__main__":
    unittest.main()
