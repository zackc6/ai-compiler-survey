# KernelShift: Benchmarking Kernel Optimization Across Evolving Hardware

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Carnegie Mellon University (L3 Lab) · Arm Ltd. |
| **Publisher** | arXiv · project documentation · Hugging Face dataset |
| **Type** | paper |
| **Group** | GPU kernels & inference compilers |
| **Link** | [arXiv:2611.29590](https://arxiv.org/abs/2611.29590v2) |
| **Evidence tier** | **A** — a CPU-side agentic kernel result with an application denominator, an explicit expert-library comparison the agents lose, and a negative result on an unfamiliar instruction set |
| **Version / reviewed** | v2, 4 December 2026 (v1 22–24 November); documentation, dataset card, `TASKS.md` and the Qwen end-to-end results JSON read 14 December 2026 |

## Key contributions

KernelShift is a benchmark and harness for coding agents that optimize **CPU** kernels across four generations of Arm vector extensions: Neon, SVE, SVE2 and SME2 (Scalable Matrix Extension 2, which adds matrix tiles and a streaming mode). It takes 144 kernel definitions from four real libraries — ncnn (23), llama.cpp (26), Arm SIMD Loops (47) and KleidiAI (30), plus 18 end-to-end llama.cpp quantized matrix-multiplication definitions — and scores a candidate only when it is correct on every workload, with the score being its speedup over that library's expert implementation. Each agent harness reaches a KernelShift server over MCP (Model Context Protocol) through an SSH tunnel; the server runs on a cloud instance holding the target processor, one instance per target: Graviton3 for SVE, Graviton4 for SVE2, Apple M4 for SME2.

The distinguishing feature is the second tier of evaluation: the 18 end-to-end definitions are substituted into a real llama.cpp build and the whole engine is timed, so the benchmark reports an **application** number and not only a kernel number.

## Summary

The evaluation set is 99 kernels: 79 on Graviton3 (23 ncnn, 26 llama.cpp, 24 SIMD Loops, 6 KleidiAI) and 20 KleidiAI kernels on the M4. Against the compiler's own auto-vectorization the agents are far ahead (2.4–19.8×); against ncnn's Neon kernels they reach up to 2.74×; against KleidiAI, Arm's hand-tuned library, they reach only **0.70×** — that is, they lose. The authors' headline negative result is that agents do not *reliably* adapt to an extension whose programming model is unfamiliar — and the failure is model-specific, not universal: on SME2's matrix tiles one evaluated model falls from 0.46× to 0.21× of expert speed, while the two Claude models in the same comparison hold their level.

End to end (first-party results JSON, Qwen3.5-4B, Q4_K_M, AWS Graviton4 `c8g.4xlarge`, llama.cpp commit `b29c606`, 512 prompt tokens, 128 generated tokens, median of 5 repetitions), the agent kernels give prefill speedups of 1.395× / 1.348× / 1.298× at 1 / 4 / 16 threads and decode speedups of 1.045× / 1.059× / 1.048×, measured against **stock llama.cpp with its repacked i8mm kernels**. Llama-3.1-8B-Instruct, reported in the paper, gives prefill 1.568 / 1.454 / 1.391 and decode 1.099 / 1.069 / 1.102. The 18 kernels were written by **Claude Code with Claude Fable 5.1** — 11 for Qwen3.5-4B and 7 for Llama-3.1-8B-Instruct.

## Key takeaways

- **The application gain is real but small and shrinking with load.** Prefill throughput at 16 threads rises from 172.68 to 224.11 tokens per second for Qwen; decode rises from 37.81 to 39.62. The prefill speedup falls with prompt length (1.298 at 512 tokens, 1.281 at 2048, 1.260 at 4096, 1.226 at 8192) and with micro-batching (1.053 at batch 1, 1.270 at 2, 1.164 at 8, 1.061 at 64; the paper's Llama figure at micro-batch 64 is 0.989, a loss).
- **The denominator is the conservative one.** A third build — stock without weight repacking and KleidiAI — runs at 0.460 / 0.465 / 0.521× of stock on prefill and 0.758 / 0.744 / 0.879× on decode. The agent kernels are built on that weakened build, so the ratio against it (1.298 / 0.521 = 2.49× prefill, 1.048 / 0.879 = 1.19× decode) is **not** an application gain and must not be quoted as one. Quoted against stock, the 1.30–1.57× figure understates nothing.
- **Kernel speed and application speed separate cleanly here.** Isolated, the agent kernels beat llama.cpp's repacked kernels by a geometric mean of 1.45× over 84 cases (the paper reports 1.45× for Qwen and 1.62× for Llama in Appendix E.1), while the engine gains 1.30× on prefill and 1.05× on decode. This is a measured instance of the kernel-time-to-application-throughput gap the survey asks every result to declare.
- **Model quality is unchanged on one metric only.** Perplexity on wikitext-2 over 64 chunks: 9.5056 stock, 9.5041 agent kernels, 9.5078 without repacking. The values differ at the fourth significant digit; this is "no measurable degradation on one corpus", not numerical equivalence.
- **The expert library still wins.** 0.70× against KleidiAI is the cleanest public statement of the remaining gap between an agent and a vendor's hand-tuned library on the same operators.

## Why it matters for this survey

This is the first evidence family in the index in which an agentic kernel campaign is measured **inside a running inference engine on a CPU**, with the vendor library it fails to beat in the same table. It bears on three things.

First, the 2027 horizon predicate. The predicate asks for an agent-chosen or agent-synthesized optimization in a **shipping** compiler or serving path. KernelShift substitutes agent kernels into a llama.cpp build the authors run, and the documentation says nothing about upstreaming; a search of merged pull requests in `ggml-org/llama.cpp` and `ARM-software/kleidiai` on 14 December 2026 returned no KernelShift-attributed change. By the criterion already applied to Together (admitted) and TileFoundry (rejected), this is a **candidate, not qualifying**. Two authors are from Arm, the owner of KleidiAI, so a first-party shipping route exists and the status could change without any third party acting.

Second, cross-target transfer. The SME2 result is a measured failure of transfer to an unfamiliar programming model, on real hardware, which is scarce evidence: most transfer claims in the index are positive and come from the system's own authors.

Third, the alternatives column. KleidiAI beating every evaluated agent on its own operators is a direct data point for the survey's rule that strong non-agentic alternatives are carried with the same care as agentic ones.

**Lineage:** Carnegie Mellon's L3 Lab, the group behind several of the kernel-agent benchmarks already in the index; the agent is Claude Code, the same harness family measured in [MetaKernelBench](metakernelbench.md) and the harness-attribution work. The benchmark's Arm/CPU target makes it a complement to, not a replication of, the GPU benchmarks ([KernelBench](kernelbench.md), [SOL-ExecBench](sol-execbench.md)).

## Limits / caveats

- **No matched non-agent arm for the shape specialization.** The agent kernels are specialized to the two models' shapes; no search-based or hand-written shape-specialized comparator is run at the same budget, so the comparison does not isolate the agent's decision method from the act of specializing.
- **No campaign budget and no failure record.** Neither the paper (v2 §4.5 and Appendix E.1, pp. 9 and 23–25, re-read 14 December 2026) nor its released artifacts nor the results JSON report attempts, tool calls, wall-clock or money for the 18 end-to-end kernels: **not reported**. Appendix E.2 lists every tool call of one SME2 kernel run (36 calls), which is a kernel-set case study, not the end-to-end campaign. The project page states 40 tool calls per task for the evaluation set; nothing equivalent is published for the end-to-end campaign. Until that exists, the cost side of the comparison is unknown.
- **One target for the application result.** The end-to-end runs exist only on Graviton4. `TASKS.md` states that the other tiers' marks for those definitions are *inferred* ("a cell with no recorded run is ✓ when the same op and data type ran on that machine"), and that q5_K and q6_K were never run on Graviton3 or the M4.
- **Baseline caveats inside the kernel set, which must not be mixed with the application denominator.** ncnn is built with its SVE options off, so its baseline is Neon code on every tier; ggml's bf16 matrix multiply is scalar on Arm, so that baseline is a Neon BFMMLA kernel written for the benchmark; two SIMD Loops tasks (`loop_120`, `loop_124`) are excluded because their timings are invalid.
- **Only the Qwen results JSON is published.** The `results/` directory of the dataset holds `e2e-qwen3.5-4b.json` alone, so the Llama three-way comparison and the micro-batch loss are readable only in the paper's tables.
- **Uncertainty is reported for the kernel population, not for the end-to-end timings.** The paper's bootstrap intervals concern the kernel scores; the end-to-end tables report medians without a spread, and a 1.05× decode gain is the kind of figure that a spread could cover.
- **Version read.** The v2 numbers quoted above (Llama tables, Appendix E.1, the authors' scope sentence) were read from the official arXiv PDF on 13 December 2026 and re-read from `arxiv.org/pdf/2611.29590v2` on 14 December 2026 (pp. 9, 23–25: Tables 6, 18, 19 and the scope sentence held). The 14 December sweep also re-verified the agent attribution, the kernel split, the baseline, the Qwen speedups, throughputs, sweeps and perplexity against the first-party dataset card and results JSON. The paper prints Qwen perplexity rounded (9.506 → 9.504, Table 18) and calls it "unchanged"; the four-decimal values 9.5056 → 9.5041 are the results JSON's `baseline` and `agent_kernels` fields.
- **The authors' own strongest caveat** is that the work is "not a general claim that agents out-engineer expert libraries end-to-end, but rather demonstrates the potential".
