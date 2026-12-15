# FABRICA: Agentic CUDA-to-CSL Translation and Optimization for Wafer-Scale Systems

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | University of Minnesota, Twin Cities · Argonne National Laboratory · University of Chicago |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | Agentic & RL compilers |
| **Link** | [arXiv 2608.25124](https://arxiv.org/abs/2608.25124) ([code](https://github.com/luozoupi/FABRICA-CUDA2CSL-Optmization-Benchmark-and-Agentic-Framework)) |
| **Evidence tier** | **A** — the agentic wafer-scale system found in this review (December 2026); it decides placement and layout, and it is measured against hand-written CSL, which makes it the counterweight to the non-agentic wafer-scale results |
| **Version / reviewed** | v1, 25 August 2026; reviewed 15 December 2026 |

## Key contributions

FABRICA translates CUDA kernels into Cerebras Software Language (CSL) for the Wafer-Scale Engine and then optimizes them, through an orchestrated sequence of role-specific model calls rather than persistent agents: an *analyst* works out the per-processing-element algorithm and the multi-element communication pattern, an *architect* produces the placement and layout design, an *implementer* writes both the per-element and the layout CSL, a *reviewer* classifies each failure and routes it to redesign, code repair or interface repair, and an *optimizer* proposes cycle-reducing edits only after correctness holds. Retrieval supplies SDK documentation, Cerebras tutorials and CSL skill notes per role; a deterministic extractor reads the visible files for parameters, launch order and exports; and a reference-isolation firewall hides the reference CSL and the held-out inputs from the model. Each candidate is staged into a fresh copy of the reference bundle and built and run by that bundle's unmodified scripts. The paper also releases a benchmark of CUDA/CSL task pairs (52 registered tasks; 49 evaluated).

## Summary

Primary studies use Claude Opus 4.8 on the SDK 1.4.0 simulator, with a hardware replay recompiled under SDK 2.10 and run on **WSE-3**. On the 28-task core set, a single attempt passes **6 of 28 (21%)** with one result faster than the reference, while the full workflow passes **26 of 28 (93%)**, with 22 matching or beating the reference and 16 strictly faster. Across the 49-task benchmark, 38 (78%) produce a correct program — 14 of 23 (61%) on the originally held-out tasks, against 18 of 18 on the enrichment tasks the authors added. On the 27 timing-comparable pairs, the agent's code is **3.75× the hand-written same-target CSL reference by geometric mean on the simulator and 3.47× on WSE-3**, by construction level 8.64×/7.49× (L1), 2.67×/2.56× (L2), 2.89×/2.71× (L3) and 1.29×/1.24× (L4); 23 of 27 are faster on hardware and 26 of 27 match or beat the reference. Optimization applied to the references alone improves 14 of them by a 1.44× geometric mean, accepting 110 of 601 proposed edits (18%).

## Key takeaways

- **Retrieval is necessary; reasoning's share is not measured.** On a Level 1–3 panel, with retrieved Cerebras material the workflow passes 7 of 15 tasks, without it 1 of 15, and a CSL primer alone does not move the 1 of 15. That shows access to the vendor's documentation and tutorials, routed per role, is a precondition in this workflow. It does not isolate the marginal contribution of the model's reasoning, because no arm keeps retrieval and removes or replaces the reasoning.
- **Capability is concentrated in a few frontier models.** Opus 4.8 passes 26 of 28, Sonnet 4.6 25 of 28 and Opus 4.6 24 of 28, while gpt-oss-120b passes 2 of 28, Gemma 4 31B 1 of 28, and five other open-weight models 0–1 of 12 on a probe set. These are one workflow run per model–task pair, so they are not a statistical ranking.
- **The structure, not the model, does much of the lifting.** The compile-only gate filters 140 of 224 malformed candidates; a generic starting template is selected for 47 of 49 tasks, so coverage largely reflects a stable starting structure plus bounded repair; and 130 of 189 repair requests (68.8%) are local implementation fixes rather than new decompositions.
- **Placement is inside the agent's scope** — the architect designs placement and layout and the implementer writes the layout CSL — but in the main workflow the validated layout is *fixed* and only the compute file may change; a separate variant makes the layout editable. So the headline numbers are mostly per-element code quality, not autonomous place-and-route.
- **The per-kernel results do not transfer intact to hardware.** ReLU falls from 86.6× to 46.2× between simulator and hardware, and the geometric mean falls from 3.75× to 3.47×. The level-4 figure rests on a single task (row-parallel softmax, 13,688 against 17,714 cycles, 1.29×).
- No token or dollar cost is reported. Budgets are attempt caps: three initial candidates plus bounded repair in the full workflow, a 20-attempt cap in the knowledge ablation, ten evaluations per run, with a median of two evaluations to a retained pass.

## Why it matters for this survey

This is the source that stops the wafer-scale story from being a clean non-agentic one. The coordinating argument for this batch was that a wafer-scale engine has no CUDA, no SIMT model and no tuned-kernel fallback, so whatever beats hand-written code there is a compiler rather than an agent — and [WaferTetris](wafertetris.md) and the [MLIR stencil pipeline](wse-stencil-mlir.md) support exactly that. FABRICA shows an agentic workflow beating hand-written CSL references on the same vendor's hardware, on the part of the problem (per-element kernel code) where hand-writing was previously the only option. The thesis-weakening row is therefore weakened *and* strengthened by this batch, on different parts of the problem: non-agentic search and lowering win on the spatial mapping problem, where both results are real; an agentic workflow beats its references on the kernel-translation problem, where the evidence is one paper, with simulator-only correctness coverage, a hardware replay of the timing comparison, and a documented dependence on retrieval.

The three results must not be compared arithmetically. They differ in task granularity (whole decode graphs against individual kernels), baseline (reimplemented CU.POKer, published hand-written stencils, bundled reference CSL), and measurement setting (real WSE-3 throughput against simulator cycles with partial hardware replay). What the batch supports is the conjunction: on a target without a kernel ecosystem, automation of some kind now beats expert hand-written code, and which kind is unsettled. It also places a concrete instance under the question of how broadly reported gains transfer — the simulator-to-hardware drop here is a measured, in-paper instance of the transfer problem that most agentic kernel papers cannot report at all.

## Limits / caveats

- Correctness coverage (26 of 28, 38 of 49) is measured on the **SDK simulator**; only the timing comparison on the 27 timing-comparable pairs is replayed on WSE-3 hardware; per-kernel factors move considerably between the two, and the paper reports it.
- 18 of the benchmark's task pairs were **model-assisted and manually integrated**, not independent expert references, so part of the reference set the agent is measured against was produced with model help. GEMM and GEMV are train-only because retrieved [WaferLLM](waferllm.md) patterns overlap them — meaning the strongest published hand-written wafer-scale kernels are inside the retrieval corpus rather than in the held-out set.
- The reviewer's failure labels are deterministic rules, not a learned reward model; the optimizer's profiling signals are heuristic (event mixes, wavelet and backpressure signals, SRAM estimates), not calibrated occupancy or congestion counters. The design records are prompt guidance, not compiler intermediate representation.
- Held-out coverage (61%) is well below enrichment coverage (100%), which is the gap a reader should weigh against the 78% headline.
- The supervised-fine-tuning pilot (Qwen3-8B and 14B on the collected trajectories) is scored on structural proxies — usable, contract, chrF, vocabulary — not executable correctness, so it establishes nothing about distilling the workflow.
- The released repository (BSD 3-Clause) contains the benchmark and framework but not the paper's run logs or generated candidates, so the headline numbers are not independently re-checkable from the artifact.
- The experiment that would settle its standing against the non-agentic arm is a matched-budget comparison on the same tasks: FABRICA against a cost-model-driven search over the same CSL action space, both measured on hardware, with the agent's retrieval corpus and the search's cost model given equivalent information.
