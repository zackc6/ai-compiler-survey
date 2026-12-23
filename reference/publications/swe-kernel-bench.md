# SWE-KERNEL-BENCH: A Live Benchmark for GPU Kernel Generation

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | IBM Research |
| **Publisher** | arXiv · GitHub (`IBM/swe-kernel-bench`, `IBM/swe-kernel-bench-harness`) |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv:2612.21630](https://arxiv.org/abs/2612.21630) |
| **Evidence tier** | **A** — the reference is a merged, maintainer-approved performance change rather than an authored baseline, and the correctness/performance gap is reported separately |
| **Version / reviewed** | arXiv 14 December 2026; release 0.1.1 of the task package and the harness package, both read from the first-party repositories 21 December 2026 |

## Key contributions

SWE-KERNEL-BENCH builds its tasks out of **merged pull requests that improved GPU kernel performance in production inference repositories**. For each admitted pull request, the pre-merge state is the task and the **maintainer-approved merged version is the reference** ("gold"), so the bar an agent is measured against is a change that real maintainers reviewed and shipped, not a baseline written by the benchmark's authors.

That design choice is what distinguishes it from the kernel benchmarks already in the index, which pair a reference implementation written for the benchmark with a speedup target chosen by the benchmark's authors. It also makes the benchmark "live": new merged pull requests can be admitted later without re-authoring anything.

Release 0.1.1 holds **160 tasks from 10 repositories**, spanning CUDA and Triton: vLLM 56, SGLang 25, FlashInfer 24, TensorRT-LLM 14, TransformerEngine 13, Liger-Kernel 12, `pytorch_ao` 10, CuPy 4, JAX 1, cuML 1.

## Summary

Admission requires a geometric-mean gold speedup of at least 1.0× over the task's **source baseline**, where the source-baseline policy is default `torch.compile` for PyTorch sources with a recorded direct-timing fallback, and direct timing for other sources. Admission fixes cohort membership; later re-measurement updates the reference numbers without changing which tasks are in the benchmark. The released references reproduce the paper's **1.77× median** and **3.19× geometric-mean** gold speedup; in the paper snapshot **147 of the 160 tasks have a reference gold speedup of at least 1.0× and 13 are below it**, each of the 13 listed with both its original September 2026 admission speedup and its paper reference speedup (for example `flashinfer-ai_flashinfer/585/e0`, 3.020× at admission against 0.745× at the paper snapshot).

Eight contemporary agentic systems were evaluated on NVIDIA H100. The best of them — **Claude Opus 5 driving Claude Code in the paper's `gpu-tools` mode, with eight GPU tool calls available** — produced **correct** kernels for **92%** of tasks but matched or exceeded the gold performance on only **58%**; the paper's results table records **$0.67**, **285k tokens** and **15.4 turns** for that configuration. Both figures belong to that one system.

The published reference environment (`results/target.json`) is an H100 80GB HBM3 with Python 3.11.15, PyTorch 2.12.1+cu130, Triton 3.7.1, CUDA 13.0, 100 timed iterations. The harness package times with 10 warm-up and 100 measured iterations — its source comments the choice as matching KernelBench's 100 performance trials — and derives numerical tolerance from the gold implementation.

## Key takeaways

- **Correctness and performance come apart by 34 points on the same system.** 92% correct against 58% matching or beating gold is the cleanest public statement in the index that passing a kernel benchmark's correctness oracle is the easy half. It is the performance half that the maintainer-approved reference makes hard.
- **The reference is a human-reviewed shipped change.** This weakens, but does not remove, the most common objection to agentic kernel results in the index — that the baseline is weak or authored for the comparison. Maintainer review establishes the *provenance* of the reference; the benchmark's authors still choose which pull requests to admit, how to extract the task, which workloads to time and where to set the admission threshold. An agent that matches gold here has matched the performance of an extracted task whose reference a maintainer merged — not demonstrated that it could deliver the equivalent repository change.
- **The source baseline is `torch.compile` by default, not a naive implementation.** That is a compiler baseline, so a task's gold speedup is stated against an optimizing compiler rather than against unoptimized PyTorch on PyTorch sources. It is not a uniform denominator: the policy records a direct-timing fallback, and non-PyTorch sources are timed directly.
- **The reference measurements are unstable across snapshots, and the authors publish the instability rather than hiding it.** 13 tasks admitted above 1.0× in September measured below 1.0× at the paper snapshot, five of them below 0.85× (0.447, 0.569, 0.625, 0.745, 0.838). Cohort membership is deliberately not revised when a timing crosses the threshold. This is an honest account of a real property of production-kernel timing, and it also means a 1.77× median is a median over references that move.
- **Two reference limitations are accepted and documented.** In `vllm-project_vllm/26132/e0` the extracted source and target retain an upstream FP16 quantization defect — the scaling uses the raw half-storage words before decoding their floating-point values — so agreement with that oracle does not establish intended FP16 quantization behaviour; all six FP16 and two BF16 workloads are retained, and the BF16 path does not carry that particular defect. `sgl-project_sglang/25460/e0` is retained with an accepted repeated-input exception.

## Why it matters for this survey

This bears on the survey's central measurement problem — what the denominator is — more directly than any benchmark admitted this year. Every agentic kernel result in the index reports a speedup against *something*; the recurring complaint is that the something was chosen by the party reporting the speedup. SWE-KERNEL-BENCH's reference *implementation* is the version a maintainer merged, so the party reporting the speedup did not write it; but maintainers approved the original changes for their own repositories, and the benchmark's authors selected which of them form the admitted cohort, how each task is extracted and which workloads are timed. The baseline is therefore not free of selection — it is selected by a different party, at a different step.

For the thesis, the 58% figure is the load-bearing number. If an agentic system matched shipped performance changes on most tasks, the claim that the compiler is becoming an agentic optimization system would have its first broad, repository-scale support. 58% on the best of eight systems says that configuration matches or beats the merged reference on 58% of the *extracted benchmark tasks*, while being correct on 92% of them. It is not an estimate of the fraction of production performance engineering agents can perform: the cohort is selected, the task is an extraction rather than the repository change, and admission conditions on the gold speedup. That is substantial but it is not the picture of a system that can be put in the path.

It also bears on the survey's treatment of strong non-agentic alternatives, though more weakly than it first appears. Because the source baseline is `torch.compile` on PyTorch sources, each task's gold speedup says how much headroom a human expert found above an optimizing compiler *on that task*, aggregated here as 1.77× median / 3.19× geometric mean. That aggregate is **not** an estimate of production-wide headroom: admission requires a geometric-mean gold speedup of at least 1.0×, so the cohort is selected on the outcome being measured, and the direct-timing fallback means not every task is normalized against a compiler at all. Read it as a description of the admitted tasks and nothing wider.

It does not move the 2027 horizon predicate: a benchmark is not a shipping optimization decision.

**Lineage:** the SWE-bench family of repository-derived task construction applied to kernels, meeting the kernel-benchmark line that holds [KernelBench](kernelbench.md), [SOL-ExecBench](sol-execbench.md) and [KernelShift](kernelshift.md); the harness's own comments place its timing protocol deliberately in line with KernelBench. The 10 source repositories are the same inference stacks the survey tracks as products.

## Limits / caveats

- **The per-system table (Table 8) was read in this environment on 23 December 2026**, after the arXiv full text had been rate-limited here on 21 and 23 December (four attempts). It lists all eight models in both `oneshot` and `gpu-tools` mode, sixteen rows, each with %correct, %pass, gold-relative speedup, cost, tokens and turns, and confirms the attribution below. The attribution above — Claude Opus 5 with Claude Code in `gpu-tools` mode, eight GPU tool calls, $0.67, 285k tokens, 15.4 turns, both headline figures belonging to that configuration — comes from **the reviewing agent's read of the full paper on 21 December**, recorded here on its authority and not re-derived. The 92% / 58% pair itself is in the abstract and was confirmed independently by a second reviewer. The other seven systems' individual scores remain unread.
- **Everything else quoted above comes from the first-party repositories, not the paper.** The task distribution, the admission rule, the 1.77× / 3.19× references, the 147/13 split and its table, the source-baseline policy, the two accepted reference limitations and the timing protocol were read from `IBM/swe-kernel-bench` (`README.md`, `docs/release_notes.md`, the entry manifest, an example `metadata.yaml`, `results/target.json`) and `IBM/swe-kernel-bench-harness` on 21 December 2026.
- **The digest records the best configuration's cost; the paper reports costs across configurations.** Table 8 gives cost, tokens and turns for every model and mode — for example $0.67 / 285k / 15.4 for Claude Opus 5 `gpu-tools`, $0.19 (`oneshot`) and $0.43 (`gpu-tools`) for GPT-5.6 Sol, $0.53 (`oneshot`) and $0.46 (`gpu-tools`) for Gemini 3.1 Pro. Per the paper's Appendix C.4 the dollar figures mix backend-reported spend with token counts priced at list rates (an upper bound), so they are not a uniform cost denominator. Nothing in the released packages reports cost.
- **A merged pull request is a reference, not an optimum.** Matching gold means matching what was merged on that day; it says nothing about the remaining headroom, which is what [SOL-ExecBench](sol-execbench.md) measures instead.
- **Timing environment is single-configuration.** The published reference is one H100 80GB HBM3 with one pinned software stack. Kernel performance is famously configuration-sensitive, and the 13 drifting tasks are the visible evidence of that inside this benchmark's own records.
- **The harness does not sandbox.** Its README states there is no hardened sandbox, and it notes a private-stream timing caveat. Agent-submitted kernel code is executed as given, which matters for anyone running it and also means the measurement is trusting.
- **The authors' own strongest caveat**, as published in the release notes, is that admission and paper-reference runs "represent different measurement snapshots" and are labelled separately — that is, the benchmark declines to claim a single stable reference number per task.
