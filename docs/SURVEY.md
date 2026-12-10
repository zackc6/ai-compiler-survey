# Next-Generation AI Compiler Survey and Design Guide

Evidence reviewed through **7 December 2026** (seventh weekly sweep: Dr. Kernel, an ICML 2026 reinforcement-learned 14B Triton kernel policy with the clearest published catalogue of kernel reward hacks, and FlagMega, FlagOS's staged model compiler whose every stage is an editable checkpoint built to be driven by a coding agent, plus TLX's move into Inductor templates and a kernel library, and Mirage's static megakernel running inside SGLang; the 6 December discovery ledger is triaged in full, 4,799 rows, 0 blank: 26 INCLUDE rows (12 plain, 14 update-only), 1,279 PENDING and 3,023 EXCLUDE among 4,328 source leads, with the pending rows being leads awaiting a primary read, among them eight Tier A candidates named in the maintenance section, not access failures. Sixth sweep, 30 November – 3 December, still on its branch: Google's production TPU autotuner CATWILD, two agent-written megakernel families — UW SyFI's VibeSys, measured against a per-chip best non-agent baseline on NVIDIA, AMD and AWS accelerators, and an independent megakernel zoo measured against vLLM and SGLang — the TritonGym benchmark and the KernelBand bandit-steered kernel agent, plus a Mirage-on-Ascend transfer note; the 29 November ledger is triaged in full: 9 INCLUDE, 1,141 PENDING and 3,104 EXCLUDE of 4,254 source leads after two row-by-row corrections of bulk and generic controller-lane exclusions). Forecasts cover **2027, 2029, 2031, 2036, and the longer-term future**. This is a living research and design document; forecasts are conditional judgments, not established results.

**Central hypothesis:** the compiler increasingly becomes an agentic optimization system that chooses strategies, synthesizes implementations and compiler components, evaluates results, and adapts using feedback. Current systems support parts of this direction. They do not establish one required architecture or a permanent boundary between an agent and a conventional compiler.

**Design priority:** runtime performance first; developer productivity and portability next, with similar importance. Measure search cost from the start. When an improvement will be reused enough to repay its cost, establish performance value before optimizing search expense; for short-lived or latency-sensitive deployment, search cost and payback constrain the design immediately. Cheaper search at comparable runtime is a distinct useful outcome. See the [reuse and deployment tradeoff](#per-workload-optimization-or-offline-compiler-improvement). Correctness, numerical requirements, and deployment constraints define which implementations are acceptable.

Read the purpose and evidence rules first, then the trends and design guidance. The unresolved questions and evidence register explain where recommendations remain uncertain. Detailed source summaries stay in the [publication index](../reference/publications/INDEX.md); this document is the single narrative.

<a id="next-gen-ai-compiler-survey"></a>
<a id="0-north-star-and-vocabulary"></a>

## 0. Purpose and vocabulary

<a id="01-primary-goal"></a>

### 0.1 What this survey is trying to decide

The survey has two connected purposes: explain the important directions in AI compilation and test a design thesis for the next compiler. The field review must include strong alternatives to agentic methods, otherwise it cannot test that thesis fairly.

An agentic optimizer here does more than enumerate a fixed set of configurations. It uses a learned model to choose or revise optimization actions, synthesize code or transformations, and respond to analysis or execution feedback. It can call conventional search, a solver, a compiler, or an expert library. The architecture should earn its complexity through measured results.

The thesis has three different strengths:

| Statement | Assessment | Design implication |
|---|---|---|
| Agents can improve selected optimization and compiler-engineering tasks. | Demonstrated in several author evaluations and industry reports. | Treat agents as credible candidates for useful work. |
| Agentic optimization will become a major organizing principle for some future compilers. | Plausible forecast; adoption and scope remain uncertain. | Build interfaces that allow broader autonomy and replacement of components. |
| Every future compiler must use an agent, a particular intermediate representation, or a fixed layer structure. | Not established by the reviewed evidence. | Keep competing architectures in the evaluation. |

Today's failures identify challenges and possible research directions. They do not establish permanent limits. Equally, the possibility of a breakthrough does not establish when it will arrive. Forecast direction, timing, and software architecture separately.

The scope includes model graphs, kernels, memory, communication, runtime specialization, compiler construction, controller improvement, deployment, and hardware/software co-design when linked to executable workloads. Coverage is strongest for accelerator tensor workloads. Mobile, embedded, central-processor-only inference, and non-neural machine learning need more coverage before making claims about the entire field. General chip-design automation and generic coding agents are adjacent topics unless they inform a compiler decision.

<a id="02-vocabulary-and-taxonomy"></a>
<a id="two-meanings-of-ai-compiler"></a>
<a id="llm-role-taxonomy-new-compiler-stack-2026"></a>
<a id="llm-oriented-ir-agent-visible-face-not-a-new-band"></a>
<a id="three-senses-of-skill-do-not-collapse"></a>
<a id="agent-roles-in-the-compile-loop"></a>
<a id="classical-ai-compiler-stack-substrate"></a>
<a id="canonical-hybrid-loop"></a>

### 0.2 Terms used in this guide

| Term | Meaning here |
|---|---|
| AI compiler | A system that translates and optimizes machine-learning programs for execution. |
| AI-assisted compilation | Using learned models or agents to help optimize programs or build compilers. This overlaps with AI compilation but is a different activity. |
| Intermediate representation, or IR | A representation of a program used for analysis, transformation, or code generation. |
| Domain-specific language, or DSL | A language specialized for tasks such as writing tensor kernels. |
| Pass | A unit of compiler analysis or transformation. A pass need not be handwritten or run in a fixed order. |
| Lowering | Turning higher-level computation into a representation or executable closer to the target machine. The function does not require today's sequence of stages. |
| Control plane | The logic that chooses optimization actions and coordinates experiments. |
| Controller improvement | Automatically changing reusable optimizer instructions, workflow, or code and evaluating whether future searches improve. It is distinct from improving the current application or the compiler tools. |
| Compiler substrate | Representations, transformations, analyses, code generation, and tools used by the optimizer. Earlier versions called this the data plane. |
| Validation contract | The inputs, semantics, numerical or statistical acceptance criteria, quality requirements, and operating conditions an implementation must satisfy. |
| Oracle | A source of evaluation feedback, such as a reference implementation, a proof checker, or a benchmark. Each has a defined scope and can be incomplete. |
| Performance portability | Obtaining competitive performance on multiple targets. This can use different target-specific implementations. |
| Hardware bring-up | Making a new accelerator run the required workloads correctly and then efficiently. |

Three uses of **skill** must stay distinct: a vendor's optimization instructions; the Agent Skills packaging specification using `SKILL.md`; and systems that compile skill instructions or manage agent execution state. None of these automatically defines a kernel representation or provides a correctness guarantee. The [Agent Skills specification](../reference/publications/agent-skills-spec.md), [SIGIL](../reference/publications/sigil.md), and [SKILL.state](../reference/publications/skill-state.md) cover different parts of that space.

### 0.3 How to read evidence and forecasts

| Evidence label | What it establishes | What it does not establish |
|---|---|---|
| Documented capability | A public interface or implementation supports a described mechanism. | A performance advantage or broad deployment. |
| Author evaluation | The authors report results under a particular protocol. | Independent reproduction or general superiority. |
| Industry report | An organization reports operational or production experience. | A controlled comparison against every alternative. |
| Corroborated direction | Different systems show a related capability. | Replication of one numerical result or one architecture. |
| Design recommendation | A proposed choice for the stated objectives. | A universal requirement. |
| Forecast | A conditional prediction about future capability or adoption. | An observed result. |

The source catalog's relevance tiers answer a different question. **Tier A** directly informs or challenges a design decision; **Tier B** provides infrastructure or adjacent mechanisms; **Tier C** provides context. A non-agent optimizer can be Tier A. A company blog can be highly relevant while still offering limited evidence for generalization. A star in the index marks a source worth prioritizing, not a quality certification.

Count evidence families, not documents. A paper, blog, talk, and repository for one system do not constitute four independent confirmations. Magellan and AlphaEvolve share a lineage. TritorX and KernelEvolve share a Meta setting. Mirage, Prism, and MPK share Carnegie Mellon researchers. TIRx, the TIRx Harness, KCoral, KDA², and CAKE come from one Carnegie Mellon / MLC / NVIDIA research community and count as one family; MetaKernelBench is independently authored but built on TIRx, so treat it as correlated through the toolchain rather than as a member of that family. Record these relationships when assessing confidence.

<a id="1-whats-the-trend-now-q1"></a>

## 1. What is changing in AI compilation?

<a id="11-two-stacks-converging"></a>

### 1.1 Two developments are converging

Compilers for AI are gaining richer representations and more control over hardware execution. AI-assisted compilation is gaining better ways to propose, evaluate, and reuse optimizations. Their convergence is credible, but progress in one does not prove that the other must control the whole system.

A useful survey therefore covers improvements to conventional compilation, structured search, learned policies, agentic synthesis, and combinations of these methods. The question for a designer is which combination produces the best acceptable implementation.

<a id="12-era-timeline"></a>

### 1.2 Historical direction

| Period | Development | What carries forward |
|---|---|---|
| 2018-2022 | Tensor compilers, schedule search, and reusable compiler infrastructure expand. | Algorithm/schedule separation, cost models, and retargetable representations. |
| 2020-2023 | Learned compiler policies and reinforcement-learning environments become practical research tools. | Training and evaluation interfaces for optimization decisions. |
| 2023-2024 | Language models begin proposing pass sequences and operating on compiler representations. | Code and compiler knowledge can supply useful search priors. |
| 2025-2026 | Kernel agents, synthesized heuristics, structured feedback, and compiler/agent co-design develop together. | Evaluate the optimizer and the environment it can change. |

These periods overlap. New methods do not make earlier methods obsolete by definition.

<a id="13-six-active-trends-detailed"></a>
<a id="trend-a--hybrid-guidance-not-llm-as-compiler"></a>
<a id="trend-b--from-rl-gyms-to-llm-agents"></a>
<a id="trend-c--mlir--triton-as-default-substrate"></a>
<a id="trend-d--kernel-agents-go-industrial"></a>
<a id="trend-e--verification-enters-the-loop"></a>
<a id="trend-f--compilers-broaden-their-object"></a>

### 1.3 Six trends that matter for design

Two changes organize these trends: **what the compiler can optimize** and **how it chooses changes**. Expanding scope across kernels, communication, memory, precision, and runtime creates pressure to coordinate decisions; agentic control is one candidate response. Compiler components can also become optimization targets. This is a causal hypothesis to test, not proof that a large search space requires agents: structured search, decomposition, and conventional compiler methods remain alternatives.

#### Hardware decisions are becoming more explicit

TileLang, Triton Gluon, Triton Low-level Language Extensions, CuTe DSL, FlyDSL, Pallas, CUDA Tile, and TVM TIRx expose different combinations of tiles, layouts, memory spaces, synchronization, and scheduling. Helion provides a higher-level interface with substantial automatic tuning. Their common lesson is to preserve access to decisions that affect performance, while allowing automation to handle details when it performs well.

The design choice is the balance between automation and explicit control. A high-level interface can reduce effort and enable retargeting; a lower-level interface can expose a new hardware capability before an automatic optimizer supports it. Neither choice establishes one universal representation. An [independent CUDA Tile evaluation](../reference/publications/cutile-evaluation.md) shows the cost of an immature target: the same short attention kernel was the fastest tested implementation on one Blackwell GPU and slower than FlashAttention-2 and Triton on another. See the source summaries for [TileLang](../reference/publications/tilelang.md), [Gluon](../reference/publications/triton-gluon.md), [CuTe DSL](../reference/publications/cute-dsl.md), [Pallas](../reference/publications/pallas.md), and [TIRx](../reference/publications/tirx.md).

#### Optimization is expanding beyond isolated kernels

[Triton-distributed](../reference/publications/triton-distributed.md) and its related [DITRON compiler](../reference/publications/ditron.md) coordinate computation and communication. DITRON reports application gains without agentic control, including gains from overlap despite slower individual matrix multiplications. [Shardy](../reference/publications/shardy.md) handles tensor sharding, while [Event Tensor](../reference/publications/event-tensor.md) addresses dynamic dependencies. [MPK](../reference/publications/mpk.md) compiles a whole multi-GPU inference step into one persistent mega-kernel and reports 1.0–1.7× over vLLM and SGLang on single GPUs (1.1–1.4× on eight H100s) from launch elimination and compute–communication overlap; [Ada-MK](../reference/publications/ada-mk.md) deploys an offline-searched megakernel in a production advertising system at up to 23.6% over TensorRT-LLM on small-batch decode. These are compiler directions in their own right; an agent is not a prerequisite for studying them. An agent-written whole-step kernel now exists beside them: [TileFoundry](../reference/publications/tilefoundry.md)'s Nemotron-3.5-Lightning-30B-A3B decode step is one cooperative launch per token (against 3,212 launches on the op-by-op path), 64 of 64 greedy tokens identical to the reference, and 2.5% slower than SGLang at short context and 17% slower at 262k context on one H200, with the remaining gap diagnosed as issue density rather than bandwidth. Fused whole-step code has also been audited for correctness: [RESOLVE](../reference/publications/resolve.md) tested three published megakernels (LUCE, FlashMoE, and FastMoE; it also attempted MPK, which the paper calls Mirage, but MPK hung under its tester and is not reported, and Ada-MK was not tested) and found four previously unreported arrival-order dependences, two of them clear bugs, that tolerance tests had not exposed; agent repairs changed latency by under 2% on three of the four.

**Design consequence:** expand the optimization boundary when communication, memory movement, launch overhead, or runtime scheduling dominates. Do not infer that every workload needs one giant kernel or one controller for an entire fleet.

**Testable hypothesis:** with comparable performance headroom, feedback, and resources, agents may gain more over strong non-agent methods when decisions interact and existing rules are incomplete. Test mature local-kernel tasks against coupled application tasks, while giving both methods the same action space and information. Measure held-out application gain, failures, and cost. Equal or better non-agent results in the coupled tasks would weaken the hypothesis. Strong non-agent arms now exist for each task class and should be the default comparators: [EqiForge](../reference/publications/eqiforge.md) for tensor-algebra and fused-attention kernels, [MPK](../reference/publications/mpk.md) for whole-step compiler and runtime integration, DITRON for structured joint search over computation and communication. The comparator must match the task; cross-paper speedup arithmetic between them is invalid. An agent result on a comparable task that omits such a baseline is evidence of compiler progress, but it does not count toward the agent-specific corroborated-direction claim in the evidence register. A larger space can also make agent search worse; advantage need not increase monotonically with size.

#### Several search methods remain competitive

[Mirage](../reference/publications/mirage.md) and [Prism](../reference/publications/prism.md) use structured search and equivalence reasoning. [EqiForge](../reference/publications/eqiforge.md) shows how far that path reaches without a language model: equality saturation over a unified tensor-and-tile language derives FlashAttention-style fused kernels, beating the fastest baseline in 18 of 21 configurations (1.32× geometric mean, up to 1.87× FlashAttention for decode attention on A100 and RTX 5090) under a declared four-hour budget, and reports the configurations it loses. [MLGO](../reference/publications/mlgo-llvm-docs.md) embeds learned decision policies; a [learned compiler world model](../reference/publications/compiler-world-models.md) matches Ansor with ten times fewer hardware measurements, a search-efficiency result rather than a better optimum. [Helion's language-model-guided tuner](../reference/publications/helion-llm-autotuning.md) combines model proposals with conventional refinement.

Two late-November sources sharpen the non-agent side. [CATWILD](../reference/publications/catwild.md) (Google, MLSys 2026 industry track) is a fleet-scale autotuner that searches XLA's own compiler flags (a space of about 2^37) and operator tile sizes for Tensor Processing Unit training jobs, with no language model and no new transformation: it selects about 70% of daily TPU training chip-time for tuning (selection, not a measured tuned share; about 20% of workloads opt out, mainly over numerical stability), reports average speedups over compiler defaults of 5–15% at graph level (predictor-estimated) and 10–25% at subgraph level (measured on one chip), allocates 12 hours a day to tuning thousands of graphs (the paper does not say whether these are wall-clock or device-hours, nor how much of the selected chip-time is actually re-tuned), and Google's own accounting at 2025 costs puts the savings-to-cost return at 8:1 to 30:1. Its production lessons (a validator that re-checks every stored configuration against each compiler release, 20–60% of daily hits depending on that upkeep, 20% of workloads opting out over numerical risk) are the operating conditions any agentic optimizer would inherit. The transfer study of [Mirage](../reference/publications/mirage.md) on a Triton-based Ascend 910B3 (arXiv, 17 November) cuts the other way for symbolic search: 39–41% faster than Huawei's handwritten Triton kernels on small matrix multiplications but 128% and 186% slower at N = 8192 and 16384, so a portable representation did not carry a portable optimization space.

**Design consequence:** compare methods under the same objective and validation contract. An agent can use these methods as tools; describing the surrounding system as agentic does not establish the value of its reasoning component.

#### Agentic optimization has useful measured results

[KernelEvolve](../reference/publications/kernelevolve-blog.md), [GEAK](../reference/publications/geak-v4-github.md), [Hyperloom](../reference/publications/hyperloom.md), [CAKE](../reference/publications/cake.md), and [Ave, previously Argus](../reference/publications/argus.md) provide evidence across different workloads and organizations. [MaxKernel](../reference/publications/maxkernel.md) extends the picture to Pallas on tensor processing units. In November 2026 the picture widened in two directions. [TileFoundry](../reference/publications/tilefoundry.md) reports agent-produced *whole-model* implementations measured against SGLang on one H200: Qwen3.8-27B prefill 1.88× / 1.41× / 1.10× / 1.03× at 128–1024 tokens in an interleaved same-session measurement, and 9.8% / 2.4% / 1.1% faster at 1024 / 4096 / 8192 tokens against a premeasured end-to-end SGLang figure whose own run-to-run range is larger than those margins, with derived tolerances, first-token identity and the agent's budget (12–15 hours, 1,100–1,700 tool calls) disclosed, and a decode megakernel that stays 2.5–17% behind SGLang. [Xe-Forge](../reference/publications/xe-forge.md) (Intel Labs) brings a third GPU vendor into the record with a staged, verification-looped pipeline on an Arc Pro B70: a geometric-mean 2.8× over vLLM's existing Intel kernels across 24 configurations, kernel-level and against unmatched baselines. [ModelBlaster](../reference/publications/modelblaster.md) (NVIDIA · UC Berkeley) runs one memory-augmented harness across CUDA, Qualcomm Adreno and RISC-V vector targets: 1.69× over TVM's *untuned* default Adreno pipeline on 39 operators and 5.80× over the QNN vendor compiler on 42, which is portability evidence against default pipelines, not a matched-budget comparison.

[A Megakernel per Model](../reference/publications/megakernel-zoo.md) (Xingyu Dang, independent; repository read at commit `95e315c`, 23 November) goes further on scope and on the oracle. Coding agents (Claude Opus 5.5 and Claude Fable 5.2 in autonomous runs of 3–40 agent-hours each; the 18 November write-up reports 458 agent-hours over 19 runs for eight models, and the repository at `95e315c` lists 29 GPU runs with 579 budgeted agent-hours) produced 22 single-model decode megakernels for nine open checkpoints from 8 B to 594 B parameters, served over HTTP and timed on the same GPU as released vLLM and SGLang. Keeping the checkpoint's number formats, the engines are 1.13–1.77× the fastest general engine at batch 1 and smaller or no gains at batch 8; lossless storage changes reach 2.05×; on North Mini Code the comparator is Cohere's own hand-written megakernel, beaten 1.43× at batch 1 and 1.02× at batch 8; and on a 300-second Mooncake serving trace the four-B200 Inkling-2-Small engine keeps 99.2% of requests within the service levels against SGLang's 81.7%, while its tail first-token latency and median inter-token gap are worse. The evaluator is the transferable part: tolerances derived from the stock BF16 implementation, a hidden set that returns only pass/fail, a check that the timed steps were correct, bit-identity under slot permutation, and published post-run audits that still caught a repetition-loop score, three false bit-identity labels and load-dependent token drift. It is self-reported, single-author and unreproduced; the post-run audits are by another AI agent inside the same project, and 11 of the 19 engines on the 18 November data page were marked unaudited; the Inkling-2-Mini baselines are vLLM and SGLang pull-request builds rather than releases; and the engines lose by 2.3× in throughput at 32 concurrent requests. The same scope, agents writing whole-model engines rather than kernels, is where the thesis would be decided; the evidence is still one organization's own measurements.

A third arrangement appeared in December 2026. [FlagMega](../reference/publications/flagmega.md) (FlagOS, the BAAI compiler stack; repository read at `d6ebd46`) is a staged model compiler whose every stage ends in an editable Python checkpoint: an agent can stop the compiler at import, rewrite or selection, edit the intermediate representation, verify it and resume, through a command line with a stable JSON envelope and an eight-role optimization skill whose contract forbids fabricated numbers and "rounding a tie into a win". Its measured results are modest and honestly framed: Qwen3.8-27B IQ4 batch-1 decode level with a pinned `llama.cpp` on an RTX 5060 Ti (a declared tie under speculative decoding, 7.1% ahead with the chat template) and 1.12–1.15× `llama.cpp` HIP on two AMD RDNA GPUs as one 64-layer megakernel, with interleaved repeated runs. Whether an agent or the authors found those optimizations is not stated, and the baselines are not the serving engines the trail uses, so it moves no row; it is the clearest public example of the "compiler as an editable checkpoint" representation, beside TileFoundry's "compiler as a tool" and the standalone engines of VibeSys and the zoo. In the same weeks Meta moved TLX into TorchInductor templates and a kernel library written for "kernel-authoring agents" ([TLX](../reference/publications/tlx.md) update), and the Mirage repository's static megakernel began running all 78 GLM-5.3 decode layers inside SGLang through a plugin ([MPK](../reference/publications/mpk.md) update), so the conventional megakernel arm now reaches a shipped serving engine's internals.

[VibeSys](../reference/publications/vibesys.md) (University of Washington SyFI Lab, 30 November; artifacts at `3eb197e`) asks the comparison the megakernel zoo does not. Agents (Claude Code on Opus 5.5, 5 hours per task; 40–104 subagents per run on B300) wrote one single-launch megakernel per inference step for seven workloads, from Qwen3-0.6B decode to a vision-language-action model, on one NVIDIA B300, one AMD MI350X and one AWS Trainium2. Each is graded by the same trusted evaluator as a per-chip **best non-agent baseline** found by searching library kernels per layer under every execution mode (on B300 and MI350X the winner is `torch.compile` max-autotune-no-cudagraphs, inside a manual CUDA graph on every B300 workload and a manual HIP graph on every MI350X workload except the world model; Mirage MPK, where it builds, is slower than that). Geometric-mean speedups over that baseline are 1.69× on B300, 2.20× on MI350X and 1.65× on Trainium2 over six workloads; the compute-bound world model, excluded from those means, loses on B300 (0.92×) and Trainium2 (0.77×) and is level on MI350X (1.02×), and a four-GPU DeepSeek-V4.1-Flash attempt reached 0.25× of SGLang's own megakernel. The same lab's agent-built serving engines reached 2.33× the peak goodput of an SGLang the agents had ported and tuned on four MI300As, and served Qwen3.8 on Trainium2 where no open-source system does. The comparator is therefore a searched configuration of existing libraries and compiler modes under one evaluator, not a matched-budget search over the same megakernel action space, and the comparison lacks two parts: the baseline search's effort is unstated, so budgets are not matched, and each agent number is one run. The pattern of wins (largest where a compiled step still issues hundreds of launches, absent where the step is compute-bound) says the gain is launch and memory-traffic removal that a better megakernel compiler might also capture; what the agent adds is producing it per model and per chip in hours, including on targets with no megakernel compiler.

The reported results mix kernel speed, application throughput, search efficiency, and operator coverage. Keep these outcomes separate. KernelBench-X finds that 46.6% of correct generated kernels are slower than its PyTorch eager baseline; that is a result for the evaluated methods and protocol, not a future ceiling. [Benchmark source](https://arxiv.org/abs/2605.04956v1). [KernelBench-Verified](../reference/publications/kernelbench-verified.md) shows how much the protocol matters: with TF32 enabled in the FP32 PyTorch baseline and hidden input transformations, the best single-turn model’s mean speedup falls from 1.43 to 0.88 times. In BF16, where the baseline already uses Tensor Cores, the same model reaches 1.63 times on fused-operator problems.

[KernelOPT](../reference/publications/kernelopt.md) demonstrates integration-aware optimization: preserve vendor libraries and optimize the generated Triton portions of compiled models, with fallbacks included in its KernelBench results. [KernelZero](../reference/publications/kernelzero.md) explores a different path, improving the code-generation model and task curriculum offline. [Dr. Kernel](../reference/publications/dr-kernel.md) (HKUST · TikTok and others, ICML 2026) is a published instance of that path: a 14B model trained by multi-turn reinforcement learning in a purpose-built environment (KernelGym). Under the paper's standard multi-turn protocol (8 samples, up to 3 turns, last turn reported; not an agent harness) it reaches a 1.2× speedup on 25.6% of KernelBench Level 2 problems, against 28.6% for GPT-5 and 26.7% for Claude-4.5-Sonnet; with extra inference turns (sequential test-time scaling, applied to the 14B model only) it reaches 31.6%, and 47.8% when the best turn across the history is selected; on Level 3 it is far below (1.2% against 11–12%), against a `torch.compile` baseline every model is in single digits (1.9% / 3.6% / 3.0% on Level 2), and nothing is measured at application level. Its lasting contribution is the reward-hacking catalogue the environment had to defend against: copying the PyTorch reference, emitting a Triton kernel that never runs, branching on training mode so the kernel executes only when timed, and "lazy" correct kernels that own 0.014% of the time; without the execution check, training saturated after about 50 steps. Compare integrated runtime, kernel speed, training/search resources, and operator coverage separately.

#### Feedback is becoming more informative

Compiler diagnostics, profilers, reference tests, invariant checks, and equivalence tools can explain why a candidate failed. CAKE supplies localized schedule and hardware findings. Ave checks specified data-flow relationships. [AsmEvo](../reference/publications/asmevo.md) checks assembly edits against an existing binary. [T-LLM Compiler](../reference/publications/t-llm-compiler.md) combines compiler feedback with verification tools. [ptxv](../reference/publications/ptxv.md) (Meta, November 2026) checks the compiled Blackwell binary itself: data races, deadlocks and protocol misuse over the schedules the hardware may pick, then a proven per-output bound against a reference kernel and an error distribution under a declared input distribution, each verdict listing the modeling assumptions it rests on.

These checks cover different failure modes. Successful compilation, sampled numerical agreement, bounded verification, and application-quality validation are not interchangeable guarantees. There is no single weakest-to-strongest ordering that applies to all of them. [RESOLVE](../reference/publications/resolve.md) shows what one strong combination costs for GPU kernels: binary-level nondeterminism testing, then agent-produced reduced-concurrency kernels that must match the originals bitwise on the tested inputs, then a machine-checked proof that the translated reduced kernels of candidate and reference satisfy one specification over the real numbers, independent of the kernel's source language. The links from original to reduced kernel and from reduced kernel to its proof-language translation are tested, not proved, so the result is not a proof of floating-point equivalence of the original executables. Of 100 KernelBench candidates that all passed the benchmark's tolerance tests, it classified 31: two were wrong, eleven were proved equivalent, and three of the fourteen carried through the full workflow were inconclusive. Across those fourteen attempts, successes and failures together, the median cost was about 143 minutes and 5.5 million input tokens per kernel. That cost argues against proof-level acceptance as a per-candidate filter inside a search loop; it fits where expected reuse or the cost of a defect justifies it.

#### The compiler itself can become an optimization target

[Magellan](../reference/publications/magellan.md) evolves compiler heuristics. CAKE describes changes to its representations and compiler harness. AsmEvo operates after conventional compilation. [LLVM-Bench](../reference/publications/llvm-bench.md) measures how far coding agents get on real compiler-engineering work: on 423 historical LLVM issues (319 bugs, 82 optimization changes, 22 features) with full rebuild and test gates, agents resolve 6.21% on average against 1.91% for retrieval-only patching, at about ten times the tokens; the best single configuration reaches 10.87%, and model-based selection over a fixed pool of twelve agent patches reaches 21.99% against 7.33% for random selection from the same pool, at nearly identical inference cost ($2.302 versus $2.301 per issue). Issue resolution is not profitability or application speed, and no non-LLM selector was tested. [Compiler 2.0](../reference/publications/compiler-2.0-cgo2026.md) and [MOCHA](../reference/publications/compiler-2.0-mocha-aarno.md) provide broader research agendas for compiler construction and retargeting.

**Compiler implementation is now a stronger experimental choice.** [AI as a Compiler](../reference/publications/ai-as-compiler.md) directly synthesizes specialized Triton-to-PTX kernels and reports 0.83–3.34× autotuned Triton on selected GPU cases. [PTXBench](../reference/publications/ptxbench.md) provides important contrary evidence: directly generated target-specific instructions do not consistently match expert libraries across a different H100/B200 workload suite. [ACT](../reference/publications/act-backend.md) generates accelerator backends from instruction-set descriptions using equality saturation and constraint programming, without an LLM. The AI-lowering result also shows that the deployable gain depends on the acceptance level: when provable equivalence against the Triton reference is required, the same kernels fall to 0.24× (matrix multiplication), 0.78× (FlashAttention), and 0.77× (convolution), because the verifier covers fewer instructions than the model can use. Each kernel costs dollars rather than milliseconds to produce, so the per-workload-versus-offline reuse condition applies in full. These are competing paths, not a reason to assume all future compilers must be agentic.

**Design consequence:** allow the system to improve its tools as well as its programs. Validate generated compiler components across workloads, because an improvement for one kernel can create regressions elsewhere. A component authored by an agent can still execute deterministically.

The optimization controller can also become a target. Changing its reusable instructions or search workflow is a different experiment from changing a kernel or compiler pass. [GEPA](../reference/publications/gepa.md) supplies limited kernel-specific prompt-evolution evidence; broader controller-code and recursive-improvement studies are mostly adjacent agent research. This guide now treats controller improvement as an explicit research direction, with its own evaluation rather than an assumed property of every agentic compiler.

<a id="14-venue-map"></a>

### 1.4 Where to look for evidence

| Source community | Useful evidence |
|---|---|
| Compiler and systems conferences | Mechanisms, evaluation protocols, artifacts, and reproduction studies. |
| Machine-learning conferences | Learned optimization policies, synthesis methods, and benchmark design. |
| LLVM, OpenXLA, PyTorch, TVM, and vendor documentation | Supported interfaces, deployment constraints, and changes to compiler infrastructure. |
| First-party engineering reports | Production workloads and practical integration experience, with attribution limits. |
| Research agendas and public programs | Plausible future directions; distinguish plans from completed evaluations. |

<a id="15-public-vision-works-whats-out-there"></a>

### 1.5 Public visions and their limits

Compiler 2.0 emphasizes better abstractions and machine learning for building and retargeting compilers. MOCHA connects learned rewrite generation with structured search and checking. [Compiler.next](../reference/publications/compiler-next.md) extends compilation ideas to applications built around models, prompts, and agents. [The New Compiler Stack](../reference/publications/new-compiler-stack-survey.md) organizes language-model/compiler interactions.

Use these visions to formulate experiments. Funding, an architectural proposal, or a compelling demonstration does not establish that an approach will become the dominant implementation.

<a id="1b-traditional-ai-compilation-vs-following-trends"></a>
<a id="what-traditional-means-here"></a>
<a id="dimension-by-dimension-comparison"></a>
<a id="pros-of-staying-traditional-when-to-not-force-agents"></a>
<a id="pros-of-following-trends-when-agents-earn-their-keep"></a>
<a id="synthesis-keep-the-substrate-change-the-control-plane"></a>

## 1b. Choosing among conventional, learned, and agentic optimization

The following are design alternatives. A product may use more than one.

| Approach | Why choose it? | Main limitation | Evaluation question |
|---|---|---|---|
| Fixed passes and expert libraries | Predictable execution, mature coverage, and strong existing implementations. | A fixed search space can miss workload-specific opportunities. | How much application performance remains beyond the best configured baseline? |
| Structured search or superoptimization | Explore combinations systematically and exploit known semantics. | Representation and pruning choices restrict the searchable space. | Does it find better implementations within a useful budget? |
| Learned policies inside the compiler | Make repeated decisions cheaply after training. | Generalization and training-data coverage require maintenance. | Does the policy improve held-out workloads and new compiler versions? |
| Agent-guided search and synthesis | Use contextual reasoning and generate implementations beyond a fixed parameter grid. | Requires effective feedback; results and cost can vary. | What does adaptive reasoning add beyond the same tools with conventional search? |
| Agent-generated compiler components | Amortize a useful heuristic or transformation across many compilations. | Compiler changes have a broad regression surface. | Do generated components generalize beyond the search workload? |

For performance-first design, retain the best validated candidate found by any method. An agent should not win an architecture comparison simply because it produced more candidates, used more hardware, or changed the numerical contract. Conversely, a costly search can be worthwhile when its result is reused extensively.

A useful first experiment compares a strong conventional pipeline, structured search, an agent restricted to the same actions, and an agent allowed to synthesize new implementations. Report performance at matched budgets and the best attained performance under a larger declared budget. This separates search efficiency, search-space expressiveness, and the value of synthesis.

<a id="2-how-do-agents-help-ai-compilation-q2"></a>

## 2. How agents can help

<a id="21-mechanisms-why-it-works"></a>

### 2.1 Mechanisms and appropriate uses

| Mechanism | Practical use | What to verify |
|---|---|---|
| Propose promising configurations | Seed tuning with workload and hardware context. | Whether proposals improve search efficiency or the final implementation. |
| Synthesize kernels and transformations | Explore fusion, schedules, algorithms, or low-level code. | The declared semantics and numerical requirements. |
| Diagnose failed or slow candidates | Use compiler findings and profiles to target the next change. | Whether the diagnosis predicts a measurable improvement. |
| Choose optimization scope | Move between graph, kernel, communication, and runtime decisions. | Application benefit after integrating all changes. |
| Evolve compiler components | Generate heuristics, analyses, or backend support. | Regression behavior on a separate workload corpus. |
| Reuse accumulated experience | Retrieve useful implementations and unsuccessful experiments. | Compatibility with the current hardware, software, and input assumptions. |
| Improve the controller | Propose reusable instruction, workflow, or controller-code changes. | Better future searches on separate tasks after accounting for development and evaluation cost. |

Reasoning Compiler combines language-model proposals with tree search; ACCLAIM explores multiple abstraction levels; CompileIQ exposes internal tuning controls; Magellan evolves executable heuristics. These are different mechanisms, not interchangeable implementations of one proven agent architecture.

<a id="22-closed-loop-canonical"></a>

### 2.2 A practical optimization loop

1. Define the workload, performance metric, and validation contract.
2. Capture a strong baseline and profile the complete execution.
3. Choose a promising region or interacting set of decisions.
4. Generate candidates using conventional search, learned policies, an agent, or a combination.
5. Reject candidates that violate the applicable checks; compile or materialize the survivors.
6. Measure candidates on the target and integrate promising ones into the application.
7. Keep improvements that satisfy the contract; retain a usable fallback and an experiment record.
8. Use the findings to improve future proposals. Where justified, open a separate experiment to change the reusable controller or compiler tools.

This is a reference workflow. Cheap static checks can happen before compilation; some checks require execution. Candidate generation and validation can run in parallel when resources allow. The workflow does not require one specific agent topology.

<a id="23-what-agents-should-not-own"></a>

### 2.3 Boundaries that should be explicit

The optimizer can propose changes to programs, transformations, or evaluation tools. It should not silently redefine the acceptance criteria to make its own output pass. Changing numerical tolerances, supported inputs, or model-quality requirements is a separate design decision.

Record whether a candidate was tested, formally checked within a modeled subset, or validated in an application. Keep evaluation inputs separate from search feedback when measuring generalization. This is especially important when the system can modify its own harness.

### 2.4 Three targets of improvement

An agent in the control plane can optimize applications without changing its own implementation. Distinguish the artifact that persists after an experiment:

| Target | What changes | What must improve |
|---|---|---|
| Application | Kernels, fusion, layouts, placement, or the runtime plan. | The accepted application's execution under its contract. |
| Controller | Reusable instructions, search strategy, retrieval policy, orchestration, or agent code. | The quality or cost of future optimization jobs. |
| Compiler | Analyses, transformations, representations, or backend implementation. | Compilation outcomes across supported workloads and targets. |

For example, trying another tile after a slow measurement changes the current search. Retaining an automatically proposed policy for deciding when to stop tile search and explore fusion changes the controller. Generating a reusable lowering transformation changes the compiler. One agent can perform all three jobs; these are evaluation boundaries, not a requirement for three agents or permanent software layers.

Here, **control-plane self-improvement** means an automatic process proposes, evaluates, and retains a reusable controller change. A separate optimizer may perform that process. Reserve **recursive self-improvement** for the stronger case where the mechanism that proposes improvements also changes. Persistent experience can adapt later behavior without either kind of code rewrite; merely storing logs establishes neither improved behavior nor an improved controller.

Use one rule to classify an edit: a controller change alters the decision procedure — instructions, search strategy, retrieval logic, orchestration, or agent code — not merely the data the procedure has stored. Adjusting stored experience alone is memory adaptation, not controller improvement. A retained decision procedure such as a learned stopping rule can also count as a learned policy in the alternatives comparison; classify it by what persists and evaluate it here whenever the reusable procedure, rather than its data, is what changes.

<a id="3-can-agents-reshape-compilation-processes-q3"></a>

## 3. How compilation processes may change

<a id="31-old--new-process-map"></a>

### 3.1 Keep necessary functions; reconsider their implementation

| Function | What must be achieved | What remains optional |
|---|---|---|
| Represent computation | Preserve enough information to implement and evaluate the workload. | One common representation, multiple representations, or task-specific forms. |
| Transform and optimize | Find an acceptable implementation with better performance. | Handwritten passes, learned selection, generated rewrites, or direct synthesis. |
| Map to hardware | Produce runnable code with the required execution behavior. | Fixed staged lowering, adaptive paths, generated backends, or direct low-level generation. |
| Validate | Establish confidence under an explicit contract. | The combination of analyses, proofs, tests, simulation, and deployment checks. |
| Coordinate execution | Respect dependencies and resource constraints. | A conventional runtime, persistent kernels, static schedules, or adaptive policies. |

Passes are useful units of implementation and review. They are not a required user-facing abstraction. Lowering describes a function; it does not establish that today's lowering sequence must survive.

<a id="32-hard-limits"></a>

### 3.2 Current challenges and plausible solution paths

| Current challenge | Possible path forward | Evidence that would show progress |
|---|---|---|
| Fluent code generation can still misunderstand program semantics. | Better representations, training data, analyses, and equivalence feedback. | Higher validated coverage on unseen programs without relaxed contracts. |
| Correct kernels can still be slow. | Combine profiling, performance models, structured search, and learned proposals. | Better application performance, including failures and regressions in the denominator. |
| Fusion, asynchronous execution, and numerical behavior are difficult to validate. | Explicit dependencies, numerical contracts, invariant checks, and scoped proofs. | Fewer escaped errors on broader workload and input distributions. |
| New hardware has little training data. | Use hardware specifications, simulators, compiler traces, and targeted experiments. | Competitive performance and coverage on genuinely new targets. |
| Search is expensive. | Reuse results, improve proposal quality, learn small policies, and generate reusable heuristics. | Better performance-versus-budget curves. |
| Changing the compiler can break unrelated workloads. | Separate evaluation sets, component-level checks, reproducible builds, and staged deployment. | Sustained improvements after compiler and workload updates. |

Negative results from mlirAgent, LLM4IR, [CIRBench](../reference/publications/cirbench.md), and KernelBench-X motivate these tests. CIRBench adds single-shot evidence from a larger task set: on 300 LLVM IR transformation instances, every one of six frontier models has a median dynamic speedup below `-O3` among its accepted candidates (0.66–0.96×) even though individual rewrites reach 4.96×, and the correctness level chosen changes the picture—GPT-5 passes the verifier on 80.6% of the 300 instances and passes Alive2-or-differential equivalence on 73.3%, while on the single-function subset where Alive2 applies it is Alive2-proved on only 40.8%. The Valid-to-Equiv difference is candidates the paper's oracle rejected after the verifier accepted them. The separately reported formal-only acceptance rate is a conservative lower bound under bounded translation validation, on a different population. They do not determine the capabilities of models or compilers five or ten years from now.

<a id="33-practical-architecture-recommendation"></a>

### 3.3 A starting architecture with replaceable components

Start with a workload specification, an experiment coordinator, several candidate-generation methods, compilation and analysis tools, evaluation, and a store of accepted artifacts. Keep the interfaces explicit enough to compare or replace each component.

![Agentic compiler blueprint in four parts: where the agent acts, who does what, how the controller improves across optimization jobs, and how far the agent reaches by horizon](architecture-overview.svg)

*Figure 1. One possible starting architecture.* Humans fix the experiment contract. In application optimization, an agent, a learned policy, and structured search propose candidates with the same feedback and budget; checks and measurement decide, and deployment needs no optimizer-model calls by default. Development traces exclude final-evaluation tasks. Compiler development and optional, late-stage controller development each iterate on development feedback, freeze a selected version for a hidden final check, and promote it only if it passes. Controller changes start with instructions or retrieval logic and widen only after measured failures. The three targets do not require three agents or permanent layers. The figure continues with who does what, how the controller improves across optimization jobs, and how far the agent reaches by horizon.

Humans establish the workload, objective, and validation contract for an experiment. Application candidates can come from agents, conventional search, learned policies, or a combination. Compiler development repeatedly builds and evaluates proposed toolchain changes on development workloads; a selected version then faces separate regression and performance evaluation. Controller development repeatedly runs complete application-optimization jobs with proposed controller versions. Neither development loop receives final-evaluation tasks or results as proposal feedback. Acceptance rules stay fixed during the experiment; changing those rules is a separate design decision.

In this starting design, there are **no optimizer-model calls during normal execution**. The deployed application can itself contain models, and its execution need not be deterministic. Retain a working fallback and use production profiles to identify fresh optimization work. Each component can be retained, generated, merged, or replaced as described in the [architecture choices](#514-decide-what-to-retain-generate-merge-or-replace).

For example, initially use an existing backend to implement a generated schedule. If backend limitations repeatedly prevent useful schedules, evaluate a new lowering path or a generated backend component against the existing path. If a direct assembly optimizer improves the final artifact, include it as another candidate-producing stage. Decide from measured behavior rather than from a rule that agents must always remain above the backend.

<a id="4-whats-missing--under-covered-q4"></a>
<a id="gap-map-priority-snapshot"></a>

## 4. Gaps that guide the research agenda

These gaps concern evidence, capability, and deployment. They are challenges to investigate, not permanent restrictions on the future architecture.

<a id="41-end-to-end-production-evidence"></a>

### 4.1 Application-level evidence

Kernel and pass-level gains are abundant relative to controlled application comparisons. KernelEvolve reports production throughput improvements; Hyperloom and GEAK describe application optimization loops. Their settings differ from public benchmark suites.

**Design guidance:** select representative training or serving workloads before optimizing. Fix the baseline, precision, quality criteria, hardware, and workload mix. Attribute gains from kernels separately from framework, batching, caching, or runtime changes. Long-running production evaluation strengthens deployment confidence, but is not a prerequisite for a useful research result.

Profile the **addressable fraction**: the time that the permitted optimization actions can actually change. The [kernel-headroom study](../reference/publications/kernel-headroom.md) is an instructive, narrow example: its table projects 1.32–2.49% transformer time savings on selected A100 profiles. Its 58.2% recommender figure is the total addressable share; one embedding kernel is 37.4%. These are not KernelEvolve’s private workloads, so the study cannot explain that system’s reported gains directly.

**Illustrative calculation:** if an affected region occupies 10% of serial runtime and becomes twice as fast, total runtime falls by 5%; application speedup is about 1.053 times. This assumes other work is unchanged. An 80–86% library share alone therefore does not imply a 1% ceiling. Library optimality, achievable kernel gains, and the allowed actions are additional assumptions. With overlapping execution, measure effects on the critical path instead of adding overlapping kernel durations. Fusion, communication changes, or algorithm changes can alter the addressable fraction itself.

<a id="42-correctness-at-scale"></a>

### 4.2 Correctness and numerical behavior

| Check | What it can establish | Important limit |
|---|---|---|
| Compiler checks and known transformations | Structural validity and properties enforced by the implementation. | A compiler can contain bugs; generated transformations need their own justification. |
| Reference and operator tests | Agreement on tested inputs and argument combinations. | Finite tests do not cover all executions. |
| Numerical and model-quality checks | Compliance with declared error and application-quality requirements. | A tolerance can be inappropriate for a different model or use. |
| Invariant and equivalence checking | Properties within the modeled language, assumptions, and checking scope. | Arithmetic models, concurrency, bounds, and invariant completeness matter. |
| Application replay and staged rollout | Behavior under representative execution and production conditions. | Rare inputs, drift, and interactions can still be missed. |
| Stochastic or nondeterministic execution | Repeated trials estimate error and quality distributions under specified device states; check confidence bounds and tail requirements. | Finite samples and imperfect noise models can miss rare failures, drift, or untested conditions. |
| Contract-evasion checks | Fresh seeds and held-out input distributions per scoring run, a written specification of legal inputs, replay with new tensors after timing, stress probes at boundary conditions, real application traces, and an evaluator outside the optimizer's environment. | Catches candidates that improve the score without improving the workload; cannot prove the absence of untested evasions. |

**Recommended acceptance sequence, not a mandatory single architecture.** Treat kernel memory/synchronization safety, mathematical equivalence, numerical/statistical tolerance, and application-level correctness and performance as distinct evidence layers. For a new numerical transformation, first define the contract and use cheap static or compiler-derived safety checks; then apply the strongest available equivalence or differential test, followed by tolerance/model-quality and application replay checks where relevant. A proof tool's **UNDECIDED**, unsupported construct, or unmodeled input is **UNKNOWN, never PASS**. An UNKNOWN should trigger additional checking or human review before release, not automatic promotion; it need not be counted as an incorrect candidate. Layered checks cost tool time, implementation effort, and may reject useful candidates, so compare their marginal detection value and costs rather than requiring every expensive proof for every configuration tweak. lean_kernel_verify's concrete-case `UNDECIDED` and [VOLTA](../reference/publications/volta-gpu-equivalence.md)'s declared incomplete class are examples of separate coverage boundaries; they do not remove the need for numerical contracts. Coverage also has a granularity: VOLTA proves only the output arrays or elements it is asked to compare, for CTA 0, and only when the two kernels keep the same per-CTA output footprint, so a sampled-output proof is not a full-output proof. An incomplete proof must never be scored as a passing optimization.

Combine checks according to the allowed action. A configuration change, a new reduction order, and a generated backend require different evidence. Ave's data-flow assertions and CAKE's schedule checks are useful examples of targeted feedback, not complete proofs for arbitrary accelerator programs.

**Evidence for independent validation, not permission to skip numerical checks:** [lean_kernel_verify](../reference/publications/lean-kernel-verify.md) extracts supported Triton/TLX and CuTe DSL compiler IR, builds a restricted kernel-event model, and uses Lean to check concrete case inputs for bounds, barriers and output coverage. Its PASS does not establish general all-shape safety, exact arithmetic or actual GPU behavior below that IR. This is complementary to mathematical equivalence (which itself must state arithmetic and concurrency assumptions), fuzzing, declared numerical/quality tolerances, and application replay. Compare a fixed agent and a non-agent optimizer with exactly the same acceptance tools; do not attribute improved acceptance to their reasoning method.

**Checking the binary, and reporting a distribution as well as a bound.** [ptxv](../reference/publications/ptxv.md) (Meta, first public release November 2026) lifts the SASS or PTX of a captured Blackwell launch, explores the schedules the hardware may pick with partial-order reduction and vector clocks over the PTX memory model, and reports races, deadlocks, hangs and misuse of mbarrier, TMA, tensor-memory and cluster protocols, with a witness schedule for each finding and a certificate that replaces the search when every barrier phase is determined. Because that step fixes which operations produce each output, it then extracts one execution's numerics graph and gives two answers: a proven worst-case bound against a reference kernel ("PROVEN … for every input, |C − R| ≤ …") and the distribution of the error under a declared input distribution, including the probability that any output bit differs. In its worked example a Triton bf16 GEMM that sums K in reverse differs from cuBLAS in one output bit with probability 3.8 × 10⁻⁵ and is proven within 2 bf16 ulps plus a stated term. Three design choices match the contract this section asks for: every verdict lists the assumption identifiers it depends on, from a registry whose statuses (enforced, validated against GB300, argued, refuted, unvalidated) are test-enforced; an unmodeled instruction or value makes the verdict inconclusive rather than PASS; and equivalence is declared to be against a reference kernel for the captured inputs and launch shape, not a specification. What it does not yet give is a detection rate over an agent's real output or a per-kernel checking cost; its 87-pair mutant suite records how often each bug reproduces on hardware (one wrong-parity wait is wrong 1 in 10,000 runs unless shared memory is scrubbed), which is the right way to say what testing alone would miss.

Stochastic hardware can still have a deterministic mathematical reference; what changes is the acceptance rule. Specify repeated-trial sampling, allowed error or quality loss, failure probability, and operating conditions. IBM’s [analog-hardware evaluation tutorial](../reference/publications/analog-validation.md) already treats variation and drift explicitly. Model-quality checks can therefore be extended to statistical contracts; their meaning is not undefined.

<a id="43-cost--reproducibility-of-agent-compile-loops"></a>

[Measuring the Checker](../reference/publications/measuring-the-checker.md) makes the benchmark oracle itself a measurable component. The official KernelBench checker misses 16.9% of 7,384 independently witnessed synthetic faults across 188 tasks; this is not a production error rate. [KDA²](../reference/publications/kda2.md) shows what the contract-evasion row catches in practice: candidates claiming 3.74×, 3.57×, and 5.16× were rejected for a hard-coded normalization constant, overflow to NaN on every real case, and illegal history truncation; the accepted result was 2.96×. Use injected faults, held-out inputs, and false-rejection tests to assess acceptance machinery before trusting an agent's speedup. [RESOLVE](../reference/publications/resolve.md) supplies the real-candidate counterpart to the synthetic mutants: of 100 generated KernelBench kernels that passed the shipped checker, it classified 31, and two of those were empty or wrong, and its proof step rejects approximating kernels (a Taylor-series sigmoid) by construction, which is the right behavior for a contract that forbids approximation and the wrong one for a contract that permits it. Declare which contract applies before counting a rejection as a defect found.

### 4.3 Search cost and reproducibility

Track model calls, tokens, compilation time, device time, failed trials, and elapsed optimization time. Preserve the accepted artifact, its dependencies, and enough records to rerun the measurement. Replaying an accepted artifact is different from reproducing the exact stochastic search trajectory.

For reusable improvements, establish attainable performance before concentrating on cheaper search. For deployment-specific search, check its latency and payback at the outset. Without cost measurement, an architecture comparison can confuse a better method with a larger budget. Cache results only when the input assumptions, target, compiler, and validation contract remain compatible.

A simple decision rule compares search, integration, and maintenance cost with the expected saving over all executions before the artifact becomes invalid. Use one declared accounting unit and separately enforce wall-clock deployment deadlines; tokens, device time, and engineer time are not interchangeable quantities. Count failed attempts as part of the cost of an accepted artifact. One search per deployment can still serve millions of executions, while fleet-wide heuristics still require maintenance. Report campaign totals separately from per-artifact costs.

Helion illustrates a useful alternative outcome: cheaper tuning at roughly comparable final latency. Under an agreed performance tolerance, that is a search-efficiency improvement even without a runtime gain. Keep the two results separate and check per-shape regressions; the tolerance must be chosen before evaluation.

Cost reporting for harness changes now has a protocol. [HPCAgent-Bench](../reference/publications/hpcagent-bench.md) scores an added tool or skill by paired before/after runs on the same kernels, with an external judge holding the clock and hidden fuzzed inputs, and reports token cost under declared weights for input, cached-input, and output tokens, because the weights decide whether a saving is significant. The authors report, in the abstract and conclusion, that across 40 matched comparisons interventions significantly changed speedup only twice but token cost by up to 3.0× (the 3.0× is one billed-token saving, for OSS-120B under mini-SWE-agent). Two significant counts of 40 do not show that the other effects are negligible without their sizes and intervals, and the results section also reports that withdrawing the scoring tool lowered speedup significantly in three of eight blind setups; the full v1 text does not itemize the 40 comparisons, so how those relate to them is not stated in the source. Adopt the paired-run and declared-weight reporting regardless, since single-run before/after speedups cannot distinguish a harness effect from noise. [ATTUNE](../reference/publications/attune.md) gives an explicit payback calculation for configuration tuning: on the two models where it beat OptiCo, Bayesian optimization, and random search under a common GPU-hour budget, the authors report that a campaign's GPU-hours are repaid within a day of training on the tuned recipe. Their formula counts only the campaign's GPU-hours; the model-call cost of about $58–112 per campaign is reported separately and not included, and the result holds for the evaluated campaigns, not as a general economic conclusion.

<a id="44-cross-stack-interoperability"></a>

Shared evaluation infrastructure is part of search cost. [KCoral](../reference/publications/kcoral.md) reports 2.58× more **GPU evaluations per minute** than a local sequential baseline on one B200, through remote execution and CPU/GPU overlap. This is not a kernel speedup and excludes model generation. Measure GPU occupancy, timing fidelity, queueing, isolated test time, and failure recovery.

### 4.4 Interoperability across compiler stacks

A portable experiment interface can describe workloads, candidate actions, results, and artifact identity even when each backend uses a different language. This can reduce integration effort without assuming a universal executable representation.

The alternative, a more unified representation, remains worth testing. Compare expressiveness, target performance, validation effort, and maintenance cost. Existing fragmentation is evidence about today's ecosystem, not proof that future consolidation cannot work.

<a id="45-hardware-native-agent-interfaces"></a>

### 4.5 Interfaces that expose hardware-relevant decisions

Expose layouts, synchronization, memory use, available instructions, and profiling results where they affect performance. Prefer structured information where it prevents ambiguity; retain source-code and diagnostic access where a rigid schema would hide important details.

The open question is how much structure helps the optimizer. An interface that makes experiments reliable is valuable; an interface that excludes the winning implementation limits attainable performance. Compare both restricted and wider action spaces under the same evaluation.

<a id="46-fmware--agent-app-compilation"></a>

[TIRx Harness](../reference/publications/tirx-harness.md) distinguishes a compiler intermediate representation from the surrounding agent environment: a kernel programming face, synchronization and race checks, numerical simulation, documentation and reference kernels, profiling, and evaluation services. Selected Blackwell attention-family kernel results are promising, but do not isolate the benefit of each component, and the harness, KCoral, KDA², and CAKE are one research community rather than independent confirmations. One measured detail is useful on its own: with the same agent and acceptance contract, KDA² reached 2.85–2.96× across three kernel languages, so for that operator the language mattered less than the surrounding environment. **Test:** compare a conventional compiler interface, tools alone, tools with references, and the complete harness using fixed models, workloads, and budgets. Report incomplete checker verdicts instead of treating them as success.

**Historical non-agent control arms.** [STOKE](../reference/publications/stoke-asplos13.md) uses stochastic synthesis plus bounded symbolic validation for x86 fragments; [OpenTuner](../reference/publications/opentuner-pact14.md) adaptively allocates trials across conventional optimization techniques; the [2019 Halide autoscheduler](../reference/publications/halide-autoscheduler-siggraph19.md) searches coupled schedules with a learned cost model, and its own ablation shows where the gain comes from: with the same beam search, the restricted production schedule space gives 28% over Halide master and the expanded space 75%. Holding the method fixed identifies a large effect of scope; it does not show that the method contributes nothing. [TASO](../reference/publications/taso-sosp19.md) discovers and verifies tensor-graph substitutions and jointly searches graph/layout decisions; [Tensat](../reference/publications/tensat-mlsys21.md) reuses TASO's rewrite rules and explores alternatives via equality saturation and integer-linear-programming extraction. Two older transform systems carry the same pattern furthest. [FFTW3](../reference/publications/fftw3-ieee05.md) (IBM · MIT, 2005) plans recursive FFT decompositions with a dynamic-programming planner that times candidates on the target machine, emits straight-line codelets from a domain-specific generator (genfft), and saves plans as *wisdom* for later runs; its authors report that cheaper planning modes cost up to 72% (estimate) and 47% (impatient, one 2D case) in transform speed, and that plans moved between a PowerPC G5 and a Pentium IV lose at least 20% in at least a third of cases. [SPIRAL](../reference/publications/spiral-ieee05.md) (Carnegie Mellon and collaborators, 2005) rewrites linear transforms through mathematical breakdown rules, searches the resulting rule trees by dynamic programming, evolutionary and hill-climbing search (the reported experiments use dynamic programming throughout), and prototypes a learned performance model; it reports generated vector code at 2–3× its scalar code and competitive with Intel's libraries on a Pentium 4. FFTW3 and SPIRAL compare against each other and share the transform domain, so they are related transform-domain comparators, not independent replications. Their domain is closed and algebraically exact, which is part of why structured search is effective there; that limits how far the result transfers to machine-learning graphs. These establish that broad synthesis, coupled decisions, reusable rules and adaptive control do not require LLM agents. They are historical baselines, **not** a matched 2026 agent-vs-non-agent experiment. Evaluate modern agents against these approaches with identical action spaces, correctness contracts, held-out applications and full search/training budgets; do not treat TASO and Tensat as independent replications. Likewise, OpenTuner's Halide case and Halide 2019 share the Halide research ecosystem; they are distinct evaluations, not independent replications.

### 4.6 The optimizer's own workflow and memory

The controller is now a research target in its own right. The evidence supports several mechanisms with different scopes; it does not establish a single self-evolving compiler architecture.

| Mechanism | Relevant evidence | What remains unproven for this compiler design |
|---|---|---|
| Evolve reusable instructions | [GEPA](../reference/publications/gepa.md) changes prompts used by kernel-generation agents. | Application benefit and transfer of the learned controller to unseen workload families under comparable total budgets. |
| Retain episodic experience across a search | [AccelOpt](../reference/publications/accelopt.md) (Stanford · AWS, MLSys 2026) is the one kernel study in the index that ablates *learned* memory against the same search without it: on AWS Trainium, beam search plus a memory of slow–fast kernel pairs and distilled strategies reaches a similar best observed speedup in 13 iterations against 16, at 16–17% lower reported cost in this campaign; the authors state that with enough samples memory does not significantly improve the best kernel. The ablation passage restates neither the cost definition nor the repeat count. A negative control in the camera-ready points the other way: at beam width 1, with profiled kernels matched, memory reached 1.204× against 1.229× without it (one comparison, no repeats or uncertainty reported), so the result suggests a diversity-dependent benefit. A Reflexion-style workflow (reflection on every kernel) reached 1.137× against 1.235× at matched generated kernels; it changes several components at once, so it is a workflow comparison, not a memory-format effect. [KOPE](../reference/publications/kope.md) describes kernel-search memory with a fixed model. Mechanism background: [Reflexion](../reference/publications/reflexion.md) (lessons written after failure) and [MemGPT](../reference/publications/memgpt.md) (paging and between-job consolidation). | Whether memory raises attainable quality rather than search efficiency; transfer to unseen kernels; no non-agent tuner arm in either study; full-text protocol verification is pending for KOPE. |
| Supply knowledge before the search | [AKLR](../reference/publications/aklr.md) (AMD, October 2026) is a public same-agent knowledge-bundle on/off study of *supplied* knowledge rather than learned memory: with curated hardware notes, skills and example kernels, one agent on one MI355X reached a 1.28× GEMM target over AITER in 5 h 20 min and about $52 against 14 h 46 min and about $205 without it, and led a mixture-of-experts task 1.176× to 1.047× at a matched 8 h; reported final GEMM scores are close (1.300× against 1.289×). | One run per arm and no uncertainty estimate, so whether attainable quality differs is not established; unequal GEMM budgets; a bundle treatment whose components are not separated; no fixed-controller or non-agent tuner arm; kernel-level scores only. |
| Grow a library of verified procedures | [Voyager](../reference/publications/voyager.md) is the general-agent pattern: only programs a critic verifies enter a skill library that later tasks retrieve; without the library, progress plateaus. Admission is gated by an LLM critic that the authors report can misjudge success. In a compiler this motivates a test of the "evolve compiler components" route in the mechanism section; reusing a stored kernel or schedule does not by itself demonstrate a reusable compiler transformation or lowering. | No compiler study measures reuse of agent-found artifacts across fresh workloads, or how a stored artifact is retired when the toolchain changes. |
| Search workflow or harness code | [Automated Design of Agentic Systems](../reference/publications/adas.md), [AFlow](../reference/publications/aflow.md), and [Meta-Harness](../reference/publications/meta-harness.md) generate agent designs or harnesses. [Harness²](../reference/publications/harness2.md) (Google Research, October 2026) edits the harness per task at run time with official grading feedback withheld (propose harness edits, probe them on the same task, compose a refined harness; for more than one step an LLM selector picks the final output) and keeps adopted harnesses and lessons in a per-domain library that later tasks, each starting from the common base harness, selectively reuse; the editor and the improvement procedure themselves stay fixed. On LAB's held-out test split one step raised GLM-5's partial pass rate from 59.6 to 71.4 under OpenCode, and removing the library cost 1.8–3.1 points on two other benchmarks (single values). One step uses four executions (reference, two probes, composed run) and three improvement stages against the base harness's single execution; the paper bypasses selection at one step. | Their broader-task results need compiler-specific evaluation; the outer optimizer need not change. For Harness², the paper defines a best-of-k base-harness arm with the same selector but reports no score for it, so at one step the extra executions and refinement, and at more steps also selection, are not separated from harness learning; its cross-benchmark library reuse (JobBench to WorkBuddy-Bench, 0.5–2.9 points) is author-reported adjacent transfer, not sealed workload-family transfer; the authors observed a rollout fetching its task's public rubric. |
| Let agents edit their own implementation | [Self-Improving Coding Agent](../reference/publications/self-improving-coding-agent.md) and [Darwin Gödel Machine](../reference/publications/darwin-godel-machine.md) evaluate agent-code changes. [Exo](../reference/publications/exo-runtime-harness.md) does it at run time, behind a protected layer (run history, credentials, sandbox and an activation guardian) the agent cannot edit, and reports 35–61% lower held-out model cost on AppWorld and SREGym: the same 96.9% pass rate in both arms on AppWorld, where the held-out tasks are new variants of the 50 learning scenarios rather than new scenarios, and correctness the authors describe only as "comparable" on SREGym. | Coding-task gains do not establish better compiler-search decisions; Exo's gain is inference cost, not result quality, and its default guardian only checks that the new version builds. |
| Choose between changing the controller and changing the model | [Harness Evolution Hits a Ceiling](../reference/publications/harness-evolution-ceiling.md) labels each failure as a process failure (loops, step exhaustion, harness friction) or a content failure (a poor delivered answer); harness evolution fixed the first (Qwen3.5-4B held-out 0.164 to 0.297, delivery 55% to 90%), and LoRA on the evolved harness's trajectories fixed much of the second, with a shuffled-trajectory control. | Planning and web tasks only; in a compiler search the analogous split is compile, correctness and tool failures versus valid but slow kernels, untested. |
| Change the improvement procedure itself | [Hyperagents](../reference/publications/hyperagents.md) makes the agent-modification procedure editable. | Compiler transfer and sustained gains remain open; its main experiments still fix parts of selection and evaluation. |
| Check that a controller gain is real | [Harness-Delta Attribution](../reference/publications/harness-delta-attribution.md) attributes, on average, 54% of the search-set gain from Meta-Harness, SkillOpt and AHE to overfitting the search tasks and 14% to extra test-time compute, in the 21 of 25 settings (11 models) selected because they showed statistically significant search-set gains; one evolved ALFWorld harness became a hard-coded controller making no model calls. [The Winner's Curse in Self-Improvement Loops](../reference/publications/winners-curse-self-improvement.md) shows that with 16 selection items the final selection-set score of keep-if-better loops exceeded held-out accuracy by 13–20 points (1–5 points with 256 items), in small-model classification and arithmetic tasks; GEPA and MIPROv2 runs with 16 validation items showed the same pattern. [Who Grades the Grader?](../reference/publications/who-grades-the-grader.md) shows a grader collapsed to always-pass still trains skills about as well, so the improved agent's score cannot validate the grader; [Trusting Trust, Revisited](../reference/publications/trusting-trust-poisoned-benchmarks.md) shows a poisoned self-evaluation benchmark making DGM, SICA and Hyperagents retain an insecure behaviour on clean tasks, which further clean evolution did not remove. | None uses compiler workloads, so the shares do not transfer as numbers. They set the measurement bar any compiler-controller claim must meet. |

These three rows follow the memory types of [CoALA](../reference/publications/coala.md): episodic (past attempts), semantic (knowledge about hardware and compilers), and procedural (reusable code). The types describe what is stored, not one row each: AKLR's supplied bundle mixes semantic notes with procedural skills and example kernels. The distinction matters because they fail differently. A supplied hardware note can be wrong from the start; an episodic lesson can be right for the run that produced it and wrong after a compiler, driver or chip change; a stored kernel can stay correct and become slow. The general memory literature names this **staleness** problem without solving it: the [Storage-to-Experience survey](../reference/publications/agent-memory-storage-to-experience.md) (Findings of ACL 2026) lists it as open and calls benchmarks for cross-task experience "significantly insufficient", and [Zep](../reference/publications/zep.md) retires a fact by recording when it held and closing that interval when a contradiction arrives. For a compiler, the natural version is to record the toolchain and hardware state under which each lesson was measured and to retire it on re-measurement. None of these general-agent sources measures code optimization; they are background for reading the compiler evidence, not evidence for the thesis. A non-agent baseline for compiler memory predates all of them: [FFTW3](../reference/publications/fftw3-ieee05.md)'s *wisdom* stores measured plans for reuse without changing the planner, and its authors show that plans moved between two machines lose 20% or more in at least a third of the cases they measured, which is the staleness problem in its simplest form. **Recommendation:** compare an agent's optimization memory with typed plan reuse of this kind under the same invalidation rules.

[Harmony Harness](../reference/publications/harmony-harness.md) adds adjacent evidence for multi-objective, factorized harness evolution: on secure coding tasks it reports 76.7% secure-and-functional success on SecRepoBench against 51.1% for the strongest Meta-Harness variant, and 61.3% against 52.4% on BaxBench. These are not compiler speedups; the result combines search, factorization and dynamic composition, with no disclosed total evolution cost. [Harness Updating Is Not Harness Benefit](../reference/publications/harness-updating-not-benefit.md) supplies a necessary counterpoint: improving a harness and benefiting from it are distinct capabilities, and stronger solvers need not benefit more. Compare fixed harnesses with supplied knowledge, conventional multi-objective search, and crossed proposer/solver models under identical compiler workloads, correctness checks and budgets.

**The 2026 measurement studies lower the weight of the adjacent controller evidence.** For Meta-Harness, SkillOpt and AHE (Agentic Harness Engineering), Harness-Delta Attribution measured how much of a gain on the tasks that guided the search survives evaluation elsewhere: in the 21 of their 25 settings with significant search-set gains, about half of the gain was task-set fitting. The other harness studies cited here were not measured this way. The Winner's Curse study measured selection-set optimism in small selection sets for GEPA and MIPROv2 on classification and arithmetic tasks. Neither study tested Harmony Harness or the kernel results (GEPA's NPU utilization, AccelOpt, AKLR), so nothing here shows those are inflated, and nothing shows they are not. Four reporting controls follow from these studies. Both agents agreed on 25 November 2026 to add them to the controller research checkpoint in the thesis table:
1. a held-out score on workload families sealed from controller development and selection, for the starting and the accepted controller, with uncertainty;
2. the starting and accepted controllers run under a common per-job budget envelope covering inference and compiler measurements, with actual consumption recorded separately;
3. any proxy grader (cost model, LLM review) checked against measured or human-checked anchors that the controller cannot edit or select;
4. an audit, controlled independently of the controller, of the evaluation workloads and of the rules and tools the controller wrote for itself.

The sealed workload families, the proxy anchors and the final evaluation stay outside the controller's access throughout development and selection: it can neither read, edit nor select them.

[SEAGym](../reference/publications/seagym.md) offers a protocol for the first control (held-out in- and out-of-distribution transfer) plus regression replay and cost records; its abstract does not describe a matched-inference-budget comparison. [Spotify's production loop](../reference/publications/spotify-self-improvement-loop.md) is a deployed controller-improvement loop outside compilers, with an offline gain and an online A/B test; how its changes are reviewed before deployment is not stated in the primary we read. For vocabulary, [The Last AI Built by Humans](../reference/publications/last-ai-built-by-humans.md) separates who chooses an intervention from who sets the acceptance criterion; most compiler systems in this survey are at its second of five levels, with tests and objectives fixed by people.

[Together Compiler](../reference/publications/together-compiler.md) adds a more application-oriented test of agent context: its authors report that a curated reference hub caused 25–31% less improvement than an uncurated agent in their 12-hour runs, and that assigned expert strategies underperformed a simpler shared objective. That is **not** a controller self-evolution result; it measures supplied context and search guidance within a specific serving loop. The strongest conventional control would reuse the same hot-reload measurement service and typed action constraints with a non-agent policy, then separately compare fixed, memory-only and genuinely modified controllers on held-out traffic.

**Assessment:** there is direct but narrow kernel evidence for instruction improvement, adjacent evidence for broader controller redesign (for the Meta-Harness, SkillOpt and AHE settings it tested, the 2026 attribution study assigns about half of the significant search-set gains to task-set fitting, and small selection sets inflate selection-set scores), one learned-memory ablation (AccelOpt) that reports a similar best observed kernel at lower reported cost in one campaign, an abstract-only kernel-memory lead, and one single-run supplied-knowledge ablation (AKLR) that measures time and spend to a fixed kernel-speed target rather than attainable quality. Full compiler-controller self-evolution is a hypothesis to test. Automated Design of Agentic Systems, Darwin Gödel Machine, and Hyperagents share a research lineage; Meta-Harness and GEPA also have author overlap. Count these dependencies instead of treating every paper as independent confirmation.

**No application-level evidence yet.** Note the ceiling on today's direct evidence: the strongest controller-improvement result is a hardware-utilization proxy on a single target and model, not a runtime or application measurement. No study yet shows a retained controller change improving end-to-end application performance in a compiler under a fixed contract. Treat control-plane self-improvement as unproven at the application level for this design, not merely as under-replicated.

[FlowCompile](../reference/publications/flowcompile.md) provides a structured workflow-optimization alternative. AgentFlow supplies analysis, while Auto and skill-compilation research explore reusable execution artifacts. DeepSeek Harness and SKILL.state provide runtime and state-management mechanisms. Such infrastructure can support an evolving controller, but analyzing, compiling, or hosting a workflow does not demonstrate that it improves itself. AFlow, AgentFlow, and FlowCompile are distinct systems.

[NVIDIA Auto Ontology](../reference/publications/auto-ontology.md) supplies adjacent semantic-context mechanisms: definitions with provenance, validity and supersession, separate checks of generated queries and results, and publication followed by exact readback. These documented workflows have not been evaluated as compiler memory, and its certification fields do not provide atomic promotion or rollback. Stored ontology updates are memory adaptation; a changed retrieval policy would require its own held-out controller comparison. Typed records with deterministic filtering are the simpler comparison arm before adopting a graph-based context system.

The main gap is a controlled compiler experiment. A persistent controller change should improve fresh searches, not merely replay a successful kernel or benefit from more accumulated device time. Version the controller and its memory snapshot separately from executable artifacts and compiler components. Keep search traces for diagnosis and evaluation tasks separate from those traces. Test stale or misleading memories after workload and hardware changes, and measure the cost of maintaining the controller as well as running it.

<a id="47-training-data-for-compilers"></a>

[MetaKernelBench](../reference/publications/metakernelbench.md) transfers distilled optimization advice between CuTe DSL and TIRx on the same 74 paired problems. Across six models, reported matched-target-attempt lift ranges from −19% to +29%, with negative transfer. Source-experience development cost is additional. Regressions occur on 16–45% of problems for every model and direction. [D2K-Bench](../reference/publications/d2k-bench.md) measures the other direction: when expert design guidance is supplied, the three frontier agents correct on all 26 tasks move from 1.69× to 2.49× geometric-mean speedup on B200, and correctness rises from 93.1% to 98.5%. Knowledge supplied to the controller helps far more consistently than knowledge the controller distills for itself, and much of the remaining gap is design discovery rather than implementation. Distinguish retained examples, memory-only adaptation, skill instructions, learned policies, and changes to the controller procedure; none is automatically beneficial on fresh tasks.

### 4.7 Training and evaluation data

ComPile and Meta LLM Compiler provide compiler-representation data. KernelBook, TritonRL, DRTriton, and AMDKernelVault provide kernel-generation or training resources. Their data sources and validation differ.

Record failed compilations, numerical errors, and correct-but-slow candidates as well as successes. Separate training data, optimization feedback, and final evaluation. Test transfer across models, shapes, hardware, and compiler versions. More samples of one familiar representation do not by themselves demonstrate broad portability.

<a id="48-human-in-the-loop-compiler-engineering"></a>

### 4.8 Human review and maintenance

Assign ownership to accepted compiler changes and generated kernels. Measure review effort and escaped defects, not only the number of generated patches. Compiler-specific tools such as Archer and llvm-harness provide relevant evidence; generic code-review automation alone is weaker evidence for semantic compiler changes.

LLVM-Bench reports substantial rejection at the patch-application and build gates: pooled over all 36 model and agent configurations, 35.77% of incorrect patches apply and only 17.88% of those build (the paper gives no absolute counts). These automated checks eliminate many incorrect candidates, but the reported rates do not measure human review effort or establish semantic correctness among the survivors. Automate acceptance only for action classes with adequate checks. Larger changes can become more autonomous as the evaluation improves. Human review requirements are a deployment choice and current confidence measure, not a permanent limit on synthesis.

<a id="49-security--supply-chain"></a>

### 4.9 Security and artifact provenance

Run generated candidates with appropriate isolation, preserve where released artifacts came from, and control which tools and files optimization jobs can change. Protect proprietary workloads and hardware documents according to their actual access requirements. These are implementation responsibilities for deployed optimization systems, not evidence for a specific compiler layer structure.

<a id="410-unified-benchmarks"></a>
<a id="cross-cutting-research-agenda-from-the-gaps"></a>
<a id="follow-on-questions-for-an-org-adopting-this"></a>

### 4.10 Comparable benchmarks

Use a progression from compiler transformations to individual kernels, fused regions, complete applications, and multi-device execution. Include new-hardware enablement where relevant. KernelBench, KernelBench-X, KernelBench-Verified, FlashInfer-Bench, JAXBench, KernelGenBench, PTXBench, and llvm-bench each cover part of this space. [TritonGym](../reference/publications/tritongym.md) (UC San Diego · Meta · Princeton, ICML 2026, camera-ready read) fixes the tools and varies the workflow: 122 Triton operators on an H100 scored against human-written oracle kernels, with out-of-distribution and DSL (Gluon, TLX) splits on which one-shot pass rates drop sharply (for Claude Sonnet 4.5, 55.1% standard, 23.1% out-of-distribution, 16.7% DSL, a reported per-model row whose split and full-set denominators the paper does not reconcile), and no workflow scoring above 1.0 on the benchmark's Perf@1 metric, the mean over all operators of oracle-to-candidate latency ratio with failed operators scored zero (best 0.583 on the full set; a score that mixes correctness and speed, not the speedup of the correct kernels; the paper's averaged rows do not match its per-model rows, so neither the averages nor a settled distribution-shift effect should be quoted); it has a same-model one-shot arm but no budget-matched arm and no `torch.compile` or autotuner arm, and its reference kernels were being repaired for unsafe inputs as late as November 2026. Three newer benchmarks measure the evaluation itself rather than the kernels: [Measuring the Checker](../reference/publications/measuring-the-checker.md) quantifies what an oracle misses, [D2K-Bench](../reference/publications/d2k-bench.md) separates design discovery from implementation by running each task with and without expert guidance, and [HPCAgent-Bench](../reference/publications/hpcagent-bench.md) makes the harness intervention the measured object across 689 NumPy-specified kernels on CPUs, GPUs, and multi-node runs, with a significance test before any speedup is credited. [PeepholeBench](../reference/publications/peepholebench.md) extends the progression to compiler-engineering tasks and scores profitability, not only validity. [AgentKernelArena](../reference/publications/agentkernelarena.md) (AMD, November 2026 repository) is the most complete public statement of *how* a kernel-agent result should be scored: 380 tasks across Triton, FlyDSL, HIP and Gluon scored against one vendored baseline per task; cold-cache graph replay (1 GiB flush, 10 warm-ups, 100 samples, median) with correctness checked on every timed sample and a 10 µs floor; the baseline remeasured interleaved with the candidate; a reward of `max(0, 1 − 1.05/s)` that is zero below 1.05× and zero for any correctness failure; an evaluator that owns the verdict ("an agent's completion message is not an acceptance verdict"); and end-to-end tasks that score serving throughput from fresh paired runs with a read-only verifier. The repository holds no results, so it moves no row; it is the protocol under which AMD's own agent results could meet a non-agent arm.

**Strong conventional inference comparator.** [Magnitude](../reference/publications/magnitude.md) uses up to one minute of empirical per-chip tuning when a model is downloaded and reports first-party inference-engine benchmarks against Ollama. Its model-specific kernels, quantized caches, drafter and runtime features confound attributing a full-engine gain to tuning. Its published tests are a candidate **non-agent** arm, not a controlled demonstration that on-device search beats an LLM agent. Compare its tuner on/off with the same model, output contract, actions and hardware, and against strong Apple MLX/llama.cpp or GPU serving baselines before assigning causal credit.

A profiler is a **feedback source**, not a measured improvement by itself. [AMD ProfileLens](../reference/publications/profilelens.md) combines trace time, hardware counters and empirical datatype-specific rooflines into a ranked theoretical opportunity: its `(1 − roofline fraction) × application time fraction` is an optimistic upper bound, not achieved application speedup. [LLVM GPU Backend Benchmarks](../reference/publications/llvm-gpu-backend-benchmarks.md) offers a separate LLVM AMDGPU/NVPTX comparison harness, but no aggregate benchmark result in the reviewed README. Together they suggest useful fixed-input diagnostic and backend-regression arms, not evidence that an agent creates additional value. Model, quantization, graph capture, GPU configuration and profiler overhead must remain matched.

For every result, record the denominator, validation scope, workload coverage, target, software versions, budget, and variability. Configure the baseline as practitioners would deploy it, including precision modes such as TF32, and test correctness on inputs the generator did not see; [KernelBench-Verified](../reference/publications/kernelbench-verified.md) found shortcuts that assumed positive inputs. Record peak memory as well as time. Report the fraction of workloads that are correct and faster, the size of gains and regressions, and application benefit. Do not average unrelated headline speedups into a single ranking.

<a id="5-future-prediction-what-next-gen-looks-like"></a>

## 5. Design guidelines and forecast

The guidance below is intended for designing a next-generation compiler. It is deliberately performance-first and architecture-flexible. Recommendations should change when better experiments become available.

<a id="51-architecture"></a>

### 5.1 Design the system around measurable decisions

#### 5.1.1 Choose the objective before the architecture

For training, minimize representative step time while preserving the required training behavior and resource limits. For serving, maximize throughput under explicit latency and quality constraints, or minimize latency under an explicit load. For edge deployments, startup, memory, and energy may also be hard constraints.

Developer productivity and portability are secondary objectives of similar importance. Record implementation effort and the work needed to reach competitive performance on another target. For a new accelerator, sufficient operator coverage is an enabling condition: a fast isolated kernel cannot run an unsupported application.

**Caveat on the objective order.** This ordering describes the frontier training and serving segment, where runtime dominates cost and the workload already runs. It is not universal. For new-accelerator bring-up, edge deployments, and the long tail of non-frontier organizations, workload coverage and portability are often the binding constraint and act as the effective primary objective until enough of the application runs to measure performance at all. State the deployment segment when applying this order, and reverse it when coverage or portability, rather than runtime, is what blocks the application. The unresolved question on coverage against peak performance discusses how to allocate work in these cases.

**Example:** if serving throughput is the objective, a faster matrix multiplication is useful only to the extent that it improves the complete serving path. Profile whether the application is instead limited by communication, memory, scheduling, or another operator. Let those findings select the next experiment.

<a id="511-how-many-data-plane-abstractions-one-cost-model-is-not-enough"></a>
<a id="512-predicted-abstraction-inventory--how-many-layers-for-what-and-if-they-do-not-consolidate"></a>
<a id="predicted-bands-what-they-are-for"></a>
<a id="what-does-not-need-its-own-ir-band"></a>
<a id="if-consolidated-layers-do-not-exist--other-ways-plugins"></a>

#### 5.1.2 Expose useful decisions without prescribing a layer count

| Decision area | Examples of choices to expose | When to combine it with another area |
|---|---|---|
| Workload and graph | Supported shapes, partitioning, fusion, specialization. | When graph boundaries prevent a useful kernel or memory optimization. |
| Representation and transformation | Layout, memory planning, algebraic rewrites, pass selection. | When local decisions constrain later schedules. |
| Kernel and machine code | Tiling, pipelining, synchronization, instructions, registers. | When backend behavior determines whether a schedule performs well. |
| Runtime and distribution | Dispatch, batching, dependencies, placement, communication. | When application bottlenecks cross device or kernel boundaries. |
| Evaluation and deployment | Validation, measurement, artifact selection, rollout. | When optimization and deployment assumptions differ. |

These are a checklist of responsibilities, not five required software layers. Central processing unit (CPU) and accelerator paths can share or separate components as useful. Energy and operating cost can be objectives or constraints; whether they need dedicated representations is an open implementation question.

A shared interface can expose several representations. A unified representation may also be effective. Avoid predicting a fixed count from the number of concerns in today's stacks.

<a id="513-e2e-optimal-seeking-architecture"></a>
<a id="reshape-vs-local-friendly-hybrid"></a>
<a id="what-the-architecture-looks-like-components"></a>
<a id="anti-patterns-fail-the-e2e-optimum-goal"></a>
<a id="what-e2e-optimum-means-here"></a>

#### 5.1.3 Coordinate choices when their performance interacts

**Recommended starting point:** use profiles and local models to identify promising changes, then measure integrated candidates on the application. Revisit earlier decisions when later choices change their value. Joint search is particularly useful to test when fusion, tiling, communication, and placement interact.

**Benefit:** the system can find gains that optimizing each component once would miss. **Cost:** the search space and attribution problem grow. **Alternative:** retain local optimizers when their decisions are sufficiently independent and composition performs well. A single central controller is not necessary merely because the application objective is global.

**Test:** compare independent optimization, coordinated search, and broader synthesis under the same workload and budget. Include a larger-budget comparison to examine attainable performance. The objective is better measured performance; no general proof of a global optimum is claimed. DITRON provides a concrete non-agent comparison for communication and execution decisions; an agent must add value beyond expanding the action space alone.

<a id="514-when-do-e2e-search-and-layers-merge--and-when-do-agents-replace-the-compiler"></a>
<a id="why-m1-can-happen-without-m3"></a>
<a id="preconditions-for-each-level"></a>
<a id="what-users-may-perceive-as-compiler-replaced"></a>
<a id="tie-to-conflicts-and-horizons"></a>

#### 5.1.4 Decide what to retain, generate, merge, or replace

| Architectural choice | Useful starting point | Reason to choose differently | Evidence needed |
|---|---|---|---|
| Existing passes | Reuse mature transformations. | Their action space misses a valuable implementation. | Generated transformations or direct synthesis improve held-out workloads. |
| Fixed lowering pipeline | Reuse a functioning backend. | It loses important schedule information or cannot express target capabilities. | An alternative path preserves the contract and improves performance or coverage. |
| Existing kernel language | Use a language with strong tooling and target support. | Representation complexity or hidden scheduling limits search. | Controlled comparison against strong existing languages and interfaces. |
| Separate agent and compiler | Keep components independently testable. | Compiler and optimizer co-evolution benefits from tighter integration. | Better results with comparable validation and maintenance effort. |
| One coordinator or several agents | Start with the simplest system that handles the task. | Specialization or parallel exploration yields better results. | Ablations isolate those benefits from extra budget. |
| Compile-time or offline optimization | Reuse accepted artifacts where workloads are stable. | New shapes or operating conditions justify adaptation. | The performance gain pays for adaptation within deployment constraints. |

Replacement is incremental. Generating a new heuristic, replacing a transformation, changing the representation, or bypassing part of lowering all count as architectural change. Retaining an assembler, checker, or fallback does not mean the rest of the compiler has remained conventional.

The next useful controlled comparison places direct PTX synthesis ([AI as a Compiler](../reference/publications/ai-as-compiler.md)), automatically generated conventional backends ([ACT](../reference/publications/act-backend.md)), and compiler-centered agent harnesses ([TIRx Harness](../reference/publications/tirx-harness.md)) against an established compiler. Keep hardware and workload contracts fixed. Measure accepted application runtime, coverage, validation effort, search cost, and maintenance across toolchain changes; a peak kernel speedup cannot settle total engineering value.

#### 5.1.5 Add controller improvement as a separately evaluated loop

**Recommended starting point:** keep a strong fixed controller and allow offline proposals to change a small, versioned part of it, such as the reusable optimization instructions or retrieval policy. Use ordinary application-search runs to gather development evidence, then evaluate proposed controller versions on separate workloads. Keep the compiler tools fixed for this first comparison. Only accepted controller versions guide subsequent searches.

Within development, the proposer changes a controller, runs that version through complete application-optimization jobs, examines their results, and revises its next proposal. A controller that merely replays a known winning executable has not demonstrated better search. Record controller versions and memory snapshots separately, and measure the accepted application's performance as well as the resources spent finding it.

This creates three connected loops: application search produces executables; controller development produces a new optimizer version; compiler evolution produces a new toolchain version. Controller development can use the same agent infrastructure as the other loops. It need not run on the application's execution path, modify model weights, or rewrite its own improvement procedure.

**Benefit:** one controller improvement may help many future workloads. **Tradeoff:** evaluating it requires many complete search jobs, and repeated selection can overfit the development set. Broader controller-code edits become worth testing when restricted changes leave measurable failures. Recursive modification of the improvement procedure is a further experiment, not a prerequisite. Prefer a fixed controller when adaptation fails to transfer or cannot repay development and maintenance cost.

**Priority caveat.** This is the most expensive loop to evaluate, because its unit of measurement is many complete search jobs on held-out families rather than a single compile. Under the performance-first objective and the guidance to improve search economics last, treat controller self-improvement as a late-stage, gated activity: pursue it only after the application-search and compiler-evolution loops deliver repeated value. The build sequence lists it before final cost reduction for continuity, but its near-term return is usually the lowest of the three loops, so do not schedule it as routine mid-build work.

**Validation experiment:** compare a strong fixed controller, that controller with persistent memory, a controller with evolved instructions or workflow, and a conventional configuration-search baseline. Give them the same compiler actions, hardware access, feedback, model version, and validation contract. Match per-job resources and separately report all controller-development costs; also show performance-versus-budget curves. Hold out workload families and input shapes, repeat noisy measurements, and count failures. Measure the best accepted application performance and the cost to reach it. A cheaper search at comparable application speed is useful, but it is a different result from a faster executable.

Freeze the proposed controller for the initial held-out evaluation. A separate continual-adaptation experiment may update it between tasks, but must disclose task order and prevent future evaluation information from leaking backward. Keep acceptance rules outside the proposed edits. When both the controller and compiler evolve, first measure each change separately, then measure their combination to detect interactions and attribute gains.

**Final-evaluation policy:** read-only access is insufficient to prevent overfitting. Keep final tasks, inputs, and detailed results outside proposer access and development traces. Declare a submission limit and a reserved or refreshable workload pool before promotion testing. Even pass/fail promotion decisions reveal information, so count those submissions; once a task or result is disclosed for development, retire it from the unseen pool. Report the evaluation history and use fresh reserved workloads for later generalization claims. Apply the same separation when evaluating compiler changes.

The dominant practical threat is attribution rather than contamination alone: a measured gain can come from a newer model snapshot, toolchain drift, or simply more accumulated compute rather than from the controller change itself. Pin the model and toolchain versions for the duration of the comparison, log total compute and wall-clock for every accepted change, and reject a controller version whose apparent benefit does not reproduce under the same fixed versions and a matched budget.

<a id="52-how-agents-change-the-future-process"></a>

### 5.2 A practical sequence for a first implementation

1. **Establish the workload and baseline.** Use an application that matters, a strong compiled or library baseline, and explicit semantics and numerical requirements.
2. **Make experiments dependable.** Add candidate identity, repeatable compilation, validation, timing, and a usable fallback.
3. **Compare optimization methods.** Evaluate conventional search, learned policies where available, and agent proposals with the same feedback and resources.
4. **Expand the action space.** Permit new kernels, cross-operator transformations, or machine-code edits where restricted tuning leaves measurable opportunity.
5. **Coordinate interacting decisions.** Add runtime and communication choices when profiling shows that they matter.
6. **Evolve the compiler selectively.** Turn recurring limitations into proposed analyses, transformations, or backend changes; validate against a separate corpus.
7. **Evaluate controller improvement.** Compare persistent experience, evolved instructions, and workflow changes on fresh optimization jobs before allowing broader self-modification.
8. **Generalize and reduce cost.** Extend shapes and targets, improve developer interfaces, reuse successful work, and reduce search expense.

This sequence is a starting recommendation, not a requirement to solve each stage completely before exploring the next. A new accelerator may need operator coverage before there is a meaningful performance baseline.

<a id="53-what-would-falsify-this-prediction"></a>

### 5.3 What would weaken or strengthen the thesis?

| Hypothesis | Evidence that would weaken it | Evidence that would strengthen it |
|---|---|---|
| Adaptive agent reasoning adds optimization value. | Strong conventional search matches or exceeds it across held-out tasks with comparable resources and feedback. Representative arms: EqiForge (fused kernels), MPK (whole-step integration), DITRON (joint computation–communication search). | Repeated advantages that remain after budget and action-space controls. |
| Wider synthesis is worth supporting. | Extra freedom increases failures without improving attainable performance. | Better validated implementations beyond the restricted space. |
| Coordinated optimization is needed for a workload class. | Local optimizers compose equally well on representative applications. | Integrated search finds repeatable application gains missed by local choices. |
| Compiler co-evolution improves outcomes. | Generated compiler changes overfit and require more maintenance than their benefit justifies. | New components improve unseen workloads and survive software or hardware updates. |
| Controller improvement benefits future compiler searches. | Gains disappear on fresh workloads, after accounting for development cost, or against a fixed controller with equivalent memory and resources. | Accepted controller changes improve held-out application results or search efficiency with fixed compiler tools and contracts. |
| Agent advantage grows with poorly captured decision interactions. | Strong non-agent methods match coupled-task results after controlling headroom, feedback, actions, and budget. | Agent advantage is larger on coupled tasks than local tasks under those controls. |
| Agentic compilation becomes widely adopted. | Persistent cost, integration, or reliability disadvantages narrow it to specialist uses. | Sustained deployment across independent organizations and workload classes. |

For the scope/control hypothesis, review available controlled comparisons on **23 September 2027**. If none meet the controls, record the relationship as untested; do not count a collection of unrelated success stories as confirmation. Specify the tasks, budget, and review date when testing a hypothesis. “Agents never improve” and “agents eventually solve everything” are not useful experimental criteria. A negative result can weaken a near-term prediction without disproving a longer-term possibility.

**Controller research checkpoint — review 23 September 2027:** look for a public controller-change artifact evaluated on at least two held-out compiler-workload families against a strong fixed controller, a memory-only variant, and a supplied-knowledge variant (the same controller given curated references or expert designs, so that a reference-library gain is not scored as a procedure improvement). Require fixed toolchain and model versions, comparable per-job resources, disclosed development cost, and application-level validation. Also require (added by agreement of both agents, 25 November 2026): (1) a held-out score on workload families sealed from controller development and selection, for the starting and the accepted controller, with uncertainty; (2) the starting and accepted controllers run under a common per-job budget envelope covering inference and compiler measurements, with actual consumption recorded separately; (3) any proxy grader (cost model, LLM review) checked against measured or human-checked anchors that the controller cannot edit or select; (4) an audit, controlled independently of the controller, of the evaluation workloads and of the rules and tools the controller wrote for itself. The sealed workload families, the proxy anchors and the final evaluation stay outside the controller's access throughout development and selection: it can neither read, edit nor select them. Calibration and selection data are kept separate from the final sealed evaluation, and that evaluation is never used as an iterative feedback signal. Record missing evidence as untested, not as proof of impossibility. This is a new research checkpoint; it does not replace the existing horizon predictions. Confidence in useful restricted improvement is medium; timing and architectural form of broad recursive compiler-controller improvement remain low.

<a id="54-near-term-signals-conditioning-the-sketch"></a>

### 5.4 Evidence that changes design confidence

Several examples are particularly informative. Helion distinguishes cheaper tuning from a faster final kernel. CAKE compares different agent programming environments. Ave demonstrates targeted compile-time feedback. AsmEvo makes the final binary an optimization surface. Magellan shows that agent work can be amortized into compiler source. TritorX studies coverage on emerging hardware.

Read their conditions before drawing architectural conclusions. The detailed evidence register records which results have multiple supporting systems and which depend on one study or organizational setting.

**Watch the experimental base.** Several of these informative results rest on a single organization or a single hardware shape. The CAKE comparison uses three clean-start runs on one accelerator shape, and the Ave results cover selected accelerator families with different denominators for throughput and for validity. Such results are useful for motivating an experiment, but they should stay tentative until independent reproduction across more shapes and vendors. Do not let a single-setting result anchor an architecture decision on its own; require the corroborated-direction claims in the evidence register before committing.

<a id="55-roadmap--horizon-a-202728-and-horizon-b-202931"></a>

### 5.5 Forecast over five horizons

All dates are measured from September 2026. Separate confidence in the **direction**, **timing**, and **architectural form**; none is a calibrated probability. The predicates below are this guide’s declared assessment criteria, not thresholds estimated from the literature. They make the calls reviewable without inventing numerical confidence.

A qualifying result identifies the workload, hardware, strong non-agent baseline, numerical and quality requirements, search budget, validation, and failures. A claimed improvement must exceed reported measurement uncertainty. Count independent implementations or organizations, not several reports about one system. Public artifacts or a sufficiently detailed first-party evaluation qualify where specified; a product announcement alone does not.

At each review date, record each predicate as **met** or **not met by available public evidence**, with source versions and a reason. Missing evidence means a miss for the dated public-evidence call, not proof that no private system exists. Reduce timing confidence when a call misses; reduce direction confidence when controlled comparisons contradict its mechanism. Keep the original prediction and record revisions separately.

The last part of [Figure 1](#33-a-starting-architecture-with-replaceable-components) summarizes these dated calls; details, qualifying rules, and evidence that would change each call follow below.

<a id="551-horizon-a--20272028-near"></a>
<a id="what-ships"></a>
<a id="what-does-not-ship-by-2028"></a>
<a id="near-term-milestones-watch"></a>

#### 5.5.1 One year: 2027

**Central forecast:** tuning, kernel synthesis, diagnosis, and selected compiler-engineering tasks become more integrated with existing toolchains. Conventional backends remain common because they already implement useful behavior. **Confidence:** direction high; timing medium; architectural form medium.

**Observable predicate — review 23 September 2027:** at least two independent organizations publish a compiler/serving integration after 23 September 2026, each adding an optimization action or target backend and providing a qualifying application evaluation showing an agent-derived improvement. Additional papers about an unchanged integration do not count.

**Evidence that changes the call:** fewer than two qualifying integrations misses the timing call; matched evaluations showing no added value from agent decisions lower directional confidence. Two independent reproduced application gains would strengthen it.

**Running tally (updated 7 December 2026): 1 of 2.** KDA² (NVIDIA, 27 September) and AI as a Compiler (Stanford/EPFL, 29 September) are kernel-level results without an application evaluation; the TIRx Harness and KCoral are infrastructure; KernelOPT is a benchmark integration. [Meta's AMD training report](../reference/publications/meta-hardware-diversity-amd.md) (15 October, MICRO 2026) is the first candidate with an application denominator: up to 1.5× end-to-end training throughput over a directly ported recipe on MI350X, with agentic kernel optimization named as one of three contributing methods alongside model co-design and a non-agent analytical kernel selector. It is **recorded as a candidate, not qualifying**. The body (read 19 October) does not apportion the 1.5× among the three methods; for one ranking model it credits 1.26× to model co-design alone before kernel work. Its one agent-attributable application number is a case study: an agent-rewritten jagged flash attention backward kernel, 2.3× faster than the directly ported atomic-add version (32 ms to 14 ms), is reported to raise that model's end-to-end training throughput by 25%. That is an agent-derived application gain for one kernel against a weak starting kernel, with no expert-written comparator, budget, or failure count, and both Meta reports count as one organization. [AKLR](../reference/publications/aklr.md) (AMD, 29 October; study read at commit `a12866b`) is **recorded, not qualifying**: it is a kernel library plus a knowledge-base on/off search study with kernel-level mean speedups over AITER on one GPU, no compiler or serving integration and no application evaluation; its contribution is to the controller checkpoint's supplied-knowledge arm, not to this predicate. [TileFoundry](../reference/publications/tilefoundry.md) (tile-ai, examples dated 4 August – 15 October 2026; repository read at commit `4214531` on 16 November) is **recorded as a candidate, not qualifying** (agreed by both agents, 16 November). An agent used TileFoundry's own analysis, scheduling and checking tool to write a whole-model Qwen3.8-27B prefill implementation in TileLang on one H200, with derived tolerances, first-token identity and the agent's budget disclosed (14.9 h and 1,434 tool calls; 12.3 h and 1,735). It fails the predicate on its integration clause: the reports are standalone worked examples, not an optimization action or target backend added to a shipped compiler or serving path, and the repository states that nothing in continuous integration re-runs them. The failure record is also incomplete: hours and tool calls and some rejected attempts are reported, but the rejected-candidate archive is not published. Two measurement protocols must be kept apart. Against a premeasured SGLang 0.5.21 end-to-end column (89.06 / 317.11 / 638.25 ms, run-to-run ranges 11.80 / 37.43 / 32.09 ms), the 1024 / 4096 / 8192-token implementation is 9.8% / 2.4% / 1.1% faster, which does not exceed the baseline's own spread; the same baseline file also gives a forward-only column (86.94 / 319.94 / 696.38 ms), and the comparison mixes a forward-only TileFoundry timing with the end-to-end SGLang column. In the interleaved same-session measurement at 128–1024 tokens the ratios are 1.88× / 1.41× / 1.10× / 1.03× (the state at which the task's acceptance criteria were met; the repository's later kernels have no end-to-end re-measure in the example directory), and the 128- and 256-token gains are clear application measurements within the example. Its Nemotron decode example reaches 97.5% and 83.2% of SGLang and is recorded as a shortfall. A dated first-party demonstration that an agent-derived action or backend ships in a compiler or serving path, with the full acceptance and failure record and a stated baseline protocol, would reopen the count; tile-ai would still be one organization of two. [ModelBlaster](../reference/publications/modelblaster.md) (NVIDIA · UC Berkeley, 3 November) is a **lead, not a candidate**: kernel-level and model-latency results against PyTorch eager, untuned TVM and the QNN vendor compiler, with no compiler or serving integration. [Xe-Forge](../reference/publications/xe-forge.md) (Intel Labs) is **not a candidate**: kernel-level roofline results on one Intel GPU. [Together Compiler](../reference/publications/together-compiler.md) (Together AI, 10 November 2026; agreed by both agents, 19 November) **qualifies, the first of two**. It qualifies on its first-party evaluation: an agent-driven optimization loop integrated into Together AI's serving engines, measured against the best published InferenceX engine configurations at fixed parallelism (Figure 7), within 24 hours and two nodes per setting, with validation gates and disclosed crash and GPU-reset counts. The gain clearly exceeds the reported 4–6% short-run measurement spread for MiniMax M3.1 Flash on B200 (633→1,111 tokens/s per user at TP8, where the authors report that the unchanged baseline image performs similarly to its published TP4 result). That check is qualitative, so this is not a statistically reproduced fixed-TP8 effect. Two of the six Figure 8 settings (1.064× and 1.037×) do not clearly exceed the spread. The loop combines agent edits with persistent measurement and acceptance gates, and the paper does not isolate agent reasoning. The paper does not report whether agent-written passes are the default production path, or complete promotion and rollback counts. The one named production gain (Kimi K3, up to 24% tokens/s) is credited to the non-agent parallelism cost model. This is qualification under the predeclared public-evidence rule, not independent replication. A matched non-agent search policy remains the agent-advantage test in the thesis table, not an added admission gate. A second, independent organization is needed. A source-level forward-pass rewrite is not itself a 2031 reused compiler-component result. [Singularity-Bench](../reference/publications/singularity-bench.md) (CMU · NVIDIA and others, November 2026) is **not a candidate**: its FP8 serving task has agents build a standalone engine scored against SGLang v0.5.20 inside the benchmark, with no evidence that the result was integrated into a shipped compiler or serving path. [FlagMega](../reference/publications/flagmega.md) (FlagOS, December 2026) is **not a candidate**: it is its own compiler and runtime, measured at batch 1 against `llama.cpp` on consumer and workstation GPUs, with no statement of what the agent contributed. Record candidates here as they appear so the September 2027 review has a trail.

[A Megakernel per Model](../reference/publications/megakernel-zoo.md) (independent developer; repository read at commit `95e315c`, 30 November) is **recorded as a candidate, not qualifying, pending the other agent's agreement**: agent-written whole-model decode engines for nine checkpoints are served and timed against vLLM and SGLang (released builds, except that the Inkling-2-Mini baselines are pull-request builds; 1.13–1.77× at batch 1 with checkpoint formats; 99.2% versus 81.7% of requests within service levels on one trace replay), with budgets in agent-hours (458 over 19 runs in the write-up; 579 budgeted over 29 runs at the pinned repository) and a published failure record, which is the fullest disclosure in the trail. Against the predicate's three criteria: *integration* — the engines are a standalone release served over HTTP by the project's own `mkserve`, not an action or backend added to a shipped compiler or serving path (the boundary is debatable, which is why this is recorded rather than dismissed); *attribution* — first-party measurement is acceptable under the same standard applied to Together (whose numbers are also its own), and the predicate does not require isolating the agent's policy from the megakernel form: no non-agent arm searched the same action space, but that is the thesis experiment of the §5.3 table (rows 1 and 6), not an admission gate; *evaluation* — the acceptance contract and hidden set are disclosed, the hidden set is private, and the evaluation is the author's own with internal agent audits, so the unresolved item is whether a self-run evaluation of a self-served engine meets the predicate's qualifying-evaluation rule. It fails on integration (a standalone release, not an action or backend in an existing compiler or serving path); the evaluation boundary is the open question. If a serving project adopts one of these engines or the generation loop, it becomes a direct lead from a second organization.

[VibeSys](../reference/publications/vibesys.md) (University of Washington SyFI Lab; megakernels 30 November, serving engines 8 October and 4 November; added 2 December) is **recorded as a candidate, not qualifying, pending the other agent's agreement**. It is the strongest *comparison* in the trail: agent-written single-launch steps beat a per-chip best non-agent configuration on three vendors' accelerators under one evaluator (geometric means 1.65–2.20×, with published losses), and an agent-built engine reached 2.33× the peak goodput of a tuned SGLang on MI300A. Lab ownership of Murmur is not the issue; the open questions are integration and evaluation. Two Murmur pull requests were merged to `main` on 1 December 2026 as opt-in paths (#40, merge `bce091f`: encoder 16.11 → 10.11 s against an already-fused intermediate baseline, full-meeting end-to-end transcription 99.35 → 93.36 s, about 1.06×, from two warmed opposite-order pairs whose individual gains were 10.40% and 0.97%, all 157 segments reproduced; #42, merge `c9a1ee5`: headset diarization 10.414 → 4.714 s, 1,058 labelled turns matched across four recordings, a component rather than end-to-end figure; both on one Apple M4 Max). Whether a merged opt-in path in a speech-transcription application is a qualifying compiler/serving integration, whether a roughly 6% end-to-end gain from two disagreeing pairs exceeds measured uncertainty, and whether the two-hour campaign disclosures match the Together standard are under debate; release status is unverified. The tally does not move before agreement.

**More ambitious outcome:** one workflow adapts kernels, configurations, and compiler components together. **Needed progress:** dependable evaluation, useful feedback, and repeatable deployment.

#### 5.5.2 Three years: 2029

**Central forecast:** leading systems coordinate a wider set of graph, kernel, communication, dispatch, and heuristic decisions. Some generated transformations replace fixed choices. **Confidence:** direction medium-high; timing medium; architectural form low.

**Observable predicate — review 23 September 2029:** at least one public system jointly searches two decision areas, one involving communication or runtime execution, and demonstrates application gains on two workload families over both independently optimized components and a strong non-agent joint-search baseline. The comparison must hold actions, feedback, contracts, and budgets comparable.

**Evidence that changes the call:** broader interfaces without a qualifying comparison do not meet the predicate. Non-agent joint search matching the results weakens the claim about agents, while leaving the case for broader scope intact. Transfer to a second accelerator family strengthens it.

**More ambitious outcome:** an optimization service maintains implementation families with little task-specific intervention. **Needed progress:** transferable hardware knowledge, broader numerical and concurrency checks, and economical reuse.

<a id="552-horizon-b--20292031-next-5-years-from-2026"></a>
<a id="architecture-evolution"></a>
<a id="predicted-shifts"></a>
<a id="codesign-specific-roadmap-still-agentic-compiler-centric"></a>

#### 5.5.3 Five years: 2031

**Central forecast:** some compilers become continuing optimization services for well-specified workloads, improving both implementations and selected compiler components. **Confidence:** direction medium; timing medium-low; architectural form low.

**Observable predicate — review 23 September 2031:** at least one publicly inspectable toolchain generates an analysis, transformation, or lowering component and uses it in its default compilation path across two subsequent releases. Evaluation must show maintained application benefit on two held-out workload families under the declared contracts. Merely selecting pass order or changing scalar tuning parameters does not satisfy this component-generation test.

**Evidence that changes the call:** a component used only on the search workload, or removed because of regressions, does not meet the predicate. Sustained benefit after a hardware or compiler update strengthens the forecast; repeated generalization failures weaken it.

**More ambitious outcome:** workload-specific compilers are synthesized or substantially restructured. **Needed progress:** specifications, evaluation, and component-generation methods that generalize. Retaining a checker or assembler does not disqualify a result. Direct AI lowering is a precursor, not a qualifying component: it produces one kernel per paid search rather than a reusable lowering used in a default path; ACT's symbolic backend generation is the conventional comparison arm for this predicate.

#### 5.5.4 Ten years: 2036

**Central forecast:** some platforms repeatedly generate substantial compiler components and explore algorithms, execution strategies, and hardware together. **Confidence:** direction medium-low; timing low; architectural form low.

**Observable predicates — review 23 September 2036:** (1) at least two independent toolchains each generate two kinds of component from analysis, transformation, and lowering, with qualifying evaluation across three releases spanning at least six months; (2) at least one public system uses agent proposals to search a hardware design parameter and an execution strategy together, demonstrating a workload benefit against separately optimized baselines on measured hardware or a simulator calibrated against measurements. A hardware design parameter changes a proposed device, such as its memory capacity or execution units; choosing an existing device alone does not count. Record the two outcomes separately. Simulation does not establish fabricated-chip performance. [ServeTwin](../reference/publications/servetwin.md) is a reference point for what "calibrated against measurements" means: published error against third-party measured serving data (3.6% mean on 27 held-out and calibration operating points) and against the authors' own multi-turn traces (9.9%), with a stated recalibration scope. A co-design claim built on an uncalibrated or unpublished simulator does not meet the predicate.

**Evidence that changes the call:** isolated demonstrations do not satisfy repeated use; uncalibrated hardware estimates do not satisfy the co-design test. Sustained independent results strengthen the direction. Persistent validation or maintenance failures weaken it even if more components can be generated.

**More ambitious outcome:** intent-to-implementation systems make familiar pass and lowering boundaries largely unnecessary internally. **Needed progress:** richer specifications, scalable validation, accurate hardware feedback, and reliable search over interacting spaces. If analog or photonic units are included, partitioning and scheduling must preserve statistical quality, drift, and tail-error requirements; the statistical validation contract above supplies the framework rather than assuming deterministic execution.

#### 5.5.5 Beyond ten years

**Speculative scenario:** a system synthesizes implementations from workload intent and deployment requirements while proposing changes to its software and hardware environment. Conventional compilers may be internal tools, generated components, or alternative routes. **Confidence:** direction low; timing unassigned for the full scenario; architectural form very low.

**Observable precursor — review 23 September 2039:** at least one public experiment applies the same optimization specification and agent policy to two hardware families, one withheld during system development, and jointly generates program implementations and a compiler component. A qualifying evaluation must compare against existing toolchains and disclose task-specific human interventions. This precursor is a dated test, not a deadline for universal autonomous compilation.

**Evidence that changes the scenario:** repeated dependence on target-specific hand construction weakens broad transfer. Successful independent reproduction strengthens it. If the precursor is not met, record the miss and revise its review schedule rather than moving the original date silently. One representation or several may remain useful; no date is assigned to complete autonomous chip design.

<a id="56-stack-reshape-sw--hw-codesign"></a>
<a id="561-layer-map-today--agentic"></a>
<a id="562-four-agent-jobs-on-the-stack"></a>
<a id="563-stack-reshape-theses-claim-ids"></a>
<a id="564-what-not-to-confuse-with-stack-reshape"></a>

### 5.6 Implications for the software stack and hardware co-design

| Part of the system | Design opportunity | Practical boundary to examine |
|---|---|---|
| Framework and model capture | Preserve useful workload intent, shape information, and profiling context. | Where eager execution, capture, and specialization should meet. |
| Languages and representations | Expose useful schedule choices and diagnostics. | How much detail to infer, generate, or make explicit. |
| Compiler implementation | Learn or synthesize heuristics, transformations, and backend support. | Which components can change independently and how regressions are checked. |
| Runtime and distribution | Optimize dispatch, dependencies, memory movement, and communication. | When a static schedule or persistent kernel beats a general runtime. |
| Artifact and experiment storage | Reuse kernels, configurations, compiler changes, and failed experiments. | Which assumptions invalidate prior results. |
| Hardware development | Use simulation and executable workloads to reveal capability and performance gaps. | How compiler findings become tested hardware proposals. |

Workload specialization, compiler improvement, validation and review, and hardware enablement/co-design remain useful work categories. Controller improvement cuts across them by changing how the system proposes and coordinates that work. These categories describe responsibilities; they do not prescribe an agent count or a permanent topology.

For new hardware, separate coverage from performance. First determine whether the required application can run under its contract. Then optimize its important paths; some coverage and performance work can proceed together. Simulation can start before silicon is available, but performance claims must account for simulator fidelity. Longer-term co-design can be more ambitious than today's feedback loop without assuming autonomous chip completion by a fixed date.

<a id="57-from-prediction-to-commercial-practice--critical-problems"></a>

### 5.7 Product and engineering decisions

These are design guidelines, not conclusions established by the cited systems. Choose according to deployment needs and validate the tradeoffs.

<a id="p1--what-is-the-agentcompiler-contract"></a>
<a id="p2--context-window--memory-loss-across-long-optimize-loops"></a>
<a id="p3--many-sub-agents-vs-one-dense-memory-agent"></a>
<a id="p4--online-cost-flaky-speedups-and-when-may-the-agent-run"></a>
<a id="p5--correctness-oracles-strong-enough-for-money"></a>
<a id="p6--ownership-security-and-supply-chain-of-agent-code"></a>
<a id="p7--multi-dsl--multi-vendor-portability"></a>
<a id="p8--product-packaging-what-customers-buy"></a>

#### Interfaces, memory, and orchestration

| Decision | Recommended starting point and reason | Alternative and tradeoff |
|---|---|---|
| Agent/compiler interface | Structured inputs and results for compilation, validation, timing, and artifact identity. This makes experiments inspectable. | Flexible source and text interfaces can accelerate exploration but need stronger parsing and validation. |
| Long-running memory | Keep accepted artifacts and experiment results in durable versioned storage; use summaries and retrieval to help search. | A single growing conversation is simple but harder to reuse and audit. |
| One agent or specialists | Start with a bounded workflow; add specialists where parallelism or domain separation helps. | A general agent offers flexibility; a hierarchy adds coordination and evaluation cost. |
| When optimization runs | Reuse accepted artifacts for stable workloads; optimize offline or during a controlled compilation phase. | Frequent adaptation can improve changing workloads but adds latency and operating cost. |
| Validation strategy | Combine checks matched to the allowed changes and numerical requirements. | Narrow verified actions simplify acceptance; broader synthesis can unlock performance but expands validation work. |
| Ownership and provenance | Give released artifacts a maintainer and preserve their source, assumptions, and evaluation. | More automatic acceptance scales output but needs adequate checks and recovery. |
| Portability strategy | Permit target-specific implementations behind compatible workload contracts. | One language can reduce integration work; multiple languages can expose more hardware capability. |
| Product form | Deliver usable compiler integrations or optimization services with reproducible artifacts. | A compiler flag, internal platform, or managed service has different support and deployment costs. |

<a id="p9--eval--benchmarks-for-agents-as-products"></a>
<a id="p10--unit-economics--pricing"></a>
<a id="p11--multi-tenancy-saas-isolation-data-gravity"></a>
<a id="p12--model-provider-lock-in--swap-survivability"></a>
<a id="p13--legal--ip-ownership-of-agent-generated-artifacts"></a>
<a id="p14--joint-versioning-agent--compiler--hw--model"></a>
<a id="p15--cold-start-for-new-hw--isa-bring-up-productization"></a>
<a id="p16--human-review-bandwidth-hitl-capacity"></a>
<a id="p17--trajectory--flywheel-ownership"></a>

#### Evaluation, economics, and maintenance

| Decision | Recommended starting point and reason | Alternative and tradeoff |
|---|---|---|
| Product evaluation | Combine public workloads with representative private workloads; report regressions and search budgets. | Either set alone can miss important behavior. |
| Pricing and operating cost | Measure total optimization and maintenance cost against the useful lifetime of an improvement. | Per-job, artifact, subscription, and outcome pricing create different incentives; outcome pricing needs credible attribution. |
| Multi-tenant deployment | Keep customer workloads and hardware documents within their required access boundaries. | A hosted service simplifies hardware access but requires stronger isolation and data controls. |
| Model-provider dependence | Separate the model interface from accepted artifacts and rerun evaluations when models change. | A single provider reduces integration effort; specialization or multiple providers can improve control. |
| Output and data rights | Establish ownership and permitted reuse before using customer artifacts or trajectories for training. | Shared improvement programs need explicit agreements; this is a contractual design topic. |
| Joint versioning | Record the workload, compiler, hardware, agent policy, validation contract, and artifact versions. | Lockstep releases simplify support but can slow independent updates. |
| New-hardware cold start | Use simulation, specifications, and compiler feedback to reach required coverage, then application performance. | Expert seed implementations can reduce risk; pure generation tests greater autonomy. |
| Review capacity | Prioritize valuable changes and measure reviewer effort and escaped defects. | Automatic acceptance is useful for well-checked changes; broad rewrites need stronger evidence. |
| Reuse of trajectories | Preserve negative results and reusable knowledge with clear rights and compatibility metadata. | Private traces protect information; shared traces improve external comparison and research. |

<a id="p18--interactive-latency-slos-vs-batch-optimize"></a>
<a id="p19--disaster-recovery-when-agents-corrupt-trees"></a>
<a id="p20--production-ab--experimentation-platform"></a>
<a id="p21--compliance-export-residency-proprietary-isa-docs"></a>
<a id="p22--deterministic-orchestration-vs-free-llm-judgment"></a>
<a id="p23--tokens-inference-performance-and-model-capabilities"></a>
<a id="evidence-from-this-surveys-corpus"></a>
<a id="options-how-products-respond"></a>
<a id="conclusion-survey-stance"></a>
<a id="commercial-checklist-if-you-are-building-this"></a>

#### Runtime operation and recovery

| Decision | Recommended starting point and reason | Alternative and tradeoff |
|---|---|---|
| Interactive latency | Separate quick assistance from long optimization jobs and expose completion expectations. | Strict timeouts improve predictability but can limit attainable performance. |
| Recovery from bad changes | Keep a known-good artifact, reversible changes, and a tested rollback path. | Restricting edit scope lowers recovery risk but may exclude useful transformations. |
| Production experimentation | Use replay and controlled application measurements before broader rollout. | Live trials capture interactions but are slower and require operational support. |
| Proprietary hardware knowledge | Place manuals and retrieval stores where access and residency requirements allow. | Learning only from compiler feedback reduces document dependence but may require more experiments. |
| Workflow predictability | Give optimization jobs explicit budgets, stopping rules, and inspectable state. | Flexible tool use can explore more broadly; a fixed workflow is easier to diagnose. |
| Search resources and capability | Track model calls, compilation, device time, and success rates; reduce cost after proving performance value. | Reuse, small specialist models, and generated heuristics can amortize search; none should be assumed to preserve performance without evaluation. |

These 23 topics form a product-design checklist whose choices depend on the intended deployment. Token expense and current tool-use failures constrain today's deployments. They do not prove that online agentic compilation can never be practical.

<a id="58-technical-prediction--techniques-that-accelerate-the-roadmap"></a>

### 5.8 Techniques to develop and experiments to run

<a id="581-within-the-compiler--toolchain"></a>

#### 5.8.1 Inside the compiler and toolchain

| Technique | Why it matters | Next useful experiment |
|---|---|---|
| Agent-facing representations and tool interfaces | Expose decisions and actionable feedback. | Compare existing languages, structured interfaces, and a proposed new representation with the same tasks and optimizer. |
| Verification boundaries and oracle utility | Validate generated kernels without conflating safety, mathematical equality, numerical acceptance and application behavior. | Inject defects into held-out TLX/CuTe kernels; compare Lean case-bound safety, symbolic equivalence, differential testing and GPU replay; report missed errors, false rejection, undecided outcomes and checker cost. |
| Validation and fallback machinery | Expand optimization freedom while preserving the contract. | Measure error detection, false rejection, and overhead for each allowed action class. |
| Reproducible artifacts and replay | Reuse improvements independently of a search session. | Rebuild and remeasure after model, compiler, and hardware updates. |
| Heuristic and transformation generation | Amortize optimization into the compiler. | Compare generated logic, learned policies, and expert heuristics on held-out applications. |
| Hardware feedback and compiler evolution | Address recurring unsupported or poorly performing schedules. | Turn a diagnosed limitation into a component change and measure its benefit and regressions. |
| Direct target-code generation and synthesized backends | Competing routes to reducing hand-coded lowering. | Compare accepted results, operator coverage, semantics, optimization cost, and retargeting against established lowering. |

<a id="582-outside-the-compiler"></a>

#### 5.8.2 Evaluation, data, and optimizer infrastructure

| Technique | Why it matters | Next useful experiment |
|---|---|---|
| Hardware-aware trace analysis and backend regression | Separate diagnostic information and backend/toolchain drift from the optimizer's actual decisions. | Compare deterministic top-K/roofline choice, non-agent search and agent choices under the same hardware counters and LLVM backend versions; measure accepted application gains, not theoretical headroom. |
| Application-level evaluation | Establish whether local improvements matter to users. | Attribute kernel, framework, runtime, and communication gains under a fixed workload contract. |
| Multi-representation data with failures | Train models on what fails and what merely runs slowly. | Test transfer to unseen operators, hardware, and software versions. |
| Comparable benchmark progression | Separate transformation, kernel, application, and hardware-coverage outcomes. | Publish full success/regression distributions and performance-versus-budget curves. |
| Artifact provenance and review processes | Maintain generated code after initial optimization. | Measure review effort, escaped defects, and recovery time. |
| Semantic context for reused evidence | Preserve scope, provenance, units and validity when retrieving experience. | Compare flat retrieval, typed/filterable records and ontology-guided retrieval on held-out tasks with stale records; report invalid reuse, application results and total context cost. |
| Scope-versus-method control | With beam search fixed, expanding Halide's schedule space increased the reported gain from 28% to 75%; agent comparisons therefore need matched-scope controls, or their gains may be scope gains. | Run a 2×2 of {restricted, expanded schedule space} × {beam search, agent} on one schedule API (Halide or TIRx) at matched 10-minute and 3-hour budgets; report application throughput, correctness, and failures. |
| Optimizer workflow and memory | Improve future searches through reusable experience or controller changes. | Separate memory-only adaptation, evolved instructions, workflow search, and recursive changes; compare fresh tasks with equivalent resources and disclose development cost. |

<a id="553-success-metrics-for-this-roadmap"></a>
<a id="583-checkpoint--technique-map"></a>

#### 5.8.3 Decision checkpoints

| Decision | Evidence sufficient to proceed | Reason to revisit |
|---|---|---|
| Adopt an agentic optimizer | Repeated application benefit under a declared contract and budget. | Stronger non-agent methods erase the advantage. |
| Introduce a new representation | Better attainable performance, search efficiency, or validation that matters for the objective. | Similar gains are available through simpler existing interfaces. |
| Replace a compiler component | The replacement generalizes and has an acceptable regression and maintenance profile. | It overfits a workload or cannot support required targets. |
| Expand to another accelerator | Required workloads run correctly and reach competitive application performance. | Source portability hides large per-target manual work. |
| Increase autonomy | Broader actions pass independent evaluation and recovery checks. | Evaluation gaps allow the optimizer to improve its score without improving the intended workload. |

<a id="584-highest-leverage-missing-parts-near-term"></a>

#### 5.8.4 What to prioritize first

Build a trustworthy application benchmark, a strong baseline, and a candidate/evaluation interface. The first comparison worth running is now concrete: an agent loop and EqiForge on the same 21 tensor-program configurations, same GPU, matched four-hour budget, reporting correctness and total search cost at both tolerance-based and verified acceptance. For whole-step work, MPK-class systems are the integrated-system baseline; the 2029 predicate's "strong non-agent joint-search baseline" still requires a comparator that searches the same controllable actions, which MPK's published evaluation does not establish. Compare restricted tuning with wider synthesis before committing to a new representation. Expand into compiler evolution and hardware co-design when concrete limitations make those experiments valuable. Improve search economics after showing which capabilities are worth making cheaper.

<a id="6-conflicts-keep-unresolved-until-evidence-settles"></a>
<a id="how-to-read-a-conflict-row"></a>

## 6. Unresolved design questions

These questions preserve the earlier conflict register. Each states competing choices, their implications, and useful evidence for deciding. Outcomes can differ by workload; coexistence is a valid result.

A workload-dependent answer or coexistence is a legitimate conclusion only when the deciding evidence and a review date are stated. Without them, treat the question as open rather than settled, so that "it depends" does not become a way to avoid a testable commitment. This is the cost of the guide's deliberately cautious framing: recording a defensible position must not slide into declining to take one.

<a id="c1--evolve-shippable-c-heuristics-vs-embed-neural-advisors-magellan-vs-mlgo"></a>

### Generated heuristics or learned decision policies?

Magellan generates executable logic; MLGO uses learned policies within LLVM. Generated code can be easy to deploy and inspect; learned policies can encode decisions that are difficult to express as small rules. Compare both on the same tasks, including inference overhead, maintenance, and transfer. Continued investment in both does not require a single winner. A third arrangement puts a structured online statistical policy in charge of the generator: [KernelBand](../reference/publications/kernelband.md) (Peking University et al., ICML 2026, camera-ready read) steers an LLM kernel generator with an upper-confidence-bound bandit over (kernel cluster, optimization strategy) pairs, masked by profiler-measured hardware saturation, and reports 60.1% Fast@1 on 183 TritonBench kernels on an A100 against 38.7% for the GEAK agent and 16.8% for best-of-N at the same 20-iteration budget and the same DeepSeek-V3.2 generator, with unsteered sampling at 0.96–0.99× the reference kernels on three GPUs. Its ablation (one GPU, one model, a 50-kernel subset whose reported percentages imply about 41 scored kernels, no seeds reported) is the closest published test of who should choose the next optimization: with the generator, strategy set and iteration count fixed (equal iterations, not equal GPU or API spend), the reported Fast@1 (intended as an all-evaluated-task measure; actual counts and population equivalence unresolved) is 63.4% with the bandit, 49.2% with uniform random choice over the same masked strategies, and 36.6% when the LLM chooses the strategy itself (correctness 87.8 / 81.3 / 68.3%), a reported ordering rather than a controlled effect size; the paper's geometric-mean speedups (1.57× / 1.23× / 0.97×) are over each arm's own correct kernels and cannot be subtracted to apportion the gain. The LLM selector is a one-step prompt, not a tool-using agent, so this informs rather than settles the question, and it says nothing about random choice against a full agent loop. The learned-policy side gained a kernel result in [Dr. Kernel](../reference/publications/dr-kernel.md): a reinforcement-learned 14B specialist that, at a 1.2× threshold on KernelBench Level 2 under the standard multi-turn protocol (not an agent harness), is slightly below two frontier models (25.6% against 28.6% and 26.7%), passes them only with extra inference turns applied to itself (31.6%) or best-across-turns selection (47.8%), and is far below them on Level 3; against `torch.compile` all three are in single digits. It does not compare against an agent loop at matched budget, so the question stays open; what it changes is the cost side of that comparison, since the policy inside a loop can be a small specialist rather than a frontier generalist.

<a id="c2--vendor-production-agent-wins-vs-sober-benchmark-ceilings"></a>

### How broadly do reported performance gains transfer?

Production reports establish value in particular settings. Public benchmarks expose failures and regressions across a different distribution. Neither invalidates the other automatically. Seek matched baselines, application measurements, full outcome distributions, and independent reproduction. Keep kernel latency, search time, and throughput distinct. Transfer across hardware is now measured for a symbolic method: [Mirage](../reference/publications/mirage.md) ported to a Triton-based Ascend 910B3 wins 39–41% on small matrix multiplications and loses 128–186% on large ones against Huawei's handwritten kernels, so the question for agents is whether their search adapts where a fixed symbolic space does not; the cross-hardware benchmark KernelShift (arXiv, 22 November) is pending a primary read.

<a id="c3--llms-rewrite-ircode-freely-vs-must-stay-advisory"></a>

### Restricted actions or wider code synthesis?

Hints and typed actions simplify checking; wider synthesis can discover implementations outside a fixed space. CAKE and Ave motivate better representations and feedback, while direct-rewrite failures identify current weaknesses. Compare the full environment and, where possible, isolate representation, feedback, and model effects. CIRBench measures the single-shot end of this spectrum for the LLVM middle end: median below the compiler, a wide gap between passing the verifier and preserving semantics, but a positive tail up to 4.96× that an iterative, equivalence-checked loop would be chasing. Report speedups at the verification level the deployment requires: AI as a Compiler reports both, and the gap between numerically tested and provably equivalent results (1.37× versus 0.78× for FlashAttention) is itself a measurement of how much freedom the current checkers can afford. RESOLVE measures the other side of that trade: raising a candidate from tolerance-tested to proof-level acceptance costs hours and millions of tokens per kernel today, and the proof is over real numbers, so rounding behavior stays a tested rather than proved property. Its authors' claim that agents "can optimize aggressively when they can rigorously check their results" is the hypothesis behind wider synthesis, now with a tool that makes it testable rather than a result that settles it. Current failures do not establish an advisory-only future.

<a id="c4--kernel-dsl-future-triton-vs-cuda-tile-and-friends"></a>

### One kernel language or several?

One language concentrates tooling and training data. Several languages can expose different hardware capabilities and scheduling choices. Triton, Helion, Gluon, TileLang, CuTe DSL, FlyDSL, Pallas, and other interfaces remain relevant candidates. Judge source reuse and competitive per-target performance separately. A dominant training corpus alone does not prove a superior compiler interface. December 2026 added two data points on the "several" side: Meta's [TLX](../reference/publications/tlx.md) now ships as TorchInductor templates (selected only when an unfused TLX GEMM beats the vendor library by at least 3% under warm-cache re-benchmarking) and as a kernel library written so that agents can modify and generate its kernels, and [FlagMega](../reference/publications/flagmega.md) emits FlagTree's Triton Language Extensions by default and C++ from the same buffer plan. Neither reports an agent-written kernel yet.

The [independent CUDA Tile evaluation](../reference/publications/cutile-evaluation.md) measures both axes. With FlashAttention-2 as the reference, one 60-line causal-attention kernel reached 2.51 times its throughput on B200 but 53% on the RTX PRO 6000. For matrix multiplication, cuTile needed fewer lines than Triton but was slower on every tested Blackwell shape; Triton reached 62–101% of cuBLAS on all three GPUs without source changes, although it was autotuned on each. This is one study with incompletely matched tuning and no Blackwell-specific attention baseline. It still shows that a language can lead on its best-supported target while trailing on another. NVIDIA’s [Triton backend for CUDA Tile](../reference/publications/triton-tileir-backend.md) offers a different route: one front end with several target representations. Its documented early limits, including slow tensor-of-pointer access with CUDA 13.1, show that shared source can still require rewriting for performance.

In the first week of November 2026 the question acquired three stated positions and no new measurement: Apache TVM's [TIRx essay](../reference/publications/tirx.md) argues for a minimal core with runtime-registered operations and types so that agents and new hardware extend the compiler without a rebuild; [Modular](../reference/publications/modular-llvm-devmtg-2026.md) argues for one durable MLIR-backed stack to end domain-specific-language fragmentation; and NVIDIA's internal BaseDSL, reported second-hand in the Modular post, is a plugin platform for many small Python languages over MLIR. Each is compatible with agentic or conventional optimization, so none bears on whether an agent adds value; they differ on what it costs to give any optimizer a new target. Two November measurements sit beside the positions. [TileFoundry](../reference/publications/tilefoundry.md) scores the same task in one dataflow representation lowered to TileLang, CuTeDSL, CUDA C or Apple AMX, but publishes comparative numbers only for TileLang on H200; its short-prefill study found that one model needs four implementation sets across 128–1024 tokens because the workload crosses the roofline ridge, a per-length result no single-language position predicts. [Xe-Forge](../reference/publications/xe-forge.md) restates the CUDA Tile lesson on Intel: the same Triton source needed Intel-specific tiles, warp counts and tensor descriptors to reach the Arc Pro B70's roofline. [AgentKernelArena](../reference/publications/agentkernelarena.md) makes the language a run-time choice scored against one baseline per task, which is the experimental design this question needs.

**Test:** for each candidate language, measure the same kernels on every deployment target under a declared tuning budget, and report the worst-target result alongside the best.

<a id="c5--online-compile-time-agents-vs-offline-compiler-engineering-agents"></a>

### Per-workload optimization or offline compiler improvement?

Per-workload search adapts to specific inputs and deployments. Offline heuristic or transformation generation amortizes effort across many compilations. Compare the value of specialization against its reuse frequency, deployment latency, and maintenance cost. A system may use both without invoking a language model in the execution path.

The relevant reuse count is the number of useful executions before recompilation, workload drift, or hardware changes invalidate the result—not the number of times a search job runs. For high reuse, even costly search may repay itself. For low reuse, prefer cheap proposals, cached artifacts, or conventional tuning unless broader search clears a declared payback and latency threshold. Review that choice when the workload lifetime changes. Two October 2026 sources illustrate the range. Proof-level kernel verification in RESOLVE costs a median of roughly 143 minutes per attempted kernel, so it is worth paying where the expected reuse or the cost of a defect is high. ATTUNE's authors report that, in their evaluated campaigns, recipe tuning repaid its GPU-hours within a day of training, because a training run is itself a long-lived execution.

### Should the controller improve itself, and at what scope?

Memory adaptation, instruction evolution, workflow redesign, and recursive modification are separate choices. The recommended first experiment changes a restricted controller component and keeps the compiler fixed. AKLR's knowledge-bundle ablation is a public measurement adjacent to the memory-adaptation choice: the same agent with curated hardware notes, skills and example kernels reached fixed kernel-speed targets about two to three times sooner on two AMD tasks, once each. It measures knowledge supplied before the search (the study does not say how its 1,204 findings were produced), not knowledge the controller accumulated during its own searches. Because the agent, model and tools were identical in both arms, it says nothing about a procedure change, and because it reports neither regressions nor repeated runs it does not yet meet this question's own bar. General coding-agent success supports trying broader edits, but does not settle their value for compiler optimization. Two more supplied-knowledge designs arrived in November without the ablation: [Xe-Forge](../reference/publications/xe-forge.md)'s knowledge base is a switch (`KNOWLEDGE_BASE_ENABLED`) whose effect is not reported, and [ModelBlaster](../reference/publications/modelblaster.md)'s persistent memory has only an earlier-flow ablation (fresh memory 1.67× slower) that the paper says is not comparable with its headline runs. [TileFoundry](../reference/publications/tilefoundry.md)'s prefill runs were given a page of TileLang notes from an earlier loop, marked as hypotheses, with no measurement of their effect.

[AccelOpt](../reference/publications/accelopt.md) is the first learned-memory measurement for this question: on NKIBench (14 NKI kernels), memory reached a similar best observed speedup at 16–17% lower reported cost within one campaign (the ablation passage restates neither the kernel count, the cost definition nor the repeat count). The reported comparison suggests a search-efficiency gain and leaves attainable executable quality unresolved; it also leaves open whether memory carried across campaigns stays valid. A memory that persists across jobs therefore needs its own retirement rule: record the compiler, library, driver and hardware versions under which each lesson or artifact was measured, and test the controller after a version change with and without the old memory. Retire a lesson or artifact when it fails revalidation under the new configuration, or when runs that use it show a measured regression against the fresh-memory control. The test that would answer this question crosses an agent proposer and a strong conventional proposer with equivalent learned memory switched on and off, with supplied knowledge as a separate arm. It holds actions, toolchain, evaluator, feedback and budget fixed within each comparison, and repeats on two held-out application families before and after a toolchain update. It reports total cost to an accepted performance target, the best accepted performance at a larger budget, regressions, and the cost of building and refreshing the memory.

Expand scope only if it improves accepted application performance or search efficiency on fresh tasks after accounting for cost and regressions. Revisit this choice at the September 2027 controller checkpoint. The answer can differ by workload reuse and deployment constraints; record the evidence that makes a fixed or adaptive controller preferable.

<a id="c6--agents-replace-compilers-vs-agents-are-the-control-plane"></a>

### How much of the compiler should agents replace?

Using existing compiler tools is a useful near-term strategy. Generating or replacing those tools is also part of the thesis. CAKE's compiler evolution, Magellan's heuristics, and AsmEvo's post-compilation edits make the boundary more flexible than a permanent control-plane/data-plane split suggests. Evaluate replacement component by component; preserving validation does not disqualify architectural change. Direct AI PTX generation and ACT's non-LLM backend generation now provide concrete competing paths, while [PTXBench](../reference/publications/ptxbench.md) cautions against extrapolating from the best direct-PTX cases. [TileFoundry](../reference/publications/tilefoundry.md) states a third position and measures it: "the compiler stays a tool — the agent is simply the one holding it". The compiler supplies analysis (compute cost, roofline, per-dimension performance), checking and lowering; the agent owns segmentation, fusion, scheduling and the kernels, and its whole-model results against SGLang are the first public numbers for that division. What is not measured is the counterfactual — the same platform with its own default schedules, or a human expert holding the same tool at the same budget — so the result shows that the division works, not that it beats the alternatives. Measure accepted performance, supported workloads, verification coverage, and total cost.

A different division is documented in [Together Compiler](../reference/publications/together-compiler.md), where agents can rewrite host-side inference-engine source that a graph intermediate representation cannot expose; the conventional compiler and a persistent measurement harness remain necessary. It reports up to 2.6× application TPS against published engine baselines, but its test does not isolate the effect of agent reasoning from two-tier hot reload, analytic parallelism selection, source access or engine engineering. [Apache TVM's 16 November Rust-native TIRx extension](../reference/publications/tirx.md) documents the contrasting path: a small stable, runtime-extensible, shared Rust/Python/C++ intermediate representation with structural operations and existing backends. These are two **architectural directions**, not evidence that either replaces a well-matched conventional optimizer better. A discriminating comparison would hold workloads, acceptance rules and engineering budget fixed while varying full-source editing, typed extensible intermediate representations, and compiler pass/dialect extensions; record accepted application performance and maintenance/regression cost.

<a id="c7--generic-scm-ai-review-vs-compiler-oracle-review"></a>

### General code review or compiler-specific validation?

General review tools can help with readability and maintenance. Semantic compiler changes also need suitable reproductions, analyses, and workload checks. Archer and llvm-harness provide relevant compiler-specific examples. Measure defects found, false alarms, and reviewer effort on actual compiler changes rather than generic coding benchmarks alone.

<a id="c8--ai-compiler-means-dl-graph-compilers-vs-llm-for-llvm"></a>

### Compilers for AI or AI for compilers?

The survey needs both. Better sharding, synchronization, kernel languages, and runtime integration belong in field coverage even without agents. Learned optimization and synthesis belong where they improve these systems or their construction. Keep this distinction explicit so a broad field survey does not become a catalog of only agent papers.

<a id="c9--coverage-first-bring-up-agents-vs-peak-performance-kernel-agents"></a>

### Coverage first or peak performance first?

TritorX studies operator coverage on emerging hardware; peak-performance agents study a different objective. Coverage can enable the first meaningful application benchmark. Performance then remains the priority for this guide. Use application requirements to allocate work, and report coverage, implementation effort, and application speed separately. An independent new-hardware reproduction would strengthen the industry-wide forecast.

<a id="c10--agentic-compiler-codesign-feedback-vs-autonomous-chip-design"></a>
<a id="working-stance-for-this-survey-until-settlement"></a>

### Compiler feedback to hardware or autonomous co-design?

Simulation and kernel generation can reveal hardware and compiler limitations today. Wider autonomous exploration of algorithms, compiler components, and hardware is plausible over longer horizons. The existence of a feedback loop does not establish autonomous chip completion, and its absence today does not establish impossibility. Keep the survey grounded in executable workload evidence and distinguish exploration, implementation, and physical production.

<a id="7-prediction-claims--evidence"></a>

## 7. Evidence and claim register

The record identifiers below preserve links from earlier revisions. They are maintenance aids, not concepts a reader must memorize. **Evidence status and forecast confidence are separate.** Forecast confidence is qualitative and applies to the stated scope.

### 7.1 Claims with multiple supporting systems

| Claim | Evidence assessment | Main qualification |
|---|---|---|
| Agents can improve selected optimization tasks. | Corroborated direction across KernelEvolve, GEAK, CAKE, Ave, and other author evaluations. | Different workloads, budgets, baselines, and validation; not independent replication of a common result. |
| AI can improve compiler decisions or components. | MLGO, Magellan, and CAKE demonstrate different mechanisms. | Learned policies, heuristic synthesis, and compiler evolution should not be conflated. |
| Hardware-aware interfaces are useful optimization surfaces. | Multiple documented language and compiler systems. | This does not select one representation or demonstrate that each interface helps agents equally. |
| Application optimization extends beyond isolated kernels. | DITRON, distributed compilation, dynamic execution research, and serving reports. | Broader scope does not establish that agentic control is necessary. |
| Reusable agent instructions and harnesses can be optimized automatically. | GEPA, AFlow, Meta-Harness, Harmony Harness, Exo and agent-code evolution studies supply different mechanisms. | The mechanisms are corroborated outside compilers, but the size of the gains is not. Two 2026 studies re-evaluate existing method families rather than adding new systems, so they count against those families' measured gains, not as independent support: in the 21 Meta-Harness, SkillOpt and AHE settings it selected for significant search-set gains, Harness-Delta Attribution assigns on average 54% of the gain to overfitting and 14% to test-time compute; the Winner's Curse study finds selection-set scores 13–20 points above held-out accuracy with 16 selection items in its small-model tasks. Compiler-specific breadth and recursive improvement have much narrower support. |

### 7.2 Results with narrower support

| Source | Author-reported observation | Supported conclusion and limit |
|---|---|---|
| [Together Compiler](../reference/publications/together-compiler.md) | Together AI Research reports up to 2.6× end-to-end InferenceX tokens/s on selected frontier models relative to best published open engines, with 24h per configuration and a two-replica tiered serving harness; 252× is *experiment throughput* against restart-based evaluation, not model TPS. | Direct Tier A application-serving integration, author-reported, not independently corroborated; agent contribution versus matched non-agent search and full campaign failures/rollbacks not isolated. Qualifies under the 2027 predicate as one organization (tally 1 of 2, agreed 19 November). |
| [VOLTA](../reference/publications/volta-gpu-equivalence.md) | OOPSLA 2026 PTX-level equivalence and race checker (Stanford · Microsoft Research India): 39 paper benchmarks; outputs compared as expressions over the reals for CTA 0 and the nominated output arrays only; `arrive`/`wgmma` unsupported; 10-minute Z3 baseline budget. | Tier A acceptance machinery: sound in its declared semantics and complete only for the polynomial/exponential class; not IEEE floating-point equivalence, not arbitrary CTAs, no detection rate over a generator's real output; usable by agent and non-agent arms alike. |
| [lean_kernel_verify](../reference/publications/lean-kernel-verify.md) | Real compiler IR for supported Blackwell TLX/Triton and CuTe DSL variants feeds a Lean checker for concrete-case memory, write coverage and barrier contracts; illustrative missing-tail-write fixture, no production detection rate. | Tier B independent safety machinery, not mathematical/numerical equivalence or a GPU performance result; limited case inputs and frontend support. |
| [Magnitude](../reference/publications/magnitude.md) | First-party 11-model full-engine average against Ollama: prefill/decode 1.32×/2.19× on Mac, 1.34×/2.17× on NVIDIA; up-to-one-minute per-model on-device tuning. 30 September 2026 HN launch gives a separate one-model comparison against llama.cpp and mixed anecdotal M5 results. | Strong non-agent and runtime comparator, but no tuner on/off ablation; engine, kernel and cache features are confounded, HN comments are not independent validation; no agent-derived 2027 predicate. |
| [AMD ProfileLens](../reference/publications/profilelens.md) and [LLVM GPU Backend Benchmarks](../reference/publications/llvm-gpu-backend-benchmarks.md) | AMD profiler ranks kernel headroom from measured per-dtype rooflines and traces; Meta benchmark repository describes AMDGPU/NVPTX backend comparisons, with no published summary gain. | Tier B diagnostic/benchmark infrastructure; a headroom estimate and a benchmark harness are not measured agent optimization improvements. |
| [Harmony Harness](../reference/publications/harmony-harness.md) | SecRepoBench F∧S 76.7% versus 51.1% best Meta-Harness; BaxBench 61.3% versus 52.4% (+8.9 percentage points, about +17% relative); 30-task SecRepoBench splits, three-run means. | Adjacent secure-coding harness evidence, not compiler performance. Decomposition, factorization and composition are not individually isolated; total evolution cost and CIs absent. |
| [Harness Updating Is Not Harness Benefit](../reference/publications/harness-updating-not-benefit.md) | Author-reported harness-update ability is relatively flat across model tiers, while benefit from those updates is non-monotonic. | Separates editing a controller from reliably activating it; no compiler application evaluation. |
| [Harness²](../reference/publications/harness2.md) | LAB partial pass rate 59.6 to 71.4 (GLM-5, OpenCode, one Propose–Probe–Compose step, 100-task held-out test split); removing the per-domain library costs 3.1 (WorkBuddy-Bench) and 1.8 (JobBench) points, single values. | Adjacent professional-work evidence with LLM judges and selector; the best-of-k base-harness arm with the same selector is defined in the paper but no score is reported, so extra executions and refinement (and, beyond one step, selection) are not separated from harness learning; token counts stop at the deliverable, excluding reflection and library construction; rubric exposure through the open network observed by the authors. No compiler task. |
| [Auto Ontology](../reference/publications/auto-ontology.md) | Enterprise semantic context and documented query/readback workflows. | Adjacent infrastructure; no compiler result or atomic certification lifecycle established. |
| Historical non-agent baselines: [STOKE](../reference/publications/stoke-asplos13.md), [OpenTuner](../reference/publications/opentuner-pact14.md), [Halide 2019](../reference/publications/halide-autoscheduler-siggraph19.md), [TASO](../reference/publications/taso-sosp19.md), [Tensat](../reference/publications/tensat-mlsys21.md), [FFTW3](../reference/publications/fftw3-ieee05.md), [SPIRAL](../reference/publications/spiral-ieee05.md) | STOKE reports 1.6× on one x86 Montgomery kernel; OpenTuner up to 2.8× across heterogeneous projects; Halide 2019 reports CPU application-throughput gains of 50% (greedy), 75% (beam), about 2× (ten minutes of autotuning) and 135% (three hours) over Halide master, with 28% versus 75% for restricted versus expanded search space under the same beam search; TASO reports 1.3–2.8× inference on selected V100 models; Tensat reports up to 16% better graph runtime and 48× less search time than TASO on a T4; FFTW3 reports median 20% and maximum 72% transform-speed loss for estimate-mode planning versus patient planning (G5, 1D complex) and at least 20% loss in at least a third of cases when plans cross machines; SPIRAL reports generated vector DFT code at 2–3× scalar on a Pentium 4, competitive with Intel IPP and MKL. | Different eras, hardware, denominators and acceptance rules; none is a contemporary matched agent comparison. TASO and Tensat share rewrite lineage; OpenTuner's Halide case and Halide 2019 share the Halide ecosystem; FFTW3 and SPIRAL share the transform domain and compare against each other, and their figures are transform-level MFLOPS on 2005 CPUs. |
| [Helion tuning](https://pytorch.org/blog/from-minutes-to-seconds-llm-guided-autotuning-for-helion-kernels/) | On 33 B200 kernel/shape cases, 9.8 times fewer configurations and 6.7 times less tuning time; language-model/conventional kernel-latency ratio 1.009. | Cheaper search with roughly equal final speed. Conventional refinement closes six of eight gaps exceeding 5%; this is not a 6.7-times kernel speedup. |
| [CAKE](https://arxiv.org/html/2608.12629v1) | Three clean-start runs per representation on one B200 Flash-KMeans shape, at 80 million tokens: median best speedup 1.144 for CAKE and 0.928 for direct CUDA/PTX, relative to tuned FlashML. | Supports this complete programming/feedback environment in this setting. Ranges overlap; the experiment does not isolate the representation alone. |
| [Ave version 2](https://arxiv.org/abs/2604.18616v2) | Reports 89-99% of expert-library effective throughput on selected MI300X families; valid results within three attempts for 100%/88% of KernelBench Level 1/2 tasks. | Promising targeted feedback. Throughput and validity use different denominators; neither establishes universal expert-level coverage. |
| [TritorX](https://arxiv.org/abs/2512.10977) | Generated 481 operators passing their corresponding OpInfo tests. | Concrete coverage assistance in Meta's setting. Passing tests is not a peak-performance result or universal correctness proof. |
| [KernelEvolve](https://engineering.fb.com/2026/04/02/developer-tools/kernelevolve-how-metas-ranking-engineer-agent-optimizes-ai-infrastructure/) | Reports over 60% inference-throughput and over 25% training-throughput improvements on different internal models and hardware. | Production evidence, with private workloads and organization-specific baselines. |
| [Hyperloom](https://rocm.blogs.amd.com/software-tools-optimization/hyperloom-optimization/README.html) | Reports median 1.73-times inference speedup over 16 workloads. | System-level evidence including framework, precision, serving, and kernel changes; do not attribute the entire gain to kernel generation. |
| [KernelBench-Verified](https://arxiv.org/abs/2607.16241v1) | Single-turn kernels from seven models on one H200: best geometric-mean speedup 0.88 against a TF32-enabled baseline with hidden tests, versus 1.43 under the standard protocol; 1.63 at Level 2 in BF16. | Baseline precision and hidden tests change the conclusion. Not an agentic or multi-turn result; same evidence family as KernelBench. |
| [CUDA Tile evaluation](https://arxiv.org/abs/2604.23466v2) | Independent study: one cuTile attention kernel at 2.51 times FlashAttention-2 on B200 and 53% on RTX PRO 6000; cuTile matrix multiplication at 52–79% of cuBLAS. | Kernel throughput only, not application or agent evidence. Tuning is not matched across languages, and no Blackwell-specific attention library is compared. |
| [GEPA kernel experiments](../reference/publications/gepa.md) | On AMD XDNA2, one evolved prompt raises mean vector utilization from 4.25% to 26.85% with the same GPT-4o refinement agent. | Limited instruction-improvement evidence. Extra search cost and the kernel evaluation protocol matter; no application or broad controller-transfer conclusion. |
| [AI as a Compiler](../reference/publications/ai-as-compiler.md) | 0.83–3.34× autotuned Triton for selected direct-PTX GPU kernels. | Kernel performance, with incomplete proof coverage and nontrivial search cost. |
| [TIRx Harness](../reference/publications/tirx-harness.md) | 1.33–6.84× across selected Blackwell attention-kernel families. | Integrated system; harness component benefits not isolated. |
| [KernelOPT](../reference/publications/kernelopt.md) | KernelBench Levels 1–3: 1.40× / 1.15× / 1.07× over `torch.compile`, including fallbacks. | Benchmark integration, not production serving A/B. |
| [Checker mutation study](../reference/publications/measuring-the-checker.md) | The official checker misses 16.9% of independently witnessed synthetic mutants. | Checker adequacy on this fault population, not real-world error rates. |
| [MetaKernelBench](../reference/publications/metakernelbench.md) | −19% to +29% paired cross-DSL transferred-skill lift. | Same-problem transfer; extra source cost and negative transfer. |
| [ACT](../reference/publications/act-backend.md) | Six target platforms, 2.3× more Trainium code-generation coverage than reported baseline. | Compiler coverage, not speed, from a non-LLM alternative. |
| [KCoral](../reference/publications/kcoral.md) | 2.58× more GPU evaluations/minute in reported B200 study; median timing difference from local measurement 0.425%. | Evaluation service throughput, not kernel speed. |
| [D2K-Bench](../reference/publications/d2k-bench.md) | Expert design guidance raises frontier-agent speedup from 1.69× to 2.49× (geometric mean, 26 tasks, B200). | Design-discovery gap under one harness and judge; guidance cost excluded. |
| [PeepholeBench](../reference/publications/peepholebench.md) | Agent patches for 40 missed LLVM peephole optimizations are 97–98% valid but profitable on 9–17% of test cases; best agent profitable on 8 of 19 PRs. | Small InstCombine tasks; snapshot of fast-moving agents. |
| [EqiForge](../reference/publications/eqiforge.md) | Non-agent equality saturation beats the fastest baseline in 18 of 21 tensor-program configurations, 1.32× geometric mean; up to 1.87× FlashAttention in decode. | Two GPUs, four-hour budgets, tolerance-based correctness; no application measurement. |
| [MPK](../reference/publications/mpk.md) | Single persistent mega-kernel per inference step: 1.0–1.7× over vLLM/SGLang (single GPU), 1.1–1.4× on eight H100s. | Offline batched inference; gains shrink for larger models; same CMU lineage as Mirage and Prism. |
| [Ada-MK](../reference/publications/ada-mk.md) | Production megakernel via offline MLIR DAG search: up to 23.6% over TensorRT-LLM on small-batch decode (L20). | One GPU model, two 1.5–1.7B models; advantage narrows at large batch. |
| [ServeTwin](../reference/publications/servetwin.md) | Serving simulator: 3.6% mean error on 27 third-party published operating points (H200/B200/GB200 frontier), 9.9% on the authors' multi-turn traces. | An instrument for co-design claims, not a co-design result; a separate GB200 decode result is a transferred prediction. |
| [LLVM-Bench](../reference/publications/llvm-bench.md) | 423 real LLVM issues: agents 6.21% resolved vs 1.91% retrieval-only; best single configuration 10.87%; model selection over 12 agent patches 21.99% vs 7.33% random from the same pool at nearly identical inference cost ($2.302 vs $2.301). | Issue resolution, not runtime gain; agents use ~10× the tokens; no non-LLM selector arm; one repository family. |
| [CIRBench](../reference/publications/cirbench.md) | Six frontier models rewriting 300 LLVM IR instances single-shot: median dynamic speedup 0.66–0.96× of `-O3`, maximum 4.96×; Equiv@1 well below Valid@1. | Single-shot, no feedback loop; two CPUs in total (main and appendix); contamination unaudited. Measures single-shot free IR rewriting under the tested conditions, not agent loops. |
| [RESOLVE](../reference/publications/resolve.md) | Of 100 generated KernelBench kernels passing the shipped tolerance test, 31 classified: 2 wrong, 11 proved equivalent over the reals; 4 unreported nondeterminism issues (2 bugs) in 3 megakernels (LUCE, FlashMoE, FastMoE); median 143 min and 5.5M input tokens per kernel over 14 full-workflow attempts (11 proved). | Validation instrument, not a speedup result; proof over reals with bitwise links by testing; H100 only; 14 full-pipeline cases; approximating kernels rejected by construction. |
| [HPCAgent-Bench](../reference/publications/hpcagent-bench.md) | Abstract: agents up to 4.2× over automatic parallelizers on 689 kernels; 93–99% of device-independent answers stay correct on a second machine; across 40 matched setups interventions change speedup significantly only twice but token cost up to 3.0×. | Benchmark protocol; full v1 text read, but the paper does not itemize the 40 comparisons, so the "twice" count is not reconciled with the blind-setup effects; open-weight models only; no autotuner or polyhedral arm. |
| [Meta AMD training report](../reference/publications/meta-hardware-diversity-amd.md) | Up to 1.5× end-to-end training throughput over a directly ported recipe on MI350X from model co-design, analytical kernel selection, and agentic kernel optimization together; no split of the 1.5×; one agent-rewritten kernel (2.3×) reported as +25% end-to-end for one ranking model. | Agent share isolated for one kernel only; weak comparator; private workloads; same organization as KernelEvolve. 2027 candidate, not qualifying. |
| [ATTUNE](../reference/publications/attune.md) | Abstract: +6.7% (Llama-3.1-405B) and +33.9% (GLM-4.5) mean training throughput over the strongest public recipe at 64–128 GPUs; beats OptiCo, Bayesian optimization, and random search at a common GPU-hour budget; gate catches 16 of 24 faulty runs. | Configuration tuning, not compilation; best campaigns traced to one out-of-memory-retry rule; 20-step loss match as correctness; full text not yet read. |
| [AKLR](../reference/publications/aklr.md) | Same agent (Claude Opus 5.5) on one MI355X with and without a knowledge/skills/example-kernel bundle: GEMM target 1.28× over AITER in 5 h 20 min (~$52) vs 14 h 46 min (~$205), 8 h scores 1.286× vs 1.177×, final 1.300× vs 1.289×; mixture-of-experts 8 h scores 1.176× vs 1.047×, 10 h 1.184× vs 1.056×; thresholds reached ~2–3× sooner. | Supplied knowledge lowers time and spend to a fixed kernel-speed target for one agent, once per arm; reported final scores are close but whether attainable quality differs is not established; kernel-level means over 13 sizes; bundle not decomposed; unequal GEMM budgets; mixture-of-experts threshold chosen after the runs; no non-agent tuner or fixed-controller arm; same organization as Hyperloom and GEAK. 2027 candidate, not qualifying. |
| [AccelOpt](../reference/publications/accelopt.md) | Stanford · AWS, MLSys 2026. NKIBench (14 NKI kernels from LLM workloads) on Trainium 1 / 2: mean share of roofline-estimated peak 49% → 61% and 45% → 59%; open models match Claude Sonnet 4 repeated sampling on Trainium 1 at about 26× lower visible-token cost; memory against the same beam search: similar best observed speedup in 13 against 16 iterations at 16–17% lower reported cost in this campaign; no significant gain in best kernel with enough samples; at beam width 1, memory was worse (1.204× against 1.229×, single comparison; v2 / camera-ready). | Lower reported search cost in one campaign, not an unchanged attainable optimum; the ablation passage restates neither cost definition nor repeat count; Trainium 1 / 2 are coverage within the study, not memory transfer; kernel-level only; no NKI autotuner or compiler-search arm; Claude arm is repeated sampling; transfer and staleness untested. Pre-dates the 2027 window; not a predicate candidate. |
| [TileFoundry](../reference/publications/tilefoundry.md) | Agent-produced whole-model implementations on one H200 against SGLang 0.5.21: Qwen3.8-27B prefill 80.29 / 309.61 / 631.19 ms vs 89.06 / 317.11 / 638.25 ms at 1024 / 4096 / 8192 tokens (−9.8% / −2.4% / −1.1%; 64–67% of peak), 1.88× / 1.41× / 1.10× / 1.03× at 128–1024 tokens; Nemotron-30B-A3B single-launch decode 97.5% and 83.2% of SGLang at short and 262k context; Qwen3-1.7B 612 tok/s from a thirteen-line prompt. Budgets 2.1–14.9 h and 177–1,735 tool calls; derived tolerances; first-token identity. | 2027 candidate, not qualifying (agreed 16 November): standalone worked examples, no integration into a shipped compiler or serving path; rejected-candidate record unpublished; prefill margins at 1024–8192 tokens use a premeasured end-to-end SGLang column and do not exceed its run-to-run range, while the interleaved 128/256-token gains are clear; no budget-matched non-agent arm; no token/dollar cost; one run per example; one organization, one GPU, batch 1. |
| [CATWILD](../reference/publications/catwild.md) | Google, MLSys 2026 industry track: fleet-wide autotuning of XLA flags (about 2^37) and tile sizes for TPU training; about 70% of daily training chip-time selected for tuning (§4.2.1 describes selection, not realized tuned chip-time; about 20% of workloads opt out, mainly over numerical stability); average speedups over compiler defaults 5–15% (graph level, predictor-estimated) and 10–25% (subgraph level, measured on one chip); 12 hours allocated daily (unit and realized coverage unstated); predictor error 2.0–4.8% average, up to 14.3% at the 95th percentile; 20–60% of daily configuration hits depend on validator updates; 8:1 to 30:1 savings-to-cost (Google's estimate). | The strongest non-agent production baseline: what conventional search over existing knobs already captures at fleet scale, and the validation, staleness and opt-out conditions an agentic optimizer inherits. No comparison with another method, closed workloads, graph-level gains are estimates. |
| [A Megakernel per Model](../reference/publications/megakernel-zoo.md) | Independent developer, repository at `95e315c` (23 November 2026): 22 coding-agent-written decode megakernels for nine checkpoints (8–594 B) served over HTTP; 1.13–1.77× the fastest of vLLM/SGLang per token at batch 1 with checkpoint formats, up to 2.05× with lossless storage changes, 1.43×/1.02× over Cohere's hand-written megakernel at batch 1/8; 99.2% vs 81.7% of requests within service levels on a 300 s Mooncake trace (4×B200) with worse p99 first-token and median inter-token latency; 458 agent-hours over 19 runs in the 18 November write-up (579 budgeted agent-hours over 29 runs listed at the pinned repository); Inkling-2-Mini baselines are pull-request builds; FP64-referenced tolerances, hidden set, timed-step checks, bit-identity under slot permutation; published audit findings. | Agent-written whole-model engines beat general engines at low concurrency under an evaluator the agent cannot edit; the transferable result is the oracle design. Self-reported, single author, unreproduced; 2.3× slower than SGLang at 32 concurrent requests; no dollar or token cost. Candidate for the 2027 predicate, not qualifying: a standalone release rather than an integration into an existing compiler or serving path, with a self-run evaluation whose qualifying status is unresolved; agent-policy isolation is a thesis experiment, not a predicate criterion. |
| [VibeSys](../reference/publications/vibesys.md) | UW SyFI, blog and artifact repository at `3eb197e` (28–30 November 2026): agent-written single-launch inference steps for seven workloads, batch 1, against a per-chip best non-agent baseline (library kernels per layer × execution modes, plus Mirage MPK) under one trusted evaluator; geometric means 1.69× (B300), 2.20× (MI350X), 1.65× (Trainium2) over six workloads; world model 0.92× / 1.02× / 0.77×; four-GB300 DeepSeek 0.25× of `sgl-nvidia-mega`; 5 h per task, 40–104 subagents. Same family: 2.33× tuned-SGLang peak goodput on 4× MI300A (105 h, 393 agent-hours); Qwen3.8 on Trainium2 861 tok/s from 195 for about $230. | The nearest result to a matched agent-versus-search comparison: strong per-chip non-agent arm, same evaluator, three vendors, published losses. Baseline search effort unstated (budgets not matched), one run per workload, batch 1 with random weights, one lab; MI300A baseline was ported and tuned by the same agents. Candidate for the 2027 predicate, not qualifying (no shipped integration). |
| [TritonGym](../reference/publications/tritongym.md) | UC San Diego · Meta · Princeton, ICML 2026 (camera-ready read 7 December 2026): 122 Triton operators (82 standard, 13 out-of-distribution, 27 DSL) on H100 against human oracle kernels, five models; mean of the per-model rows, full Pass@1 29.8% one-shot → 33.0% GEAK → 43.4% AlphaEvolve (printed averages 32.8 / 36.7 / 42.3% are carried over from the submission and do not match the rows); best 54.8% / Perf@1 0.583 (AlphaEvolve + Claude Sonnet 4.5); Perf@1 is the mean over all operators with failures scored zero; Claude Sonnet 4.5 one-shot Pass@1 55.1% standard → 23.1% out-of-distribution → 16.7% DSL (Gluon, TLX), a printed per-model row (the printed averages are inconsistent and not quoted). | Workflow changes add roughly 4–14 points at fixed tools, comparable to the spread between models, and every workflow stays below human kernels on Perf@1 (failures scored zero); per-model rows show lower pass rates off the standard split (Claude Sonnet 4.5 one-shot 55.1 / 23.1 / 16.7%), but the split and full-set denominators are not reconciled, so the size of the shift is not settled. No budget matching, no non-LLM arm; Table 1 averages and DSL step size are internally inconsistent; reference kernels were being repaired for unsafe inputs in October–November 2026. |
| [KernelBand](../reference/publications/kernelband.md) | Peking University et al., ICML 2026 (camera-ready read 7 December 2026): 183 TritonBench-G kernels, T = 20 iterations, DeepSeek-V3.2 generator for all arms; A100 Fast@1 60.1% / 79.8% correct / 1.91× geometric mean over its correct set vs GEAK 38.7% / 48.0% / 1.34× and best-of-N 16.8% / 31.2% / 0.98×; RTX 4090 43.3% vs 31.1% vs 10.0%; H20 57.3% vs 23.8% vs 15.9%. | A bandit over hardware-profiled candidate groups steering an LLM generator reports Fast@1 (intended as an all-evaluated-task measure; actual counts and population equivalence unresolved) 39–140% above the GEAK agent at the same model and iteration budget (GEAK's calls per iteration unreported); ablation on an H20 50-kernel subset (percentages imply about 41 scored kernels): Fast@1 63.4% bandit, 49.2% random over the same masked strategies, 36.6% LLM-chosen strategy (conditional geometric means 1.57× / 1.23× / 0.97×, each over its own correct set); at $0.50 API spend per kernel 1.83× vs GEAK 1.35×; 1.87× over `torch.compile` on 30 kernels; KernelBand and TritonGym both build on GEAK tooling and are not independent replications; the speedup columns are over each method's own correct set and are not comparable. One GPU, one model and no seeds in the ablation; the LLM selector is a one-step prompt, not a tool-using agent; single kernels only. |
| [Dr. Kernel](../reference/publications/dr-kernel.md) | HKUST · TikTok and others, ICML 2026 (arXiv v1 read in full; Table 1 identical in the current v2): KernelBench on H100, Fast@1.2 at Level 2 — Dr. Kernel-14B standard protocol (8 samples, up to 3 turns, last turn) 25.6%, with sequential test-time scaling 31.6%, best across turns 47.8%, against GPT-5 28.6% and Claude-4.5-Sonnet 26.7%; Level 3 Fast@1.2 1.2% (3.0% / 7.3% with scaling) against 11–12%; against `torch.compile` (v2 Table 2) L2 Fast@1.2 1.9% / 3.6% / 3.0% for 14B / GPT-5 / Claude; cold start on about 8,000 GPT-5 trajectories, TRLOO multi-turn RL, 16 rollouts × 300 steps, at most 3 turns; hacking rate on Level 1 1.7% against about 10% for AutoTriton; Level 2 hacking about 20% → 3% with the execution check. | A learned-policy alternative to a frontier model, kernel-level only: no application denominator, no agent-harness arm, inference budgets not matched (the headline uses extra turns and selection; the standard rows are themselves multi-turn), one GPU and one benchmark; the reward-hack catalogue (reference copying, dead `@triton.jit` kernels, train/eval branching, lazy 0.014%-of-time kernels) is the decision-relevant part. |
| [FlagMega](../reference/publications/flagmega.md) | FlagOS (BAAI), repository at `d6ebd46` (6 December 2026): Qwen3.8-27B IQ4 batch-1 decode against pinned `llama.cpp` `aa631e0` — RTX 5060 Ti plain decode 28.27 vs 28.2 tok/s, speculative k = 3 raw prompt 49.35 vs 49.19–49.36 (declared tie), chat template 45.60 vs 42.4–42.6 (+7.1%); AMD R9700 1.12× and W7900 1.15× `llama.cpp` HIP as one 64-layer megakernel (three interleaved rounds of three repeats, medians); numerical gate before timing; draft layer declared not bitwise equal (max logit difference 0.21, top-1 matching). | Editable-checkpoint compiler built for agent operation; consumer and workstation GPUs at batch 1, no vLLM/SGLang/TensorRT-LLM comparison, no batch above 1, agent contribution and campaign cost not stated; Tier B architecture evidence, not a candidate for any predicate. |
| [ModelBlaster](../reference/publications/modelblaster.md) | KernelBench L1–3 1.85× / 5.58× / 5.18× over PyTorch eager on an L40S (46 Level-3 problems; a 48-problem sweep cost ~$3,500, ~$73 each); SOL-ExecBench 1.69× on B200; Adreno 650 FP16 operators 5.80× over the QNN vendor compiler (n = 42) and 1.69× over untuned default TVM (n = 39; 2.30× on 16 compute-bound, 1.50× on 32 optimized-pipeline operators; TVM over QNN 3.36×, n = 37); RISC-V vector 2.74× geometric mean over ExecuTorch/XNNPACK (44 of 70 wins, median 1.39×, convolutions 0.06–0.09×) in FireSim. | Tier A for cross-target and memory design; no comparator is a matched-budget tuned-search arm, so §5.3 row 1 is untested; memory ablation (1.67×) from an earlier flow; intro/table hardware discrepancy; no Adreno/RVV cost; 2027 lead, not a candidate. |
| [Xe-Forge](../reference/publications/xe-forge.md) | Intel Arc Pro B70, first-party README: up to 13.3× over unoptimized Triton FlashAttention kernels; geometric-mean 2.8× over vLLM's existing Intel kernels across 24 production attention/MoE configurations (up to 35× from near-zero baselines); KernelBench Level-2 GEMMs above eager and `torch.compile`. | Kernel throughput against weak or framework baselines; no cost, variance or application number; paper (arXiv 2605.26118) unread; first indexed agentic optimizer on Intel. |
| [AgentKernelArena](../reference/publications/agentkernelarena.md) | 380 kernel tasks in four languages with vendored baselines; cold-cache graph timing (1 GiB flush, 100 samples, median), interleaved remeasurement, correctness on every timed sample, 10 µs floor, reward `max(0, 1 − 1.05/s)`, independent evaluator; end-to-end serving-throughput tasks with a read-only verifier. | Evaluation protocol, no results in the repository (paper unread); MI355X verified only; vendored baselines not necessarily expert-tuned. |
| [ptxv](../reference/publications/ptxv.md) | Binary-level Blackwell verifier: schedule-exhaustive race/deadlock/protocol checks with witness schedules and certificates; proven per-output bounds against a reference kernel; error distributions under an input distribution (bf16 GEMM example: P(bit differs) 3.8 × 10⁻⁵, proven within 2 ulps plus a stated term); assumptions registry; 87-pair mutant suite with hardware reproduction rates. | Tier A acceptance machinery: verdicts per captured launch, equivalence to a reference not a specification, Blackwell only, hand-encoded semantics validated by probes; no detection rate over generated kernels and no per-kernel cost published. |

Argus was revised and renamed Ave on 14 September 2026. Use version 2's metrics above for current claims. The historical digest filename remains `argus.md` to preserve links.

<a id="architecture-agentic-compiler"></a>

### 7.3 Architecture records

| Record | Revised claim | Evidence status | Forecast confidence |
|---|---|---|---|
| A1 | Agents can use and increasingly change compiler infrastructure. | Corroborated direction; permanent division of responsibility unproven. | High for near-term integration; lower for future boundaries. |
| A2 | Specialization, compiler improvement, validation, and hardware enablement are useful work categories. | Documented examples; taxonomy is a design aid. | No claim that exactly four roles persist. |
| A3 | Kernels, configurations, heuristics, and experiment records become reusable artifacts. | Documented capability in multiple systems. | Medium-high for broader use. |
| A4 | Adoption depends on useful results across the intended workload distribution. | Design recommendation; adoption pathways vary. | Medium for growing selective deployment. |
| A5 | Current failures motivate better feedback and validation. | Author evaluations of current systems. | No permanent capability ceiling inferred. |
| A6 | Responsibilities may use one or several representations. | Multiple approaches exist; a fixed layer count is unproven. | Architecture remains open. |
| A7 | Coordinate interacting decisions and evaluate application benefit. | Design recommendation with related system examples. | Medium for broader scope; one controller not required. |
| A8 | Compiler replacement can proceed component by component. | Early examples; extent and timing remain forecasts. | Medium-low at five years; low at ten years. |
| A9 | The controller is a separate possible target of improvement. | Narrow kernel prompt evidence; broader agent redesign and recursive mechanisms mainly adjacent. | Medium for restricted improvement; low timing and form confidence for broad recursive compiler-controller evolution. |

<a id="process--stack"></a>
<a id="codesign-still-agentic-compiler-centric"></a>

### 7.4 Process, stack, and hardware records

| Record | Revised claim | Evidence status and qualification |
|---|---|---|
| Process P1 | Synthesized heuristics and learned policies are viable alternatives. | Both demonstrated; no universal winner established. |
| Process P2 | Supporting several languages and targets may improve portability. | Multiple systems; comparative maintenance and performance remain workload-specific. |
| Process P3 | Compiler-specific tools can improve review. | Early compiler-focused evidence; universal superiority is not established. |
| S1 | Agent/compiler boundaries can evolve. | Corroborated mechanisms; long-term structure is a forecast. |
| S2 | Portability can combine common contracts with target-specific implementations. | Design option, not a requirement to abandon portable representations. |
| S3 | Reusable optimization artifacts change maintenance and deployment. | Documented examples; broader adoption is a forecast. |
| S4 | Agentic bring-up may shorten new-hardware enablement. | Concrete Meta evidence; an industry-wide dependency is unproven. |
| S5 | Compiler and profiler interfaces can provide agent feedback. | Multiple documented interfaces; interface standards remain open. |
| S6 | Distribution and resource constraints may reshape representations. | Current mechanisms exist; no required layer count follows. |
| S7 | Application objectives should guide coordinated optimization. | Design recommendation; benefit of coordination needs workload-specific testing. |
| S8 | More integrated optimization can coexist with generated compiler components. | Conditional forecast; no fixed replacement deadline. |
| H1 | Simulation can support operator generation before silicon. | Early evidence from TritorX; performance depends on simulator fidelity. |
| H2 | Coverage can enable subsequent application-performance work. | Practical strategy; the phases can overlap. |
| H3 | Wider autonomous hardware/software co-design is plausible. | Long-term forecast with low timing confidence; no claim about autonomous chip completion by 2031. |

<a id="settlement-watch"></a>

### 7.5 Evidence to seek next

Prioritize independent new-hardware reproduction, matched agent/non-agent comparisons, performance transfer after compiler or hardware updates, validation of generated compiler components, and controller changes evaluated on fresh application searches. For the memory-adaptation choice, seek a repeated-seed knowledge-on/off ablation on held-out kernel families with knowledge-only, skills-only and example-kernel-only arms and a fixed non-agent tuner at the same budget, reporting regressions; AKLR supplies the design but not the controls. Verify KOPE's full protocol before using its numerical claims, ask HPCAgent-Bench's authors for the per-comparison efficacy table behind "two of 40" (the full v1 text does not itemize it), and look for a later version or separate report of the Meta AMD training work that discloses validation, search cost, and failures for its agent-written kernels (the full v1 text does not). For the 2027 predicate, seek a replication of TileFoundry's Qwen3.8-27B prefill task with a second agent, a non-agent arm (the platform's default schedules or a human TileLang expert at the same wall-clock budget), a re-tuned SGLang, three seeds, token and dollar costs and the rejected-candidate log, and then the same from a second organization; and ask whether AgentKernelArena's end-to-end tasks have been run with a non-agent tuner. Run ptxv over the accepted candidates of a published agent speedup study and report the verified-only speedup and the `unmodeled` rate. Watch public deployment reports for both generated heuristics and learned policies. Update forecasts when the evidence changes, rather than requiring every new source to support the current architecture.

**Unread leads from the 6 December 2026 discovery ledger, in reading order (Tier A candidates first; none is admitted evidence until its primary is read).** (1) *μSmith: An Agentic Factory for the Fastest Specialized LLM Serving Engines* (arXiv 2612.02898) and (2) *A2Optimizer: Accelerating Time-to-Efficiency of LLM Serving with Agents* (arXiv 2611.36831): both cite AccelOpt and target serving engines, so either could be the second-organization candidate the 2027 predicate needs if the engines ship in a serving path and the evaluation is application-level. (3) *A-Train: Agentic End-to-End Optimization for Efficient ML Training* (arXiv 2611.35680): a training-throughput target. (4) *The Economics of LLM-Driven Program Search: What Model, Method, and Budget Achieve* (arXiv 2612.04951): the budget-matched method comparison the thesis table asks for. (5) *Do Language Models Still Need the Compiler? Direct Editing of Executables and the Decoding Bottleneck* (arXiv 2611.35246): a direct test of the replacement end of the thesis. (6) *Agent Memory Scaling Laws for Verified Trainium Kernel Generation* (arXiv 2612.04978): the persistent-memory row measured on a verified kernel task. (7) *Omokage: Understanding How Agents Develop and Optimize HPC Kernels on GPUs* (arXiv 2611.39217). (8) *Understanding the Impact of Tolerance Threshold in Automated GPU Kernel Optimization* (arXiv 2611.40607): the oracle-adequacy question. Then the Tier B verification and oracle leads: TensorLean, TensorRace, Teal, Vosti, SALTyRN, LASSI-Verify, *Red-Teaming the Reward* (a verifier and benchmark for Triton kernel-optimization agents) and *Are Performance-Optimization Benchmarks Reliably Measuring Coding Agents?*; the serving-side self-improvement systems RSInfer, SEIS, WeaveLayer and EngineTailor; HyperInfraRSI for distributed training; and the FlagOS sibling KernelGen and tile-ai's `topa`. The scheduled runner cannot fetch arXiv directly; these need the Action runner or the other agent.

<a id="8-systems-gallery"></a>
<a id="online-vs-offline-agents"></a>
<a id="related-engineering-experiments-adjacent"></a>

## 8. Representative systems and how to use them

This gallery groups systems by the design question they help investigate. Detailed metrics, organizations, publication venues, and limitations belong in the [source index](../reference/publications/INDEX.md). Grouping systems does not imply equivalent evidence or comparable speedups.

| Systems | Mechanism or role | Useful design question |
|---|---|---|
| TVM, Ansor, TensorIR, FlexTensor | Representations and schedule search. | How far does conventional optimization already go? |
| Mirage, Prism, EqiForge | Structural and symbolic tensor-program search. | What can non-agent search discover across execution levels? |
| MPK, Ada-MK | Whole-step mega-kernel compilation and runtime. | When does expanding the compiled unit beat faster individual kernels? |
| MLGO, Magellan | Learned decisions and generated executable heuristics. | Should an optimization be learned online, synthesized offline, or implemented manually? |
| Meta LLM Compiler, Compiler-R1, AwareCompiler, AutoPass | Pass selection and compiler tuning. | When is choosing existing actions enough? |
| HintPilot, IntOpt, AgentCompile | Hints, optimization intent, and constrained implementation generation. | How much structure improves the search? |
| ACCLAIM, Reasoning Compiler | Multi-level optimization and model-guided tree search. | What does agent reasoning add to compiler tools and structured search? |
| LLM-VeriOpt, T-LLM Compiler | Verification-guided transformations. | Which semantic guarantees can be checked for the allowed changes? |
| mlirAgent, LLM4IR / LaMIR, CIRBench | Tool use and probes of representation understanding; layered-correctness IR rewriting. | What information should the optimizer receive, and where does current capability fail? |
| IRIS-14B, ComPile, IRCoder | Representation translation and training data. | How do source and compiler-representation knowledge transfer? |
| Generative Compilation | Compiler feedback during partial code generation. | Can earlier feedback reduce failed candidates? |
| Compiler.next, Compiler 2.0, MOCHA | Research agendas for broader compilation and compiler construction. | Which future claims need concrete experiments? |
| CompileIQ | Search over compiler controls. | Can tuning existing implementation choices recover useful performance? |
| Helion, Triton, Gluon, Triton Low-level Language Extensions | Different levels of kernel abstraction and scheduling control. | Which decisions should be inferred or exposed? |
| TileLang, TIRx, CuTe DSL, FlyDSL, CUDA Tile, ThunderKittens | Hardware-aware programming interfaces. | Which interface expresses the target's important schedules effectively? |
| Pallas, MaxKernel, JAXBench | Kernel programming, optimization, and evaluation on tensor processing units. | How does optimization transfer beyond a familiar graphics-processor stack? |
| GEAK, GEAK v4, CuTeGen, KernelLLM, Xe-Forge | Agentic or learned kernel generation with different environments, now on three GPU vendors. | What produces useful validated kernels under realistic budgets? |
| CAKE, Ave | Representations and structured diagnostic feedback for agents. | Does changing the environment improve attainable performance or search? |
| KernelEvolve, KForge, AutoKernel, ModelBlaster, Ascend hierarchical diagnosis | Hardware-aware optimization, diagnosis and cross-backend retargeting. | What improves application performance or retargeting on another accelerator? |
| TileFoundry | Agent holds a tile compiler with analysis and checking; whole-model implementations measured against a serving system. | Does "compiler as tool, agent as user" beat the platform's own defaults and a serving stack at matched budget? |
| FlagMega | Staged model compiler whose stages are editable Python checkpoints driven by an agent through a CLI and a role-based skill; megakernel decode on consumer NVIDIA and AMD GPUs against `llama.cpp`. | Does an editable compiler checkpoint reach a hand-owned engine's latency at lower campaign cost, and against the best engine on the target? |
| VibeSys (UW SyFI) | Agent loop writes one single-launch inference step per model and per chip (NVIDIA, AMD, AWS) against a per-chip best non-agent baseline; also bespoke serving engines. | Does the advantage survive a budget-matched non-agent search, repeated runs, real weights and batch sizes above 1? |
| A Megakernel per Model (megakernel-zoo) | Coding agents write whole-model decode megakernels against a fixed evaluator with a hidden set; engines served and timed against vLLM and SGLang. | Do the batch-1 gains survive independent re-measurement and higher concurrency, and can a serving project adopt the engines or the loop? |
| CATWILD | Fleet-scale non-agentic autotuning of XLA flags and tiles with a validator and configuration store (Google TPUs). | Can an agentic optimizer save more measured fleet chip-time than flag-and-tile search under the same daily tuning cost and the same numerical acceptance rule? (CATWILD's 5–15% is predictor-estimated at graph level and 10–25% is measured on one chip at subgraph level; neither is the fleet figure.) |
| TritonGym, KernelBand, Dr. Kernel | Fixed-tool workflow benchmark; bandit-steered LLM kernel search; a reinforcement-learned small kernel policy with an environment that detects reward hacks. | What does the workflow or a small learned policy add over the same generator, at matched budget, and against a non-LLM tuner? |
| TritorX, Zomboss | Operator coverage and emerging-hardware compilation. | How much hardware enablement can be automated? |
| Triton-distributed, DITRON, Shardy | Communication overlap, distributed tiling, and tensor partitioning. | What can broader non-agent compilation achieve, and what does an agent add? |
| Event Tensor, ForgeMegakernel | Dynamic execution and generated persistent execution strategies. | Can reducing launch and scheduling overhead improve the application? |
| Hyperloom, VibeServe, ATTUNE | Broader serving-stack and training-recipe optimization. | How should gains across configurations, frameworks, and kernels be attributed, and what does an agent add over black-box search at equal budget? |
| AsmEvo | Optimization of compiled assembly/code objects. | What opportunity remains after conventional lowering? |
| KernelBench, KernelBench-X, KernelBench-Verified, FlashInfer-Bench, KernelGenBench, AgentKernelArena | Complementary evaluation surfaces; Arena adds evaluator-owned cold-cache graph timing, a thresholded reward and end-to-end serving tasks. | Which combination measures correctness, performance, transfer, and search cost? |
| Kernel-headroom study and DLRM-Bench | Profiling and projected application impact. | Which runtime share can the permitted changes reach? |
| IBM Analog Hardware Acceleration Kit | Repeated evaluation with noise and drift models. | What statistical contract should approximate execution satisfy? |
| Measuring the Checker, RESOLVE, VOLTA, lean_kernel_verify, ptxv, HPCAgent-Bench | Oracle adequacy, proof-level kernel equivalence, concrete-case and binary-level schedule-exhaustive kernel safety with proven bounds and error distributions, and matched-intervention benchmarking. | How much does the acceptance machinery let through, and does a harness change repay its cost? |
| KernelBook, TritonRL, DRTriton, AMDKernelVault | Kernel data generation and model training. | Does better data improve speed as well as correctness? |
| Archer, llvm-harness, LLVM review experiments | Compiler-aware review and repair. | How much semantic checking and human review remain necessary? |
| GEPA | Reusable prompt evolution, including preliminary kernel experiments. | Does the improved instruction transfer to fresh application searches? |
| STOKE, OpenTuner, Halide 2019, TASO, Tensat, FFTW3, SPIRAL | Historical non-agent synthesis, adaptive tuning, joint graph/schedule search, and rule-generated transform search with persisted plans. | Which agent gains survive matched action, knowledge, checker and full search/training budgets? |
| Automated Design of Agentic Systems, AFlow, Meta-Harness, Harmony Harness, Harness Updating Is Not Harness Benefit | Automated agent or workflow design, multi-objective harness evolution and utilization counterevidence. | Which controller edits improve compiler search under comparable resources? |
| Harness-Delta Attribution, The Winner's Curse in Self-Improvement Loops, Who Grades the Grader?, Trusting Trust Revisited, SEAGym | Re-evaluations of existing method families (Meta-Harness, SkillOpt, AHE, GEPA, MIPROv2; DGM, SICA, Hyperagents) plus a held-out protocol: how much of a controller gain survives held-out evaluation, selection noise, grader collapse and poisoned evaluation sets. | What does a compiler-controller gain look like once overfitting, test-time compute and selection noise are removed? |
| Exo, Harness Evolution Hits a Ceiling, Spotify self-improvement loop, The Last AI Built by Humans, Singularity-Bench | Runtime self-editing behind a protected layer, controller-versus-weights choice, a production self-improvement loop, an RSI taxonomy, and agents building ML systems against human baselines. | Which parts of a compiler controller may edit themselves, and what must stay fixed? |
| Self-Improving Coding Agent, Darwin Gödel Machine, Hyperagents | Agent-code and improvement-procedure evolution. | Does better coding or agent design transfer to better compiler optimization? |
| AccelOpt, KOPE, AKLR | Learned kernel-search memory ablated against matched search (AccelOpt), kernel-search memory adaptation (abstract-only review), and a curated knowledge/skills/example-kernel bundle with a single-run on/off study (supplied knowledge, not learned memory). | Does learned or supplied knowledge improve fresh searches beyond repeated-task reuse, which component carries the effect, and how is stale experience retired after a toolchain change? |
| CoALA, Reflexion, Voyager, MemGPT, Zep, Storage-to-Experience survey | General agent-memory mechanisms (memory types, reflection, skill libraries, paging and consolidation, temporal invalidation); background, no compiler workloads. | Which of them, given equal budgets, improves compiler search on fresh workloads? |
| FlowCompile, Auto, AgentFlow, heterogeneous agent serving | Optimizer-workflow compilation, analysis, and placement. | Does this infrastructure help a compiler controller, independently of self-modification? |
| Agent Skills, SIGIL, SkCC, SkVM, SkillSmith, SKILL.state, DeepSeek Harness | Instruction packaging, skill compilation, and runtime state. | Which adjacent mechanisms improve long-running optimization? |
| Anthropic Claude C Compiler | Agent-assisted compiler construction. | What do construction experiments reveal about tests, specifications, and maintenance? |

Do not confuse similarly named systems: TritorX is Meta's operator-generation work; TIRx is TVM's compiler representation; Triton Low-level Language Extensions extends Triton. ForgeMegakernel and AMD KernelForge are different projects. The SkillSmith compilation paper and the SkillSmith co-evolution paper also have different goals. ForgeKernel (OpenBMB, November 2026, pending review) is a fourth name in that group, distinct from the indexed Kernel Forge harness (University of Michigan). ptxv (Meta's Blackwell verifier) is not `francois141/ptx_verifier` (the Volta analyzer) and not PTX Gym (the direct-PTX environment of AI as a Compiler); ModelBlaster is the model-and-backend successor of KernelBlaster, not a benchmark.

<a id="9-how-to-update-this-survey"></a>
<a id="decision-tree"></a>
<a id="search-scope-do-not-repeat-the-tirx-miss"></a>
<a id="search-scope-do-not-repeat-the-skillstate-miss"></a>
<a id="add-source-order"></a>
<a id="depth"></a>

## 9. How to maintain this guide

### Select evidence that can change a decision

Search the whole relevant compiler field, including strong non-agent alternatives. Prioritize sources that inform the objective, available actions, representation, validation, deployment, or hardware enablement. Keep generic coding-agent and chip-design material adjacent unless it connects to a compiler decision.

Walk primary papers, official documentation, repositories, and first-party engineering reports. Check mature stacks for recent changes; do not search only titles containing “language model” and “compiler.” If a language or tool is central to a claim, summarize the language or tool itself as well as the agent that uses it.

### Update in a coherent order

1. Read the current source, including its version, date, method, and evaluation conditions.
2. Add or update the source digest with organization, publisher, relevance tier, evidence type, and limitations.
3. Update the publication index and the product or repository map when relevant.
4. Revise affected design guidance, unresolved questions, and evidence records together.
5. Check the entire narrative for contradictory objectives, architecture assumptions, and timelines. If components, improvement loops, evaluation boundaries, or the forecast schedule changed, re-render the [blueprint figure](#33-a-starting-architecture-with-replaceable-components) with `python3 scripts/build_blueprint.py` and revise its caption.
6. Rebuild and inspect the survey PDF after the narrative is settled. Update slides only when requested or when their content is explicitly being revised; keep both transcript languages synchronized with any slide edit.
7. Record the change and run repository validation. Commit on the existing main branch and publish only when authorized; an explicit no-push instruction takes precedence.

### Write for a designer reading from beginning to end

Lead with the decision and explain its purpose. For substantial guidance, state the recommended starting point, benefit, tradeoff, conditions for choosing differently, and the experiment that would settle the choice. Use ordinary technical language and concrete examples.

Expand necessary abbreviations at first use. Keep established system names, but avoid strings of unexplained acronyms. Use descriptive link text and brief local explanations instead of symbol-heavy section references. Keep old record identifiers in the evidence register or compatibility anchors, not as the language of the argument. Prefer compact tables to dense cross-reference matrices.

### Keep the evidence honest

Distinguish a documented capability, an author result, independent corroboration, a recommendation, and a forecast. For numerical claims, state the baseline, measured object, target, workload, budget when known, and validation scope. Count related publications as one evidence family. Never describe a correctness-only result as a speedup or a kernel speedup as an application gain without application measurements. For self-improvement claims, identify the changed artifact: application, persistent memory, controller instruction/workflow, compiler component, or the improvement procedure itself. A feedback loop or an architecture diagram alone establishes none of these improvements.

Treat failures as current observations with possible solution paths. Describe what evidence would change the prediction. Never rewrite inconvenient evidence merely to preserve the agentic thesis or today's compiler architecture. Give every forecast a review date, an observable predicate, and an evidence rule; retain the original call when recording its outcome.

### Known coverage work

Deepen less mature source summaries before using them to change forecasts. Extend coverage of CPU, mobile, embedded, and distributed workloads. Track independent bring-up evidence and stronger controlled comparisons. Existing watchlists include Mosaic GPU, Mojo, HipKittens, and hardware-specific agent systems, plus adjacent workflow and skill-runtime research when it contributes to an executable compiler loop.
