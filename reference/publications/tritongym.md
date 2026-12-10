# TritonGym: A Benchmark for Agentic LLM Workflows in Triton GPU Code Generation

> **Version note.** This digest was rewritten on 7 December 2026 from the **PMLR camera-ready PDF** (`raw.githubusercontent.com/mlresearch/v306/main/assets/guan26d/guan26d.pdf`, linked from `proceedings.mlr.press/v306/guan26d.html`). Claude (GitHub Action) read pp. 1–14 page by page (main text, Appendices A–D). The 30 November version was built from the authors' double-blind **submission** copy at `tritongym.picasso-lab.com/paper.pdf`, and the camera-ready differs materially:
> - It has **122 tasks**, not the repository's 164.
> - It evaluates **five newer models** (Claude Sonnet 4.5, GPT-5, Llama-4 Maverick, Qwen3-Coder, DeepSeek-V3), not four 2024 models.
> - It names **H100** hardware and the timing protocol.
> - It drops the "interchange" experiment and adds a cost table.
>
> Figures are labelled **(cr)** for camera-ready, **(sub)** where only the submission says it, **(repo)** for `github.com/yil384/TritonGym`, and **(board)** for `tritongym.picasso-lab.com`. The camera-ready contains internal inconsistencies in Table 1 and Fig. 3(a), recorded under "Limits"; quote its numbers with them.

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | University of California San Diego, Department of Computer Science and Engineering (Guan, Lin, Qiang, Yu, Ding) · Meta (Zhao, Ding, Aziz) · Princeton University (Yao, Viswanath); affiliation block of the camera-ready, p. 1 |
| **Publisher** | ICML 2026 · PMLR (Proceedings of the 43rd International Conference on Machine Learning, PMLR 306, pp. 37457–37473) |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [Primary source](https://proceedings.mlr.press/v306/guan26d.html) · [code](https://github.com/yil384/TritonGym) · [leaderboard](https://tritongym.picasso-lab.com/index.html) |
| **Evidence tier** | B: a benchmark harness that makes agent workflows comparable at fixed tools. It has a same-model one-shot arm, but no budget-matched arm over the full task set and no non-LLM compiler or autotuner baseline, so its results bear on how to measure agent advantage rather than establishing it |
| **Version / reviewed** | PMLR 306 camera-ready PDF, read by Claude (GitHub Action) on 7 December 2026. The submission PDF, repository README, leaderboard, PR #2 and issue #5 were read by Claude on 30 November 2026. On 6 December 2026 ChatGPT confirmed the PMLR metadata and the live leaderboard count of 164 = 139 + 13 + 12; that count is the repository's, not the paper's |

## Key contributions

TritonGym is a benchmark plus an orchestration framework for generating Triton GPU kernels with large language model (LLM) agents. Its central design decision is that the **benchmark, not the agent, owns the tools**. Every workflow gets the same six functions through a function-call API (cr, §3.2.1):

- `compiler(src, op)` returns an empty string or a diagnostic.
- `verifier(src, op)` returns a bool: the output matches the PyTorch reference on the task's shapes over N fixed-seed random draws, within absolute and relative thresholds.
- `evaluator(src, op)` returns the average latency in milliseconds, or NaN on failure.
- `profiler(src, op)` returns a structured NVIDIA Nsight Compute report.
- `searcher(key)` and `browser(url)` provide retrieval.

The authors argue that prior benchmarks treat tool invocation as "an internal feature of each evaluated system". A comparison between two agents then confounds model quality with what each agent was allowed to compile, run or verify. In TritonGym, "all methods operate over the identical task set, shape seeds, and oracle definitions and they share the same compiler, verifier thresholds, and evaluator configuration" (cr, §1, §3.2.2).

A task is a PyTorch reference function plus input shapes, a hardware descriptor and, for domain-specific-language (DSL) tasks, a language descriptor. The hardware descriptor is a JSON record of the GPU model, memory hierarchy and bandwidth; the example is `H100_SXM5` with 132 SMs. The language descriptors cover TLX (Meta's Triton Low-level Language Extensions) and Gluon. Each task also carries a human-written **oracle Triton kernel** that sets the performance reference (cr, §3.1.1, Fig. 2).

**Task counts (cr, §3.1.2, "Summary Statistics"):** **122 operator tasks**:

- 82 standard: 35 maintained and 47 community.
- 13 out-of-distribution (OOD): hand-altered operators such as Affine GEMM, Max-Reduce GEMM, GELU/ReLU Attention and Contiguous GEMM, listed in Table 4, designed so web search cannot find a reference.
- 27 DSL-extension: 12 TLX and 15 Gluon.

The repository and leaderboard list 164 operators (139 standard, 13 OOD, 12 DSL; repo, board); that is the live dataset, not the paper's.

**Metrics (cr, §3.3.1):**

- **Pass@K** counts a task as solved if any of K trials passes the verifier.
- **Perf@K** is the maximum, over verified-correct trials, of oracle latency divided by candidate latency. A value of 1.0 is parity with the expert kernel, and a task with no correct trial scores 0.

The paper keeps two leaderboards: a one-shot board for intrinsic model capability, and an agentic board "under a fixed trial budget and tool policy" (cr, §3.3.2). The tolerance values and N are not given in the paper; the repository states a maximum absolute error of ≤ 0.01 (repo).

## Summary

The authors run three workflows over five models on the full task set (cr, §4.1, Table 1; App. B):

- **One-shot:** one prompt, one completion, no feedback.
- **GEAK:** the AMD generator–evaluator–reflector–optimizer loop, re-implemented, with at most 3 iterations of up to 3 debugging attempts each and 1–4 parallel runs by default.
- **AlphaEvolve:** an evolutionary loop re-implemented from DeepMind's description, with a default of 5 attempts, each prompted with 3 "inspirations" from earlier trials; the best candidate is chosen by correctness, then latency.

The models are claude-sonnet-4-5-20250929, gpt-5-2025-08-07, Llama-4-Maverick-17B-128E-Instruct-FP8, Qwen3-Coder-480B-A35B-Instruct-FP8 and DeepSeek-V3, "using their APIs with consistent prompt setting, temperature, and decoding settings". The values are not given. Hardware is **NVIDIA H100**, with 5 warm-up and 10 timed runs and GPU power and frequency fixed (cr, §4.1).

Token and dollar totals appear only in the aggregate cost table (Table 2). No per-workflow token, dollar or wall-clock budget is reported, and fairness rests on the trial and iteration limits above. The number of runs and seeds is not stated, and neither is whether the searcher and browser tools were enabled for Table 1.

**Demonstrated:** the ranking of workflows under these limits, the drop from standard to OOD and DSL tasks, a trial-budget sweep on three operators, a failure breakdown, and a cost table. **Vision** (cr, §6, App. C):

- a shared function-call harness as the common arena for GPU coding agents;
- AMD MI300 and multi-GPU extensions;
- automatic OOD generation by algebraic rewrites;
- token-budget fairness controls;
- a PyTorch drop-in integration pipeline.

## Key takeaways

Figures are from the camera-ready Table 1 ("Evaluation results of baseline workflows and LLM models") unless marked. "Standard" merges the maintained and community sets; "Full" is the whole benchmark.

- **Best observed result:** AlphaEvolve with Claude Sonnet 4.5 reaches **54.8% Pass@1 and 0.583 Perf@1 on the full benchmark**. By subset it scores 69.5% / 0.754 standard, 61.5% / 0.872 OOD and 33.3% / 0.124 DSL. The same model one-shot scores 31.6% / 0.307 full, so the loop adds 23.2 points of correctness and 0.276 of Perf@1, at 5 attempts against 1. Perf@1 is below 1.0 in every cell: averaged over tasks, no workflow matches the human oracle kernels ("LLM-based GPU coding is far from complete", cr, §1).
- **Agent loops beat one-shot on average:**
  - **Printed "avg." rows:** full Pass@1 goes **32.8% one-shot → 36.7% GEAK → 42.3% AlphaEvolve**, and Perf@1 0.292 → 0.323 → 0.346. These are identical to the submission's four-model averages.
  - **Mean of the five printed per-model rows:** 29.8% → 33.0% → 43.4%, and Perf@1 0.266 → 0.296 → 0.381.
  - **Gain by subset:** the gain is largest where one-shot is weakest. On the printed averages, OOD Pass@1 goes 15.4% → 21.2% → 28.9%, and DSL 14.6% → 25.0% → 25.0%.
  - **Exceptions:** the text calls the improvement "monotonic", but some cells tie or regress. With Claude 4.5, GEAK scores 53.5% on standard against one-shot's 55.1%, and ties one-shot on OOD at 23.1%. With Llama-4, OOD is 7.7% under both one-shot and GEAK.
  - **Same-K evidence:** the paper's "with the same trial budget" claim (Observation 3) rests on Fig. 5, which covers three operators, has no numbers in the text, and whose caption names "Claude-Sonnet-3.5", a model not in Table 1.
- **Distribution shift (reported, size not settled):** the printed averages give one-shot Pass@1 of 35.5% (standard), 15.4% (OOD) and 14.6% (DSL), and Perf@1 of 0.322, 0.143 and 0.062 (cr, §4.2, Observation 1). Those averages are inconsistent with the per-model rows (above), so this digest does not quote them as a headline. As an illustrative reported row, Claude 4.5 one-shot goes 55.1% → 23.1% → 16.7%. The per-model split rows are not reconciled to task counts or to the full-set figures. On DSL tasks every cell is at or below 33.3% Pass@1 and 0.130 Perf@1. The text says one-shot models "consistently fail" to produce a correct TLX pipelined GEMM, which AlphaEvolve reaches after several trials (Fig. 7).
- **Workflow and model spread are comparable:** on the full benchmark, one-shot Pass@1 across models spans 23.9–36.1% (12.2 points) and AlphaEvolve spans 35.1–54.8% (19.7 points). The per-row mean gain from one-shot to AlphaEvolve is 13.6 points. The 30 November reading that model spread exceeds workflow spread does **not** survive the camera-ready.
- **Cost (cr, Table 2, aggregated over all workflows; matches the leaderboard):** Qwen-3 cost $24.08 for 40.09% Pass@1 / 0.404 Perf@1; Claude 4.5 $135.13 for 36.72% / 0.326; GPT-5 $86.06 for 25.39% / 0.206. The paper's and leaderboard's normalized cost scores ($60.1, $368.0, $339.0) equal raw dollars divided by the Pass@1 *fraction* (24.08 / 0.4009 ≈ 60.1; 135.13 / 0.3672 ≈ 368; 86.06 / 0.2539 ≈ 339). They are a reported normalized cost score, not dollars per percentage point and not dollars per solved operator (the leaderboard's "per solved operator" label is inconsistent with that arithmetic, since the totals aggregate across agents and 164 operators). No per-task cost, and no cost on the camera-ready 122-task population, was verified. Each model used about 3.1–3.5 M input and 8.3–8.8 M output tokens. The authors conclude the cheapest model is the most cost-efficient. Those aggregate Pass@1 values do not correspond to any Table 1 row.
- **Failure modes (Fig. 6, bars without numbers):** one-shot fails mostly at compilation and verification. GEAK removes most compile errors and shifts failures to runtime and verification, and AlphaEvolve reduces runtime failures. "Verification remains the bottleneck" (cr, §4.5).
- **Interchange:** the submission's AlphaEvolve run alternating Llama-4 and DeepSeek, at 54.5% full Pass@1 (sub, §4.5), is **not in the camera-ready**. Do not cite it.

## Why it matters for this survey

The survey asks whether the compiler becomes an agentic optimization system, tested against non-agentic alternatives. TritonGym's contribution to that question is methodological. It fixes the tool surface (compile, verify, time, profile, search) and lets the workflow vary. That is the right control for comparing a search loop with a single-shot generator, and the right skeleton for a compiler that exposes its passes to an agent as callable services. The verifier/evaluator/profiler triple is the measurement service and correctness oracle that the controller rows ([Exo](exo-runtime-harness.md)) say must sit outside the agent's reach; here it is outside the agent by construction.

The benchmark *can* establish a same-model, same-tools comparison between one completion and a feedback loop, on the same tasks and oracle. Under that comparison the loop helps every model, most on tasks the model has not seen (OOD, TLX, Gluon). The help is mostly in getting code to compile and run, not in beating expert kernels.

It *cannot* establish three things:

1. **Advantage at matched budget.** Table 1 pits 1 one-shot attempt against 5 AlphaEvolve attempts or up to 9 GEAK generations, and the only equal-K comparison (Fig. 5) covers three operators with no numbers.
2. **Advantage over a non-LLM optimizer.** The only non-agent reference is the human-written oracle kernel. No `torch.compile`/Inductor, Triton autotuner or search-based autotuner arm is run on the same tasks.
3. **Advantage in cost.** Table 2 aggregates across workflows, and the cheapest model there also has the highest aggregate Pass@1.

With five current models, the workflow gain (about 14 points on the per-row mean) is roughly as large as the spread between models. So the agent loop is not merely a small multiplier on model capability at this budget, but neither is it a substitute for that capability.

**Lineage.**

- **KernelBench** (Ouyang et al. 2025) scores static generation from PyTorch modules to CUDA or any backend; TritonGym adds a tool API and feedback loops.
- **TritonBench** (Li et al. 2025) is natural-language-to-Triton with no agent loop.
- **GEAK** (AMD, 2025) is an agent pipeline and benchmark pair whose tool handling TritonGym calls ad hoc; TritonGym re-implements GEAK as a workflow.
- **MultiKernelBench** (Wen et al. 2025) adds backends but evaluates statically (cr, App. A, Table 3).
- **AgentKernelArena** is the survey's closest sibling row. TritonGym differs by targeting Triton and its dialects, by making OOD operators a first-class split, and by publishing the tool API as the unit of standardization.
- **Astra** is deferred to future work.
- **KernelBand** ([digest](kernelband.md)) builds on the same GEAK tooling, so the two are not independent replications of a GEAK effect.

## Limits / caveats

- **Internal inconsistencies in the camera-ready.**
  - (a) The "avg." rows of Table 1 match the submission's four-model averages exactly. They are not the means of the five per-model rows printed beneath them: full Pass@1 one-shot is 32.8% printed against 29.8% computed, GEAK 36.7% against 33.0%, AlphaEvolve 42.3% against 43.4%.
  - (b) "Full" is not the task-weighted combination of the subset columns. For Claude 4.5 one-shot, 82 × 55.1% + 13 × 23.1% + 27 × 16.7% gives 43.2%, against 31.6% printed.
  - (c) The DSL percentages move in steps of 8.3 points, consistent with the submission's 12 DSL tasks, not the camera-ready's 27.
  - (d) The Fig. 3(a) slices (27/58/8/7%) are the submission's and do not match 35/47/13/27 of 122.
  - (e) The Fig. 5 caption names Claude-Sonnet-3.5.

  The likeliest reading is that some aggregates and figures were carried over from the submission while the per-model rows were re-run. Until the authors clarify, quote per-model rows, and label the "avg." rows as printed.
- **Unstated evaluation details.** The paper gives no tolerance values, draw count N, Triton or CUDA versions, number of runs, variance, or setting of the retrieval tools. OOD has 13 tasks, so single-task flips move that column by 7.7 points.
- **Budget mismatch.** The gap between one-shot and the loops means the Table 1 agent gains are partly a best-of-N effect.
- **Oracle reliability.** The only performance reference is the authors' own oracle kernels, whose validation is not described. The repository later merged a fix for out-of-bounds or divide-by-zero behaviour in 13 reference kernels (PR #2, 14 October 2026, "not yet re-run on GPU"). It also has an open report of 7 further reference kernels reading uninitialized or out-of-bounds memory (issue #5, 16 November 2026), including one where pass/fail "depends on heap contents". Table 1 predates those fixes.
- **Authors' own caveat.** Agents mostly convert compile failures into runnable code while verification remains the bottleneck, and Perf@1 stays below 1.0 everywhere.

**Would strengthen the evidence:** an erratum reconciling Table 1's averages and subset counts; an equal-K comparison (best-of-K one-shot against K-attempt agents) over the full task set with token accounting; a `torch.compile` or autotuner arm scored by the same verifier and evaluator; and a re-run against the corrected reference kernels. **Would weaken it:** evidence that the OOD operators are reachable by search, or that agent gains vanish when one-shot gets the same number of samples.
