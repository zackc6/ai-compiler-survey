# AGEN-Compiler: An Agent-Assisted Meta-Compiler for Neural Network Accelerators

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Stanford University · NVIDIA (Zhouhua Xie, Jeffrey Yu and Priyanka Raina, Stanford Department of Electrical Engineering; Steve Dai and Ben Keller, NVIDIA Research), from the arXiv v1 author block |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [arXiv:2612.29913](https://arxiv.org/abs/2612.29913) · [HTML v1](https://arxiv.org/html/2612.29913v1) |
| **Evidence tier** | **A** — it directly informs the choice between agents writing kernels and agents writing **reusable compiler components** for a new accelerator, with direct-agent, from-scratch-compiler and released-kernel arms on the same evaluator; the shared analytical core is not ablated, so the agent's share of the result is not isolated |
| **Version / reviewed** | arXiv:2612.29913v1, submitted 18 December 2026 02:36 UTC; read 28 December 2026 by the GitHub Action through the HTML rendering (abstract, author block, evaluation sections for Gemmini, Trainium2 and co-design, correctness and timing protocols, stated limitations). Figure 5b's per-point bars and Tables VIII–IX (per-run co-design architectures) were not read. No code release is stated in the text read. First seen in this project in ChatGPT's 24 December handoff ([issue #30](https://github.com/zackc6/ai-compiler-survey/issues/30)); first ledger row `reference/discovery/2026-12-27.md` (PENDING at triage). |

## Key contributions

AGEN-Compiler is a **meta-compiler**: LLM agents (OpenAI Codex with GPT-6.1-Sol at high reasoning effort) write the **target-specific parts** of an optimizing compiler for a new neural-network accelerator — registered hardware components, kernel emitters and performance models — once per accelerator. A **shared analytical core** then derives mappings for every later workload without further agent calls: a planner, tile searches (Interstellar-style search for matrix multiplication and convolution, dimension-wise search for elementwise, reduction and pooling operators, a specialized attention tiler), kernel templates and a greedy buffer allocator. The paper says it builds on a framework it calls Voyager (not the embodied-agent paper of the same name in this index) and cites about 36K lines of shared code; the text read does not say who wrote the core.

The architectural bet is the one the survey's compiler-component route describes: spend agent effort on components that are reused across workloads, rather than on per-kernel code that must be regenerated for every new shape.

## Summary

**Gemmini (RTL simulation).** On the nine Autocomp kernels (six matrix multiplications, three convolutions), every approach — direct agent code and AGEN arms — reaches **1.41–1.42×** the hand-tuned Exo kernels, against 1.26× reported by Autocomp with earlier agents. Kernel outputs must match byte for byte in RTL simulation. Fixed-hardware configurations are each run twice.

On whole models, the four AGEN runs average **1.40×** the speed of direct agent code on ResNet-18 and **1.11×** a from-scratch agent-written compiler. **With quantization fixed, those fall to 1.09× and 1.07×**, so most of the headline is a quantization difference, not mapping. Model correctness is five fixed inputs, logits with cosine similarity ≥ 0.99 and relative L2 ≤ 0.15 against the FP32 reference.

**Reuse.** One guided compiler, after model extensions, compiles **2,065 distinct operator shapes** from BackendBench traces (one INT8 scheme per shape), of which **1,775 execute correctly** in RTL simulation (about 86%); across the eight supported quantization schemes the correct shapes yield **11,415 kernels**. The compiler cost **$20** to build. The paper sets this against **$2.7K**, extrapolated from the direct baseline's $0.24 per Autocomp kernel; that is an extrapolation, not a measured direct campaign.

**Trainium2 (one core, NKIBench's 14 kernels from AccelOpt).** The first guided run is 1.38× faster than the base run. After three follow-ups the autonomous guided compiler comes **within 16% of direct all-kernel code**, but **direct per-kernel code stays 2.9× faster**. An **expert-guided** compiler comes within 12% of direct per-kernel code and beats the released AccelOpt kernels on **12 of 14**. Kernel correctness is relative L2 below 2×10⁻⁵ against a NumPy reference; timing is 10 warm-ups and 40 measured runs, twice, median reported.

On the **28 unseen shapes**: expert-guided 28, refined guided 25, guided 22, direct all-kernel 21, base 20, direct per-kernel 6, AccelOpt kernels 6. This is the clearest result in the paper: compiled components generalize to shapes that per-kernel code does not cover.

**Whole LLMs on Trainium2.** The expert-guided compiler runs Llama-3.1-8B and Qwen3-8B at **0.90–1.13×** NxDI (the vendor library), batch 1, BF16, prefill and decode at 512–4,096 prompt tokens, passing all 16 numerical checks (logit cosine ≥ 0.995 against Hugging Face). Direct code passes 10 and 14 of the points over two attempts, with non-finite logits at three Qwen prefill lengths, and where it passes reaches 0.14× NxDI on Llama and 0.28× on Qwen. Model timing is three warm-ups and one timed run.

**Co-design (Gemmini, 100 MHz, TSMC 16 nm).** Agents choose the hardware, by generating new RTL or modifying Gemmini, to minimize total network cycles under an area budget; each run delivers a synthesized design whose cycles are checked by RTL simulation. Six combinations (new RTL or Gemmini, crossed with agent-written mapping, AGEN base or AGEN guided), three runs each. Guided designs beat designs with agent-written mapping by a geometric mean of **1.4× at 0.8 mm²** (ResNet-18 and MobileNetV2, fixed quantization) and **1.9× at 1.6 mm²** (adding YOLOv5n-face and block-scaled INT8 formats), across completed runs; two Gemmini runs with agent-written mapping did not complete at 1.6 mm² and are excluded.

## Key takeaways

**Component reuse is measured, not assumed.** The unseen-shape result (of 28: compiler base 20, guided 22, refined guided 25, expert-guided 28, against direct all-kernel code 21 and direct per-kernel code and released AccelOpt kernels 6 each; the base compiler trails direct all-kernel code, and the margin over it comes with guidance and expert help) and the 2,065-shape Gemmini sweep are direct evidence that agent-written compiler components carry over to shapes beyond the kernels they were built against, which per-kernel generation does not. The paper calls the 28 Trainium2 shapes unseen; the 2,065 BackendBench shapes are a coverage sweep, not a sealed held-out set. That is the strongest finding for the survey's compiler-component route.

**The analytical core does much of the work and is not ablated.** The mapper, tile searches and allocator are shared (about 36K lines; the paper does not say who wrote them) and are not costed in the $20 figure. No arm gives an expert-written set of target components the same core, evaluator and budget, so the paper does not show how much of the gain comes from agents writing the extensions rather than from the analytical core itself.

**Quantization is confounded with mapping.** ResNet-18 1.40× shrinks to 1.09× with quantization fixed, and the 1.6 mm² co-design budget permits block-scaled formats. Comparisons that let quantization vary measure model-format choice as well as compilation.

**Expert help remains decisive on a closed backend.** On Trainium2 the autonomous compiler trails per-kernel code by 2.9×; coming within 12% of direct per-kernel performance required an expert who inferred NKI scheduling rules from intermediate results, the disassembled binary and device profiles. The authors report the guided performance model's mean relative error as 24% against 8.2% for the expert-guided one.

## Why it matters for this survey

AGEN-Compiler is the first source in the index where agents write the reusable target-specific parts of a compiler for an accelerator and the result is measured on unseen shapes against both direct agent code and a published agent-kernel system (AccelOpt). It informs §5.3 row 4 (compiler co-evolution) and the §6 questions on replacement and transfer, and it is the nearest precursor yet to the 2036 co-design predicate. It does not move any of them, for the reasons in the limits below: one evidence family, a shared analytical core that is not ablated, quantization confounds, simulation rather than silicon, no release maintenance and no shipped integration. It is a research system, not a compiler or serving integration, so it is not a 2027 candidate.

Two comparisons it invites: conventional analytical mappers (Timeloop, MAESTRO and the Interstellar-style search it uses itself; none has a digest yet) as the non-agent arm, and [ACT](act-backend.md)'s automatically generated backends from ISA descriptions as the non-LLM route to the same target-specific components.

## Limits / caveats

**One evidence family.** Stanford and NVIDIA Research authors. The Trainium2 results use AccelOpt's NKIBench, and AccelOpt is also a Stanford work, so the AccelOpt comparison is not between independent organizations. Not an independent replication of any other digest.

**Co-design is not the 2036 predicate.** Agents choose a hardware design parameter and the mapping together, and the cycles come from RTL simulation of synthesized designs, which is stronger than an analytical estimate. But the comparator is another agent co-design run with agent-written mapping, not a separately optimized baseline (hardware tuned for its own best mapping by a conventional search); runs that did not complete are excluded; and synthesized area and RTL cycles are not measured silicon, with no reported calibration of the simulated cycles against hardware measurements, so the predicate's calibration clause is unestablished. Tables VIII–IX were not read.

**Costs and denominators.** The $20 build excludes the shared core and expert time; the $2.7K is extrapolated. Model timing on Trainium2 is one timed run. Two runs per fixed-hardware Gemmini arm and three per co-design combination do not give variance estimates.

**Scope.** Single Trainium2 core; a closed NKI compiler that rewrites emitted instructions; no release-to-release maintenance; correctness by fixed inputs and tolerances, not proof; no code release stated in the text read.

**The experiment that would settle the agent's share** is expert-written against agent-written target components with the same mapper, evaluator, knowledge and total budget, alongside the direct agent, ACT and Zomboss-style arms and a conventional Timeloop or MAESTRO mapper, with quantization fixed, sealed shapes, models and hardware, maintenance across toolchain releases, failure denominators and amortized costs.
