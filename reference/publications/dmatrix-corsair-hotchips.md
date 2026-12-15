# d-Matrix Corsair: An In-Memory Computing Architecture for Inference (Hot Chips 2025)

| Field | Value |
|---|---|
| **Year** | 2025 |
| **Org** | d-Matrix |
| **Publisher** | Hot Chips 2025 |
| **Type** | talk |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [Hot Chips 2025 slides (Bhoja)](https://hc2025.hotchips.org/assets/program/conference/day2/24_dMatrix_Bhoja_final.pdf) |
| **Evidence tier** | **B** — vendor slides with preliminary numbers and no end-to-end benchmark. Its value is as the design point that uses *both* memory choices deliberately: static RAM as the compute substrate and LPDDR as the capacity tier, with the split between weights and activations made explicit. |
| **Version / reviewed** | Hot Chips 2025 deck, marked "preliminary and subject to change"; reviewed 15 December 2026 |

## Key contributions

Corsair performs the matrix multiply inside logic-rule static RAM arrays — fully digital in-memory compute, not analogue — using a dual bit-serial, 4-bit-parallel multiply-accumulate array with 64x64 operations in MXINT8 and 64x128 in MXINT4 under Open Compute Project block floating point, alongside a 4-wide very long instruction word vector unit and line-rate weight decompression giving a claimed 5x compression.

The memory split is the part a compiler engineer should read. Per card there are 8 chiplets on TSMC 6nm with 2 GB of static RAM at 150 TB/s and 256 GB of LPDDR5 at 400 GB/s. Within a chiplet the deck separates two static RAM pools by role: a "Stash" at 614 GB/s holding weights and a "Global Memory" at 307 GB/s holding activations, with LPDDR contributing 51.2 GB/s across two interfaces. A server holds 16 GB of static RAM. In other words the architecture puts the weights in static RAM where the arithmetic happens, and uses LPDDR for everything that does not fit — the same capacity-versus-bandwidth split as the SN40L's DDR tier, but one level further down the hierarchy.

## Summary

The software stack, Aviator, is described in terms of what it automates: push-button quantization of pretrained weights, topology-aware collectives embedded into the execution graph rather than called as a library, asynchronous graph execution, matrix-multiply lowering with ping-pong buffering and instruction merging, an on-device autoregression engine that extends spatial and temporal spans without recompilation, and a serving engine with paged attention, continuous batching and speculative decoding.

The deck mentions no search, no autotuning and no learned optimization anywhere in that flow, and it does not say whether kernels are hand-written or compiler-generated. Several of the listed features — embedded collectives, graph-level quantization, an autoregression engine that avoids recompilation — are compiler responsibilities that a GPU stack would split between a library and a runtime.

## Key takeaways

All figures are vendor claims from a deck labelled preliminary.

- **Card:** 2 GB static RAM at 150 TB/s, 256 GB LPDDR5 at 400 GB/s, PCI Express Generation 5, 600 W thermal design power, 2,400 TOPS in MXINT8 and 9,600 TOPS in MXINT4, and 38 TOPS per watt for the in-memory compute block.
- **The power figures are worst-case stress patterns**, and the deck expects typical workloads at 60–80% of the reported power — an unusually candid qualification that should be carried wherever the TOPS-per-watt number is quoted.
- **Interconnect latencies:** 115 ns die-to-die, 400 ns across the PCI Express bridge, 650 ns across the switch; a transparent network interface controller at 2 microseconds against 4 for remote direct memory access.
- **No system-level comparison against a GPU or an HBM part appears in the text.** The throughput, latency and efficiency charts carry no extractable numbers, and the token-generation and reasoning-model framing is cited to third parties rather than to Corsair measurements.
- **The 3D DRAM figures are a projection, not a product:** 20 TB/s at 0.3 pJ/bit against HBM4 at about 2 TB/s and roughly 3 pJ/bit, presented as roughly 10x on both bandwidth and energy per bit. The follow-on Raptor part was presented at Hot Chips 2026; treat the two decks as one evidence family.

## Why it matters for this survey

Two points, one for the memory axis and one for the thesis.

On the memory axis, Corsair refuses the either/or. It is not "static RAM instead of HBM" like the Groq lineage, nor "LPDDR instead of HBM" like [Crescent Island](intel-crescent-island.md); it is static RAM for the weights that are being multiplied and LPDDR for capacity, with the division written into the hardware as two named pools. For a survey that asks where in the hierarchy the compiler should assume weights live, this is the design point that says: both, and the compiler decides which.

On the thesis, it is a further case where a vendor's performance story rests entirely on compiler and serving-stack automation — quantization, collective placement, graph scheduling — with no mention of adaptive search or learned decisions. It is weaker evidence than the Groq or SambaNova sources because nothing is measured end to end, so it corroborates a direction rather than establishing a result.

## Limits / caveats

- **Vendor slides, preliminary numbers, no benchmark.** Nothing in this deck can support a performance claim; the specification figures are the only usable content.
- The deck does not resolve whether the 2 GB static RAM figure is per card or per chiplet in every slide where it appears, and the per-chiplet bandwidths do not obviously compose to the 150 TB/s card figure. Quote the per-role figures (Stash 614 GB/s, Global Memory 307 GB/s) rather than the aggregate.
- Whether kernels are hand-written or compiler-generated is not stated, so this source cannot be used either for or against the "no kernel-level escape hatch" argument.
- The 3D DRAM comparison is a projection against a future HBM generation, which is the least reliable form of a bandwidth claim.
- A settling experiment: publish tokens per second per watt for one fixed model at a fixed accuracy bar, with the quantization that Aviator's push-button path produces rather than a hand-tuned one, against a GPU baseline at the same accuracy. Everything in this deck's efficiency argument depends on the quantization holding at quality.
