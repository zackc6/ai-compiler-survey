# KCert: A Verified Optimizing Compiler for GPU Kernels

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | University of Texas at Austin |
| **Publisher** | arXiv |
| **Type** | paper + repository |
| **Group** | Validation and approximate hardware |
| **Link** | [Paper v1](https://arxiv.org/abs/2612.18795) · [repository `ut-infraai/kcert`](https://github.com/ut-infraai/kcert) · [results page](https://github.com/ut-infraai/kcert/blob/main/docs/project/results.md) |
| **Evidence tier** | A for the proof-carrying pass architecture and its KernelBench measurements; not an agent-versus-conventional search comparison |
| **Version / reviewed** | arXiv v1, submitted 11 December 2026. Reviewed 15 December 2026 (Claude): abstract, HTML §§1–3.5 and the trusted-base and pass-library passages, repository README and `docs/project/results.md`. The evaluation section (§§4–5) and the limitations section were not retrievable in this session's HTML reads; per-level numbers below come from the repository results page, not from the paper's Table 3, and are labelled as such. |

## Key contributions

KCert moves the correctness obligation off the search and onto the action space. An untrusted agent proposes a schedule as a composition of passes from a fixed library; each pass was proved correct once in the Rocq 9.1 proof assistant against a shared GPU execution model, and a pass either applies to the kernel at hand or is rejected. Acceptance is a precondition check, reported at about 3 ms for matrix multiplications from 32×32×32 to 4096×4096×4096, with no SMT call, no compilation and no GPU run. An accepted kernel is memory-safe and race-free and matches its reference either bitwise or within a proved error bound, under the stated caller contract and numerical policy.

The pass library is itself agent-produced. The authors bootstrapped 96 verified MLIR-to-MLIR passes — 62 strict single-stage, 16 numerical single-stage, 18 multi-stage — from 250 KernelBench kernels, with a separate compiler agent writing each rewrite, its validator and its proof, and human effort concentrated on the shared model and specifications. One pass found missing during evaluation was developed and verified in 76 minutes. The repository reports zero `Admitted` and zero custom axioms across 20,975 closed theorems, with numerical proofs resting on at most four standard axioms from Rocq's reals and Flocq.

## Summary

Interface. The input is source MLIR plus the preconditions callers satisfy; the output is a kernel that replays deterministically, compiles to CUBIN and launches. The library covers loop parallelization, vectorization, fusion, quantized decode, warp and CTA reductions, and Ampere- and Hopper-specific lowerings. Two targets ship: `a100@v0` (sm_80) and `h100@v0` (sm_90a, H100 and GH200). An LLM drives beam search over passes, keeping the top-k candidates at each depth and profiling promising ones; the paper's visible text does not name the model, state k, or report a search budget, candidate count or wall-clock time.

Headline results (paper abstract). Geometric-mean speedups of up to 2.10× over PyTorch Eager and 1.42× over `torch.compile` under PyTorch defaults on KernelBench Levels 1–3, and 1.05–1.30× over hand-tuned implementations across five quantized formats.

Per-level results (repository results page, PyTorch 2.11.0, live baselines). Coverage is Level 1 92 of 100 problems (8 excluded for reduced witness shapes or unmaterialized configs), Level 2 99 of 100 (L2-015 has no materialized config) and Level 3 50 whole models in two precision modes, 100 pipelines per target. Against `torch.compile`: A100 Level 1 1.401–1.438× and Level 2 1.377–1.457×; GH200 Level 1 1.517–1.593× and Level 2 1.298–1.456×. The weakest cell is the GH200 Level 2 `default` Graph run, 43 losses of 99. Level 3 separates sharply by timing method: A100 `tf32` against `compile_tf32` is 1.001× under Graph/Events and 1.367× under Events alone; GH200 `wgmma` against `compile_tf32` is 1.020× under Graph (47 models) and 1.716–1.733× under Events and Host. Against eager on A100 Level 2 `default` Events the page reports a 2.079× geometric mean with zero losses.

Expert-kernel comparison. The paper's quantized GEMV case study runs a 4096×4096 kernel in 10.40 μs on an A100 against 12.24 μs for vLLM's Marlin kernel, a 1.18× margin. The repository's quantization suite passes 13 of 13 configs on both GPUs, twelve matching bitwise and one using an fp16-rounded dot with maximum absolute error 9.77 × 10⁻⁴; its very large ratios (up to 81,266×) are against a serial reference, not a tuned baseline, and should not be read as kernel speedups.

Harness reuse. The authors adapted AccelOpt and CudaForge to search over verified passes instead of free-form code on 25 KernelBench tasks: all 25 passed held-out correctness checks, LLM API cost fell 30–41% and search ran 1.8–2.4× faster. The baseline cost figures behind those percentages are not in the text retrieved here.

Negative-result discipline. The results page reports zero unverified emissions across all A100 and GH200 stages, including all 11,819 GH200 Level 3 stages, zero `ptxas` errors or `(C7515)` warnings with `--fmad=false`, zero CUDA errors, poison-guard failures, read-only buffer mutations or caller value-premise violations, and deterministic replay matching in 100% of cases. Conformance testing covers 13 kernels, over 1,000 edge-case inputs, 71 litmus cases and all 41 modeled operations.

## Key takeaways

A verified action space is a different safety claim from a verified result, and a cheaper one. Proving each rewrite once and checking applicability per kernel gives a constant-time acceptance gate, which is what lets an untrusted searcher run at all; it does not establish that the searcher is good, and it does not cover anything outside the modeled language. Report the checking cost, the pass-library construction cost and the search cost separately — this paper reports the first clearly, the second only as one 76-minute anecdote, and the third not at all in the text read here.

Timing method decides the headline. On whole models the same system is near parity with `torch.compile` under CUDA-graph timing and 1.37–1.73× faster under event timing. Any speedup over a compiler baseline must state which clock was used.

## Why it matters for this survey

This is the clearest instance so far of the pattern §4.2 recommends: define the contract first, then make the cheap check the gate. It is also the first indexed system in which the proof obligations themselves were discharged by an agent and accumulated into a reusable library, which is the mechanism §4.6 asks about — reusable optimization knowledge that persists across tasks rather than per-task search output. The AccelOpt and CudaForge adaptation is the first measurement in the index of what a restricted, proof-carrying action space does to an existing agent harness's cost and hit rate, and it points the same way on both axes.

It does not move the §5.5 2027 tally. KernelBench Levels 1–3 and a quantized-GEMV case study are kernel and whole-model benchmark denominators, not an application or serving evaluation, and KCert is its own compiler rather than an agent-derived action added to a shipped compiler or serving path.

## Limits / caveats

No matched non-agent arm. Both the pass-writing agent and the search agent are agents; nothing here compares a conventional or Bayesian policy over the same 96-pass action space at the same budget, so the result bears on the correctness contract, not on the agent-advantage row in §5.3.

Search cost is unreported in the text read here: no model name, beam width, candidate count, token or dollar cost, or wall-clock. The 30–41% API-cost reduction is relative to unstated baselines.

The guarantee is bounded by the trusted computing base, which the authors list: the MLIR printer and parser, Rocq's proof checker and extraction, the OCaml compiler, and downstream `mlir-opt`, LLVM, `ptxas`, the CUDA driver and the hardware, plus the input reference kernel, the caller contract and the numerical policy. Hardware error bounds for Tensor Core and fast-math instructions are premises tested on GPUs, which the authors say "can falsify it but cannot establish it for all inputs." The optional input-range scan becomes a caller obligation when skipped. The validator can reject a correct rewrite. Guarantees hold only for inputs the contract admits.

Benchmark coverage is partial by construction (92 and 99 of 100 problems at Levels 1 and 2), and Level 3's Graph-timed near-parity results are the ones closest to an application measurement.

Adoption evidence is absent: the repository shows 7 commits on `main`, 1 star, no forks and an empty Releases section as read on 15 December 2026, and it is licensed AGPL-3.0-or-later, which is a consideration for the vendor-compiler integration path this survey tracks. Nothing establishes third-party use.

This digest rests on the abstract, the paper's first three sections and the repository. The paper's own evaluation tables and limitations section have not been read; the per-level figures above are the authors' repository results, which carry the same first-party status and may not match Table 3's rounding or configuration labels.
