# The Design and Implementation of FFTW3

| Field | Value |
|---|---|
| **Year** | 2005 |
| **Org** | IBM Austin Research Laboratory · Massachusetts Institute of Technology |
| **Publisher** | Proceedings of the IEEE 93(2), 216–231 |
| **Type** | paper |
| **Group** | Classic DL compilers |
| **Link** | [Author PDF](https://www.fftw.org/~fftw/fftw-paper-ieee.pdf) · [DOI](https://doi.org/10.1109/jproc.2004.840301) |
| **Evidence tier** | A — directly relevant conventional comparator for empirical planning, generated implementations, persistent plans and amortized cost |
| **Version / reviewed** | February 2005 journal publication, DOI 10.1109/JPROC.2004.840301; first flagged 26 November 2026, primary paper checked 3 December 2026; [3.3.11 manual](https://www.fftw.org/fftw3_doc/Planner-Flags.html) checked 3 December; documentation update date not established |

## Key contributions

A fixed dynamic-programming planner selects recursively decomposed FFT algorithms using empirical runtime; a domain-specific generator, genfft, emits optimized straight-line codelets from mathematical descriptions. The library separates planning from repeated execution, with explicit problem shape, layout and alignment. There is no LLM agent.

## Summary

Section III evaluates FFTW 3.0.1 against more than 50 implementations overall, with selected 1D complex transform curves on 2.8 GHz Pentium IV, 2 GHz PowerPC 970 (G5), and 833 MHz Alpha EV6. Comparators include MKL 6.1, IPPS 3.0, Compaq CXML, FFTPACK and Apple vDSP. Figures 1–6 report conventional FFT MFLOPS (5n log2(n)/transform time), not literal instruction FLOPS or application throughput; initialization is excluded. The authors describe competitive vendor-library performance rather than a universal win. Apple vDSP uses a different complex layout, limiting direct comparison.

Section V-B, Figs 9–10: impatient planning often takes roughly one tenth the time of patient planning; on the G5 1D complex case estimate mode incurs median 20% and maximum 72% speed penalties, impatient mode at most 11%, but impatient loses 47% on a 1024×1024 2D transform. Reusing the other architecture's plan between G5 and Pentium IV incurs at least 20% loss in at least one third of benchmarked cases, maximum penalties 40% and 34% respectively. These are author-reported per-transform measurements, not independent reproduction.

## Key takeaways

The 3.3.11 manual documents ESTIMATE, MEASURE, PATIENT, EXHAUSTIVE, WISDOM_ONLY and an approximate planning time limit. [Wisdom](https://www.fftw.org/fftw3_doc/Words-of-Wisdom_002dSaving-Plans.html) is cumulative saved information to reconstruct plans, not changes to the planner procedure. The requested planning rigor constrains reuse. [Caveats](https://www.fftw.org/fftw3_doc/Caveats-in-Using-Wisdom.html) should guide environment invalidation; the paper directly demonstrates cross-machine degradation. Planning may overwrite input; the algorithmic contract and alignment/layout restrictions must be preserved. Mathematical decomposition and generated code do not establish general all-input bitwise equivalence. The paper does not provide a modern matched total-cost or repeated application evaluation.

## Why it matters for this survey

Conventional planners can explore compositional schedules, generate specialized code, retain experience, and choose time/performance tradeoffs without LLM reasoning. Compare fixed DP with cold search, warm typed wisdom and agent-guided search over identical rule/codelet actions, with sealed shape and hardware splits, precision checks, equal budgets, revalidation cost and useful execution counts. Keep generator development costs separate from per-plan timing. Related SPIRAL is a separate system in the same transform domain and a related comparator, not an independent replication.

## Limits / caveats

Narrow mathematical domain and historical CPU workloads; no modern GPU, serving, agent-vs-non-agent or controller self-modification result. Evidence classification: documented mechanism and author-reported measurements; no independently corroborated result in this review. No forecast predicate moves.
