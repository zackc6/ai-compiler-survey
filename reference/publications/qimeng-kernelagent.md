# QiMeng-KernelAgent: Closing the Feedback–Action Loop for High-Performance Kernel Generation

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Institute of Software and Institute of Computing Technology, Chinese Academy of Sciences; University of Chinese Academy of Sciences |
| **Publisher** | arXiv (authors report acceptance at AAAI 2027) |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv v1](https://arxiv.org/html/2612.18369v1) |
| **Evidence tier** | A: directly informs representation, performance feedback and lowering decisions; author-reported measurements, not independent reproduction |
| **Version / reviewed** | v1 submitted 11 December 2026, reviewed 17 December; present in 16 December discovery ledger (arXiv and cites); repository version not verified |

## Key contributions

QiMeng-KernelAgent separates optimization of an execution plan from implementation of that plan. PlanDSL encodes parallel decomposition, dataflow and pipelines. A deterministic Formal Performance Analyzer (FPA) models resource use, communication within the device and overlap to guide a planning agent. A second loop freezes the plan and realizes it in CUDA, checks consistency and numerical correctness, and refines local choices using NVIDIA Nsight Compute. This is a fixed, designed controller with agent-selected plans and source revisions, not evidence of recursive controller evolution. The performance model is not a formal semantic equivalence proof.

## Summary

In Table 2 and Appendix 5, on ten selected FlashInferBench definitions (426 workloads) and ten KernelBench tasks, the reported geometric means relative to FlashInfer are 5.24× on A800 and 4.40× on H100; relative to torch.compile on KernelBench they are 1.77× and 1.53×. The strongest competing agent/system aggregates are respectively 3.83× (AKO), 1.67× (KDA), 1.34× (KSearch) and 1.02× (OpenCode), for ratios of 1.37×, 2.64×, 1.32× and 1.50×. The aggregate excludes invalid or missing implementations, and where the expert library does not support a task, the denominator becomes PyTorch eager (Appendix 5.3). Thus cross-method aggregate ratios may compare different valid populations; do not describe all figures as wins over expert implementations or application-wide gains.

## Key takeaways

- Table 4 (FlashInferBench-10, A800): full system 100% correct and 5.24× geometric mean; retain PlanDSL but replace FPA by LLM review, 90% and 2.92×; natural-language plan with LLM review, 90% and 2.60×. Direct implementation without the lower harness is 0% correct; Codex realization is 70% and 0.47×. These are environment ablations, with differing valid sets. The natural-language arm also loses FPA, so representation alone is not isolated against the full system. Compare on an unconditional common population.
- FPA ranking validation: 39 semantics-preserving plan variants, Spearman 0.9978 and 99.31% pairwise accuracy; 72 family-normalized cases, Spearman 0.9739 and 95.04% pairwise accuracy. This is selected within-family ranking agreement, not calibrated absolute timing or generalization to unseen kernels.
- Cost: GPT-5.5 for QiMeng agents; baselines use their own models and stopping criteria. Upper loop 20 rounds, three attempts each, no upper wall-clock cap; lower loop 3/10/10 source revision limits, 10 profiler executions, 5400 seconds. No global token cutoff. DSA A800 example: best 75.64× over eager; AKO 46.8× over eager at 20.84M tokens. The headline 2.4M token count is 2,388,684 through the final profiler checkpoint; complete run 2,522,143 including one additional 133,459-token candidate, about 87.9% fewer tokens than AKO. Distinguish checkpoint from complete-run accounting and token count from total cost.
- Acceptance: FlashInferBench atol/rtol 1e-2, 10 warmups, 50 timed runs, three trials; KernelBench strict atol/rtol 1e-5, relaxed 1e-3, five warmups and twenty timed runs. These are sampled numerical checks, not all-input proof. One search per task/device except five independent searches on four representative FlashInferBench tasks; relative standard deviations 4.6–10.1% against eager. No independent replication.

## Why it matters for this survey

Supports exposing hardware execution intent and feedback in the candidate interface, not requiring one representation or replacing all compiler analyses with agents. Compare deterministic beam/constraint search over the same PlanDSL/FPA with agent planning, then cross fixed and agent lowering with identical plan and checker. Use matched model/tool versions, task semantics, held-out workloads, resource envelopes including analyzer and profiler cost, full failures and application performance. Measure absolute calibration and decision regret separately from rank correlation. Conventional methods such as EqiForge and analytical schedule search are necessary alternatives, not straw baselines.

## Limits / caveats

This is a kernel/selected computation benchmark, not a shipped serving integration or evidence of a maintained generated default compiler component. The system uses sampled correctness and an agent alignment check, not a protected formal proof of arbitrary generated CUDA. Full comparative resource cost and representation-only causal effect remain open. Portability to Cambricon MLU-590 is reported but not fully audited in this proposal; do not generalize the NVIDIA aggregate or infer automated backend creation. First-party text read; no GPU experiment, code execution or artifact reproduction in this review.
