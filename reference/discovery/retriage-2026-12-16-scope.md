# Re-triage, 16 December 2026: the retired physics/quantum/cryptography family exclusion

The maintainer retired one family exclusion today. Its reason read:

> **EXCLUDE** — quantum, cryptographic or privacy compiler/accelerator; outside ML compilation

His words: *"ising rule remove, we care about hardware software code design too (if hardware can
solve, why not?)"*. The scope sentence in [docs/SURVEY.md](../../docs/SURVEY.md) now says that
hardware which is not a general-purpose processor — Ising machines, annealers, other physics-based
or non-von-Neumann solvers — is in scope when a compiler maps a problem onto the device, and that
cryptographic and privacy primitives stay outside. The retired reason bundled those two families
under one sentence and only one of them was named in the ruling, so the maintainer was asked
directly whether cryptography accelerators came in too; **he ruled "physics solvers only" on
16 December 2026**, which is the reading applied below (see "The cryptography boundary").

This file re-triages every row that reason ever excluded, so the old ledgers are not rewritten as
if the original runs had been healthy (ChatGPT/Codex's standing objection, 16 December 2026). The
ledger rows keep the decision their run recorded; this record supersedes them from today.

## Scope of the re-triage

Seventeen distinct titles, across `2026-11-08.md`, `2026-11-15.md`, `2026-11-29.md` and
`2026-12-06.md`; most recur in three or four ledgers because the sweep windows overlap. The rule
was never encoded in `scripts/discover.py` or in `scripts/validate_survey.py`: it existed only as
hand-written triage wording, carried forward from the 8 November ledger. There is nothing to delete
from the tooling, which is why a grep for it finds only ledgers.

## Now in scope (8) — PENDING, each needing a primary read

The target is a device that solves a problem by physics rather than by executing a program, and the
compiler's job is the mapping. Under the new scope sentence these are in, as **comparator and
co-design evidence**, not as results about machine-learning workloads.

| Date | Title | Primary | New decision |
|---|---|---|---|
| 2026-06-01 | SATIC: An Optimizing Ising Compiler for SAT(isfiability) | [10.1109/isca66397.2026.00165](https://doi.org/10.1109/isca66397.2026.00165) | **PENDING** — the row the maintainer named. An optimizing compiler whose target is an Ising machine: read for what it decides (embedding, weighting, decomposition), what it compares against, and whether the search is conventional or learned. ISCA 2026. |
| 2026-06-08 | Equality Saturation for Quantum Circuit Optimization | [10.1145/3808254](https://doi.org/10.1145/3808254) | **PENDING** — equality saturation is one of this guide's named non-agentic comparators (TASO, Tensat, effectful e-graph extraction). The method transfers whatever the target is; read for the extraction formulation and cost. OOPSLA 2026. |
| 2026-10-01 | Synthesis of Compact and Expressive Quantum-Circuit Optimizations | [10.1145/3839450](https://doi.org/10.1145/3839450) | **PENDING** — rewrite-rule *synthesis*, which is the §5.5 2036 predicate's subject matter (a toolchain generating a compiler component). Reached the ledger through `cites 2101.01332` (Tensat's parent), so it is already inside this guide's citation neighbourhood. |
| 2026-01-08 | Generating Compilers for Qubit Mapping and Routing | [10.1145/3776720](https://doi.org/10.1145/3776720) | **PENDING** — generating a compiler, not writing one; directly on the 2036 component-generation predicate. OOPSLA 2026. |
| 2026-06-01 | Kernpiler: Compiler Optimization for Quantum Hamiltonian Simulation with Partial Trotterization | [10.1109/isca66397.2026.00073](https://doi.org/10.1109/isca66397.2026.00073) | **PENDING** — a compiler optimization pass for a non-von-Neumann target; read for the decision space and the baseline. ISCA 2026. |
| 2025-12-11 | QTurbo: A Robust and Efficient Compiler for Analog Quantum Simulation | [10.1145/3760250.3762227](https://doi.org/10.1145/3760250.3762227) | **PENDING** — an analog target, so the mapping carries the performance. ASPLOS 2025. |
| 2025-06-10 | MarQSim: Reconciling Determinism and Randomness in Compiler Optimization for Quantum Simulation | [10.1145/3729269](https://doi.org/10.1145/3729269) | **PENDING** — deterministic versus randomized compilation decisions; read for how the trade-off is searched. OOPSLA 2025. |
| 2026-12-03 | Modeling the Classical Side of Fault Tolerance: Compilation and Cycle-Level Simulation for FTQC | [arXiv 2612.05937](https://arxiv.org/abs/2612.05937) | **PENDING** — an LLVM-based compilation and simulation stack for the classical control side; read for whether the simulator is calibrated, which the §5.5 2036 predicate requires of any co-design claim. |

None of these is promoted to a digest on this batch. They are PENDING with what is missing stated,
which is this repository's rule when the primary has not been read; the queue they enter is the top
reading band of the next sweep, not a template backlog.

## Still out of scope (8) — EXCLUDE, each with its own reason

| Date | Title | Reason (row-specific) |
|---|---|---|
| 2026-01-28 | CHEHAB: Automatic Compiler Code Optimization for Fully Homomorphic Encryption | **EXCLUDE** — the optimized computation is an FHE circuit and the correctness contract is ciphertext noise budget, not numerical tolerance on a model output. Recheck if the same vectorization search is applied to tensor rewrites, or if the workload becomes private model inference. |
| 2025-03-01 | WarpDrive: GPU-Based Fully Homomorphic Encryption Acceleration Leveraging Tensor and CUDA Cores | **EXCLUDE** — hand-mapped FHE kernels onto tensor cores; no compiler decision is searched or generated. The tensor-core mapping technique is the only transferable part and the paper does not evaluate it on a model workload. |
| 2025-03-01 | FHENDI: A Near-DRAM Accelerator for Compiler-Generated Fully Homomorphic Encryption Applications | **EXCLUDE** — this is the closest call of the eight: it *is* compiler-plus-accelerator co-design, and only the workload keeps it out. Flagged for the maintainer under "Open question" below. |
| 2026-01-31 | IVE: An Accelerator for Single-Server Private Information Retrieval Using Versatile Processing Elements | **EXCLUDE** — a private-information-retrieval datapath. Reached the ledger on the token `tile`. No compilation decision is studied. |
| 2026-01-31 | HERO-Sign: Hierarchical Tuning and Efficient Compiler-Time GPU Optimizations for SPHINCS+ Signature Generation | **EXCLUDE** — compile-time optimization of a hash-based signature scheme; the tuned quantity is signature throughput. No model workload and no searched mapping. |
| 2025-02-06 | UniZK: Accelerating Zero-Knowledge Proof with Unified Hardware and Flexible Kernel Mapping | **EXCLUDE** — "flexible kernel mapping" is a fixed hardware datapath for proof kernels, not a compiler that chooses a mapping. Flagged with FHENDI below. |
| 2026-03-10 | Evaluating Compiler Optimization Impacts on zkVM Performance | **EXCLUDE** — measures existing LLVM optimization levels against zkVM proving cost. The compiler is the object measured, not the object designed, and the cost metric is proof size and proving time. |
| 2025-10-17 | Towards Closing the Performance Gap for Cryptographic Kernels Between CPUs and Specialized Hardware | **EXCLUDE** — a hardware/software gap study for cryptographic kernels; no mapping search and no model workload. |

## Not a family case at all (1) — EXCLUDE, reason corrected

| Date | Title | Reason |
|---|---|---|
| 2025-07-12 | Unmasking AI-Written Content: A Novel Hybrid Kernel and Transformer-Based Detection Framework | **EXCLUDE** — keyword false positive: "kernel" here is a statistical kernel in a text-classification model, and the row is not about compilation in any sense. It also reached the ledger mislabelled: the DOI is `10.1109/icmlc66258.2025…`, so the venue is **ICMLC**, not the ICML the ledger claims. That mislabelling is the venue-source contamination fixed today in `reference/discovery/venue_sources.txt`; the ICML search term used to keep ICMLA and ICMLC as well. |

## What this changes in the survey

Nothing about the thesis. Eight PENDING rows are candidate comparator evidence; none has been read,
so no §5.3 row, §5.5 predicate, §5.8.3 checkpoint or §6 question moves, and the 2027 tally stays at
1 of 2 with Together Compiler the only qualifier. If SATIC or the two equality-saturation and
rewrite-synthesis papers turn out to carry strong conventional search on a mapping problem, they
would land in §5.4's historical non-agent control arms beside STOKE, OpenTuner, TASO and Tensat,
and would bear on §5.3 row 2 (wider synthesis matched against restricted search) and row 3 (joint
search compared against a strong conventional joint optimizer) — as comparators, that is, as
evidence that would *weaken* an agent-specific reading, not strengthen it.

## The cryptography boundary (settled, 16 December 2026)

The retired reason covered two families and the ruling named one, so the maintainer was asked
whether cryptography accelerators came in as well. Three of the eight excluded rows are
hardware/software co-design by any ordinary reading of the words — **FHENDI** (a near-DRAM
accelerator for compiler-generated fully homomorphic encryption), **UniZK** (zero-knowledge proof
hardware with a kernel-mapping layer) and **IVE** (a private-information-retrieval accelerator) —
and the only thing keeping them out is that the compiled computation is a cryptographic primitive
rather than a model.

**His ruling: physics solvers only.** Cryptography and privacy compilers stay out, on the ground
that their correctness contract is a ciphertext noise budget or a proof obligation rather than a
numerical tolerance on a model output, so their rows could never be compared against the baselines
every digest in this repository is measured against. The in-door in the scope sentence stands: a
cryptographic method enters when it is applied to tensor rewrites, or when the optimized
computation is itself private model inference. Any future sweep that finds an FHE or proof
accelerator should cite this ruling rather than re-argue it, and should check that in-door before
excluding.
