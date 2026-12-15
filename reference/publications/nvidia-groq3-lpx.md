# NVIDIA Groq 3 LPX: Inside the Low-Latency Inference Accelerator for the Vera Rubin Platform

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | NVIDIA (language processing unit lineage from Groq) |
| **Publisher** | NVIDIA Developer Blog · Hot Chips 2026 |
| **Type** | company |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [Inside NVIDIA Groq 3 LPX](https://developer.nvidia.com/blog/inside-nvidia-groq-3-lpx-the-low-latency-inference-accelerator-for-the-nvidia-vera-rubin-platform) · [Deterministic execution and power](https://developer.nvidia.com/blog/how-nvidia-groq-3-lpx-deterministic-execution-drives-power-efficient-high-interactivity-inference-on-nvidia-vera-rubin) · [Hot Chips 2026 session "Think Fast: LPU Accelerator for Heterogeneous Compute"](https://hc2026.hotchips.org/program/conference/) |
| **Evidence tier** | **A** — the compile-time-scheduled accelerator reappears inside the incumbent GPU vendor's product line, next to a GPU rather than against it. It is the live test of whether a compiler-only architecture stays compiler-only once it has a large installed software base beside it. |
| **Version / reviewed** | Product announced 24 August 2026, "in full production"; developer blogs and Hot Chips 2026 program reviewed 15 December 2026 |

## Key contributions

NVIDIA now ships the language processing unit (LPU) as the decode-side companion to Rubin GPUs, and keeps the compile-time execution model that the [Groq Tensor Streaming Processor](groq-tsp-isca22.md) introduced. NVIDIA's own description is explicit: the compiler "explicitly schedules computation, data movement, and synchronization," the design avoids "dynamic hardware schedulers at runtime," and the compiler and runtime place the working set — weights, activations and key/value state — on chip "rather than relying on hardware-managed caches." The companion post states that the compiler produces "a schedule of exactly when each piece of data will move to which specific compute unit," down to the clock cycle, before the workload runs, and resolves in advance conflicts such as two hardware elements writing the same memory bank.

The new argument in this generation is that cycle-level predictability is a **power** result, not only a latency result. Because the compiler can predict per-cycle current draw, two mechanisms become possible: preemptive power, which moves the power-delivery network's voltage before demand arrives, and clock period synthesis, which lengthens or shortens individual clock cycles to reduce the rate of current change on the sharpest spikes.

## Summary

An LPX rack holds 256 LPUs. Per chip there is 500 MB of on-chip static RAM with about 150 TB/s of on-chip bandwidth and 96 chip-to-chip links at 112 Gbps for 2.5 TB/s of aggregate bidirectional input/output. A 16-LPU tray holds 8 GB of static RAM at 2.4 PB/s; the rack holds 128 GB at 40 PB/s and 315 PFLOP/s of FP8. Chip-to-chip links use a plesiosynchronous protocol to keep hundreds of LPUs aligned.

The division of labour with the GPU is the point of the product. Rubin GPUs run prefill and large-context processing from high-bandwidth memory; LPUs run latency-sensitive decode from on-chip static RAM; NVIDIA Dynamo routes work across the two backends. Unlike the original TSP, the tray now has a DRAM tier: up to 512 GB through fabric expansion logic and up to 256 GB through the host CPU. The blogs give no per-LPU or per-rack DRAM total.

## Key takeaways

Every figure below is NVIDIA's own claim; none of the developer posts states a methodology or says whether a number is measured or modelled.

- **35x inference throughput per megawatt versus GB200 NVL72**, at 400 tokens per second per user, on a 2-trillion-parameter mixture-of-experts model with a 400,000-token input context. Presented in an NVIDIA chart with no method.
- **Voltage droop reduced by more than 60%** in internal testing, which NVIDIA says implies a "high single-digit percentage" cut in baseline voltage (its own estimate), and a "potentially low-double-digit percentage" power reduction for the same workload against a similarly specified non-deterministic system. The supporting arithmetic is illustrative: a 5–10% voltage reduction giving roughly 8–19% less power.
- **3,400 output tokens per second on Gemma 4 31B at 100,000-token context**, attributed to Artificial Analysis, described as 4x faster than an unnamed "nearest alternative platform."
- Revenue-per-gigawatt figures ($30B Blackwell, $150B Rubin, $300B Rubin plus LPX) are NVIDIA estimates across assumed service tiers with undisclosed assumptions, and should not be read as performance evidence at all.
- **Rack-level specifications are specifications, not benchmarks:** 315 PFLOP/s FP8, 128 GB static RAM, 40 PB/s, 640 TB/s scale-up.

The Hot Chips 2026 talk adds detail that the written posts omit, reported here from a conference write-up rather than from NVIDIA (see the caveats): 11,000 tokens per second of decode per LPX rack on a 31-billion-parameter model; prefill on GPUs with attention decode handed back to the GPUs; separate key/value caches on each side exchanging only draft tokens for speculative decoding; a field-programmable gate array acting as an asynchronous bridge because the LPUs run synchronously while GPU and external cache traffic does not; and, importantly, that **total throughput efficiency falls as more work moves to the LPUs**, so the GPU remains the better choice when throughput matters more than interactivity. That last point is the honest form of the product claim and is absent from the marketing figures.

## Why it matters for this survey

This source carries the survey's strongest non-agentic data point and its strongest caveat at the same time.

The non-agentic reading is direct. A cycle-exact static schedule, whose published mechanisms are conventional and in which NVIDIA's own material mentions no search loop, autotuner or learned cost model, is now a shipping product of the vendor with the largest kernel library in the industry. How that schedule is *found* is not disclosed, so this is evidence about the published flow, not about the absence of internal search. The compiler is doing work — instruction placement, bank-conflict resolution, current-draw prediction — that no agentic system in the survey's register has been shown to do, and it is doing it by construction rather than by evaluation and feedback. Under section 1b's comparison, this belongs with "fixed passes and expert libraries," not with agent-guided search.

The caveat is that the escape hatch may already be open. A Hot Chips write-up reports that CUDA support was added so that LPUs are a fully supported CUDA target. If that is accurate, the architecture that most completely lacked a kernel-level fallback has acquired one, and the data point weakens considerably: the claim "the compiler is the whole product, with no kernel-level escape hatch" would hold for the 2022 TSP and not for the 2026 LPX. **NVIDIA's own three pages never mention CUDA, kernels or hand-tuning**, so the survey cannot assert this yet. It is recorded as an open check, not as a finding.

## Limits / caveats

- **The CUDA-target claim is secondary and unverified.** It appears in a conference write-up ([ServeTheHome's Hot Chips 2026 coverage](https://www.servethehome.com/nvidias-groq-3-lpu-accelerators-for-heterogeneous-ai-compute-at-hot-chips-2026/)), not in NVIDIA's documentation. The same write-up is the only source for the acquihire relationship with Groq, the 11,000 tokens per second rack figure and the efficiency trade-off. Resolving it needs the slides themselves, an LPX programming guide, or a CUDA release note naming the target.
- **Two token-rate figures are in tension and are not reconciled here:** NVIDIA's 3,400 output tokens per second at 100,000-token context and the write-up's 11,000 tokens per second per rack on the same model. They are probably per-user and per-rack respectively, but neither source states its denominator, so neither should be quoted as the platform's throughput.
- No measured benchmark result with a stated method appears in any of the three NVIDIA posts. The 35x figure is the one a designer would act on, and it is also the one with no disclosed workload harness, batch composition or power measurement boundary.
- The determinism-to-power argument is plausible and partly quantified, but the only hard number (more than 60% droop reduction) comes from internal testing with no instrumentation described, and the power saving is explicitly an estimate.
- A settling experiment: run the same fixed model and context length on an LPX rack and on a Rubin NVL72 rack at matched power, reporting tokens per second per user and per watt at several interactivity targets, with the schedule produced by the stock compiler in both cases and no hand-written kernels on either side.
