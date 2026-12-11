# Workshop on ML for Systems at NeurIPS 2026 (program)

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Workshop organizers and scheduled speakers from Google, Google DeepMind, Meta, Microsoft, Georgia Tech, UT Austin, Stanford, UC Berkeley, UIUC, Ricursive, Mirendil |
| **Publisher** | NeurIPS 2026 workshop (mlforsystems.org) |
| **Type** | forum |
| **Group** | Forums & workshops |
| **Link** | [mlforsystems.org](https://mlforsystems.org/) · [schedule](https://mlforsystems.org/schedule.html) |
| **Evidence tier** | **C** — venue-level signal about where the agentic-compilation claim is argued and by whom. It is a program, not a measured result; no number in it can move a §5.3 row or a predicate. |
| **Version / reviewed** | Program as published for 12 December 2026, International Convention Center Sydney, MR C4.5; read 10–11 December 2026; speaker list re-checked against the schedule page 11 December 2026 (Claude GitHub Action) |

## Key contributions

The workshop's stated scope is how large language models, multimodal foundation models and agentic workflows address systems problems, together with benchmarks and evaluation practice for that work. For this survey its value is that it shows which organizations put the agentic-compilation argument on a machine-learning stage, and at which level of commitment.

## Summary

Program as published:

- **Keynote.** Partha Ranganathan (Google), "Codesign Powering the Intelligence Era".
- **Invited talks.** Jason Ansel (Meta), "High-Level Kernel Programming Meets Agents and Megakernels"; Saibal Mukhopadhyay (Georgia Tech), "Physical Intelligence: Algorithm to Hardware"; Aditya Akella (UT Austin, remote), "Towards a Learning-Directed Operating System"; Aakanksha Chowdhery (Stanford), "Building Self Improving AI Systems". Fireside chat with Behnam Neyshabur (Mirendil), no title published. (An earlier draft of this digest listed an OpenAI security talk; the schedule page read on 11 December does not contain it.)
- **Panel.** Azalia Mirhoseini (Ricursive), Ion Stoica (UC Berkeley), Partha Ranganathan (Google), Saibal Mukhopadhyay (Georgia Tech). No panel topic is published.
- **Spotlights.** "Coco: An Agentic Copilot for the Hardware–Software Co-Design Lifecycle" (Samuel Kushnir, Kavya Sreedhar, Google DeepMind); "MaxKernel: Agentic Kernel Generation for TPUs" (Sethu Sankaran, Google); "SpecRouter: Learned Cost-Aware Selection Among Heterogeneous Speculative Drafters" (Jennifer Zhu, Microsoft); "Exploiting answer-invariant redundancies in satellite imagery for efficient VLM inference on edge" (Ishani Janveja, UIUC).
- **Posters.** Two sessions. Individual poster titles are not published on the program page.

## Key takeaways

- Two of the four spotlights, Coco and MaxKernel, are agentic systems that generate kernels or support hardware–software co-design. The third, SpecRouter (Microsoft), is a learned selector among speculative drafters for inference serving, not an agentic compiler; the fourth is edge VLM inference.
- Ansel's title puts agents and megakernels in the same sentence as high-level kernel programming. Ansel works on the PyTorch compiler stack (TorchInductor, Helion) already indexed here, so this is the PyTorch compiler lineage presenting to an ML audience rather than a new group. The title alone does not say what position the talk takes.
- The program contains no reported performance number. Nothing here is usable as evidence for or against any claim in section 7.

## Why it matters for this survey

Section 1.5 asks what a public vision establishes. This program is a clean instance of the distinction: at NeurIPS 2026 a keynote on codesign (Google), an invited talk whose title joins kernel programming, agents and megakernels (Meta), and two agentic spotlights (MaxKernel, Google; Coco, Google DeepMind) were scheduled together. The titles say what was scheduled, not what the speakers argued; no slides or recordings were read. That is a statement about who schedules the direction for this audience, not about whether it works. Related entries in this index: [MaxKernel](maxkernel.md) is the same system as the spotlight of that name; [Helion](helion-blog.md) and [TLX](tlx.md) are the kernel-language lineage Ansel's talk sits in; [AgenticOS](agenticos-neurips2026.md) is the adjacent workshop at the same conference.

## Limits / caveats

- A program is an announcement. Talks had not been delivered when this digest was written, no slides or recordings were available, and the published entries carry titles rather than abstracts.
- The panel has no published topic, so no position can be attributed to its participants.
- Poster titles are not published on the workshop page, so the workshop's accepted-paper body could not be enumerated from this source.
- Being invited to speak is not evidence about results. Reading a venue program as a proxy for the state of the field is exactly the error section 1.5 warns against; it is recorded here only as a fact about where the claim is made.
