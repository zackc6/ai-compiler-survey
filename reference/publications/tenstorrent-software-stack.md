# Building with Tenstorrent Software: TT-Forge, TT-NN and TT-Metalium

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Tenstorrent |
| **Publisher** | Tenstorrent documentation |
| **Type** | code |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [Building with Tenstorrent Software](https://docs.tenstorrent.com/getting-started/tt-software-stack.html) · [Blackhole card specifications](https://docs.tenstorrent.com/aibs/blackhole/specifications.html) |
| **Evidence tier** | **A** — the counter-example inside the dataflow class. A spatial, mesh-of-cores accelerator that ships a documented hand-written kernel path, which is precisely the escape hatch the Groq and SambaNova designs are said to lack. |
| **Version / reviewed** | Documentation as published; reviewed 15 December 2026 |

## Key contributions

Tenstorrent publishes three entry points to the same hardware, and the documentation is unusually explicit about which is which:

- **TT-Forge**, an MLIR-based compiler, takes PyTorch, JAX or TensorFlow models and offers "an automated, general path to run many types of model architectures without requiring custom kernel development." It lowers to TT-Metalium.
- **TT-NN**, a Python and C++ operator library built on TT-Metalium, supplies "a stable set of pre-packaged, optimized operations."
- **TT-Metalium**, the low-level software development kit, is for users who "must write custom C++ kernels for machine learning or other high-performance computing workloads." It exposes the RISC-V processors, the network on chip, and the matrix and vector engines inside each Tensix core.

A serving layer, TT-Inference-Server, sits above these with an OpenAI-compatible endpoint.

## Summary

The hardware is spatial in the same sense as the other members of this class: a Blackhole p150 card has 120 Tensix cores with 1.5 MB of static RAM each for 180 MB on chip in the current specifications (cards shipped before January 2026 had 140 cores and 210 MB; the [firmware 19.5.0 release notes](https://docs.tenstorrent.com/tt-system-firmware/release/release-notes-19.5.html) say all p150 cards ship with 120 from January 2026 and that firmware 19.5.0 and later reduces existing cards to 120 as well, with a stated ~1–2% performance difference on typical workloads), and each core carries its own RISC-V processors and engines on a network on chip. The memory choice, however, is a third one again — 32 GB of GDDR6 on a 256-bit bus at 16 GT/s, giving 512 GB/s — neither the static-RAM-only choice of the Groq lineage nor the LPDDR capacity tier, and the card adds four 800G QSFP-DD ports for card-to-card connection.

What matters for the survey is not the silicon but the stack's shape. Tenstorrent does not claim the compiler is the only path to performance. It ships the compiler path and the hand-written path side by side and tells users when to choose each.

## Key takeaways

- **The hand-written kernel path is a documented product, not a research escape hatch.** TT-Metalium is described as the way to get "explicit control over hardware, memory, and performance," which is the same promise CUDA makes on a GPU.
- **The compiler path is positioned by coverage, not by peak performance.** TT-Forge's claim is that many architectures run without custom kernel development — an operator-coverage claim. Nothing on the page claims that the compiler path matches the hand-written path.
- **The documentation states no performance numbers at all**, for either path. There is no published comparison of TT-Forge output against TT-Metalium kernels on the same operator, which is the measurement a designer would most want.
- The page does not say whether the TT-NN library operators are themselves hand-written, only that they are pre-packaged and optimized. In practice an operator library on a spatial architecture has to come from somewhere, and the page does not say from where.

## Why it matters for this survey

This source is the reason the "no kernel-level escape hatch" argument has to be stated per vendor rather than per architecture class. Spatial, statically scheduled, compiler-mapped hardware does not force a compiler-only software model: Tenstorrent chose a GPU-shaped three-layer stack, with a general compiler on top of an operator library on top of a kernel software development kit. A survey that treats "dataflow accelerator" as a synonym for "the compiler is the whole product" would be wrong about this vendor.

It also sharpens what the Groq and SambaNova evidence can and cannot establish. Those sources show that a compiler-only model *can* carry a commercial accelerator. They do not show that it is the only viable model for such hardware, and Tenstorrent is the standing counter-example. Read it against [the Groq TSP](groq-tsp-isca22.md) and [the SN40L](sambanova-sn40l.md), and against [Zomboss/Contour](zomboss.md), which argues the research case for a typed mapping surface that keeps legality inside a compiler while leaving mapping choices to an agent — a third position between the two stacks.

## Limits / caveats

- Vendor documentation is a statement of intent and interface, not evidence of outcome. It establishes that the hand-written path exists and is supported; it establishes nothing about how much performance depends on it in deployed workloads.
- Independent reporting on the usability of this stack has been critical (for example [The Register's QuietBox review](https://www.theregister.com/2025/11/27/tenstorrent_quietbox_review/)); that is secondary commentary and is noted here only as a lead, not as a measured result.
- The page does not describe TT-MLIR or tt-lang, both of which appear elsewhere in Tenstorrent's documentation tree and may change the picture of where the compiler boundary sits. That is an open check.
- No mention of search, autotuning or learned optimization appears in the stack description. Whether the compiler's mapping decisions use any form of search is not addressed on this page.
- A settling experiment: publish, for one representative transformer, the per-operator gap between TT-Forge's compiled output and tuned TT-Metalium kernels on the same card. That number decides whether the compiler path is a coverage tool or a performance product.
