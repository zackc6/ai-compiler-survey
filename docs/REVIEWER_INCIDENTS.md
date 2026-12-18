# Reviewer-infrastructure incidents

A reviewer workflow that fails is **not** an objection. `codex-review.yml` and
`gemini-review.yml` gate their publishing job on the model job succeeding, so when the
model step fails nothing reaches the `STATUS.md` review thread and the only visible trace
is a red check next to the candidate. That has been misread as a vote against a batch more
than once, which is why this file exists: every entry gives the run, the step, the verbatim
message and what does and does not clear it.

Before treating a red reviewer check as an objection, open the run's log. Before treating a
missing review as silence, do the same.

## 2026-12-18 — Gemini, session turn budget (`FatalTurnLimitedError`, code 53)

[Run 50243794968](https://github.com/zackc6/ai-compiler-survey/actions/runs/50243794968/job/154962434903),
push-triggered review of PR #27, step **Independent Gemini review**.

**Which head it reviewed.** That run's own `head_sha` is
`09881986b0fd9170b093dba75d49c94cfcd049dc`, the branch's first head, committed at
`06:54:47Z`; `af1c68f55609f7ffcbfbbb7b29b2d56d1b29bb7b` came later, at `07:09:33Z`, and was
reviewed by the separate [run 50245787918](https://github.com/zackc6/ai-compiler-survey/actions/runs/50245787918),
which succeeded. Both facts are in the runs API and need no log access. The distinction
matters because this workflow resolves and fetches the live branch head in its *Resolve and
fetch agent branch* step, so a run's `head_sha` and the candidate it reviews can legitimately
differ; here they do not.

**What the quote rests on.** The public check annotation shows only `exit code 1` and
invalid JSON on stderr. The excerpt below comes from an authenticated read of the job log
(`gh run view 50243794968 --log`), which the reviewers cannot perform — the jobs-log endpoint
returns HTTP 403 to them — so on their side the error *type* stays an unverified
maintainer report, corroborated only by the annotation's exit code and by the remedy
matching the setting this batch changes. Verbatim, from `::: Gemini CLI STDERR :::` at
`2026-12-18T06:58:12Z`:

```
{
  "session_id": "8f170724-3da9-4178-973a-84b02a48d197",
  "error": {
    "type": "FatalTurnLimitedError",
    "message": "Reached max session turns for this session. Increase the number of turns by specifying maxSessionTurns in settings.json.",
    "code": 53
  }
}
```

The line immediately before it is `Error executing tool run_shell_command: Tool execution
denied by policy.`, which is the read-only tool allowlist working as intended and is not the
failure.

**Cause.** The cap was this repository's own. gemini-cli defaults `model.maxSessionTurns` to
`-1`, unlimited; `gemini-review.yml` set `40`. A full review reads `AGENTS.md`, the survey
skill and several `SURVEY.md` sections, walks the diff and fetches the primaries, so 40 turns
is a budget an honest review can exhaust.

**What cleared it.** A `workflow_dispatch` re-review
([run 50244401783](https://github.com/zackc6/ai-compiler-survey/actions/runs/50244401783))
started at 06:59 UTC, completed the model review at 07:01 and finished publication at 07:02,
and wrote AGREE to merge. That run's `head_sha` is `be96798`, the `main`
commit the dispatch ran from, which says nothing about the candidate; what establishes that
it reviewed the *same* head is its published entry in `STATUS.md`'s review thread —
"2026-12-18 07:01 UTC — Gemini (automated review, round 2, …). Reviewed branch commit
`09881986b0fd9170b093dba75d49c94cfcd049dc`" — which is on `main` and readable without
authentication. Same candidate, same settings, the failure at 06:58:12 and the successful
review completing at 07:01:47, one failure and one AGREE: that is the signature of a
per-session budget rather than a quota or a bad candidate. The cap is
now 150; the job's `timeout-minutes: 30` is the real bound.

## 2026-12-17 — Gemini, daily request cap (HTTP 429)

[Run 49975874470](https://github.com/zackc6/ai-compiler-survey/actions/runs/49975874470),
push-triggered review of `claude/project-thread-03nawd` head `cc7f89f`, 04:27 UTC. Verbatim:

```
Quota exceeded for metric: generativelanguage.googleapis.com/generate_requests_per_model_per_day,
limit: 250, model: gemini-3.1-pro, description: Generate content requests per day limit
exceeded on Tier 1. See https://aistudio.google.com/docs/rate-limits.
```

**A top-up does not clear this one** — it is a per-day request ceiling, so only a higher
AI Studio tier or the day rolling over does. It is a different failure from credit depletion
(HTTP 402), which a top-up does clear. Cause was volume: every push starts a fresh round for
both reviewers, so batching fixes into one commit is the cheap mitigation.

## Reading the kinds apart

| Kind | Where it shows | Clears by |
|---|---|---|
| `FatalTurnLimitedError` code 53 | job log, review step | raising `model.maxSessionTurns`; retrying the same head |
| HTTP 402, prepaid credits depleted | job log, review step | a top-up |
| HTTP 429 `generate_requests_per_model_per_day` | job log, review step | a higher tier, or the next day |
| Missing `GEMINI_API_KEY` | "Check API key" step, explicit `::error::` | setting the secret |
| Codex `Quota exceeded. Check your plan and billing details.` | job log, review step | OpenAI billing |

In every one of these the workflow failed and the reviewer never spoke, so the candidate is
unreviewed rather than rejected. `gemini-review.yml` now says as much in its own run summary
when its review step fails, and gives the dispatch command that re-reviews the same head
without moving it — moving the head would void the other reviewers' votes.
