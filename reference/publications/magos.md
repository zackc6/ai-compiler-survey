# MAGOS: An Autonomous Megakernel Agent for Jointly Optimizing Task Graphs, Operators, and Schedules

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Zhejiang University · Peking University · AgiBot (Xingbo Gao, Zhejiang; Lingxiao Ma, Peking; Yunchao Jiang, Ruxia Zhang, Xiao Ma, Tong Meng, Yang Yang, Yuling Zhou, Ruiyang Zhou, Honglin Wang, Jiawei Li and Maoqing Yao, AgiBot), from the arXiv v1 author block |
| **Publisher** | arXiv · GitHub (`AgibotTech/MAGOS`) |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv:2612.36795](https://arxiv.org/abs/2612.36795) · [repository](https://github.com/AgibotTech/MAGOS) |
| **Evidence tier** | **A** — it directly informs the restricted-actions-versus-wider-scope design decision with a seven-arm **action-scope ablation** over every nonempty subset of its three scopes from one shared baseline; the arms' proposal counts are not equal (graph+operator got one extra proposal), and no arm composes independently optimized components |
| **Version / reviewed** | arXiv:2612.36795v1 [cs.DC], 22 December 2026, read 28 December 2026 (ablation section, Figure 6 text, author block); repository pinned at commit `afeeaf1e5a420f8b78be918ad99a2c70db55cc8a` (24 December 2026), read 28 December 2026, including the published per-target assets, the [ablation report at that commit](https://github.com/AgibotTech/MAGOS/blob/afeeaf1e5a420f8b78be918ad99a2c70db55cc8a/megakernel_models/qwen3_5_4b/hardware/rtx5090/batch1/ablation/report/README.md) and the measurement protocol |

## Key contributions

MAGOS is an agent that builds and tunes **persistent decode megakernels** — single GPU kernels that run a whole language-model decode step without returning to the host between operators. It reads GPU traces and device counters to locate where the kernel stalls, then revises the kernel along three scopes, which the project calls **GOS**:

- **G, the task graph**: what the units of work are and how they depend on one another, including when a produced tile is published relative to its first use.
- **O, the operator**: how each unit is implemented, including page utilization, the operator pipeline, and which warp issues a prefetch and on what trigger.
- **S, the schedule**: which worker each task sits on and in what order, over fixed per-worker FIFO queues.

Published runbooks (`skills/optimize-megakernel`, `skills/diagnose-megakernel`) pair each observed bottleneck with the scope that addresses it and with a **paired control**, and require each proposal to be stated as an observable prediction before it is measured. Every candidate is checked for finite logits, cosine similarity, maximum absolute error, RMSE and top-1 agreement against committed Hugging Face reference logits, with tracing off and candidate and control alternated under identical state restoration.

The architectural claim is that these three scopes are not separable: a schedule is only as good as the graph whose dependencies it orders, and an operator's prefetch is only as good as the schedule that leaves room for it. The ablation is the test of that claim.

## Summary

The repository publishes **17 targets across 9 models** on three GPUs, each target carrying a committed task graph, worker plan, fixed inputs, shared reference logits and results. A published asset uses **one implementation, graph and schedule across all four context lengths** (16, 128, 1,024 and 8,192 tokens), so a target is a single artifact rather than four tuned ones.

| GPU | Models | Batch sizes | MAGOS logical MBU | Geometric-mean throughput gain | Speedup vs. MPK |
|---|---:|---|---:|---:|---:|
| RTX 4090D (24 GB) | 5 | 8 | 75.15%–92.39% | +5.74% | 1.147× |
| RTX 5090 (32 GB) | 5 | 8 | 74.71%–93.20% | +11.88% | 1.197× |
| H100 SXM (80 GB) | 1 | 1, 2, 4, 8, 16 | 78.51%–88.68% | +7.00% | 1.488× |

The baselines are unusually strong, and that is the point worth carrying. For vLLM and SGLang the authors swept the attention backend (FlashAttention, FlashInfer, Triton), `torch.compile` on and off, and the CUDA Graph setting **independently for each model, GPU and batch size**, then kept the configuration with the lowest geometric-mean decode latency. The reported gain is against **the faster of the two tuned engines at each point**, with Mirage Persistent Kernel (MPK) as a second, megakernel-shaped comparator. A separate comparison against Hazy (Llama 3.2 1B Instruct, H100 SXM, batch 1, 8,192 tokens) gives 0.968 ms per decode step against 4.561 ms, a 4.71× speedup.

The **GOS ablation** (Qwen3.5-4B, RTX 5090, batch 1) runs seven independent searches, one per nonempty subset of {G, O, S}, all starting from the same dense BF16 megakernel of 84,456 tasks assigned round-robin to 170 worker queues, with shared inputs and reference. The paper counts the common baseline as round 1: "Each search then evaluated 29 proposals, with one additional proposal for G+O." So six arms saw 30 rounds and G+O saw 31. The repository's ablation report gives each arm's final logical MBU with the relative gain over round-robin; the G+O row is the result of that extra proposal (below):

| Variant | 16 tokens | 128 tokens | 1,024 tokens | 8,192 tokens |
|---|---:|---:|---:|---:|
| RR (baseline) | 67.39% | 67.28% | 66.11% | 58.01% |
| G | 81.12% (+20.38%) | 81.07% (+20.49%) | 81.06% (+22.62%) | 81.04% (+39.70%) |
| O | 76.80% (+13.96%) | 76.68% (+13.96%) | 75.60% (+14.36%) | 68.05% (+17.30%) |
| S | 71.27% (+5.75%) | 71.16% (+5.77%) | 69.83% (+5.63%) | 60.72% (+4.67%) |
| GO | 84.10% (+24.79%) | 84.06% (+24.94%) | 83.86% (+26.86%) | 82.97% (+43.03%) |
| OS | 82.84% (+22.92%) | 82.60% (+22.76%) | 80.43% (+21.67%) | 67.55% (+16.44%) |
| GS | 80.74% (+19.81%) | 80.74% (+19.99%) | 80.75% (+22.15%) | 80.77% (+39.23%) |
| **GOS** | **86.83% (+28.85%)** | **86.78% (+28.98%)** | **86.56% (+30.94%)** | **85.77% (+47.84%)** |

**Trajectory peaks and final measurements are different numbers.** The paper's Figure 6 text reports the first-30-round peaks at 8,192 tokens: "the joint search peaked at 85.74% MBU at 8192", against "82.43% for G+O, the strongest restricted trajectory shown". "The additional G+O proposal reached 82.97%", which is the G+O figure in the table above; GOS's 85.77% is the repository's final-implementation measurement of the artifact whose trajectory peak was 85.74%. Read at equal proposal count, the joint lead over the best restricted arm at 8,192 tokens is 85.74% against 82.43%, about 3.3 points; read from the final table it is 2.8 points, with G+O on one more proposal. The paper also notes: "The ranking of the restricted searches depends on context length.".

**The winning GOS artifact keeps the baseline schedule.** In the joint search the agent "tested five schedule edits and ultimately retained RR on the revised graph of 48,432 tasks", and the paper attributes the peak to "a round 29 operator edit" that parallelized a reduction. So the joint arm's final schedule is round-robin over a graph revised from 84,456 to 48,432 tasks, and its lead over G+O is not shown to come from schedule revision. Whether allowing schedule edits helped the search reach the winning graph and operator is plausible and untested.

## Key takeaways

**The joint arm has the highest final measurement at every context length, and the margin over the best single scope is modest.** At 8,192 tokens GOS reaches 85.77% against 81.04% for the graph alone — 4.73 points of the 27.76 that separate round-robin from GOS. Graph revision alone captures roughly five sixths of the total movement at long context. So the ablation supports "joint helps" and does not support "only joint helps"; a reader who wanted to argue that one well-chosen scope is nearly enough can do so from this table.

**Pairs are not uniformly better than their members.** At 8,192 tokens GS (80.77%) is marginally below G alone (81.04%), and OS (67.55%) is below O alone (68.05%). These are single-run reversals: each arm is one unreplicated search with no seeds or repeats published, and the gaps (0.27 and 0.50 points) are compatible with search variance or with how the shared proposal budget was spent across scopes. They are enough to show that a "more scopes, more gain" ordering does not hold in this one run; they are not evidence of negative interaction effects between scopes.

**The gain concentrates where the baseline degrades, and the schedule is not what degrades.** The baseline artifact falls from 67.39% to 58.01% as context grows from 16 to 8,192 tokens, while GOS holds between 86.83% and 85.77%. The original graph and operator implementation lose more logical MBU as context grows than the revised artifact does under the same scheduling policy — **both** keep round-robin — so the experiment cannot attribute the baseline’s degradation to scheduling. The absolute MBU gain from the baseline artifact to GOS is 19.4 points at 16 tokens and 27.8 points at 8,192.

**The denominator is a single GPU decode step, not application throughput.** Timing runs from fixed inputs and cached state to full-vocabulary logits and **excludes prefill, CPU scheduling and sampling**. The headline metric is *logical* memory bandwidth utilization: counted useful bytes (weights, plus KV per token and per-request embeddings scaled by batch) divided by *nominal* device bandwidth times elapsed time. It is therefore an accounting ratio against a datasheet figure, not measured DRAM traffic, and a value near 93% does not mean the kernel moved 93% of achievable bandwidth.

**Search cost is not reported.** The ablation fixes the proposal count per arm (29 after the shared baseline, 30 for G+O), not GPU time or controller cost. Neither the paper nor the repository names the agent's model or gives a token count, dollar figure or wall-clock budget; Algorithm 1 takes a budget *B* as input with no value stated.

## Why it matters for this survey

This is the first source in the index to publish an **action-scope ablation** for an agentic optimizer: the same agent, baseline, inputs and reference, with the scopes it may edit varied over every nonempty subset. That makes it useful evidence for the restricted-actions-versus-wider-scope question and limited support for wider actions. It is not a test of coordinated optimization in the sense the 2029 predicate uses: no arm optimizes components independently and then composes them, the proposal counts are not equal, there is no non-agent joint search, the denominator is one decode step, and the winning artifact retained the baseline schedule.

It also strengthens the non-agentic comparison the survey keeps asking for. The baseline here is not a default install: it is vLLM and SGLang swept over attention backend, `torch.compile` and CUDA Graph per model, GPU and batch size, with the faster of the two taken at each point, plus MPK as a megakernel-shaped comparator. Gains of +5.74%, +11.88% and +7.00% against that are small numbers honestly earned, and they sit in useful contrast to the larger figures reported elsewhere in the index against weaker baselines.

On lineage: the persistent-megakernel target and the MPK comparator put this in the same family as the megakernel work the index already holds, and the single-plan-across-contexts constraint is the same bet that TIRx Harness's contract library makes — that a fixed artifact checked once is worth more than a per-shape retune. Where the two differ is the scope of the guarantee: TIRx Harness proves a schedule class safe, MAGOS measures a plan fast.

## Limits / caveats

**Primary-source scope.** The paper was read on 28 December 2026 for its author block, its ablation methodology and its Figure 6 text; it has no explicit limitations section. The repository is pinned at commit `afeeaf1e5a420f8b78be918ad99a2c70db55cc8a` (24 December 2026), and the per-arm final table above is the [ablation report at that commit](https://github.com/AgibotTech/MAGOS/blob/afeeaf1e5a420f8b78be918ad99a2c70db55cc8a/megakernel_models/qwen3_5_4b/hardware/rtx5090/batch1/ablation/report/README.md); the paper's text agrees with it on the G+O final figure (82.97%) and the GOS trajectory peak (85.74%) and its final measurement (85.77%) are reconciled above.

**One ablation, one model, one GPU, one batch size.** The GOS table is Qwen3.5-4B on an RTX 5090 at batch 1. It does not establish that the joint arm wins on a larger model, on a datacentre part, or at batch sizes where the kernel is less bandwidth-bound; the H100 results exist but carry no ablation. A single configuration is thin ground for a claim about whether coordination is necessary in general.

**Thirty rounds is a budget, not a convergence proof.** Each arm is cut off at nearly the same proposal count (G+O got one more), which is a reasonable but not exact control for comparing arms and leaves open whether a single-scope arm given 90 rounds reaches the joint arm's result. Without a budget sweep the table cannot distinguish "joint optimization finds something separate optimization cannot" from "joint optimization finds it sooner".

**The experiment that would settle it** is a replicated, equal-cost comparison: GOS, G+O, independently optimized components composed afterwards, and a conventional joint search, with identical feedback and validation, on at least two workload families and two GPUs, reporting proposal counts, GPU time, controller cost, final schedules and application throughput. If the restricted and composed arms plateau below the joint arm, the evidence for joint search strengthens; if they converge to it more slowly, the advantage is search efficiency rather than reachability, which is the weaker reading this survey should adopt until shown otherwise. No finite budget sweep proves that coordination is necessary.
