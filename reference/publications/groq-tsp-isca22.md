# A Software-defined Tensor Streaming Multiprocessor for Large-scale Machine Learning

| Field | Value |
|---|---|
| **Year** | 2022 |
| **Org** | Groq |
| **Publisher** | ACM/IEEE ISCA 2022 |
| **Type** | paper |
| **Group** | HW codesign & accelerator bring-up |
| **Link** | [DOI (ISCA 2022)](https://doi.org/10.1145/3470496.3527405) · [vendor-hosted PDF](https://groq.com/wp-content/uploads/2024/02/GroqISCAPaper2022_ASoftwareDefinedTensorStreamingMultiprocessorForLargeScaleMachineLearning.pdf) (returned HTTP 404 on 15 December 2026; the earlier DOI 10.1145/3490422.3510453 cited here was Groq's FPGA 2022 paper "The Virtuous Cycles of Determinism", corrected via Crossref) |
| **Evidence tier** | **A** — the clearest published case of a shipping accelerator whose performance comes from compile-time scheduling rather than from hand-written kernels or runtime hardware scheduling. It tests the thesis from the hardware side: the compiler carries the mapping, and the published mechanisms are conventional (how the schedule is found is not disclosed). |
| **Version / reviewed** | ISCA 2022 paper, vendor-hosted PDF; reviewed 15 December 2026 |

## Key contributions

The Tensor Streaming Processor (TSP) removes the hardware mechanisms that normally recover from an unpredictable schedule, and moves the responsibility into the compiler. In the paper's words, "all contention for both functional units and network links are resolved at compile-time." The hardware cannot assert back-pressure, so the compiler must schedule vectors such that no transmitter ever overflows and no receiver ever underflows. The chip-to-chip network has no dynamic arbitration, no virtual channels, and essentially no buffering beyond shallow interface buffers; link-level retry is replaced by forward error correction on every link so that timing stays deterministic. Because the compiler tracks memory ordering, a consumer needs no mutex or flag to synchronize with a producer.

Scaling many chips into one schedule requires clock alignment rather than synchronization primitives. Each TSP runs a free-running hardware-aligned counter with a period under 256 cycles; peers exchange counter values to estimate link latency and align clocks along a spanning tree. A deskew step aligns program start to an epoch boundary, and a software-aligned counter tracks and corrects drift during execution.

## Summary

Groq's second ISCA paper describes the multi-chip system built from the single-chip TSP: 8 fully connected TSPs inside a 4U node, with the remaining global links per chip forming a virtual 32-port router, scaling to a 264-TSP three-hop system and a maximum 10,440-TSP five-hop system. Memory is on-chip static RAM only. Each TSP contributes 220 MiB to a physically distributed global memory, so a 264-TSP system holds 56 GiB and the maximum system more than 2 TB. The paper describes no DRAM or high-bandwidth memory on the TSP; host input and output travel over PCI Express Generation 4 x16. Global bandwidth is roughly 50 GB/s per TSP up to several hundred TSPs, and roughly 14 GB/s per TSP beyond 264.

The compiler, not a runtime, makes the decisions a GPU stack would leave to libraries and hardware: it decomposes the model to auto-scale across a chosen number of TSPs, chooses minimal or non-minimal routing per tensor size, and overlaps computation with communication to hide chip-to-chip latency.

## Key takeaways

These are the paper's own measurements unless noted.

- **Single-chip matrix multiply (Fig. 13):** at least 80% utilization sustained across [2304x4096] x [4096xN] for N from 1,376 to 3,500. The A100 figures in the same figure are taken from an NVIDIA document, so that comparison is partly cited rather than measured by the authors.
- **BERT-Large on four TSPs (GroqNode):** 24,240 runs over the SQuAD 1.1 development set, including PCI Express input/output time. 99% of inferences return in under 1,225 microseconds and all return by 1,300 microseconds. The compiler's own latency estimate is within 2% for most runs. **Batch size is not stated**, and there is no end-to-end GPU comparison for BERT anywhere in the text.
- **The compiler's spatial reasoning is itself measured:** a compiler that accounts for data movement and spatial layout rather than floating-point operations alone gave roughly 26% higher realized throughput on a 4-TSP BERT-Large run (Fig. 20). This is the paper's most directly useful number for a compiler engineer, because it isolates a compiler decision rather than the architecture.
- **BERT scaling** grows the encoder count 6, 24, 48 and 96 across 1, 4, 8 and 16 TSPs with roughly linear throughput. This scales the model with the machine; it is not a fixed-model speedup.
- **Cholesky factorization:** 22.4 FP16 TFLOP/s on 8 TSPs, with 1.2x, 1.4x and 1.5x for 2, 4 and 8 TSPs, and a claimed 3x over the best known GPU-only results from a cited 2017 study.
- **Collectives:** all-reduce compared against an 8-GPU A100 system with NVLink measured through nccl-tests; the paper claims an advantage at fine-grained sizes and parity at large tensor sizes once normalized to equal pin bandwidth. A worst-case 256-TSP all-reduce of about 2.1 microseconds is computed analytically from 722 nanoseconds per hop over three hops, not measured.
- **The "over 100x more FP16 throughput than 432 V100s" claim is the weakest number in the paper** and the authors say so: V100 FP16 results are not public, the figure comes from a cited study, and the precision differs.

## Why it matters for this survey

This is the strongest hardware-side evidence that a compiler can carry a commercial accelerator's optimization with no agentic mechanism disclosed anywhere in its flow. The documented mechanisms are what the survey's section 1b calls "fixed passes and expert libraries"; whether a structured search sits behind the scheduling algorithm is not disclosed. They carry a commercial accelerator with no documented library of hand-written kernels to fall back on and no runtime scheduler to absorb a bad schedule. The paper describes no autotuning, no learned cost model and no search loop; it refers to a scheduling algorithm and an optimal routing distribution without detailing how either is computed. That silence cuts both ways and should be read as disclosure rather than as internals: a deterministic schedule does not establish how the schedule was found.

That cuts two ways, and the survey should hold both. It shows that "the compiler is the most critical layer" does not imply "the compiler must become agentic," which is the implication the thesis most needs tested. It does not satisfy the weakening condition of the adaptive-reasoning hypothesis in section 5.3, which requires conventional search to be compared against adaptive reasoning under matched resources and feedback; no such comparison exists here, so the survey records this as a prospective comparator rather than as a result against the thesis. It also shows the cost of the position: determinism is bought by giving up capacity, because there is no DRAM tier at all, which is exactly the constraint the later [NVIDIA Groq 3 LPX](nvidia-groq3-lpx.md) generation relaxes. Read the two together as one evidence family, and read them against [SambaNova's SN40L](sambanova-sn40l.md), which reaches a similar compiler-owned mapping from the opposite memory choice.

## Limits / caveats

- **Programmability is the open question this paper does not answer.** The stack accepts PyTorch or TensorFlow input, or a custom application through a "bare-metal programming interface," and both share an assembler and runtime. The paper never says whether engineers hand-write assembly or kernels against that interface in practice. The absence of a documented kernel path is not evidence that none exists; the published Tenstorrent stack ([Tenstorrent software stack](tenstorrent-software-stack.md)) shows a vendor in the same architectural family shipping an explicit one.
- Per-chip static RAM bandwidth is not stated in this paper.
- The strongest results either scale the model with the machine (BERT) or compare against cited third-party numbers rather than the authors' own runs (A100 matrix multiply, V100 throughput, the 2017 Cholesky baseline). No matched-budget comparison against a GPU stack on a fixed model appears.
- A settling experiment: run one fixed frontier-model decode workload on this architecture and on a GPU stack with matched power and memory capacity, reporting tokens per second per user and tokens per second per watt separately. The paper's own figures cannot be assembled into that comparison.
