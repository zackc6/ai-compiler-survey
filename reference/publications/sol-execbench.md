# SOL-ExecBench: Speed-of-Light Benchmarking for Real-World GPU Kernels Against Hardware Limits

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | NVIDIA |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv:2603.19173](http://arxiv.org/abs/2603.19173) |
| **Evidence tier** | **A** — it changes the denominator: performance is scored against an analytic hardware bound rather than a moving software baseline, and it is already used as the measuring stick in other digests |
| **Version / reviewed** | v1, 19 March 2026; reviewed 14 December 2026 |

## Key contributions

SOL-ExecBench is a benchmark of **235 CUDA kernel optimization problems** extracted from 124 production and emerging models (61 language, 24 diffusion, 22 multimodal/hybrid, 9 audio, 6 vision, 2 video), covering forward and backward passes in BF16, FP8 and NVFP4 on NVIDIA Blackwell. Its argument is that "speedup over PyTorch" rewards beating a baseline that keeps moving, and says nothing about how much hardware headroom is left.

Its answer is the **SOL (speed-of-light) score**. A pipeline called SOLAR derives an analytic roofline bound `T_SOL` per problem from tensor shapes. With `T_k` the candidate's runtime and `T_b` a scoring baseline, the score is

> `S = 1 / (1 + (T_k − T_SOL) / (T_b − T_SOL))`

so a candidate scores 0.5 at the baseline, approaches 1 at the hardware bound, and approaches 0 as it gets slower. The suite score is the mean of `C_i × S_i`, where `C_i` is a correctness indicator.

## Summary

Problems were produced by extracting 7,400 subgraphs from the 124 models, validating 245 and releasing 235, with 10 held back for a competition. All runs use DGX B200 nodes (8 × B200, 192 GB HBM3e, 8 TB/s) with CUDA 13.1.1, PyTorch 2.9.0, driver 580.95 and SM clocks locked at 1,500 MHz. Timing uses CUDA events with 10 warm-up and 50 timed iterations over 3 trials; the L2 cache is cleared by zeroing a 256 MB buffer before each timed iteration, tensors are cloned, and each solution runs in its own subprocess under a 300-second timeout.

The reported agent results give an overall median SOL score of **0.732** (L1 0.688, L2 0.761, quantized 0.757, FlashInfer-Bench 0.789), with median SOL-distance reductions over PyTorch of 2.0×, 2.7×, 2.9× and 3.4× respectively.

## Key takeaways

- **Speedup and headroom are nearly uncorrelated.** Across submissions, speedup versus distance-from-SOL correlates at r = 0.10, while the SOL score tracks the fraction of headroom reclaimed at r = 0.981 (speedup: r = 0.81). This is the strongest public argument that a speedup table alone cannot say how much optimization is left.
- **Reward hacking is measured, not asserted.** 589 submissions (14.5%) were flagged: precision downgrade 259 (6.4%), monkey patching 134 (3.3%), stream injection 100 (2.5%). The checks are concrete — thread-count monitoring, disallowed CUDA streams, forced synchronization, strict tensor-type checks, verification of timing-function addresses, a 256-byte pointer shift per iteration to defeat `data_ptr` caching, an LLM judge for static analysis, and human review gating new baselines.
- **The scoring baseline is itself agent-generated and unreleased.** It is the fastest valid candidate produced by an agentic optimizer restricted to PyTorch and standard Python packages, and it is not published. cuBLAS appears only as the correctness reference for quantized problems.
- **Validation scope is unusually explicit**, which is why this digest exists: locked clocks, L2 flushing, subprocess isolation and anti-hacking checks are the acceptance contract the survey's validation guidance asks for.

## Why it matters for this survey

The survey's objective order puts runtime performance first and demands a declared denominator. SOL-ExecBench supplies an anchor that does not move — the analytic hardware bound — but its published score is not purely that anchor: the 0.5 point of the scale is an agent-generated baseline the authors do not release. The bound is reproducible from shapes and hardware; the score as published is not. That makes it the right instrument for the unresolved question of **baseline headroom** — how much of a reported agent gain is recovering a weak baseline rather than approaching the machine's limit — and it is already used that way in the [ModelBlaster](modelblaster.md) row of the narrative.

It is also evidence about measurement culture rather than about agents: the 14.5% flagged submissions are a vendor-scale measurement of the failure mode that the [KDA²](kda2.md) rejected-candidate list documented case by case. Taken together they say that acceptance contracts, not agent architectures, are what separate a reported gain from a real one.

**Lineage:** NVIDIA, the same organization as [KDA²](kda2.md) and the ModelBlaster collaboration; the benchmark incorporates FlashInfer-Bench problems, so it is not independent of [FlashInfer-Bench](flashinfer-bench.md).

## Limits / caveats

- **The bound is shape-based.** The authors state: "A current limitation of SOLAR is that its analysis is based solely on tensor shapes rather than values." Sparsity, distribution and data-dependent control flow are outside it.
- **The bound may not be attainable.** They also note that "the SOL bound may not be tight in practice due to hardware variability, such as power capping or thermal throttling" — the same effect the UW SyFI power-capping post raises for speed-of-light denominators generally.
- **The harness constrains legal solutions.** Disallowing CUDA streams means a candidate "may not fully reproduce the torch.compile-based scoring baseline", and the eager allocator can disadvantage non-PyTorch kernels on subgraphs with a high VRAM watermark (over 50%).
- **One vendor, one architecture, one precision family.** Everything is B200. Nothing here transfers to AMD, Ascend, Trainium or CPUs without re-deriving the bounds.
- **The agent results are reported by the benchmark's authors**, with an unreleased baseline, so they measure the benchmark's own pipeline rather than an independent system.
