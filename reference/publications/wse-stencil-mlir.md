# An MLIR Lowering Pipeline for Stencils at Wafer-Scale

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | TU Berlin · EPCC, University of Edinburgh · Imperial College London · University of Cambridge |
| **Publisher** | ACM ASPLOS 2026 · arXiv |
| **Type** | paper |
| **Group** | Structured and distributed compilation |
| **Link** | [ASPLOS 2026 paper](https://doi.org/10.1145/3779212.3790124) ([arXiv 2601.17754](https://arxiv.org/abs/2601.17754)) |
| **Evidence tier** | **A** — a conventional MLIR pipeline whose generated wafer-scale code beats hand-written code from a different group on real hardware; a non-agentic data point on the same target as the agentic one |
| **Version / reviewed** | arXiv January 2026; ASPLOS '26, Pittsburgh, March 2026; reviewed 15 December 2026 |

## Key contributions

A conventional multi-level compiler that lowers stencil computations all the way from existing scientific frontends (PSyclone, Devito, Flang) to Cerebras Software Language (CSL) source, with no change to application code. Three new MLIR dialects carry the lowering: `csl-stencil` separates communication from compute, `csl-wrapper` holds the layout metaprogram alongside the per-processing-element programs, and `csl-ir` reimplements a large subset of CSL so that a printer can emit it for the Cerebras SDK compiler. The pipeline decides the spatial decomposition (x and y map onto the processing-element grid, each element holding a z-column as a tensor), chunks neighbour exchanges to fit 48 kB of local memory and overlaps them with compute, converts timestep loops into the task and callback graph the device requires, and generates the layout metaprogram that places kernels on processing elements. It is open source (`xdslproject/wsestencil`, on xDSL v0.35).

## Summary

Measured on real Cerebras CS-2 (WSE-2, at the Leibniz Supercomputing Centre) and CS-3 (WSE-3, at the Edinburgh International Data Facility) in FP32, on grids of 100×100, 500×500 and 750×994 in x and y. The headline comparison is against **hand-written CSL from Jacquelin et al.** for a 25-point seismic stencil on WSE-2: the generated code is **up to 7.9% faster** than the hand-written version, which had reached 28.2% of peak in the original work. Recompiling to WSE-3 adds up to 38.1%. Against cluster baselines taken from Bisbas et al., an acoustic Devito benchmark on WSE-3 is about **14× faster than 128 A100 GPUs** (MPI + OpenACC) and about **20× faster than 128 CPU nodes on ARCHER2** (MPI + OpenMP). Source size falls from roughly 964–995 lines of generated CSL to 28–81 lines of frontend DSL.

## Key takeaways

- The 7.9% figure is the load-bearing one: **a generated program beat an expert's hand-written program on the same wafer and the same stencil**, from a group that is not the hardware vendor and not the authors of the baseline. It is a modest margin, but it is a like-for-like margin, which the cluster comparisons are not.
- **The cluster speedups are not direct comparisons and the authors say so.** The CPU and GPU baselines ran much larger grids (1024³ and 1158³), the GPU baseline used OpenACC rather than hand-tuned CUDA, and the authors state that weak scaling would likely reduce the advantage.
- **Routing is not compiled.** Communication rides on a hand-designed CSL runtime library (following Jacquelin et al.'s strategy) that supports only star-shaped stencils; box-shaped patterns "would require a library update", and the paper states that code generation for hardware routing configuration and switching remains future work. Placement is generated, routing is not — the complement of what [WaferTetris](wafertetris.md) automates.
- No search is involved and no search cost is reported: this is a deterministic lowering pipeline, not an autotuner.

## Why it matters for this survey

It is the second independent non-agentic wafer-scale compiler result, and the one that most directly tests the "compiler replaces the expert" claim without any agent: a textbook multi-level rewriting pipeline, written by compiler researchers in MLIR, generating code for a target with no CUDA and no tuned-kernel ecosystem, and beating the published hand-written implementation. Together with [WaferTetris](wafertetris.md) it means the non-agentic side of the wafer-scale record covers both halves of the mapping problem — WaferTetris automates parallelism assignment, placement and routing with a cost model and a solver; this pipeline automates decomposition, communication chunking and layout by deterministic lowering — and in both cases the comparator that loses is a person writing CSL. That is the shape of evidence the thesis-weakening test asks for in the row on adaptive agent reasoning: strong conventional methods matching or exceeding the alternative on the task where the alternative is claimed to be necessary.

It also records a triage miss. This paper first appeared in the mechanical discovery ledgers of 4 and 5 November 2026, where its Decision cell was left blank (the 4 November ledger records no decision for any of its rows), and from 8 November onward it was marked EXCLUDE on each pass as a "serving, scheduling or runtime system without a compiler decision method" — a family-level rule applied to a title, when the paper is in fact an MLIR lowering pipeline with measured results against hand-written code. The channel caught it; the triage rule discarded it. The lesson matches the November correction on bulk title-level exclusions: a row whose title names a compiler construct ("MLIR lowering pipeline") should not be decided by a family rule.

## Limits / caveats

- Stencils only, and star-shaped communication only. Nothing here transfers to the LLM decode graphs that the vendor material and the other wafer-scale sources are about.
- The 7.9% comparison is confined to WSE-2 because the hand-written baseline is not supported on WSE-3, so the strongest like-for-like result is on the older generation.
- One of the benchmarks (UVKBE) runs a single iteration, and the roofline context (WSE-3 peak 1.52 PFLOP/s against reported 678 TFLOP/s for the 25-point stencil on CS-3) shows that both hand-written and generated code remain far from peak; the comparison is between two implementations in the same regime, not a demonstration of approaching the machine's limit.
- Correctness is not formally established; the paper reports performance against existing frontends' semantics.
- The experiment that would strengthen it is the one the paper cannot run: the same stencils through Cerebras's own graph compiler, which is not available for third-party measurement.
