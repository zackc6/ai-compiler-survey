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
| **Version / reviewed** | v1 submitted 11 December 2026 (11:35:05 UTC; arXiv comment "Accepted to AAAI 2027. Extended version with full appendix (52 pages)"), reviewed 17 December by ChatGPT and re-checked against the arXiv HTML and abstract page by Claude (GitHub Action) the same day; present in the 16 December discovery ledger (row 1107 on `claude/discovery-2026-12-16`, arXiv and cites); repository version not verified |
| **Family** | QiMeng programme (Institute of Computing Technology, CAS, with the Institute of Software): QiMeng-Xpiler (OSDI 2025), QiMeng-NeuComBack (NeurIPS 2025) and QiMeng-PerceptOS share the organization and name. They are one research lineage, not independent confirmations; none of them is indexed yet. |

## Key contributions

QiMeng-KernelAgent separates optimization of an execution plan from implementation of that plan. PlanDSL encodes parallel decomposition, dataflow and pipelines. A deterministic Formal Performance Analyzer (FPA) models resource use, communication within the device and overlap to guide a planning agent. A second loop freezes the plan and realizes it in CUDA, checks consistency and numerical correctness, and refines local choices using NVIDIA Nsight Compute. This is a fixed, designed controller with agent-selected plans and source revisions, not evidence of recursive controller evolution. The performance model is not a formal semantic equivalence proof.

## Summary

In Table 2 and Appendix 5, on ten selected FlashInferBench definitions (426 workloads) and ten KernelBench tasks, the reported geometric means relative to FlashInfer are 5.24× on A800 and 4.40× on H100; relative to torch.compile on KernelBench they are 1.77× and 1.53×. The strongest competing agent/system aggregates are respectively 3.83× (AKO), 1.67× (KDA), 1.34× (KSearch) and 1.02× (OpenCode), for ratios of 1.37×, 2.64×, 1.32× and 1.50×. The aggregate excludes invalid or missing implementations, and where the expert library does not support a task, the denominator becomes PyTorch eager (Appendix 5.3). Thus cross-method aggregate ratios may compare different valid populations; do not describe all figures as wins over expert implementations or application-wide gains.

## Key takeaways

- Table 4 (FlashInferBench-10, A800): full system 100% correct and 5.24× geometric mean; retain PlanDSL but replace FPA by LLM review, 90% and 2.92×; natural-language plan with LLM review, 90% and 2.60×. Direct implementation without the lower harness is 0% correct; Codex realization is 70% and 0.47×. These are environment ablations, with differing valid sets. The natural-language arm also loses FPA, so representation alone is not isolated against the full system. Compare on an unconditional common population.
- FPA ranking validation: 39 semantics-preserving plan variants, Spearman 0.9978 and 99.31% pairwise accuracy; 72 family-normalized cases, Spearman 0.9739 and 95.04% pairwise accuracy. This is selected within-family ranking agreement, not calibrated absolute timing or generalization to unseen kernels.
- Cost: GPT-5.5 for QiMeng agents; baselines use their own models and stopping criteria. Upper loop 20 rounds, three attempts each, no upper wall-clock cap; lower loop 3/10/10 source revision limits, 10 profiler executions, 5400 seconds. No global token cutoff. DSA A800 example, two different 75.64× figures: Table 17 reports 75.64× ± 5.49× over eager as the mean over five independent searches, and the single audited trace in Figure 12 and Table 32 (appendix §6.4.4) retains a best-so-far 75.64× (reached at NCU 6), with the main text rounding to 75.6×. The trace's last tested candidate regresses to 52.64× and is rolled back, so 75.64× is the retained best, not the final candidate. AKO reaches 46.8× over eager at 20.84M tokens. Token accounting, exact counts from appendix §6.3.2 Table 27 and the Accounting Boundary paragraph: the main text's 2.4M stops at the final NCU checkpoint, 2,388,684 tokens; the complete run is 2,522,143 tokens, the extra 133,459 being the last tested candidate, not upper-layer work. Upper layer 796,333 (Plan Agent 431,350, Performance Agent 364,983); lower layer 1,725,810, of which Nsight Compute refinement 1,320,233 (52.35%). Against AKO's 20.84M the complete run is about 87.9% fewer tokens, the abstract's figure. Distinguish checkpoint from complete-run accounting and token count from total cost.
- Acceptance: FlashInferBench atol/rtol 1e-2, 10 warmups, 50 timed runs, three trials; KernelBench strict atol/rtol 1e-5, relaxed 1e-3, five warmups and twenty timed runs. These are sampled numerical checks, not all-input proof. One search per task/device except five independent searches on four representative FlashInferBench tasks; relative standard deviations 4.6–10.1% against eager. No independent replication.

## Why it matters for this survey

Supports exposing hardware execution intent and feedback in the candidate interface, not requiring one representation or replacing all compiler analyses with agents. Compare deterministic beam/constraint search over the same PlanDSL/FPA with agent planning, then cross fixed and agent lowering with identical plan and checker. Use matched model/tool versions, task semantics, held-out workloads, resource envelopes including analyzer and profiler cost, full failures and application performance. Measure absolute calibration and decision regret separately from rank correlation. Conventional methods such as EqiForge and analytical schedule search are necessary alternatives, not straw baselines.

## Limits / caveats

This is a kernel/selected computation benchmark, not a shipped serving integration or evidence of a maintained generated default compiler component. The system uses sampled correctness and an agent alignment check, not a protected formal proof of arbitrary generated CUDA. Full comparative resource cost and representation-only causal effect remain open. Portability to Cambricon MLU-590 is reported (§4.4, Table 6: 23.77× geometric mean over MLU PyTorch on FlashInferBench-10, against 5.74× for direct GPT-5.5 generation; the denominator is the framework's eager baseline, not a vendor library) but not fully audited in this review; do not generalize the NVIDIA aggregate or infer automated backend creation. First-party text read; no GPU experiment, code execution or artifact reproduction in this review.
