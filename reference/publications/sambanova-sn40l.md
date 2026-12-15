# SambaNova SN40L: Scaling the AI Memory Wall with Dataflow and Composition of Experts

| Field | Value |
|---|---|
| **Year** | 2024 |
| **Org** | SambaNova Systems |
| **Publisher** | IEEE/ACM MICRO 2024 · arXiv |
| **Type** | paper |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [arXiv:2405.07518](https://arxiv.org/abs/2405.07518) |
| **Evidence tier** | **A** — a dataflow accelerator whose compiler performs place and route, fusion and memory placement for a whole model, and whose memory hierarchy deliberately mixes static RAM, high-bandwidth memory and commodity DRAM. It separates the memory axis from the execution-style axis more cleanly than any other single source. |
| **Version / reviewed** | arXiv v2 (MICRO 2024); reviewed 15 December 2026 |

## Key contributions

The reconfigurable dataflow unit (RDU) runs a model as a spatial pipeline rather than as a sequence of separately launched kernels, and the compiler owns the mapping. The paper describes several decisions that a GPU stack would leave to a library author or to the runtime:

- **Automatic fusion.** The compiler generates fused pipelines from the framework level, "without requiring the programmer to write that kernel by hand," and the paper says pipelines commonly contain more than 20 operators.
- **Spatial mapping as resource allocation.** Heavier operators, such as general matrix multiplications, receive more compute units, and stage buffers are sized to match bandwidth.
- **Place and route inside the compiler.** A place-and-route layer sets the routing tables.
- **Static memory placement.** Symbol lifetimes are analysed statically to reuse addresses, and when the working set does not fit, the symbols with the smallest transfer footprint spill to DDR first.
- **A static bandwidth model**, not a search or a learned cost model, allocates bandwidth.

The second contribution is the three-tier memory system, which exists so that a Composition of Experts model can keep hundreds of expert models resident off-package and stream the active one in.

## Summary

Each SN40L socket is two dies on TSMC 5nm with 1,040 pattern compute units and 1,040 pattern memory units, 638 BF16 TFLOP/s, and a clock under 2 GHz. The memory tiers are 520 MB of on-chip static RAM in the pattern memory units, 64 GB of high-bandwidth memory at 1.8 TB/s in Table II (the text says about 2 TB/s per socket), and 1.5 TB of DDR at a 200 GB/s peak. Models load from DDR into high-bandwidth memory at over 1 TB/s aggregated across the sockets of a single node.

The architectural argument is that capacity and bandwidth should be bought separately. Dataflow execution keeps intermediate values moving between fused stages instead of returning to memory between kernels, which lowers the bandwidth each stage needs; the DDR tier then supplies capacity that high-bandwidth memory cannot supply affordably. The follow-on SN50 generation, presented at Hot Chips 2026 as ["Dataflow at Scale"](https://sambanova.ai/blog/hot-chips-2026-dataflow-at-scale), keeps the same structure with 432 MB of distributed on-chip static RAM, double-buffered memory units that prefetch the next model tile, collectives that can terminate in static RAM, and ten 800G Ethernet ports per RDU for 2 TB/s. Treat the SN40L paper, the SN50 talk and SambaNova's product pages as one evidence family, not as independent confirmations.

## Key takeaways

- **Fusion gain against an unfused baseline on 8 sockets:** the abstract says 2x to 13x. The body is more specific and more modest: 1.5x to 3x for prefill, training and sparseGPT; 1x to 13x for decoding (Mistral at the high end); and a separate 13x for FlashFFTConv, which §VI-A1 says is "a smaller kernel that we evaluate on a single SN40L", not the 8-socket configuration. The 13x headline is one workload, not the range's centre. §VI-A1 also says operators are fused "using a combination of automatic compiler optimizations and programmer hints", so the fusion ablation measures compiler plus hints, not compiler automation alone.
- **Composition of Experts against DGX systems (Table V, overall speedup):** 6.6x, 4.8x, 4.2x and 3.9x against A100 and 3.7x, 2.8x, 2.7x and 2.6x against H100, across batch size 8 or 1 and 20 or 200 generated tokens.
- **Footprint:** up to 19x smaller, with one node serving up to 850 experts against 19 DGX nodes. Expert switching is reported as 31x faster than A100 and 15x faster than H100 on copy time.
- **Llama 3.1 on 16 sockets in BF16 (Table IV):** 129 tokens per second per user at 405B parameters, 457 at 70B, 1,042 at 8B. The paper claims to be the fastest platform for 405B inference but gives no GPU number for that comparison.
- **The comparison is asymmetric and the paper says so.** SN40L numbers are measured on hardware. The DGX latencies are *estimated* from published model-latency numbers, with switching estimates the authors call "optimistic" and the assumption that all high-bandwidth and host memory is available for weights and the key/value cache. A designer should treat the DGX column as a modelled upper bound on the competitor, not as a measurement.
- The SN50 material carries the same asymmetry in a different form: its general matrix multiply utilization of at least 70% across 8, 16 and 32 sockets is on silicon but explicitly scoped to a kernel and not end to end, while its DeepSeek-R1 per-user rates of 200, 300 and 500 tokens per second at 64, 128 and 256 RDUs are labelled modelled.

## Why it matters for this survey

Two things for the survey's argument, one for the thesis and one for the hardware discussion in section 5.6.

For the thesis, this is a second shipping architecture whose published mapping mechanisms are entirely conventional: static lifetime analysis, a static bandwidth model, place and route, and a spill heuristic ordered by transfer footprint. The paper mentions no search, no autotuning and no learned cost model anywhere in the mapping flow, and it also discloses no search procedure, so the absence is in the disclosure. The statement that operators "are fused into fewer kernels using a combination of automatic compiler optimizations and programmer hints" further limits how much of the fusion result is attributable to the compiler alone. Together with the [Groq TSP](groq-tsp-isca22.md) and [NVIDIA Groq 3 LPX](nvidia-groq3-lpx.md) lineage, it shows that a compiler can carry a commercial accelerator's mapping with no agentic mechanism in its published flow; it does not show that no internal search exists.

For hardware co-design, it is the cleanest demonstration that memory choice and execution style are separate axes. The SN40L is dataflow with high-bandwidth memory *and* a large commodity DRAM tier; the Groq lineage is dataflow with static RAM and almost no DRAM; [Intel's Crescent Island](intel-crescent-island.md) is LPDDR with a conventional GPU execution model. Collapsing these into one "non-GPU accelerator" category loses the actual design question, which is how far down the hierarchy the weights live and who decides when they move.

## Limits / caveats

- The paper does not say whether users can write custom kernels. It says fusion removes the need to write a fused kernel by hand, and that operators are fused "using a combination of automatic compiler optimizations and programmer hints" — which concedes that some human input shapes the mapping without saying how much or where.
- Every competitor number is modelled, so no matched-budget comparison exists. The fusion ablation is the strongest internally controlled result, because baseline and treatment run on the same hardware.
- Power is not reported, which matters because the three-tier argument is ultimately an argument about cost per served token.
- The final 13,724 characters of the arXiv HTML were not read in this pass; figures or appendix material there are not reflected in this digest.
- A settling experiment: hold the model and the serving contract fixed, and compare the compiler's automatic mapping against the best mapping a human can specify through the same hints, on the same hardware. That isolates how much of the result is the compiler and how much is the architecture.
