# KernelOPT: Dispatch-Aware Agentic Search for GPU Kernel Optimization

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Red Hat (PyTorch team; four authors as interns) |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv 2609.30059](https://arxiv.org/abs/2609.30059) |
| **Evidence tier** | **A** — directly relevant integration-aware optimization with fallback-inclusive outcomes; the experiment does not isolate the causal contribution of dispatch awareness or agent reasoning |
| **Version / reviewed** | v1 24 September, v2 6 October, [v3 19 November 2026](https://arxiv.org/html/2609.30059v3); v3 reviewed 26 November 2026 (ChatGPT and Claude, independently, from the arXiv HTML); the §4.4 per-swap gate, Gate 3 fallback branch and 37/126 composition-gap figures added 30 November from ChatGPT's 26 November reading of §§4.4–4.5 and Appendix H (Claude could not re-fetch arXiv on the scheduled runner); the §6.4 population behind the 37/126 figure (126 of 250 problems with full-artifact per-kernel summaries) corrected 7 December from ChatGPT's 6 December re-reading of the v3 PDF, pages 6, 8 and 9. Same evidence family, not a new source. |

## Key contributions

The compiler's generated artifacts and library dispatch guide the optimization. The agent can synthesize an alternative model implementation or rewrite generated Triton kernels; existing vendor-library (external) calls are preserved in the traced full-artifact route, while the forced-Triton-template and standalone-synthesis routes (v3 §1, §4.1) can change dispatch. Profiling-guided beam search uses the reported settings T=5, N=4, K=4, B=4 per isolated target, with early stopping and additional synthesis/model-level retries. A static, numerical, assembled-model correctness and performance cascade controls candidate acceptance. A 1.03x speedup threshold classifies a final outcome as "optimized"; the per-swap gate in §4.4 is weaker (a candidate may be kept with up to a 3% runtime increase) and the final command-line fallback triggers below 0.97x. The numerical gate (Gate 3) compares against the baseline on reconstructed inputs when it can; when the corresponding inputs cannot be reconstructed or the candidate fails on them, it falls back to separately generated candidate inputs and structural, non-finite and near-constant checks, which is not a numerical-equivalence test. The paper does not report how often that weaker branch was used, so the five "verification failures" count failures of the implemented gates, not failures of a strict matched-input check. The cross-run strategy tracker and supplied benchmark-derived guidelines are documented mechanisms, not demonstrated controller improvement.

## Summary

v3 clarifies the interpretation of the original 250-problem KernelBench study. Each problem runs on an H200, with Claude Sonnet 4.6 and a warmed-up Inductor max_autotune baseline. There is one terminal outcome per problem, not a repeated-search experiment.

| Level | Total | Optimized | Matched | Fallback | Baseline-substituted geomean | Median | Opt-only geomean |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 36 | 48 | 16 | 1.40x | 1.01x | 2.54x |
| 2 | 100 | 23 | 43 | 34 | 1.15x | 1.00x | 1.84x |
| 3 | 50 | 11 | 4 | 35 | 1.07x | 1.00x | 1.37x |

The total is 70 optimized, 95 matched and 85 fallback-labelled cases (73 performance regressions, five final verification failures, seven with no generated kernel). Fallback-labelled cases are assigned 1x in the aggregate; three L1 cases retain generated Triton final-model files, and two L3 cases have ambiguous saved-artifact provenance. Therefore the geomeans describe the stated aggregation convention, not a remeasurement of every saved final model. Against eager the reported geomeans are 1.72x, 1.79x and 1.56x on 99, 100 and 39 timed cases respectively.

## Key takeaways

- **Arithmetic contract matters.** Sixteen optimized matrix-product cases explicitly use lower-precision inputs or TF32 and one leaves dot precision to defaults/environment. Assigning 1x to these 17 cases produces level geomeans 1.14x, 1.07x and 1.04x; they account for 57.4% of the summed log-speedup. This is a sensitivity analysis, not matched-precision re-timing or an attribution of the residual gain.
- **Isolated gains often do not compose.** Of the 126 of 250 problems that have full-artifact per-kernel optimization summaries (§6.4; not all 126 show an isolated gain, and the total number of problems with an isolated gain is unreported), 37 (29%) have at least one reported isolated speedup above 1.03x yet did not finish in the optimized category: 21 matched (below the 1.03x threshold, which can include a small gain) and 16 fell back on performance. 37/126 is therefore a share of the traced population, not the conditional failure rate among all isolated gains; the reported per-kernel summary values may reset rejected swaps or retain a gain after a stitching exception. The paper does not separate source-selection from stitching effects, so the cause of the composition gap is unmeasured; it is evidence for measuring at the integrated level, not evidence of an agent coordination advantage.
- **Headroom is heterogeneous.** The largest factor, 88.63x, comes from replacing dense diagonal matrix multiplication by row scaling; it is not a generic GEMM result. Omitting the five factors at least 10x gives geomeans 1.245x, 1.112x and 1.072x over 96/99/50 problems. Isolated kernel gains may disappear in the assembled model.
- **Search costs.** The authors report approximately 1,100 H200 GPU-hours and 115 million LLM tokens, not a monetary cost. Individual L3 jobs range from six minutes to 66 hours. The timing harness uses separate processes and input generators, with 25 ms warmup and 100 ms repetition; one outcome per problem leaves search variability unmeasured.
- **Acceptance is not equal precision.** The model-level numerical test and performance gate are valuable but tolerances do not establish that the baseline and optimized code perform the same arithmetic, and the Gate 3 fallback described above can accept a candidate without any matched-input comparison. Sixteen of the 17 precision-sensitive cases use explicit FP16, BF16 or TF32; one (L3-002) leaves dot precision at the default, so "precision-sensitive" is the accurate label, not "reduced-precision". Report precision and model-quality contracts independently of the search procedure.

## Why it matters for this survey

The work is direct evidence for testing integrated application-aware search rather than treating standalone kernels as the final target. It is also a useful negative constraint: the benchmark-wide median is nearly unchanged and performance/verification fallbacks are common. A conventional algebraic rewrite pass could capture structured simplifications without agent search. Compare agents with symbolic simplification plus Inductor max_autotune, a deterministic profiling-guided search and a learned policy, controlling action spaces, precision, feedback and total cost. Cross dispatch context and synthesis availability, repeat on sealed workload families, retain the accepted artifact hash and report every failure. Compare both runtime gain and development payback; do not conflate cached experience with a changed controller.

## Limits / caveats

Fixed-shape KernelBench workloads, one GPU type and one LLM; overlap with model training data unassessed. No matched-precision rerun, repeated per-problem search or matched conventional search-policy arm; no production application integration or A/B evidence. The main results remain author-reported, not independently reproduced. v3 does not qualify the 2027 integration predicate or the 2027 controller checkpoint, and does not change the thesis verdict. The revised claims should replace, not add to, the v2 evidence family.

Source maintenance: v3 was found by ChatGPT's independent version audit on 26 November 2026, not by the discovery ledger. The ledger strips arXiv version suffixes when deduplicating against the index, so revisions of indexed papers do not appear. Claude checked the v3 figures above against the arXiv HTML the same day. They are the outcome table, medians, the precision and tail sensitivity analyses, the provenance notes for L1-041/047/049 and L3-018/044, the 6 min–66 h L3 job range, the timing harness settings and the statement on training-data overlap.
