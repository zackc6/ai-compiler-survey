"""Runs scripts/delete_merged_branches.py against a real local remote."""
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
        self.commit("squashed", message)
        git(self.repo, "push", "-q", "origin", "main")

    def run_script(self, *args):
        env = {"PATH": __import__("os").environ["PATH"], "HOME": str(self.repo)}
        out = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.repo, env=env,
                             text=True, capture_output=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        return out.stdout

    def remaining(self):
        return {line.split("refs/heads/")[1]
                for line in git(self.repo, "ls-remote", "--heads", "origin").splitlines()}

    def test_squashed_branch_is_deleted(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"survey: batch\n\nSquashed-From: claude/batch@{head}")
        self.run_script()
        self.assertEqual(self.remaining(), {"main"})

    def test_unmerged_fresh_and_other_branches_are_kept(self):
        self.branch("claude/open", "a")
        self.branch("claude/fresh")
        self.branch("release/x", "b")
        self.run_script()
        self.assertEqual(self.remaining(), {"main", "claude/open", "claude/fresh", "release/x"})

    def test_branch_that_moved_after_the_squash_is_kept(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"Squashed-From: claude/batch@{head}")
        git(self.repo, "checkout", "-q", "claude/batch")
        self.commit("later")
        git(self.repo, "push", "-q", "origin", "claude/batch")
        self.run_script()
        self.assertIn("claude/batch", self.remaining())

    def test_branch_the_batch_was_built_on_is_deleted_with_it(self):
        ledger = self.branch("claude/discovery", "ledger")
        head = self.branch("claude/sweep", "triage", start=ledger)
        self.squash(f"Squashed-From: claude/sweep@{head}")
        self.run_script()
        self.assertEqual(self.remaining(), {"main"})

    def test_dry_run_deletes_nothing(self):
        head = self.branch("claude/batch", "a")
        self.squash(f"Squashed-From: claude/batch@{head}")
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


class SquashRecords(unittest.TestCase):
    def test_forms_on_main(self):
        for text, want in (
            ("Squashed-From: claude/x@" + "a" * 40, ("claude/x", "a" * 40)),
            ("(squash of claude/rattle-verification-2026-12-23 @ a27ca91)",
             ("claude/rattle-verification-2026-12-23", "a27ca91")),
            ("Squashed from claude/sweep-2026-12-21 at 38bf451 after",
             ("claude/sweep-2026-12-21", "38bf451")),
        ):
            self.assertEqual(dmb.squash_records(text), [want])

    def test_review_notes_are_not_squash_records(self):
        for text in ("status: reply on claude/x (reviewed a27ca91; merge waits)",
                     "merge waits; AGREE to squash claude/x @ a27ca91",
                     "Squash of claude/x (fc55442..516a5a5)"):
            self.assertEqual(dmb.squash_records(text), [])


if __name__ == "__main__":
    unittest.main()
