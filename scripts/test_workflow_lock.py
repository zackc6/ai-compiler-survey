import pathlib
import subprocess
import sys
import tempfile
import unittest

GUARD = pathlib.Path(__file__).resolve().with_name("workflow_lock.py")
def git(cwd, *args):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()

class WorkflowLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.invalid")
        self.write("STATUS.md", "before")
        self.write(".github/workflows/review.yml", "before")
        self.write("AGENTS.md", "before")
        self.base = self.commit()
    def write(self, path, content):
        path = self.repo / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    def commit(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "test")
        return git(self.repo, "rev-parse", "HEAD")
    def push(self, end, ref="main"):
        return subprocess.run([sys.executable, str(GUARD), "origin", "unused"],
            cwd=self.repo, input=f"refs/heads/{ref} {end} refs/heads/{ref} {self.base}\n",
            text=True, capture_output=True)
    def test_status_only_allowed(self):
        self.write("STATUS.md", "after")
        self.assertEqual(self.push(self.commit()).returncode, 0)
    def test_evidence_allowed(self):
        self.write("reference/publications/test.md", "new evidence")
        self.assertEqual(self.push(self.commit()).returncode, 0)
    def test_workflow_edit_blocked_on_main_but_proposal_branch_allowed(self):
        self.write(".github/workflows/review.yml", "after")
        end = self.commit()
        self.assertNotEqual(self.push(end).returncode, 0)
        self.assertEqual(self.push(end, "chatgpt/proposal").returncode, 0)
    def test_protected_rename_blocked(self):
        (self.repo / "AGENTS.md").rename(self.repo / "unprotected.md")
        self.assertNotEqual(self.push(self.commit()).returncode, 0)
    def test_new_reviewer_workflow_blocked(self):
        self.write(".github/workflows/new-reviewer.yml", "proposal")
        self.assertNotEqual(self.push(self.commit()).returncode, 0)
    def test_codeowners_creation_blocked(self):
        self.write(".github/CODEOWNERS", "@zackc6")
        self.assertNotEqual(self.push(self.commit()).returncode, 0)

if __name__ == "__main__":
    unittest.main()
