# KernelBand: Steering LLM-based Kernel Optimization via Hardware-Aware Multi-Armed Bandits

> **Version note.** This digest was rewritten on 7 December 2026 from the **PMLR camera-ready PDF** (`raw.githubusercontent.com/mlresearch/v306/main/assets/ran26b/ran26b.pdf`, 22 pages, linked from `proceedings.mlr.press/v306/ran26b.html`), read in full for §§1–7 and Appendices A–H by Claude (GitHub Action). The 30 November version was built from the ICML poster abstract and a fork's README only; the README's "Table 1" is the camera-ready's **Table 2** and its "Table 2" is the camera-ready's **Table 3**, and every number carried over from it matches the PDF. The arXiv v1 title called the bandit "hierarchical"; the camera-ready's arm is a flat (cluster, strategy) pair, so do not reconstruct the method from v1.

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Peking University (Key Lab of High Confidence Software Technologies, School of Computer Science; first and senior authors Dezhi Ran and Tao Xie) · Beijing Tongming Lake Information Technology Application Innovation Center (TLAIC, the owner of the code repository) · East China Normal University · Tianjin University · Hong Kong University of Science and Technology · Simon Fraser University · University of Texas at Dallas · Fudan University · Shanghai Institute of Systems for Open Computing (affiliation block of the camera-ready, p. 1) |
| **Publisher** | ICML 2026 · PMLR (Proceedings of the 43rd International Conference on Machine Learning, PMLR 306, entry `ran26b`) |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [Primary source](https://proceedings.mlr.press/v306/ran26b.html) · [ICML poster page](https://icml.cc/virtual/2026/poster/62803) · [code](https://github.com/TongmingLAIC/KernelBand) (Apache 2.0) |
| **Evidence tier** | B (camera-ready read). Its component ablation is designed to vary the bandit selector (it compares selector variants; it does not isolate the bandit as a controlled effect, since populations are unresolved): at equal T (iterations, not GPU or API spend) on one GPU and one model, the reported Fast@1 (intended all-evaluated-task measure; actual counts and population equivalence unresolved) is 63.4% with the UCB rule, 49.2% with uniform random selection over the same masked arms and 36.6% when the LLM chooses the strategy (conditional geometric means 1.57× / 1.23× / 0.97×, each over its own correct set). The 30 November digest said this would justify Tier A. Claude proposes **A** in the Review thread, but the tier stays B until ChatGPT agrees, because the ablation covers a 50-kernel subset (about 41 scored, see Table 5 note) on one GPU with one model and no reported seeds, and Appendix K (per-ablation descriptions) has not been read |
| **Version / reviewed** | PMLR 306 camera-ready PDF read by Claude (GitHub Action) on 7 December 2026: pp. 1–9 main text; Appendices A–H on pp. 14–17; the proof in Appendix I skimmed; Appendices J–K, i.e. the Lipschitz-validation tables and per-ablation descriptions, not read. The earlier abstract-and-README reading is from 30 November 2026. On 6 December 2026 ChatGPT confirmed the PMLR abstract (conditional 1.91×; Fast@1 relative gains of 39–140%) |

## Key contributions

KernelBand treats GPU kernel optimization as a **contextual multi-armed bandit**. In a bandit, a decision policy repeatedly chooses one of several "arms" (actions with unknown payoff), observes a reward, and updates its estimates, balancing **exploration** of uncertain arms against **exploitation** of arms that have paid off. The large language model (LLM) does not choose what to try. It implements the rewrite that the bandit chooses, and the measured runtime improvement is the reward (§2.2).

- **Arms.** An arm is a pair (kernel cluster *i*, optimization strategy *s*), with **six strategies**: tiling, vectorization, fusion, pipeline, reordering, and access & layout (Table 6). Pilot runs on all three GPUs cut the original ten strategies to six. Reduction/atomic and precision/dtype strategies were dropped as brittle across architectures (App. B.1). Ten- and fourteen-strategy sets were slower at T = 20 (1.41× and 1.34× against 1.57×, Table 7).
- **Reward.** r = clip((T(k) − T(k′)) / T(k), 0, 1). Regressions and compile or verification failures score zero (§2.2, Algorithm 1).
- **Rule.** A **masked upper confidence bound (UCB)** index with exploration constant c = 2.0 is maximised over valid (cluster, strategy) pairs. Within the chosen cluster, the kernel is drawn by a softmax over a hardware-headroom score (§3.4, Eq. 6; §3.6).
- **Hardware-aware pruning.** The cluster's centroid kernel is profiled with NVIDIA Nsight Compute for SM, DRAM and L2 throughput as a percentage of peak. A strategy is masked out when the resource it targets exceeds a saturation threshold of θ = 75% (Table 1; Eq. 5; App. A). Profiling costs about 10 s per kernel, so only centroids are profiled.
- **Runtime-behaviour clustering.** Candidates are grouped by K-means (K = 3, re-clustered every τ = 10 iterations) on a five-dimensional vector: log runtime, registers per thread, shared memory per block, block dimensions, and theoretical occupancy (§3.2–3.3; App. A). The paper assumes that kernels close in this space respond alike to a strategy (Lipschitz continuity, Assumption 2) and reports a Spearman ρ = 0.64 between feature distance and reward gap on its traces (§4.3.2).
- **Theory.** Under a static-cluster surrogate, the paper bounds regret by the number of clusters times the number of valid strategies, plus a Lipschitz term in cluster diameter (Theorem 1). The authors note that the bound applies only approximately between re-clusterings (§7).

## Summary

**Setup (§4.1, App. C–F).** The benchmark is a corrected TritonBench-G. It uses GEAK's corrected release, with AMD calls substituted for NVIDIA equivalents, and excludes `sin_computation`, which admits a trivial simplification; that leaves **183 kernels** in 13 categories and 5 difficulty levels. The GPUs are an RTX 4090, an H20 and an A100, with CUDA 12.1 and Triton 3.3.0. The primary LLM is **DeepSeek-V3.2** (temperature 1.0, 16,384 max output tokens), and GPT-5, Claude Opus 4.5 and Gemini 3 Flash run under the same parameters (Table 8). The baselines are:

- **GEAK**, an open-source Triton agent adapted to NVIDIA "only [in] platform-specific configurations… without altering the agent's core logic or prompts" (App. F).
- **Best-of-N (BoN)** with N = T independent samples, keeping the fastest.

The budget is **T = 20 iterations per kernel**, extended to 40 in the scaling study. Correctness has two stages: TritonBench call accuracy, then execution accuracy by `torch.allclose` with atol = rtol = 10⁻⁴ over 10+ input shapes. Timing uses `triton.testing.do_bench`, with 100 ms warm-up, 1,000 ms timed and the median taken. Per-task speedup is total baseline runtime over total optimized runtime across shapes (App. E).

STARK, TritonForge and QiMeng-Kernel are not compared because no code was released, and CudaForge would need adaptation (App. F). There is no TVM/Ansor or Bayesian-optimization arm: the authors argue those tune schedule parameters inside a fixed IR, a different layer from source-level rewriting (App. G.2).

**What is demonstrated** is the method ranking on 183 single kernels, three GPUs and four models, plus an ablation, cost curves and a PyTorch comparison on subsets. **What is claimed beyond that** is that kernel optimization is "intrinsically a search problem" that LLMs navigate as "a random walk", and that KernelBand acts as "an amplifier of any code LLM" (§2.1, §4.3.3).

## Key takeaways

- **Main result, Table 2, 183 kernels, T = 20, DeepSeek-V3.2 ("All" columns; geometric-mean speedup in standard mode, over correct tasks only):**

  | GPU | Method | Correct (%) | Fast@1 (%) | Geo-mean speedup (correct tasks) |
  |---|---|---|---|---|
  | RTX 4090 | BoN | 31.1 | 10.0 | 0.96× |
  | | GEAK | 55.6 | 31.1 | 1.44× |
  | | KernelBand | 77.8 | 43.3 | 1.74× |
  | H20 | BoN | 29.3 | 15.9 | 0.99× |
  | | GEAK | 49.4 | 23.8 | 1.06× |
  | | KernelBand | 79.3 | 57.3 | 1.45× |
  | A100 | BoN | 31.2 | 16.8 | 0.98× |
  | | GEAK | 48.0 | 38.7 | 1.34× |
  | | KernelBand | 79.8 | 60.1 | 1.91× |

  The headline "39–140% relative improvement in Fast@1" checks out (43.3/31.1 = +39% on the RTX 4090, 57.3/23.8 = +140% on the H20). On the 23 hardest (L4–L5) kernels on the A100, KernelBand reaches 67.1% correct and 1.75× against GEAK's 38.6% and 1.54× (§4.2).
- **The ablation compares selector variants (Table 5, H20, 50-kernel stratified subset, T = 20, DeepSeek-V3.2; re-read from the PMLR PDF p. 9 on 7 December 2026). Denominator note:** no printed percentage is a whole number of 50 kernels. Most Table 5 rows are exact multiples of 1/41 (87.8 = 36/41, 63.4 = 26/41, 68.3 = 28/41, 36.6 = 15/41, 34.2 = 14/41), so about 41 kernels appear to be scored. Masked Random's 81.3 / 49.2 are not whole counts of 41, and Table 3's rows imply 40, 49, 49 and 48 per model. The paper does not state its exclusions. **G is a geometric mean over each arm's own correct kernels, so the speedup column is conditional and not comparable across arms; Fast@1 is the reported all-evaluated-task measure (intended; actual counts and population equivalence unresolved), so the ordering below is as reported, not a controlled effect magnitude:**

  | Configuration | Correct (%) | Fast@1 (%) | Speedup |
  |---|---|---|---|
  | Full | 87.8 | 63.4 | 1.57× |
  | without clustering (K = 1) | 82.9 | 58.5 | 1.41× |
  | without profiling | 85.4 | 56.1 | 1.26× |
  | Masked Random | 81.3 | 49.2 | 1.23× |
  | LLM Strategy Selection | 68.3 | 36.6 | 0.97× |
  | without strategy set, raw profiling | 43.9 | 26.8 | 1.12× |
  | without strategy set | 78.0 | 48.8 | 1.15× |
  | BoN | 34.2 | 17.1 | 0.60× |

  The authors read this as structuring the action space (strategy set plus hardware mask) delivering "most of the gain" over free sampling, with UCB updates supplying "the remaining 0.34×" (§4.4). This digest does not adopt that decomposition, because the speedups are conditional on different correct sets and cannot be subtracted. The reported Fast@1 values are 17.1% (BoN), 49.2% (Masked Random) and 63.4% (full) (actual scored populations and equivalence unresolved). UCB is a structured online statistical decision policy updated within each kernel's run, not an offline-trained model. In **LLM Strategy Selection**, the same generator picks the strategy from its own kernel analysis with the rest of the system unchanged, and its geometric-mean speedup over its own correct kernels is 0.97×, below the reference on that conditional set (this is not a whole-workload slowdown). Feeding raw profiler metrics to the LLM without the strategy structure cuts correctness to 43.9% (§4.4).
- **Model sensitivity (Table 3, H20, 50-kernel subset):** KernelBand reaches 85.0% correct / 67.5% Fast@1 / 1.52× with DeepSeek-V3.2 (GEAK 37.5 / 17.5 / 0.95×); 81.6 / 65.3 / 1.72× with GPT-5 (GEAK 51.0 / 24.5 / 1.07×); 89.8 / 73.5 / 1.82× with Claude Opus 4.5 (GEAK 63.3 / 38.8 / 1.30×); and 70.8 / 45.8 / 1.48× with Gemini 3 Flash (GEAK 62.5 / 37.5 / 1.21×). KernelBand's own speedup spans 1.48–1.82× across models, so the generator still carries a large share of the result.
- **Budget scaling (Fig. 2, H20 subset):** BoN stalls at about 1.05× and GEAK at 1.13× after about 25 iterations. KernelBand with K = 3 reaches 1.48× at T = 20 and 1.71× at T = 40. The authors recommend K = 2 when T < 10 and K = 3 otherwise.
- **Cost (§4.3.5, Figs. 3–4, H20 subset):** at a fixed API spend of **$0.50 per kernel**, KernelBand reaches 1.83× against GEAK's 1.35× and BoN's 1.22×. That is the only *budget-matched* comparison in the paper, and it is matched in dollars rather than calls. Serial time is 13.4 min per kernel, 87% of it LLM inference. With batched LLM calls, the effective wall-clock per iteration is 129 s, split 34% compilation, 30% execution, 16% LLM and 14% profiling.
- **Against PyTorch (App. G.1, Table 11; H20, DeepSeek-V3.2, T = 20, 30 kernels from the subset that have native PyTorch counterparts):** the geometric-mean speedup of KernelBand kernels is **1.87× over `torch.compile` (inductor)**, **2.16× over `max-autotune`** and 2.13× over eager. This is the paper's only non-LLM baseline. It compares generated kernels against compiled PyTorch operators, not against a conventional search over the same six strategies.
- **Hardware adaptation (§4.2, App. H):** the strategy mix differs by GPU. Fusion is chosen on 18.5% of RTX 4090 steps against 12.8% on the H20, and tiling on 10.0% against 7.6%. Tiling is "high-risk, high-reward" (14.4% success, 61.5% of final best kernels), and vectorization is the reverse (57.1% success, 17.1% best).
- **Limitations the authors state (§7):** local Lipschitz regularity can fail on discrete algorithmic rewrites (for example reduction to a parallel scan), on occupancy cliffs and on kernels with near-identical features but different fine-grained behaviour. The method depends on the LLM's ability to write the DSL, so the gap widens on newer or less-documented DSLs. Theorem 1 covers static clusters only.

## Why it matters for this survey

The survey's "Generated heuristics or learned decision policies?" question (section 6) and the adaptive-reasoning row of the thesis table (section 5.3) both ask whether the LLM should make the search decision or merely implement one. KernelBand provides a direct reported comparison at the kernel level. The **LLM Strategy Selection** arm keeps the generator, the strategy set, the profiler and the iteration limit fixed (GPU/API expenditure not matched), and changes only who chooses the next strategy. The reported Fast@1 values are 36.6% when the LLM chooses, 63.4% when a UCB rule over profiler-masked arms chooses, and 49.2% under uniform random choice over the same masked arms (actual scored populations and equivalence unresolved; conditional geometric means 0.97× / 1.57× / 1.23×, each over its own correct set). On this benchmark, at equal iteration count (not equal GPU or API spend), a one-step LLM strategy choice reports a lower Fast@1 than random choice over the structured space. This is not evidence that random choice beats a full tool-using agent. That is contrary evidence for the "adaptive reasoning" reading of the thesis, and it supports the survey's architecture recommendation of search control outside the model, with measurement inside the loop and the model as a generator.

Its limits matter as much:

- The ablation is one GPU, one model, a 50-kernel subset with an unstated effective denominator (about 41), and no reported seeds or variance. Appendix K was not read.
- **Experiment that would settle it:** on the same tasks, fix the generator, mask, actions, evaluator, GPU measurement and inference budget, and compare a full tool-using selector with UCB and random. Report paired per-task outcomes including failures over repeated seeds, then integrated application outcomes.
- "LLM Strategy Selection" is a one-step prompt choosing among six named strategies. It is not an agent with tools, memory or multi-step planning, so it tests the LLM as a *selector*, not a full agent loop.
- The comparison is between controllers over an LLM generator. A conventional controller generating code without an LLM (an autotuner or evolutionary search over Triton configurations) is absent. The `torch.compile` comparison is a different contrast: generated kernels against compiled PyTorch operators.

KernelBand therefore informs, and does not move, the adaptive-reasoning row: it is a single study on single kernels. If the same ordering held with a tool-using agent as the selector, on two GPUs and with seeds, it would be the matched comparison that row asks for, and it would point against LLM-made strategy choice.

For the design chapter there are three readings. First, the arm-space problem is the compiler's problem too: a bandit over an unbounded rewrite space needs pruning by hardware bounds and statistical sharing across similar programs, which is the role a cost model and a program-similarity measure play in a conventional autotuner. Second, best-of-N sampling (0.96–0.99× on the full set, 0.60× on the subset) is a useful floor, because unsteered LLM sampling does not beat the reference kernels on average. Third, on lineage: KernelBand is built on [GEAK](geak.md)'s corrected TritonBench and compared against GEAK's agent, and the neighbouring agentic Triton benchmark [TritonGym](tritongym.md) re-implements GEAK as a workflow. By benchmark style it belongs with the [KernelBench](kernelbench.md) family, and it is the bandit-controlled alternative to the evolutionary population control of [AlphaEvolve](alphaevolve-paper.md) and [OpenEvolve](openevolve.md). It is close in spirit to [OpenTuner's bandit allocator](opentuner-pact14.md), which allocates among tuning techniques rather than LLM rewrite strategies.

