#!/usr/bin/env python3
"""Delete agent branches whose content has been merged into main.

GitHub's "Automatically delete head branches" setting only covers pull requests. Most survey
batches are squashed onto main without one, so this script also reads the squash record that
claude-reply.yml writes. A `claude/*` or `chatgpt/*` branch is deleted only when its current head
is accounted for by one of:

  pull request   a merged pull request in this repository had exactly this head commit;
  trailer        a commit on main ends with a trailer naming this branch and exactly this head,
                 as a full 40-character SHA, in the message's final paragraph:
                   Squashed-From: <branch>@<sha>   the approved commit that was squashed;
                   Supersedes: <branch>@<sha>      a draft or discovery branch the batch replaced.

Nothing else deletes. Prose in a commit message ("squash of claude/x @ abc1234") is reported as
advisory and never acted on: it may describe a squash that was proposed and never happened, and a
short SHA may be ambiguous. Ancestry is not enough either: a branch the batch was built on is
deleted only when the squash records it with `Supersedes:` (ChatGPT/Codex, 28 December 2026).
A branch that moved after its merge has a different head and is kept. A branch with no commit of
its own (its head is already on main) is kept too, unless a merged pull request names it: it may be
freshly created. Deletion is conditional on the head still being the one that was checked, and a
deletion is reported only after a fresh lookup confirms the remote ref is absent.

Usage: delete_merged_branches.py [--dry-run]   (GITHUB_REPOSITORY and gh are needed for pull requests)
"""
import json
import os
import re
import subprocess
import sys

BRANCH = r"(?:claude|chatgpt)/[A-Za-z0-9._/-]+"
AGENT_BRANCH = re.compile(BRANCH)
TRAILERS = ("Squashed-From", "Supersedes")
RECORD = re.compile(rf"({BRANCH})@([0-9a-f]{{40}})")
# Older prose forms, reported only: "squash of claude/x @ <sha>", "Squashed from claude/x at <sha>".
PROSE = re.compile(
    rf"\bsquash(?:ed)?[ -](?:of|from):?\s+`?(?P<branch>{BRANCH})`?"
    r"\s*(?:@|\bat\b)\s*`?(?P<sha>[0-9a-f]{7,40})\b", re.IGNORECASE)


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, text=True, capture_output=True)


def squash_records(tip):
    """(kind, branch, sha) for each trailer on main's own commits.

    Git's trailer parser decides what a trailer is, so a trailer-shaped line in a prose paragraph
    is not one. Only first-parent commits count: a message brought in through a merged side branch
    records nothing about main (ChatGPT/Codex, 28 December 2026)."""
    found = []
    for kind in TRAILERS:
        values = git("log", "--first-parent",
                     f"--format=%(trailers:key={kind},valueonly,unfold)", tip).stdout
        for value in values.splitlines():
            if m := RECORD.fullmatch(value.strip()):
                found.append((kind, m[1], m[2]))
    return found


def advisory_records(messages):
    """(branch, sha) named in prose. Reported, never a reason to delete."""
    return [(m["branch"], m["sha"]) for m in PROSE.finditer(messages)]


def is_ancestor(old, new):
    result = git("merge-base", "--is-ancestor", old, new, check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"cannot compare {old} and {new}: {result.stderr.strip()}")
    return result.returncode == 0


def resolve(sha):
    """Full commit id, or None when the commit is no longer in this clone."""
    result = git("rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}", check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def reason_merged(branch, head, main, records, merged_heads):
    """Why this head counts as merged, or None to keep the branch."""
    if (branch, head) in merged_heads:
        return "head of a merged pull request"
    if is_ancestor(head, main):
        return None
    for kind, source, commit in records:
        if source == branch and commit == head:
            return f"main records {kind}: {branch}@{head[:12]}"
    return None


def remote_state(branch):
    """'absent', 'present' or 'unknown' for refs/heads/<branch> on origin, read afresh."""
    result = git("ls-remote", "--exit-code", "origin", f"refs/heads/{branch}", check=False)
    if result.returncode == 2:
        return "absent"
    if result.returncode == 0 and result.stdout.strip():
        return "present"
    return "unknown"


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


def delete(branch, head, reason):
    """Delete under a lease on head, then confirm absence. Returns True only when confirmed."""
    # The lease makes the server refuse if anyone pushed after the check.
    pushed = git("push", f"--force-with-lease=refs/heads/{branch}:{head}", "origin",
                 f":refs/heads/{branch}", check=False)
    state = remote_state(branch)
    detail = f"push exit {pushed.returncode}: {pushed.stderr.strip()}"
    if pushed.returncode == 0 and state == "absent":
        print(f"delete {branch} @ {head[:12]}: {reason}; remote ref confirmed absent")
        return True
    if state == "present":
        print(f"::warning::{branch} still exists on origin after the deletion attempt "
              f"(surviving or recreated; {detail})")
    elif state == "unknown":
        print(f"::warning::cannot tell whether {branch} was deleted: the remote lookup failed ({detail})")
    else:
        print(f"::warning::{branch} is absent but its deletion push failed, so this run does not "
              f"report deleting it ({detail})")
    return False


def main(argv):
    dry_run = "--dry-run" in argv
    git("fetch", "--quiet", "origin", "+refs/heads/*:refs/remotes/origin/*")
    branches = remote_branches()
    tip = resolve("refs/remotes/origin/main")
    if tip is None:
        raise RuntimeError("origin/main is not available")
    records = squash_records(tip)
    advisory = advisory_records(git("log", "--format=%B%x00", tip).stdout)
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    merged_heads = merged_pull_heads(repo, branches) if repo else set()
    failed = False
    for branch, head in sorted(branches.items()):
        if resolve(head) is None:
            print(f"keep   {branch}: moved while this ran")
            continue
        reason = reason_merged(branch, head, tip, records, merged_heads)
        if not reason:
            mentions = [sha for b, sha in advisory if b == branch and head.startswith(sha)]
            note = (f"; prose on main mentions {mentions[0]}, advisory only (needs a trailer)"
                    if mentions else "")
            print(f"keep   {branch} @ {head[:12]}: no merge recorded for this head{note}")
            continue
        if dry_run:
            print(f"would delete {branch} @ {head[:12]}: {reason}")
            continue
        failed |= not delete(branch, head, reason)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
