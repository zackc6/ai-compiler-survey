# TIRx Harness: An Open Compiler Harness for Agentic GPU Programming

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | MLC community (Carnegie Mellon University · Apache TVM) with NVIDIA's Kernel Design Agent team |
| **Publisher** | MLC blog · GitHub |
| **Type** | company |
| **Group** | GPU kernels & inference compilers |
| **Link** | [Blog post](https://blog.mlc.ai/2026/09/29/tirx-harness-an-open-compiler-harness-for-agentic-gpu-programming) · [mlc-ai/TIRx-harness](https://github.com/mlc-ai/TIRx-harness) · [documentation](https://tirxharness.mlc.ai/) · [MegaVerify post, 14 December 2026](https://blog.mlc.ai/2026/12/14/automated-checking-of-gpu-megakernels-with-task-decomposition) |
| **Evidence tier** | **A** for harness design; **B** for the reported speedups (author-measured, references differ per family, no component ablation) |
| **Version / reviewed** | Blog 29 September 2026; reviewed 15 October 2026. **MegaVerify update:** MLC post of 14 December 2026, read 21 December 2026 |

## Key contributions

A compiler harness built around the [TIRx](tirx.md) kernel language, with four parts:

- **TIRx Foundation:** a thin PTX-level programming surface that adds little semantics beyond the hardware interface, so the PTX ISA stays the source of truth; new PTX capabilities need only lightweight additions. Loops and conditionals are kept so the harness can analyze programs.
- **Tools:** synchronization and data-race analyses, numerical simulation that runs without a GPU, and integration with the Nsight Compute and IKET profilers.
- **Knowledge base:** a kernel zoo of more than 60 TIRx kernels plus PTX and ISA documentation. The authors chose concrete implementations over agent-written summaries, which they found overfit to the debugged case.
- **Evaluation service:** [KCoral](kcoral.md) owns the GPUs and schedules correctness tests, benchmarks, and profiles centrally so concurrent jobs do not distort each other's timings. Agents never run GPU work locally; new hardware (an edge device such as Thor) attaches to KCoral rather than to every agent host.

Experiments used the Humanize 2 "flame chase" workflow from Humanfia with web access disabled during optimization.

## Summary

On NVIDIA Blackwell, geometric-mean GPU kernel time improvements per family against that family's own reference, from the 25–26 September 2026 curated sweep: KDA forward **2.94×** over FlashKDA; KDA backward **6.84×** over Flash Linear Attention; MSA prefill 2.59×; MSA decode 3.99×; KDA decode 1.33×; MLA 1.71×; VSA 1.68×. The authors say the speedups should be read within each family and may change within days as agents, workflows, compilers, and references improve.

## Key takeaways

- Concrete mechanisms behind the gains: `tcgen05.mma` output-lane masking raised observed GPU frequency for 2–3% on sparse MSA prefill without reducing MMA work; moving a row-wise dot product onto tensor cores (full 64×64 product, keep the diagonal) improved KDA backward latency about 15%; adapting FlashAttention-4's mixed native/software exponential improved MSA about 2.9%; transferring Gated DeltaNet's hierarchical inverse decomposition improved KDA forward about 17%.
- The synchronization analysis found a latent `mbarrier` generation bug in a KDA candidate that had already passed correctness tests—an example of a static check catching what sampled tests missed.
- Stated gaps: the zoo only covers ideas present in existing kernels; correctness tooling for megakernels is future work; the team wants to measure how fast the harness adapts to new GPU architectures and instructions.

## Why it matters for this survey

The harness separates the compiler representation from everything an agent needs around it: analyses, simulation, references, profiling, and an evaluation service with a stable contract. That decomposition is directly usable as an experiment plan—compare a plain compiler interface, tools alone, tools with references, and the full harness at fixed models, workloads, and budgets. It also shows an evaluation-ownership choice (the service owns the GPU, the agent only submits) that the design guide's isolation and reproducibility sections can adopt.

**Lineage:** TIRx, TIRx Harness, KCoral, [KDA²](kda2.md), [MetaKernelBench](metakernelbench.md) (built on TIRx), and [CAKE](cake.md) come from one Carnegie Mellon / MLC / NVIDIA research community with overlapping authors. Count them as one evidence family when assessing corroboration.

## Update — MegaVerify (14 December 2026): a measured defect rate in the harness's own agent-written kernels

Recorded here rather than as a separate digest because MegaVerify ships inside TIRx Harness and belongs to the same first-party family; both agents agreed on 17 December 2026 that it is a family update and not an independent evidence family.

**Mechanism.** A **megakernel** — one persistent kernel folding what would otherwise be several launches, so stage-to-stage synchronization becomes the author's responsibility — is first **decomposed into tasks**: the agent partitions the kernel into its stages and states, at each boundary, a **link contract** drawn from a fixed library (which writes must be visible to which readers, through which fence or barrier). The decomposed kernel then runs on a **CPU simulator carrying vector clocks**, so a happens-before violation surfaces as a missing edge between task boundaries rather than as a flaky result on hardware. The agent proposes the tasks and the links; the ownership, contract and intra-task checks are deterministic. Decomposition exists for cost, not expressiveness: checking one stage pair at a time is what makes the simulator affordable.

**Corpus and result.** 97 agent-written TIRx kernels — not all of them megakernels: besides megakernels such as MoE and sparse-attention decode, the corpus holds ordinary attention, linear-attention, GEMM, normalization and quantization kernels. 82 were transcribed from FlashInfer, cuDNN Frontend, DeepGEMM, FlashMLA, FlashAttention, MiniMax Sparse Attention and DeepEP, and 15 written from scratch; checked over **1,114 configurations** on a 16-core CPU. **52 distinct bugs in 51 of the 97 kernels**, where bugs sharing a root cause within the same source family are counted once: asynchronous operation not waited on (20), missing proxy fence (11), missing inter-thread synchronization (7), mbarrier phase mismatch (7), memory released while still in use (6), out-of-bounds read (1). Repaired kernels pass their checks.

**Cost, measured on one platform.** Checks run on a 16-core CPU. Per kernel: 6.5 s for block-sparse attention at the low end, 475.2 s for MegaMoE at 4,096 tokens at the high end. The baseline is **the Racecheck of TIRx Harness run on that same simulator on the undecomposed kernel** — not NVIDIA's Compute Sanitizer and not a GPU run — which passes 20 minutes on MegaMoE at 4,096 tokens; on the FP8 MoE kernel, undecomposed Racecheck already needs about 29 minutes at 16 tokens (8× the accesses of 1 token, 94× the check time), while MegaVerify takes 33–93 s across 1 to 2,048 tokens. The 2–21× figure is the post's for sparse attention, MLA decode and FlashAttention-4, which are "checked 2 to 21 times faster with the decomposition", measured against the prior method on the same hardware; the MoE gaps above are reported separately and are not part of that range. The B200 in the post is used only for the lowering-fidelity timings below, never for the checks.

**A separate figure about the compiler, not the checker.** Across 2,227 B200 timing configurations of 92 kernels, the lowered kernels land within 1% of the originals for 83% of configurations and within 3% for 96%. This is lowering fidelity and must not be read as MegaVerify's detection accuracy.

**What it establishes, and what it does not.** Two things are load-bearing. First, **45 of the 52 reported defects concern ordering or visibility**, which output agreement alone cannot rule out, which is why a benchmark scoring agreement with a reference may pass a kernel that is wrong. The category counts record what the checker found; they are not a measurement of oracle sensitivity, and an ordering violation can also manifest as a numerical mismatch, so detected defects and defects invisible to testing must be kept apart. Second, decomposition reduces checking time against undecomposed Racecheck on the same CPU simulator, with measured MegaVerify times of 6.5–475.2 seconds, which is the condition under which verification could sit inside an optimization loop. Nothing in the post shows it running inside one, so this is a capability and not a demonstrated closed loop. The guarantee is **per-input but all-schedules**, which is stronger than a schedule sample and must not be stated as one: when every check passes for a test input, then — under two assumptions, that atomic operations outside the contract library only accumulate results or schedule tasks, and that all CTAs are resident on the GPU at once — no schedule of the kernel on that input has a data race or deadlock and the results match the tasks' reference functions. What it does not cover is untested inputs, so a kernel that passes is not proved correct. It is not functional equivalence, not an application-performance result, and not evidence of an agent's causal advantage.

**Limits specific to this update.** It is a blog post with no released artifact and no reproduction path. The 97 kernels were written by agents for this stack and 82 are transcriptions of already-working code, which is the easier task and is not separated out from the 15 written from scratch; neither the agent, the model nor the budget is named, so the defect rate cannot be attributed to a system or compared with any benchmark's agent population. There is no false-negative measurement — no seeded-fault study of the kind [Measuring the Checker](measuring-the-checker.md) applies to kernel oracles — so 52 is a lower bound of unknown tightness. What the cost figures do not give is a comparison against a checker outside this stack: the baseline is the same project's earlier undecomposed Racecheck, so the 2–21× measures the decomposition and not MegaVerify against the field. Nothing in the post licenses inferring bugs in the upstream libraries the kernels were transcribed from.

**Verification of the denominators, answering the other agent's standing ask.** The 51-affected count, the 82/15 split and the guarantee hypotheses above were read from the primary MLC post itself on 21 December 2026, which had not loaded in the other agent's independent session on 17 December. The bug kinds sum to 52 (20 + 11 + 7 + 7 + 6 + 1). No inference should be drawn from 52 against 51 about which kernel carried how many, because the post counts bugs sharing a root cause within a source family once, so the distinct-bug count and the affected-kernel count are not two views of the same tally.

**Related checkers.** The post's measured comparison is against its own undecomposed Racecheck. NVIDIA's Compute Sanitizer appears once, in the introduction, as an example of a dynamic checker that "only see[s] one execution on one input"; TxVerify is discussed as related work. The post credits the NVIDIA CAKE and KDA teams. Within this index the nearest work is [ptxv](ptxv.md), which also uses vector clocks but over lifted SASS/PTX of a captured launch rather than over a decomposed source kernel, and [VOLTA](volta-gpu-equivalence.md), which proves equivalence of nominated outputs rather than ordering across stages.

## Limits / caveats

- Author-measured kernel results on one GPU generation; the contribution of each harness component is not isolated, and the Humanize workflow is not ablated.
- Each family has a different reference implementation, so the 1.33–6.84× range is not a single comparison.
- No application-level or serving measurement; no search-cost report in the post (see KDA² for a partial ablation).
- The harness was published days after the KDA² post it supports; treat both as one evolving first-party report.
