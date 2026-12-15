# WaferTetris: Efficient Freeform Mapping on Wafer-Scale Accelerators

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | University of Edinburgh · University of Toronto · University of Waterloo |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | Structured and distributed compilation |
| **Link** | [arXiv 2611.18527](https://arxiv.org/abs/2611.18527) |
| **Evidence tier** | **A** — a non-agentic place-and-route compiler that beats hand-optimized wafer-scale code on real hardware; the strongest non-agentic comparison arm this survey has for a spatial target |
| **Version / reviewed** | v2 (v1 submitted 13 November 2026, v2 revised 16 November 2026, per the arXiv record); reviewed 15 December 2026; the throughput, utilization, mapping-time and WaferLLM figures were re-checked against the v2 HTML on 15 December 2026 |

## Key contributions

WaferTetris treats mapping a model onto a wafer-scale engine as place-and-route and solves it with conventional optimization, no language model involved. Three parts: a **recurrence-based throughput model** that takes the maximum cycle mean of a timed graph, so branch-and-join dependencies rather than the slowest single unit determine the predicted interval; a **mixed-integer linear program** for the initial assignment of parallelism (how many processing elements each operation gets), followed by recurrence-guided local refinement under a fixed iteration budget; and **reuse of FPGA place-and-route** — VTR 9.0's simulated-annealing placer and negotiated-congestion router — over an architecture model that maps the wafer's routing colors to tracks and adds per-color unit-capacity gates at each processing element. The point of the last part is *freeform* placement: prior wafer-scale mappings, including WaferLLM and CU.POKer, allocate rectangular islands of processing elements from parameterized templates, which fragments the fabric.

## Summary

All results are on **real Cerebras WSE-3 hardware**. Against a reimplemented CU.POKer on LLM decoding (Qwen2.5-7B, LLaMA3.1-8B, LLaMA2-13B at 1k/2k/4k context), WaferTetris reaches **3.24–4.42× system throughput** wherever both run, at 93.2–98.0% processing-element utilization against CU.POKer's 53.7–85.0%; CU.POKer runs out of memory on LLaMA2-13B at 4k, where WaferTetris reaches 76.8k tokens/s. Against **manually optimized [WaferLLM](waferllm.md)** fused-kernel decoding the margin is small but positive — **1.04–1.10× per-user throughput** on LLaMA3.1-8B and LLaMA2-13B under a WSE-3 budget, measured at matched context lengths wherever both systems run, and a match or slight edge under a WSE-2 budget — while, as a separate capacity result, raising the largest successful tested context from 44k to **80k (1.8×)** and running LLaMA2-13B at 512 and 1k context where WaferLLM runs out of memory. On stencils it is 1.26× (Gray-Scott) and 1.18–1.21× (elastic wave) over CU.POKer, with utilization rising from 75.0% to 96.3% and 83.3% to 97.6%.

## Key takeaways

- **The headroom is the cost model, not the placer.** A slowest-unit objective overpredicts throughput by 199–227%; the recurrence model predicts end-to-end throughput within 8.4%, and mappings chosen under it reach **1.75–2.49×** the measured throughput of mappings chosen under the slowest-unit objective. With the objective held fixed, freeform placement adds a further 70.1k → 94.7k tokens/s (LLaMA3.1-8B) and 48.2k → 76.8k (LLaMA2-13B at 4k). Both components are reported separately.
- **Freeform shapes cost essentially nothing in routing**: against rectangular placement of the same logical topology, latency moves −1.5% to +4.1% on GEMV (dimensions 800–6400) and −0.4% to +1.5% on MeshGEMM (80–320). About 2% of processing elements are reserved for routing.
- **Search cost is stated and is large**: 36.8–37.3 minutes per mapping for LLaMA2-13B, of which about 24 minutes is CSL compilation and about 12 minutes placement, plus a one-off 90 minutes of profiling per kernel implementation and platform. That is an offline, high-reuse cost profile.
- The motivating measurement is the clearest statement of the problem: WaferLLM leaves about **344k of 862.5k processing elements unallocated** during LLaMA3.1-8B decoding, stranding roughly 40% of peak floating-point throughput and SRAM.
- The latency model is **fitted per kernel** — leave-one-out mean absolute percentage error of 2.3% (GEMV), 11.3% (softmax), 0.2% (RMSNorm), 12.8% (stencil) over 172 profiled configurations, with 95th-percentile error above 20% for softmax and stencil.

## Why it matters for this survey

This is the row the thesis test needs. On a target where there is no CUDA, no SIMT execution model and no large ecosystem of tuned kernels, the system that beats hand-optimized code is a **mixed-integer program plus simulated annealing plus negotiated-congestion routing**, borrowed wholesale from FPGA tooling, with a better cost model doing most of the work. The compiler carries much of the performance burden on this target (operator fusion, kernels and parts of routing remain human work), and nothing about it is agentic. That is a counterexample to the inference — common in the vision literature surveyed in the public-visions discussion — that a compiler becoming the critical layer implies the compiler becoming an agent. It is not, by itself, weakening evidence for the agent-reasoning row of the thesis tests, because no agentic arm was run on the same mapping tasks under matched budgets. It belongs beside [EqiForge](eqiforge.md) (equality saturation), [MPK](mpk.md) (whole-step integration) and [DITRON](ditron.md) (joint computation–communication search) as a strong non-agent arm, with the distinction that its decision variables are *spatial*.

The honest counterweight is in the same family of hardware: [FABRICA](fabrica.md) reports an agentic workflow beating bundled same-target CSL references (part of them model-assisted) on kernel-level tasks on the same vendor's hardware. The two do not compare directly — different task granularity, different baselines, one on real WSE-3 for mapping whole decode graphs and the other mostly on the SDK simulator for individual kernels — and the survey must not do that arithmetic. What they jointly establish is narrower and more useful: on a spatial target, *automation of some kind* beats hand-written code, and the choice between search and agency is still open.

## Limits / caveats

- **Not an independent reproduction of its own best baseline.** Congjie He and Luo Mai are authors of both WaferTetris and [WaferLLM](waferllm.md), so the 1.04–1.10× result is the same group improving on its own prior system. The CU.POKer comparison is against the authors' reimplementation, the original CU.POKer and GigaPlacer being closed-source.
- Partition scheduling (which operators to fuse), processing-element replication, and fabric partitioning are **manual or template-driven**; the paper names automating them as future work, so the published end-to-end numbers include human decisions that are not part of the automated pipeline.
- The latency model's accuracy is shown only for held-out points inside profiled ranges; nothing establishes it for unseen kernel families or extrapolation.
- No agentic or learned arm is compared, so the paper cannot rule out that a learned or agentic mapper would do better; equally, no agentic mapper for this problem has been published.
- Defect-aware mapping — using the per-wafer map of usable processing elements — is future work, and it is the one wafer-scale concern with no GPU analogue.
