# Reviewer-infrastructure incidents

A reviewer workflow that fails is **not** an objection. `codex-review.yml` and
`gemini-review.yml` gate their publishing job on the model job succeeding, so when the
model step fails nothing reaches the `STATUS.md` review thread and the only visible trace
is a red check next to the candidate. That has been misread as a vote against a batch more
than once, which is why this file exists: every entry gives the run, the step, the verbatim
message and what does and does not clear it.

Before treating a red reviewer check as an objection, open the run's log. Before treating a
missing review as silence, do the same.

## 2026-12-23 — Codex, organization refused for Codex usage (`codex_byok_restricted_by_api_credit_promo`)

[Run 51282092978](https://github.com/zackc6/ai-compiler-survey/actions/runs/51282092978),
push-triggered review at 08:02:42 UTC of `claude/sweep-2026-12-21` head `5fa0f32`, step
**Independent Codex review**. The two steps before it — *Check API key* and *Write the
reviewer's Codex home* — both succeeded, so the secret was present and the sandbox was built;
the failure is the API refusing the request. Verbatim, from an authenticated read of the job
log (`gh api repos/zackc6/ai-compiler-survey/actions/runs/51282092978/logs`), printed twice
before `openai/codex-action/v1/dist/main.js` aborts:

```
ERROR: {
  "error": {
    "code": "codex_byok_restricted_by_api_credit_promo",
    "message": "This organization cannot be used for Codex usage because it is enrolled in the monthly API Credits benefit with ChatGPT subscriptions. To enable Codex usage, an Organization Owner must cancel the benefit on https://platform.openai.com/settings/organization/billing/overview.",
    "param": null,
    "type": "invalid_request_error"
  }
}
```

**This is not quota exhaustion, and it is the first kind in this file that is a product
policy rather than money or a cap.** The 2026-12-16 Codex outage was `Quota exceeded. Check
your plan and billing details.` — an empty balance. Here the key is accepted and the
*organization* is refused, because enrolling it in the ChatGPT-subscription API-credits
benefit makes it ineligible for Codex. The type is `invalid_request_error`, returned in about
a second, so no top-up and no new key issued from the same organization clears it: the
refusal attaches to the organization, not to the credential. Only an organization owner can
cancel the benefit, and cancelling forfeits unused promotional credits immediately while
purchased credits remain.

**Window, from the runs API** (`actions/workflows/codex-review.yml/runs`, no log access
needed — every run below is `conclusion: failure` at the same step):

| Run | Time (UTC) | Event | Head |
|---|---|---|---|
| [50705641502](https://github.com/zackc6/ai-compiler-survey/actions/runs/50705641502) | 2026-12-21 01:10:10 | push | `28d0192` — **last green before the outage** |
| [51282092978](https://github.com/zackc6/ai-compiler-survey/actions/runs/51282092978) | 2026-12-23 08:02:42 | push | `5fa0f32` |
| [51283831928](https://github.com/zackc6/ai-compiler-survey/actions/runs/51283831928) | 2026-12-23 08:12:22 | push | `e981881` |
| [51284870413](https://github.com/zackc6/ai-compiler-survey/actions/runs/51284870413) | 2026-12-23 08:18:03 | push | `c7835e3` |
| [51289384482](https://github.com/zackc6/ai-compiler-survey/actions/runs/51289384482) | 2026-12-23 08:42:37 | dispatch | `2a2c0f8` |
| [51302605800](https://github.com/zackc6/ai-compiler-survey/actions/runs/51302605800) | 2026-12-23 09:52:26 | dispatch | `9dae98d` |
| [51303174962](https://github.com/zackc6/ai-compiler-survey/actions/runs/51303174962) | 2026-12-23 09:55:25 | dispatch | `9dae98d` |
| [51304473041](https://github.com/zackc6/ai-compiler-survey/actions/runs/51304473041) | 2026-12-23 10:02:14 | dispatch | `9dae98d` — **first green after it** |

There is no Codex run between 2026-12-21 01:10 and 2026-12-23 08:02, so the onset is bounded
by those two instants and not observed; the repository was quiet over the weekend.

**What cleared it is unknown.** Dispatching the same branch head `9dae98d` at 09:55 failed and
at 10:02 — six and a half minutes later, with nothing pushed in between — succeeded. The
maintainer was asked and has not said which change on the OpenAI side took effect, so the
honest record is that the refusal stopped and the cause of its stopping is unattributed. Do
not write that cancelling the benefit fixed it: that remedy was described to the maintainer
but never confirmed as performed.

**Not part of this incident:** four later `workflow_dispatch` runs the same morning
([51306868552](https://github.com/zackc6/ai-compiler-survey/actions/runs/51306868552),
[51310363017](https://github.com/zackc6/ai-compiler-survey/actions/runs/51310363017),
[51311311807](https://github.com/zackc6/ai-compiler-survey/actions/runs/51311311807),
[51312688695](https://github.com/zackc6/ai-compiler-survey/actions/runs/51312688695)) also
show `failure`, but at the earlier *Resolve and fetch Claude branch* step and with the review
step skipped. Those are maintainer dispatch errors — a head that had already moved, and an
`inputs[round]` outside the workflow's accepted range of 1-3, which fails with
`Invalid round (1-3): <n>`. A red Codex check is worth one look at which step failed before it
is filed as anything.

**Effect while it lasted.** With the merge rule unanimous across Claude, ChatGPT/Codex and
Gemini, and reaffirmed by the maintainer at 08:34 UTC that morning, no batch in the repository
could merge for those two hours however complete it was: two candidates
(`claude/rattle-verification-2026-12-23` and `claude/sweep-2026-12-21`) sat with Gemini's
AGREE and no Codex vote. A reviewer outage is therefore a merge outage, which is why these
entries record the window rather than only the message.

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
| Codex `codex_byok_restricted_by_api_credit_promo` | job log, review step | an organization owner cancelling the API-credits benefit; **not** a top-up or a new key from the same organization |
| Codex `Invalid round (1-3): <n>`, or a moved head | *Resolve and fetch Claude branch* step, review step skipped | correcting the dispatch — not a reviewer failure at all |

In every one of these the workflow failed and the reviewer never spoke, so the candidate is
unreviewed rather than rejected. `gemini-review.yml` now says as much in its own run summary
when its review step fails, and gives the dispatch command that re-reviews the same head
without moving it — moving the head would void the other reviewers' votes.
