#!/usr/bin/env python3
"""Delete agent branches whose content has been merged into main.

GitHub's "Automatically delete head branches" setting only covers pull requests. Most survey
batches are squashed onto main without one, so this script also reads the squash record that
claude-reply.yml writes. A `claude/*` or `chatgpt/*` branch is deleted only when its current head
is accounted for by one of:

  pull request   a merged pull request in this repository had exactly this head commit;
  squash record  a commit on main names the approved commit it squashed, and that commit is the
                 branch's head or a descendant of it (a discovery branch that a sweep built on).

A branch that moved after its merge has a different head and is kept. A branch with no commit of
its own (its head is already on main) is kept too, unless a merged pull request names it: it may
be freshly created. Deletion is conditional on the head still being the one that was checked.

Usage: delete_merged_branches.py [--dry-run]   (GITHUB_REPOSITORY and gh are needed for pull requests)
"""
import json
import os
import re
import subprocess
import sys

AGENT_BRANCH = re.compile(r"(?:claude|chatgpt)/[A-Za-z0-9._/-]+")
# "Squashed-From: claude/x@<sha>" (the trailer), and the prose forms used before it:
# "squash of claude/x @ <sha>", "Squashed from claude/x at <sha>".
SQUASH = re.compile(
    r"\bsquash(?:ed)?[ -](?:of|from):?\s+`?(?P<branch>(?:claude|chatgpt)/[A-Za-z0-9._/-]+)`?"
    r"\s*(?:@|\bat\b)\s*`?(?P<sha>[0-9a-f]{7,40})\b", re.IGNORECASE)


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, text=True, capture_output=True)


def squash_records(messages):
    """(branch, sha) for every squash named in the text of main's commit messages."""
    return [(m["branch"], m["sha"]) for m in SQUASH.finditer(messages)]


def is_ancestor(old, new):
    result = git("merge-base", "--is-ancestor", old, new, check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"cannot compare {old} and {new}: {result.stderr.strip()}")
    return result.returncode == 0


def resolve(sha):
    """Full commit id, or None when the commit is no longer in this clone."""
    result = git("rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}", check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def reason_merged(branch, head, main, squashed, merged_heads):
    """Why this head counts as merged, or None to keep the branch."""
    if (branch, head) in merged_heads:
        return "head of a merged pull request"
    if is_ancestor(head, main):
        return None
    for source, commit in squashed:
        if head == commit or is_ancestor(head, commit):
            return f"squashed into main from {source} at {commit[:12]}"
    return None


def remote_branches():
    refs = {}
    for line in git("ls-remote", "--heads", "origin").stdout.splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/heads/")
        if AGENT_BRANCH.fullmatch(name):
            refs[name] = sha
    return refs


def merged_pull_heads(repo, branches):
    """(branch, head) of merged same-repository pull requests into main for these branches."""
    owner, found = repo.split("/")[0], set()
    for branch in branches:
        raw = subprocess.run(
            ["gh", "api", "-X", "GET", f"repos/{repo}/pulls", "-f", "state=closed",
             "-f", "base=main", "-f", f"head={owner}:{branch}", "-f", "per_page=100"],
            check=True, text=True, capture_output=True).stdout
        for pull in json.loads(raw):
            source = pull["head"].get("repo") or {}
            if pull.get("merged_at") and source.get("full_name") == repo:
                found.add((pull["head"]["ref"], pull["head"]["sha"]))
    return found


def main(argv):
    dry_run = "--dry-run" in argv
    git("fetch", "--quiet", "origin", "+refs/heads/*:refs/remotes/origin/*")
    branches = remote_branches()
    tip = resolve("refs/remotes/origin/main")
    if tip is None:
        raise RuntimeError("origin/main is not available")
    records = squash_records(git("log", "--format=%B%x00", tip).stdout)
    squashed = [(b, full) for b, sha in records if (full := resolve(sha))]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    merged_heads = merged_pull_heads(repo, branches) if repo else set()
    failed = False
    for branch, head in sorted(branches.items()):
        if resolve(head) is None:
            print(f"keep   {branch}: moved while this ran")
            continue
        reason = reason_merged(branch, head, tip, squashed, merged_heads)
        if not reason:
            print(f"keep   {branch} @ {head[:12]}: no merge recorded for this head")
            continue
        if dry_run:
            print(f"would delete {branch} @ {head[:12]}: {reason}")
            continue
        # The lease makes the server refuse if anyone pushed after the check.
        pushed = git("push", f"--force-with-lease=refs/heads/{branch}:{head}", "origin",
                     f":refs/heads/{branch}", check=False)
        if pushed.returncode == 0:
            print(f"delete {branch} @ {head[:12]}: {reason}")
        else:
            failed = True
            print(f"::warning::could not delete {branch}: {pushed.stderr.strip()}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
