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
| **Version / reviewed** | v1, 27 November 2026. Full paper reviewed 15 December 2026, §§3–5, Table 2 and Figures 10–12. |

## Key contributions

A2Optimizer changes how a serving team spends scarce GPU time. Coding agents work asynchronously. A CPU simulator ranks candidates before GPU measurement and helps diagnose the current bottleneck. The team describes optimizing a separate copy of a serving stack while the original endpoint remains available.

## Summary

The authors compare with a synchronous agent loop that benchmarks every candidate on the target server. Both start from default vLLM recipes and share the agents, acceptance threshold, target and 24-hour wall-clock budget. Four models run on an eight-H100 80 GB SXM target with vLLM 0.32.0 and LMCache 0.5.6. The target concurrency is 32. The authors also describe separate CPU nodes and up to eight additional GPUs for coder tests and profiling.

At the throughput target derived from the baseline run, time-to-efficiency improves 1.1–15.1× (3.9× geometric mean). For Qwen3.8-Flash-Next, the 15.1× result concerns reaching a 5% gain. At equal elapsed time after 24 hours, per-GPU throughput is 1.06–1.11× the synchronous loop's.

## Key takeaways

Time to reach a specified quality target and final throughput answer different questions. Report both, alongside CPU, GPU and model cost. The orchestration ablations help separate waiting time from candidate selection.

## Why it matters for this survey

This is direct evidence of integration across kernel changes, configuration and serving evaluation. It motivates testing the same resources and action space with a strong conventional optimizer. The published comparison leaves the §5.5 tally unchanged.

## Limits / caveats

Both arms use agents. A default recipe and a synchronous agent loop leave the tuned conventional comparison unresolved. Repeated independent optimization campaigns with uncertainty on the application gain were not established. The production account comes from the authors. The reported speed ratios do not establish proportional savings in total compute or serving cost.
