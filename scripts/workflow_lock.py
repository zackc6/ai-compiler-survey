#!/usr/bin/env python3
"""Fail closed on automated main pushes that touch maintainer-owned workflow paths."""
import subprocess
import sys

EXACT = {
    "AGENTS.md", "docs/RESEARCH_WORKFLOW_LOCK.md", "CODEOWNERS", "docs/CODEOWNERS",
    "scripts/workflow_lock.py", "scripts/test_workflow_lock.py",
    "scripts/test_review_workflows.py",
    "scripts/delete_merged_branches.py", "scripts/test_delete_merged_branches.py",
}
PREFIXES = (".github/", ".cursor/skills/survey/", ".cursor/rules/")
ZERO = "0" * 40

def protected(path):
    return path in EXACT or path.startswith(PREFIXES)

def changed_paths(old, new):
    # Disable rename detection: both deletion and creation must be checked.
    raw = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", old, new, "--"])
    return [p.decode("utf-8", "surrogateescape") for p in raw.split(b"\0") if p]

def blocked(old, new):
    if old == ZERO or new == ZERO:
        raise ValueError("main creation/deletion is a maintainer-only action")
    subprocess.run(["git", "merge-base", "--is-ancestor", old, new], check=True)
    return sorted(p for p in changed_paths(old, new) if protected(p))

def main():
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "--check-range":
            checks = [(sys.argv[2], sys.argv[3])]
        else:
            checks = []
            for line in sys.stdin:
                local_ref, local_oid, remote_ref, remote_oid = line.split()
                if remote_ref == "refs/heads/main":
                    checks.append((remote_oid, local_oid))
        for old, new in checks:
            paths = blocked(old, new)
            if paths:
                print("MANUAL_REVIEW_REQUIRED: protected workflow change; Zack must review and merge a dedicated PR.", file=sys.stderr)
                for path in paths:
                    print(repr(path), file=sys.stderr)
                return 1
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print("MANUAL_REVIEW_REQUIRED: could not safely validate the main push:", exc, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
