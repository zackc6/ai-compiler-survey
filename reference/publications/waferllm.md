# WaferLLM: Large Language Model Inference at Wafer Scale

| Field | Value |
|---|---|
| **Year** | 2025 |
| **Org** | University of Edinburgh · Microsoft Research |
| **Publisher** | USENIX OSDI 2025 |
| **Type** | paper |
| **Group** | Structured and distributed compilation |
| **Link** | [OSDI 2025 paper](https://www.usenix.org/system/files/osdi25-he.pdf) |
| **Evidence tier** | **A** — the hand-written reference point for wafer-scale LLM inference; it defines the device model and the baselines that every later wafer-scale compiler result in this survey is measured against |
| **Version / reviewed** | OSDI 2025 (Boston, 7–9 July 2025); reviewed 15 December 2026 |

## Key contributions

WaferLLM is a hand-written LLM inference system for the Cerebras Wafer-Scale Engine (WSE), and its lasting contribution is a device model rather than a kernel. The **PLMR model** names the four properties that make a wafer different from a GPU: massive **P**arallelism (hundreds of thousands of cores), highly non-uniform access **L**atency (up to roughly 1,000× between a local and a remote access), constrained per-core local **M**emory (tens of kilobytes to a few megabytes), and constrained **R**outing resources (about 2^5 routing paths per core on WSE-2). Against that model the authors design two collectives — MeshGEMM, which keeps communication to two-hop neighbours by cyclic shifting plus an interleaved mapping, and MeshGEMV, which replaces a pipeline all-reduce with a K-tree all-reduce (K = 2) to shorten the critical path — plus a shift-based key-value cache layout that avoids transposes.

## Summary

Measured on a Cerebras WSE-2 (850,000 cores, 48 kB SRAM per core, 40 GB total) against reimplemented T10 and Ladder, Cerebras's default collectives, and SGLang on NVIDIA A100 GPUs: about **160× faster than T10 and 625× faster than Ladder** end to end on short sequences; **10–20× over the best multi-GPU SGLang setup and 30–40× over a single A100**, with about 2.5× better energy efficiency at SGLang's best configuration. At the operator level MeshGEMM is **2–3× faster than SUMMA and Cannon** and MeshGEMV is **about 4–8× faster than Cerebras's own GEMV** (and 606× a single A100 on GEMV alone). The shift-based cache holds about **360–385× more tokens** than a concat-based layout. The implementation is about **7,000 lines of hand-written CSL** plus about 2,000 lines of Python; the only automated component is offline autotuning of core counts per model and phase.

## Key takeaways

- The one compiler-relevant measurement is MeshGEMV against **Cerebras's own GEMV**: a hand-designed mapping beat the vendor stack's collective by 4–8× on the same wafer. That is the only published number in this survey that touches the Cerebras graph compiler's output at all, and it is a loss for the vendor stack.
- The dominant constraint is capacity, not compute. 48 kB per core forces pipeline parallelism, which the paper reports as **up to 5× underutilization** from bubbles; the authors estimate 5–6× more local memory would remove the need for pipelining. This is the same SRAM-capacity limit that the [vendor and industry material](cerebras-wafer-scale.md) identifies.
- Decode gains over GPUs are much smaller than prefill gains, and GPU-shaped models with narrow layers (the LLaMA family) under-use the wafer. A wafer-scale advantage is workload-shape dependent, not uniform.
- Everything of value here was designed by hand. The paper's own framing is that the wafer-scale software stack is immature; it does not claim that any of its design decisions were, or could be, found by a compiler.

## Why it matters for this survey

WaferLLM is the baseline that makes the rest of the wafer-scale evidence legible. One later system beats it by automatic means on the same hardware: [WaferTetris](wafertetris.md), by non-agentic mapping search (same research lineage: Congjie He and Luo Mai are authors of both, so WaferTetris improves on its own group's prior work and is not an independent reproduction). Two others beat *different* hand-written baselines and are not comparisons with this paper: the [MLIR lowering pipeline](wse-stencil-mlir.md), from a different group, beats Jacquelin et al.'s hand-written 25-point seismic stencil, and [FABRICA](fabrica.md) beats the bundled same-target CSL references of its own benchmark by agentic translation (its retrieval corpus contains WaferLLM patterns). Reading those three against this paper is how the survey separates "the compiler became the critical layer on this target" from "an agent became the critical layer": here the critical work was done by people, and the question the later sources answer is which kind of automation replaces them.

It also supplies a concrete instance of the hardware-interface argument in the trends discussion. PLMR is a cost model with a spatial term — distance and routing capacity — that the tile-and-schedule vocabulary of GPU kernel languages does not express, and the paper demonstrates that ignoring it (SUMMA, pipeline all-reduce, concat caches) costs multiples rather than percentages.

## Limits / caveats

- WSE-2 only, with no WSE-3 and no H100 comparison; some models (CodeLLaMA-34B, Qwen2-72B) were measured on layer subsets and scaled rather than run whole.
- The T10 and Ladder baselines were ported to the WSE by these authors, so the 160× and 625× figures compare against the authors' own implementations of other people's systems.
- The GPU comparison is a cross-architecture latency comparison, not a cost or throughput-per-dollar comparison; the energy figure is the only efficiency number given.
- Mixture-of-experts support and sparse optimization are future work, which matters because the models the vendor now targets are mixture-of-experts.
- No search cost is reported because there is almost no search: the design-time cost is human engineering, which the paper does not quantify. That omission is exactly what a matched comparison against an agentic or automatic method would need.
