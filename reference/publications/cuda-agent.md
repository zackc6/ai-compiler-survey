# CUDA Agent: Large-Scale Agentic RL for High-Performance CUDA Kernel Generation

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | ByteDance Seed · Institute for AI Industry Research (AIR), Tsinghua University · SIA-Lab (Tsinghua AIR and ByteDance Seed) |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv:2602.24286](http://arxiv.org/abs/2602.24286) |
| **Evidence tier** | **A** — a trained-policy alternative to prompted agents, with a matched harness across five frontier models, bearing directly on whether the agent or the model is doing the work |
| **Version / reviewed** | v1, 27 February 2026; reviewed 14 December 2026 |

## Key contributions

CUDA Agent trains a policy rather than prompting one. The base model is Seed1.6, a mixture-of-experts model with 23B active and 230B total parameters. Training runs single-turn reinforcement learning with PPO (proximal policy optimization) as a warm-up, then rejection fine-tuning and value pre-training to initialize actor and critic, then 150 steps of agentic PPO. The agent loop is built on OpenHands in a ReAct style, with a CUDA skill specification (`SKILL.md`) plus profiling and verification scripts, a context of up to 131k tokens, and up to 150 turns in training and 200 at evaluation.

The reward is deliberately discrete — −1 for incorrect, then 1, 2 or 3 for beating eager execution and then `torch.compile` by more than 5% — rather than proportional to raw speedup. Training data is CUDA-Agent-Ops-6K: 6,000 PyTorch operator tasks, 83.77% of them two-operator compositions, filtered for executability, determinism, non-trivial output and 1–100 ms eager runtime, and decontaminated against KernelBench with an AST similarity threshold of 0.9.

## Summary

Evaluation is KernelBench Levels 1–3 (250 tasks), with Claude Opus 4.5, Gemini 3 Pro, GLM 4.6, Kimi K2 and the untrained Seed1.6 run **inside the same agent loop** as baselines. Table 1 reports faster-than-`torch.compile` rates and geometric-mean speedups over `torch.compile` of 97.0% / 1.87× (Level 1), 100.0% / 2.80× (Level 2) and 90.0% / 1.52× (Level 3), overall 96.8% / 2.11×; pass rates are 100%, 100% and 94%. **Denominators differ (§4.1, p. 8):** the faster rate is over all tasks (a task counts only if its kernel is correct and faster), whereas the geometric-mean speedup is "computed exclusively for correct solutions", and for each task the best candidate in the trajectory is selected by maximum speedup over `torch.compile`. Each geomean therefore averages over a different, model-dependent pass population and is not an unconditional expected speedup per task. The within-family training contrast is the untrained Seed1.6 base in the same loop: overall pass 74.0%, faster than `torch.compile` on 27.2%, geomean 0.69×, against the trained policy's 98.8%, 96.8% and 2.11× (Table 1, p. 7). The cross-family gap to Claude Opus 4.5 (95.2% pass, 66.4% faster, 1.46×) also varies model family, size and pretraining, so it isolates the decision-maker, not training. Evaluation and profiling run in a sandbox pool of 128 NVIDIA H20 GPUs with CPU-side compilation in a separate Docker sandbox.

## Key takeaways

- **The matched harness is the contribution that matters here.** Because five other models run in the same loop with the same tools, the comparison separates the trained policy from the scaffolding — the control that most agentic-kernel reports lack. The paper's claimed Level-3 advantage over Claude Opus 4.5 and Gemini 3 Pro is about 40%.
- **Reward shape is a design choice with a reason.** Discrete thresholds against eager and `torch.compile` avoid paying the policy for fragile, hardware-specific wins at the margin; the survey's search-cost guidance should record this as an alternative to proportional-speedup rewards.
- **The headline numbers disagree with the table.** The abstract states 100% / 100% / 92% faster-than-`torch.compile` for Levels 1/2/3, while Table 1 gives 97.0% / 100.0% / 90.0%. Cite the table. The survey records this as a discrepancy in the source, not as a correction of it.
- **Correctness is KernelBench's protocol, not a stronger one**: outputs checked against five random inputs, with evaluation scripts permission-protected and `torch.nn.functional` fallbacks blocked. Profiling uses warm-up, synchronization and averaged repeats. The agent has no web search.

## Why it matters for this survey

This is a **trained-policy** entry in a field dominated by prompted frontier models, and it is one of the few that holds the harness constant while changing the decision-maker. That is the experiment shape the survey asks for when testing whether an agent's advantage comes from the policy or from the environment around it.

It also bears on the fixed-budget hypothesis in the thesis table: the comparison is matched in tools and turns, but not in cost — a trained 230B MoE policy and a prompted frontier model are not the same spend, and the paper reports no GPU-hours or dollars. So it supports "the policy can be improved by training" and not yet "the agent wins at equal cost".

**Lineage:** KernelBench Levels 1–3 as the task set ([KernelBench](kernelbench.md)), with the same denominator question as [KernelBench-Verified](kernelbench-verified.md) and [TritonGym](tritongym.md); ByteDance Seed is also the organization behind several kernel-agent efforts already in the index.

## Limits / caveats

- **No compiler-framework comparator.** The authors state plainly: "we do not compare CUDA Agent against more sophisticated compiler frameworks such as TVM". The baseline ceiling is `torch.compile`, not a strong search-based compiler.
- **No cost accounting.** No GPU-hours, token counts or money for training or evaluation; the limitations section says only that the setup involves "considerable computational and engineering cost", and that "our training pipeline relies on a large GPU pool with process-level isolation".
- **KernelBench's known weaknesses carry over**: five random inputs as the correctness check, operator-level tasks rather than applications, and no end-to-end model measurement.
- **Hardware is ambiguous in the text.** Evaluation runs on H20 GPUs while the paper cites Hopper (H100) documentation and a case study mentions Hopper; a reader comparing against H100 numbers elsewhere should not assume the same machine.
- **Single organization, single evaluation.** No independent replication; the baselines were run by the authors.
