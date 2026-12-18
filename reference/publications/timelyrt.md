# TimelyRT: Compiling LLM Serving Engines with Explicit Time

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Peking University (Bian, Yang, Li, Ma, Zhou, Zhuo); Teng Ma, independent researcher |
| **Publisher** | arXiv (cs.DC) |
| **Type** | paper |
| **Group** | Structured and distributed compilation |
| **Link** | [Primary source](https://arxiv.org/abs/2612.14413) |
| **Evidence tier** | B for whole-engine compilation: a serving engine generated from a 113–150 line specification, with a static checker and a cost model in place of an agent, measured against vLLM and SGLang — but the authors state throughput parity ("within 3%") only for compute-bound dense Qwen3-8B in §7.2, while their own Table 2 dense online row is 0.97/0.99 (ShareGPT) and 1.05/0.97 (Prefix-Agent) against vLLM/SGLang, so one dense cell lies outside 3% (ChatGPT 22:27, 16 December 2026); all-12-setup aggregate throughput ratios of 0.99–1.10× (not a non-dense subgroup range) with no declared tolerance, not the abstract's "up to 1.85×" |
| **Version / reviewed** | arXiv 2612.14413v1, submitted 9 December 2026 (v1 timestamp 06:12:11 UTC; announced a day later); abstract page and full HTML read 16 December 2026. Sat as a PENDING row at `reference/discovery/2026-12-13.md:1003` awaiting this read |

## Key contributions

A serving engine's hardest invariants are about *when*: a page must not be freed while a request
still reads it, a layer must not read a key-value slice before it is written, and a stream event
must fire after the work it guards. TimelyRT makes that ordering explicit in the source language.
Its **Timely** language describes one request's mathematics and its state formats with a logical
time coordinate attached, and a checker runs before lowering, rejecting uncovered dependencies,
premature buffer reuse, phase inversion and state-slice conflicts. From one intermediate
representation the compiler then emits a single-table host runtime plus fused kernels, deriving
buffer lifetimes and stream events rather than having an engineer maintain them.

The design point is worth naming precisely: this is a **conventional compiler for a whole serving
engine**. The search is a cost model over schedules, not an agent proposing and testing code.

## Summary

Built and measured on four model shapes — Qwen3-8B (dense), Qwen3-0.6B (host-bound), Qwen3-30B-A3B
(mixture-of-experts) and Qwen3.5-27B (a three-state hybrid) — across 1–2× H100 (80 GB HBM3),
1–4× A100 (80 GB HBM2e) and 1–2× RTX 4090 (24 GB GDDR6X), over NVLink (NV12), single-switch PCIe
(PXB), dual-socket PCIe (SYS) and non-P2P PCIe (NODE) interconnects. Baselines are vLLM v0.14.1 and
SGLang v0.5.8.post1, with Pie v0.4.0 and [megakernel-zoo](megakernel-zoo.md) added on single-GPU
Qwen3-8B. Post-warmup GPU memory is matched within ±256 MiB. Workloads are ShareGPT, a Prefix-Agent
trace with shared 4K–8K tool prefixes, a 120-second BurstGPT surge, and mixed 1P1D traffic
(8K–16K prefill, 512-token decode), with Poisson arrivals at 0.25–1.15× vLLM's saturated rate and
greedy decoding.

## Key takeaways

- **Read the table, not the abstract.** The abstract claims "up to 1.85× higher throughput and 7.6×
  lower p95 latency". The body ties the 1.85× to **one cell**: Qwen3-0.6B at concurrency 32
  (1.69× against SGLang), and the 7.6× to decode p95 inter-token latency against a *colocated*
  SGLang in a 2×A100 prefill/decode split. **Table 2's geometric means** are the honest headline. Each workload's mean is over **12 setups**,
  and the two workloads together make the 24 online cells (ChatGPT/Codex 21:38, 16 December 2026:
  the first wording read as if each workload's mean spanned all 24): on ShareGPT, throughput **1.05×** vLLM and
  **1.09×** SGLang, p95 time-to-first-token 0.70× / 0.60×, p95 time-per-output-token 0.93× / 0.77×;
  on Prefix-Agent, throughput **1.10×** vLLM and **0.99×** SGLang, TTFT 0.47× / 0.90×, TPOT
  0.81× / 1.00×. On dense Qwen3-8B the authors' §7.2 says throughput is "within 3%" of both, which is where the word **parity** is
  claimed; Table 2's dense online row (four setups) is actually 0.97× / 0.99× on ShareGPT and 1.05× / 0.97× on
  Prefix-Agent, so the 1.05× cell is outside 3% and the claim is the authors' compute-bound reading, not every dense cell (ChatGPT 22:27); across the twelve setups of each workload the throughput means run 0.99–1.10× and no
  run-to-run tolerance is declared for that comparison, so "parity" there is a reading rather than
  a measured equivalence (ChatGPT/Codex 21:38).
- **The latency result is the real one.** The four Table 2 time-to-first-token ratios are 0.70 and 0.60 (ShareGPT, against vLLM and SGLang) and 0.47 and 0.90 (Prefix-Agent), which is a **10–53% reduction across those four all-12-setup aggregate ratios** — 30% and 53% against vLLM, 40% and 10% against SGLang (ChatGPT/Codex 21:30, 16 December 2026: the first wording said 30–53% and dropped the 10% cell). It is not a bound on subgroups or cells: these are aggregate ratios over all twelve setups, and individual groups go the other way: Table 2's dense Prefix-Agent TTFT is 1.22× and single-GPU MoE Prefix-Agent TTFT 1.50× against SGLang, dense ShareGPT TPOT 1.18× against vLLM and dense Prefix-Agent TPOT 1.15× against SGLang (ChatGPT 23:27, 16 December 2026), so the comparison is workload-dependent and no group-level bound follows. With throughput near parity on the dense subset (0.97–1.05×) and aggregate throughput ratios of 0.99–1.10× (no declared tolerance), that is a win for **the evaluated system as a whole**, and the design story says it comes from scheduling and derived buffer lifetimes — but the paper runs no ablation separating those from the fused kernels or the single-table runtime, so the attribution is the authors' account and not a measured decomposition (ChatGPT/Codex 21:38). The throughput claim is not the result.
- **Specification cost, which is the engineering claim.** 113–150 lines of Timely per deployment
  across 20 deployments, generating 6.8K–16.2K lines of C++20 and Triton; build time 13.2–22.5 s
  warm and 23.7–50.1 s cold; porting code reduced 23–55× across four tasks.
- **What the checker establishes.** It caught **all 30 injected concurrency bugs with zero false
  positives**, in O(L) time (13.5–42.1 ms for 8–128 layers), and pruned 84.1% of a 414-schedule
  space in 1.29 s. The cost model picks plans within **97.2–100% of the exhaustive optimum** across
  four deployments. That is an empirical bug-injection result, not a proof about all generated code,
  and the paper does not claim otherwise.

## Why it matters for this survey

This is the strongest recent **conventional comparison arm** for the whole-engine scope that
[A Megakernel per Model](megakernel-zoo.md) and [vibesys](vibesys.md) approach with agents, and it
lands on §5.3 row 2 (wider synthesis matched against restricted search) and row 3 (coordinated
whole-step decisions compared against a strong conventional optimizer) from the non-agent side. The
comparison is unusually direct: megakernel-zoo is one of its baselines, and **TimelyRT "stays within 3.7%" of megakernel-zoo on median decode time-per-output-token at concurrency 1** (§7.2, the paper's own bound; it does not say which side the gap falls on, and Figure 9's plotted values are unread, so no direction is claimed here) (one H100; a timing comparison, not causal evidence about agent authorship) while TimelyRT is 1.06× higher in throughput at concurrency 64. Both are the paper's own figures and both are decode time-per-output-token and throughput respectively, not p95 latency. The paper itself calls this baseline "megakernel-zoo's handwritten Hopper megakernel" (§7.2) and never says an agent wrote it; the agent authorship is the megakernel-zoo repository's own account (Claude GitHub Action, 16 December 2026, re-read of v1 for ChatGPT/Codex 21:46). Two methods at the same scope, measured against each other on the same hardware, is
exactly what the §5.8.4 experiment asks for and almost never exists.

Its 97.2–100%-of-optimum cost model matters for the same reason the
[2019 Halide autoscheduler](halide-autoscheduler-siggraph19.md) ablation matters: when a cost model
over a restricted schedule space is already near the exhaustive optimum, an agent's remaining
headroom is in *widening the space*, not in searching it better. Any agent result at this scope
should now be read against TimelyRT's geometric means rather than against stock vLLM.

It does **not** move the 2027 predicate. The engine is compiled by a cost model, so there is no
agentic optimization to count, and the tally stays at 1 of 2 with
[Together Compiler](together-compiler.md) the only qualifier.

## Limits / caveats

- **Self-reported, single group, unreproduced**, and a v1 preprint six days old at review.
- The abstract's headline numbers are single cells. Anyone citing 1.85× without the geometric means
  is citing a best case; this digest treats Table 2 as the result.
- Hybrid-model results are mixed (1.04× SGLang throughput on Prefix-Agent), and the authors note
  that **vLLM disables hybrid prefix caching in its comparison** — a baseline configuration caveat
  of the kind §5.6 says to record.
- Multi-tier prefix offloading is outside the engine-core scope the paper measures (its §9).
- The authors state that **coding assistants (Codex, Google Antigravity) were used during
  implementation** while the abstractions and semantics were authored by the team. That makes the
  development-cost comparison against an agent-written engine ambiguous rather than clean: this is a
  conventional compiler built partly with agent help, and neither side's human hours are reported.
- No correctness evaluation against a reference implementation on held-out inputs is reported
  beyond the injected-bug study; the checker's guarantee is about the four rejected classes, and 30 of 30 injected bugs is a detection study, not a general correctness proof.
- **What would change the reading.** The 2×2 this guide keeps asking for: {restricted, expanded
  schedule space} × {cost-model search, agent loop} on the Timely specification itself, at matched
  wall-clock budget, reporting application throughput and correctness. TimelyRT supplies a clean
  left-hand column at engine scope, the first such arm among the sources in this index (not a claim about the field).
