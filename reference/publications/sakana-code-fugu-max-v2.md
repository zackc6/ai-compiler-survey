# Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Sakana AI |
| **Publisher** | Company announcement (sakana.ai) · GitHub |
| **Type** | company |
| **Group** | Controller improvement |
| **Link** | [Primary source](https://sakana.ai/sakana-code-release/) |
| **Evidence tier** | C: background for the controller-versus-model question; no compiler, kernel or code-optimization task is evaluated |
| **Version / reviewed** | Announcement of 15 December 2026; reviewed 16 December 2026; table, per-benchmark scores, task and trial counts, license, prices, release date, SWE-PolyBench note and "first turn" quote re-checked against the announcement 16 December 2026 |

## Key contributions

Two artifacts released together. **Sakana Code** is an open-source coding agent: a frontend-agnostic Rust core, a command-line interface for macOS and Linux, a macOS desktop application, and plugin software development kits, with a pluggable control loop, toolset, middleware and user interface, editable system-prompt templates, and custom middleware written in WebAssembly. **Fugu Max v2** is a hosted orchestration model that routes each piece of work to an open, closed or customized model, trained end to end to make that routing choice, with mid-response re-routing when a downstream model fails. The announcement frames the pair as "closing the loop for recursive self-improvement": execution signals from the harness improve the model, and the model in turn refines and extends the harness.

## Summary

The release is a product announcement, not a study. Its one methodologically interesting artifact is a **complete two-harness-by-two-model comparison** — Sakana Code and Codex, each run with Fugu Max v2 and with GPT-6.2 Sol, on the same five benchmarks — plus one additional Pi + Fugu Max v2 observation. Five of the six possible harness-model combinations are reported; Pi + GPT-6.2 Sol is absent. Within the two-by-two, the harness contribution can be read at a fixed model and the model contribution at a fixed harness. This is the axis the survey cares about in [Harness Evolution Hits a Ceiling](harness-evolution-ceiling.md) — whether to change the controller or change the model — measured here by a vendor on its own stack.

The loop itself is **not measured**. The announcement states that this release is "just the first turn of the loop". It does not say that Fugu Max v2 was trained on traces collected from Sakana Code, does not say the model modified or extended the harness, and reports no before/after result across rounds. The harness table is a single snapshot. [MASS](https://sakana.ai/mass/) (Multi-Agent Self-Supervision, one model acting as task solver, workflow improver and evaluator, retrained on successful workflow traces) is linked as separate prior work with no numbers restated here.

The agent core and command-line interface are Apache 2.0 at [SakanaAI/SakanaCode](https://github.com/SakanaAI/SakanaCode) (license and description verified directly against the GitHub API, 16 December 2026; the announcement itself names the license but no repository URL). Fugu Max v2 is priced at $1.00 per million input tokens, $4.50 per million output tokens and $0.10 per million cached input tokens.

## Key takeaways

**Harness-by-model comparison (five of six combinations), five-benchmark average and cost per task** (Terminal-Bench 4.0, DeepSWE, Terminal-Bench 2.1, SWE-Bench Pro, SWE-Atlas-QnA; 1,120 tasks and 3,112 trials per harness and effort setting; three trials per task on the first four benchmarks and one on SWE-Atlas-QnA; Fugu scores are averages of three repetitions). The two columns have **different denominators**: the score is the five-benchmark average, but the announcement's cost column is headed "Cost per task (USD, all trials on 6 benchmarks)" and defined as total spend over all trials divided by the number of trials, with SWE-Atlas judge calls excluded. It is therefore a cost per trial over six benchmarks, including SWE-PolyBench Verified, which is excluded from the score (see the caveats):

| Harness + model | xhigh | $/task | high | $/task |
|---|---|---|---|---|
| Sakana Code + Fugu Max v2 | 75.4 | 0.57 | 72.1 | 0.33 |
| Pi + Fugu Max v2 | 73.4 | 0.55 | 68.5 | 0.33 |
| Codex + Fugu Max v2 | 72.5 | 0.59 | 72.2 | 0.38 |
| Sakana Code + GPT-6.2 Sol | 65.7 | 0.65 | 66.5 | not measured |
| Codex + GPT-6.2 Sol | 64.8 | 0.61 | 65.8 | 0.43 |

For Sakana Code + Fugu Max v2 at xhigh the per-benchmark scores are 65.6, 80.5, 90.6, 58.1 and 82.3 in the order above; these average to the reported 75.4, which is the one internal consistency check the published figures permit.

**Within the Sakana Code versus Codex two-by-two, the model swap moves the average more than the harness swap.** At xhigh, swapping the model at a fixed harness is worth 9.7 points (Sakana Code) and 7.7 points (Codex); swapping the harness at a fixed model is worth 2.9 points (Fugu Max v2) and 0.9 points (GPT-6.2 Sol). At "high" the same ordering holds (model swaps 5.6 and 6.4 points; harness swaps −0.1 and 0.7 points), and the vendor's own harness scores 0.1 points lower than Codex with Fugu Max v2 (72.1 against 72.2), with uncertainty unreported. The Pi + Fugu Max v2 row has no GPT-6.2 Sol counterpart, so it adds a harness observation at one model, not a model contrast. These differences are arithmetic on the vendor's published averages, not a significance test; no uncertainty is reported for the averages.

**Model-level results** (Fugu Max v2 score, cost per task, strongest compared model), third-party figures taken from the sources the announcement names — OpenRouter, Artificial Analysis and Zapier — at those sources' own settings: Terminal-Bench 4.0 72.2 xhigh / 67.7 high, $1.53 / $0.82, against Kimi K3.1 Pro 68.8 max at $3.90; DeepSWE 85.0 high, $0.56, against Gemini 4 Carbon 79.6 at $6.15; SWE-Atlas-QnA 76.9 / 76.1, $0.89 / $0.46, against Gemini 4 Neon 71.8 at $1.57; MMMU-Pro (Vision) 89.0 high, $0.03, against Claude Opus 5.5 81.8 at $0.026; SWE-Fish 2.0 (Sakana's own internal benchmark) 80.2 / 76.7, $0.29 / $0.16, against Gemini 4 Neon 83.6 xhigh at $1.81; AutomationBench 55.3 / 53.2, $0.29 / $0.14, against Gemini 4 Neon 56.3 xhigh at $1.69; Tau3-Banking 52.9 high, $0.27, against Kimi K3.1 Pro 54.6 at $0.66; Terminal-Bench-Science 0.1 69.0 high, $1.48, against GPT-6.2 Astra 78.6 xhigh at $6.27. The consistent claim across these rows is the announcement's own denominator, **cost per task**, rather than top score: Fugu Max v2 is behind the leader on four of the eight. Cost per *resolved* task is a different quantity whenever the resolve rate is below 100%, and the announcement does not report it; Compatible binary resolution rates and aggregation weights are not established across these benchmark rows, so cost per resolution is not derived.

**Training changes stated for Fugu Max v2:** multi-stage training that first maximizes performance and then rewards cost-efficient orchestration; a rebuilt pipeline supporting stable lower-precision training at larger scale; more data and tasks drawn from real agentic usage; adaptive mid-response re-routing on outage or terminal failure. No parameter count or base model is stated, and the announcement does not claim the model was produced by an agent or by evolution.

## Why it matters for this survey

It informs the controller-versus-model row of the optimizer-workflow mechanism table, and it is the rare case where the two are crossed rather than compared one at a time. Read alongside [Harness Updating Is Not Harness Benefit](harness-updating-not-benefit.md) and [Harness-Delta Attribution](harness-delta-attribution.md), the comparison points the same way those do: the harness is the smaller of the two levers here, and the vendor's own harness advantage does not survive a change of effort setting. That is a mild counterweight to the harness-evolution direction in [Meta-Harness](meta-harness.md), [Harmony Harness](harmony-harness.md) and [Harness²](harness2.md). It is not evidence against the vendor's interest: Sakana sells the model as well as the harness and benefits from showing the model's value, so this is one co-developed evidence family with no independent replication, weighed no higher than any other single-vendor result.

The release is from an organization already in the index: Sakana AI is a listed affiliation on [Darwin Gödel Machine](darwin-godel-machine.md), and its [MASS](https://github.com/SakanaAI/mass) and ShinkaEvolve lines are the same self-improvement research lineage. Under the discovery rule that a system from a tracked organization is in scope the day it ships, this belongs in the index whether or not a paper follows.

For the thesis it is background only. There is no compiler, kernel, GPU, CUDA or performance-optimization task anywhere in the evaluation; "performance" throughout means benchmark resolve rate and dollars per task. Coding-task and terminal-task success is not compiler optimization, the same caveat that applies to Darwin Gödel Machine.

## Limits / caveats

- **The loop is a direction, not a result.** The announcement's own words put this at the first turn. No round-over-round measurement, no statement that the model trained on harness traces, no statement that the model edited the harness. A recursive-self-improvement claim with no second turn cannot be read as controller-improvement evidence; it is a stated intention.
- **Harness and model are co-developed by one vendor**, so Sakana Code + Fugu Max v2 is not an arm's-length comparison, and the release discloses no holdout or decontamination procedure (an undisclosed holdout, not an established absence of one). The four reporting controls this survey requires of a controller claim — a sealed held-out workload family, a common budget envelope, unmanipulable proxy anchors and an independent audit — are not established as met by this release, which is a failure of disclosure and not a demonstration that each underlying control was absent.
- **No non-agentic or conventional baseline exists anywhere in the release.** Every comparison is agent-to-agent or model-to-model. Under the survey's rule for choosing among conventional, learned and agentic optimization, that makes this a prospective comparator at most, never weakening evidence and never a strengthening data point.
- **The five-benchmark average mixes trial counts** (three repetitions on four benchmarks, one on SWE-Atlas-QnA) and is reported without uncertainty, so the 0.1-point gap at the "high" setting and the 2.9-point gap at xhigh are not separated from run-to-run variation.
- **"Effort" (high, xhigh, max) is never defined.** What the setting controls is unstated, yet it is the axis on which the vendor's harness advantage disappears, so the comparison cannot be interpreted.
- **The model arm is not a model-capability arm alone.** Fugu Max v2 is an orchestration model that routes work to other models, so swapping it in also changes which models run, the inference spent and the orchestration choices; with effort undefined, the model gap cannot be attributed to model capability. Conventional search, learned routing, fixed workflows and vendor libraries remain viable alternatives that no matched comparison here tests.
- **Acknowledged benchmark hygiene failure.** SWE-PolyBench Verified is excluded from the averages because "the trial setting was not the same": the Sakana Code + Fugu Max v2, Codex + Fugu Max v2 and Codex + GPT-6.2 Sol runs did not isolate the agent's network, and some agents downloaded the task's reference fix; only the Pi + Fugu Max v2 and Sakana Code + GPT-6.2 Sol runs were network-isolated. Three of the four two-by-two cells are thus non-isolated and one is isolated. The score is reported for reference only, but its trials remain in the six-benchmark cost column, so the dollar figures in the table above are not matched across configurations and are not a cost for the five-benchmark scores. Terminal-Bench 4.0 also differs between the model-level and harness tables because a different scaffold is used, so those two numbers are not comparable.
- **Third-party scores are not re-measured**, and are taken at the comparison sources' own settings rather than matched to Sakana's.
- **The experiment that would make this relevant:** run a complete factorial version of this comparison on compiler or kernel workloads — harness varied at a fixed model, model varied at a fixed harness, plus a conventional autotuner arm — under matched total development and inference budgets, with repeated trials and uncertainty, on workload families sealed from the development of both, with correctness checks the agent cannot edit.
