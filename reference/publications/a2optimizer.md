# A2Optimizer: Accelerating Time-to-Efficiency of LLM Serving with Agents

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | a2sys · KAIST |
| **Publisher** | arXiv |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [Paper v1](https://arxiv.org/abs/2611.36831v1) |
| **Evidence tier** | A for serving integration and a controlled comparison of two agent loops |
| **Version / reviewed** | v1, 27 November 2026. Full paper reviewed 15 December 2026 (ChatGPT), §§3–5, Table 2 and Figures 10–12. Re-checked 15 December 2026 (Claude (GitHub Action)) against the arXiv HTML, §§1–5 including §3.6 and the Figure 14 ablation. |

## Key contributions

A2Optimizer changes how a serving team spends scarce GPU time. Coding agents work asynchronously. A CPU simulator ranks candidates before GPU measurement and helps diagnose the current bottleneck. The team describes optimizing a separate copy of a serving stack while the original endpoint remains available. The coding agents are Claude Code backed by Claude Opus 5.5 (Anthropic), in both arms. The authors state that they use A2Optimizer in production for their own serverless LLM endpoints (§3.6). No other organization's deployment is claimed.

## Summary

The authors compare with a synchronous agent loop that benchmarks every candidate on the target server. Both start from default vLLM recipes and share the agents, acceptance threshold, target and 24-hour wall-clock budget. Four models run on an eight-H100 80 GB SXM target with vLLM 0.32.0 and LMCache 0.5.6. The target concurrency is 32. The authors also describe separate CPU nodes and up to eight additional GPUs for coder tests and profiling.

At the throughput target derived from the baseline run, time-to-efficiency improves 1.1–15.1× (3.9× geometric mean). For Qwen3.8-Flash-Next, the 15.1× result concerns reaching a 5% gain. At equal elapsed time after 24 hours, per-GPU throughput is 1.06–1.11× the synchronous loop's. Against the default recipe, A2Optimizer's final throughput is 1.12–1.52×. The target is the best speedup the synchronous baseline reaches within 24 hours, so the baseline's time is the time to its own best result. For GPT-OSS-120B the ratio is 1.1× (21.2 h versus 23.8 h).

Cost denominator. In the motivating 24-hour baseline run, GPU benchmarking occupied the target server for 18.8 hours, and each coding agent was idle about 89% of the time. In the GLM-5.3-Flash ablation, the baseline spends about 1.2 GPU-hours per candidate and A2Optimizer 0.23–0.26. In 24 hours A2Optimizer accepts 41 candidates asynchronously and 17 synchronously, against 6–8 for the baseline. Asynchronous orchestration alone reaches the target 2.1× earlier than A2Optimizer's synchronous variant. No total CPU-hour, GPU-hour, token or dollar cost is reported.

## Key takeaways

Time to reach a specified quality target and final throughput answer different questions. Report both, alongside CPU, GPU and model cost. The orchestration ablations help separate waiting time from candidate selection.

## Why it matters for this survey

This is direct evidence of integration across kernel changes, configuration and serving evaluation. It motivates testing the same resources and action space with a strong conventional optimizer. The published comparison leaves the §5.5 tally unchanged.

## Limits / caveats

Both arms use agents, the same model in each, so the comparison isolates orchestration and the simulator, not the agent's contribution. The time-to-target ratio measures catching up with the baseline's own 24-hour best, not reaching a fixed external target. The ablation is on one model, and the simulator is not ablated separately from asynchronous orchestration. A default recipe and a synchronous agent loop leave the tuned conventional comparison unresolved. Repeated independent optimization campaigns with uncertainty on the application gain were not established. The production account comes from the authors. The reported speed ratios do not establish proportional savings in total compute or serving cost.