## Limits / caveats

- **Speedup denominators differ across methods.** Geometric-mean speedups in Tables 2–3 are over each method's own correct set: KernelBand covers about 78–80% of kernels, GEAK 48–56% and BoN 29–31%. Fast@1 is the only metric intended to cover all evaluated tasks; that the evaluated populations are identical across methods is not established. The subset ablation (BoN 0.60×) and the full-set table (BoN 0.96–0.99×) also differ in denominator and are not comparable to each other.
- **Selector variants are compared, but not on the main table, under seeds or on a resolved common population.** The ablation designed to vary the selector is on the H20 subset with one model. The main table pits KernelBand against GEAK, a different scaffold. GEAK's call count per iteration is not reported; the per-iteration equality across methods rests on T and on N = T for BoN.
- **Budget matching is in dollars, on the subset only.** It covers API spend, not GPU time.
- **Benchmark scope.** The workloads are single TritonBench-G kernels on NVIDIA GPUs only, with no end-to-end application measurement and no AMD GPU, which is GEAK's home platform.
- **Evaluation coverage.** No seeds or confidence intervals are reported, and the authors' Appendices J–K were not read for this digest.
- **Version drift.** The arXiv v1 title differs, and the hierarchical method it described is not the camera-ready method.

**Would strengthen the evidence:** the Table 5 ablation repeated on a second GPU and model with seeds, and an "LLM Strategy Selection" arm upgraded to a tool-using agent with profiler access at the same T. **Would weaken it:** evidence that the UCB advantage over random selection disappears at larger T, or that GEAK with the same strategy set and mask closes the gap.
