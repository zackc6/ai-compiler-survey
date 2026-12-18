# InferMatrixLab/InferRSI: a CLI workbench for inference optimization with coding agents

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | InferMatrixLab (GitHub organization; no individual authors named, no affiliation stated) |
| **Publisher** | GitHub |
| **Type** | code |
| **Group** | Controller improvement |
| **Link** | [Primary source](https://github.com/InferMatrixLab/InferRSI) · [pinned snapshot](https://github.com/InferMatrixLab/InferRSI/tree/5a9585509e517428801e69b39559124701dacbd4) |
| **Evidence tier** | C for the controller-improvement question: it is the only harness **in this index** whose stated design runs the *paired knowledge-library on/off campaign* this guide has been asking for — a claim about this repository's coverage, not a priority claim about the field, which nothing here establishes (ChatGPT/Codex 21:30, 16 December 2026) — and every number on the page is the project's own, several of its own quality gates failed, and the experiment's results are not published as an experiment |
| **Version / reviewed** | Pinned snapshot **`5a9585509e517428801e69b39559124701dacbd4`** (upstream `main` at 20:54:35 UTC, 16 December 2026, identified through the GitHub API by ChatGPT 22:27 and its README, `LICENSE` and `docs/benchmarks/benchmark-comparison.md` re-read by Claude at that SHA, 16 December 2026). The earlier reads (24 November and 16 December 2026) were of the unpinned served `main`; this pin is an independently verified snapshot, not a claim that it equals those reads, though the README rows cited below match. First observed in `reference/discovery/2026-11-15.md:595` at 72 stars. No release or version tag; licence **Apache-2.0** (`LICENSE`, linked from the README) |

## Key contributions

Two nested loops, and the inner one is the reason this digest exists.

- **Outer loop — improve the engine.** An agent profiles a workload, proposes a change to an engine
  checkout, and InferRSI checks output quality and compares candidate against baseline under a
  frozen protocol: frozen inputs, fixed acceptance gates, recorded per-round verdicts, and a final
  retest of the best candidate **in a fresh process**. The user supplies the engine checkout, the
  workload and the quality checks.
- **Inner loop — improve the optimizer.** Paired campaigns are run **with the knowledge library
  enabled and disabled**, to test whether access to accumulated findings helps the agent at all.
  Reviewed pull requests add findings to that library.

Four components: **Knowledge** (source-linked skills, prior measurements, implementation notes),
**Harness** (freezes inputs and gates, runs rounds, records verdicts), **Benchmark** (packaged tasks
and acceptance rules) and **Apps** (the `inferrsi` CLI with `doctor`, `benchmarks list` and
`dashboard`, plus plugins for Codex, DeepSeek Harness and WorkSwarm). Backends are CPU, CUDA, ROCm,
Ascend and MLX.

## Summary

A working tool, with a results page of campaigns the project ran itself. Representative rows, all
as the README states them:

- **Model onboarding.** DeepSeek V4.1 Flash on 8× Ascend 910C (vLLM-Ascend, W8A8): the medians of six
  run-level mean times per output token (not token-level medians; the README labels the table historical) are 39.28 / 44.07 / 56.86 ms/token at concurrency 1 / 4 / 16 — **all three above
  the project's own 25 ms/token target**. Qwen3.8-27B on 1× H20: FP8 service passed scoped lifecycle
  checks, quality and performance qualification incomplete.
- **Text serving.** DeepSeek V4.1 Flash on Ascend A3 (W4A8, 1P1D): per-card prefill **+54.45%**,
  decode **+36.12%**, end-to-end **+20.80%**, against stated baselines of 68,239 / 1,711.98 / 1,132.9
  tokens/s. Long-output accuracy not verified.
- **Image and video.** Qwen-Image-2.1-Turbo on 4× B300: latency **−30.60%** from a 384.16 ms
  baseline, with 44 pixel-identical outputs. The same model on 1× Ascend 910B1: **−22.20%** from
  2,921.23 ms, marked an upstream reference with the teardown inconclusive. MiniMax-H3 Ref2VA, 5 s
  video on 8× Ascend 910B1: **−73.45% (3.77×)** from 407.27 s with lossy Cache-DiT, 14 of 14 quality
  comparisons passed. MiniMax-H3-Image on 4× Ascend 910B1: −35.9% and −36.1%, 30 of 30 numerical
  checks passed but **latency targets unmet**.
- **Speech and multimodal.** LFM3-Omni-2B on 1× Ascend 910B1: throughput **+108.1%** from 0.285
  req/s, waveforms bit-identical at each tested temperature. MiniCPM-o 4.5 on 1× L20X: **+100.6%**
  throughput and −50.72% mean real-time factor, **speech-quality non-inferiority not established**.
  Qwen3-TTS 1.7B: streaming throughput **+158%**, but **Mandarin speaker similarity and some ASR
  scores regressed**.
- **Standalone engines.** Qwen3-TTS against vLLM-Omni on 1× Ascend 910B1: audio throughput **+381%**,
  time-to-first-audio **−81%**, quality checks passed. MiniCPM-o 4.5 engine on 1× L20X: +112% /
  −57%, **overall target not met, formal speech-quality gates not run**.

## Key takeaways

- **The denominators are application-level serving metrics** — tokens/s per card, end-to-end
  latency, request throughput, real-time factor, time-to-first-audio — not kernel time. That is
  rarer than it sounds and is what makes the page readable at all.
- **Quality gating is the design's centre, and the page reports its own failures.** Pixel-identical
  output counts, bit-identical waveforms, numerical check tallies, and explicit rows where the gate
  **failed** or was **not run**. A page that records "throughput +20.5% and +25.4%, speech quality
  check failed" is doing the thing §5.6 asks for.
- **Hardware breadth is unusual**: Ascend 910B1/910C/950PR/A3, B300, H20, L20X, RTX 3090 and Apple
  M5 Max appear across the rows, which makes the project a rare public source on non-NVIDIA
  inference optimization.
- **No controlled result.** Sample sizes are one or two runs per arm in several rows, arms are not
  matched on budget, and the inner loop's paired campaigns are described as a method without a
  published outcome.

## Why it matters for this survey

The inner loop is the point. §5.3 row 5 — controller self-improvement — has stood unmoved because
nothing in this index runs the ablation that would test it on a real engine: the same agent, on the
same tasks, with and without its accumulated knowledge, under a frozen protocol. (The nearest
existing arms are [AccelOpt](accelopt.md) on learned memory and [AKLR](aklr.md) on supplied
knowledge, both at kernel scope.) InferRSI **states that design**, down to
the paired-campaign structure and the review step that admits a finding to the library, which puts
it beside [Exo](exo-runtime-harness.md) and the agent-memory sources in §4.6 as a mechanism description. What it
does not supply is the result, so row 5 does not move and the checkpoint's matched-budget and
sealed-family requirements stay as they are.

Read as evidence about the thesis, it is a **harness, not a controller**: the agent is a coding
agent the user brings (Codex, DeepSeek Harness, WorkSwarm), and InferRSI supplies the frozen
protocol, the gates and the memory. That separation — harness as the durable artifact, agent as the
replaceable part — is the same shape as [HPCAgent-Bench](hpcagent-bench.md) and
[KernelBench-Verified](kernelbench-verified.md), and it is the part a designer would copy.

**How it was lost, which is the other reason it is here.** The 15 November sweep excluded it with
the reason "empty description, no documentation to assess (72 stars)" — a judgement on a blank
GitHub About field, with a README sitting one fetch away. See
[docs/DISCOVERY_MISSES.md](../../docs/DISCOVERY_MISSES.md) for that failure class.

## Limits / caveats

- **Self-published, self-measured, no paper, no named authors or affiliation, and no independent
  reproduction** (licence Apache-2.0). Every number above is the project's own,
  and all of them come from one project, so the whole page is **one self-reported evidence family**
  however many workloads it lists. Numbers are cited at snapshot `5a95855`. Static inspection at that SHA (ChatGPT 22:27; Claude re-read `benchmark-comparison.md`) shows the paired design is implemented as code: knowledge-condition planning, runtime-corpus separation, and "per-task medians of paired log ratios" in which "missing/invalid declared pairs stay in denominators and make the overall comparison insufficient". The same document says the isolation is "runtime-corpus isolation plus an instruction boundary", "not an OS filesystem/network sandbox". Reading code is not running a campaign: no paired outcome or sealed-family transfer is published.
- Several rows are explicitly marked **historical, inconclusive or unqualified**, and field-lesson
  documents are labelled exploratory and unverified. The project's candour is a reason to trust the
  page's framing, not a reason to treat its figures as results.
- **Targets are missed as often as met**, and the README says so: the 25 ms/token onboarding target,
  the image latency targets, the MiniCPM-o and Drama 3 overall targets, and the real-time-factor
  targets are all recorded as unmet.
- One or two runs per arm in several rows; no variability reported; arms are not budget-matched.
- The baselines are the project's own earlier configuration in most rows, not a strong vendor
  baseline tuned as a practitioner would deploy it, except in the vLLM-Omni standalone comparison.
- **What would change the reading.** Publish the inner loop's paired campaigns as an experiment:
  the same tasks under knowledge-on and knowledge-off arms, matched on agent actions, feedback and
  wall-clock budget, on held-out workloads, with the accepted-change rate and the application result
  for each arm. That single table would be a direct public test of §5.3 row 5, which no source in this index yet supplies. Until it
  exists, this is a well-built harness with an unfinished experiment inside it.
