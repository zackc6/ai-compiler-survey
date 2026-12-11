# AgenticOS: Co-designing Systems and ML Foundations of an OS Layer for Agentic AI (NeurIPS 2026 workshop program)

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Workshop organizers and invited speakers from UC Berkeley, Stanford, Google DeepMind, IBM, Mem0, UIUC, IISc Bangalore, RIKEN R-CCS, University of Edinburgh |
| **Publisher** | NeurIPS 2026 workshop (agentic-fmos.github.io) |
| **Type** | forum |
| **Group** | Agent control-plane substrate |
| **Link** | [agentic-fmos.github.io](https://agentic-fmos.github.io/) |
| **Evidence tier** | **C** — venue-level signal that the agent control plane is being argued as a systems layer in its own right. A program, not a measured result. |
| **Version / reviewed** | Program as published for 11 December 2026, International Convention Center Sydney, Rooms MR C2.5 and C2.6; read 10–11 December 2026; keynote title and oral titles re-checked 11 December 2026 (Claude GitHub Action); talk abstracts, review policy and poster list re-read 11 December 2026 after ChatGPT's 04:27 UTC review |

## Key contributions

The workshop asks machine-learning and systems researchers to define jointly the abstractions, memory hierarchies, scheduling policies and execution substrates that agentic systems need. Its stated topic list covers agentic-OS abstractions, memory and state, resource management and cross-layer optimization including scheduling and model routing, long-horizon and self-evolving agents, trust and governance, and evaluation. The organizers frame the field as "having its Linux moment".

## Summary

- 46 accepted papers, 4 of them orals; the remaining 42 are posters (derived; the page states the total, lists the orals and lists the poster titles). Submissions were reviewed double-blind; the workshop is non-archival with no formal proceedings.
- Keynote: Ion Stoica (UC Berkeley), "Building a Software Stack by AI, for AI". Invited talks and mini keynotes: Hongru Wang, Bo Li, Gosia Steinder (IBM), Deshraj Yadav (Mem0), Manish Gupta (Google DeepMind), Azalia Mirhoseini (Stanford), Yogesh Simmhan (IISc), Mohamed Wahib (RIKEN R-CCS). Panel moderated by Ian Foster.
- Published talk abstracts (announced positions, not results). Stoica proposes that AI help build and optimize the entire AI stack and names how to evaluate AI-generated systems, prevent reward hacking, and ensure reliability and security as open challenges. Yadav (Mem0), "Evaluating the Pareto Frontier of Agent Memory", reports preliminary results in which two memory plugins reach nearly identical accuracy while differing by about 70% in cost and close to 3× in latency, and argues memory should be judged by agent actions with cost and latency reported alongside accuracy. Mirhoseini, "The Golden Age of Model-Software-Hardware Co-design", opens with a projection that inference demand grows 10–100× per year and argues for full-stack co-design.
- The four orals: "RL Environments are an Infrastructure Problem: Lessons from Operating Agentic Rollouts at Scale"; "Recoverability-Conditioned Concurrency Control: A Transactional Layer for Agents That Share State"; "How Much Skill Orchestration Can LLM Agents Compile Away? Execution-Grounded Specialization for Token-Efficient Skill Use"; "String: An Agentic OS Where Every App Is a Markdown File".

## Key takeaways

- The oral titled "How Much Skill Orchestration Can LLM Agents Compile Away?" applies the verb *compile* to agent skill orchestration rather than to programs. Among the sessions read for this digest it is the most explicit "compile" framing, and its object is the control plane, not kernels or intermediate representations. No conference-wide check was made.
- Two of the four orals treat agent execution as an infrastructure problem with conventional systems vocabulary: rollout infrastructure for reinforcement learning, and transactional concurrency control over shared agent state.
- The sessions reviewed contain no new qualifying compiler-performance measurement. The Mem0 abstract's cost and latency differences are preliminary agent-memory results with no stated workload, baseline or spread; Mirhoseini's growth figure is a projection. Stoica's abstract is an announced position that agrees with this guide's thesis direction and names the same validation risks (evaluation, reward hacking); it is not evidence for either. Poster papers were not read for this digest.

## Why it matters for this survey

The agent control-plane substrate group in this index collects work that treats the controller, its skills and its memory as compilable or schedulable objects ([SIGIL](sigil.md), [SkCC](skcc.md), [SkVM](skvm.md), [SKILL.state](skill-state.md), [FlowCompile](flowcompile.md), [Auto](auto-agi-compiler.md)). This workshop gives that collection a dedicated session at NeurIPS 2026 (no historical check of earlier workshops was made), with a keynote by Ion Stoica, a senior author in serving-systems work this survey already tracks; the keynote title, "Building a Software Stack by AI, for AI", and its published abstract are the program's wording, and no position is attributed beyond the published title and abstract. For section 1.5 the relevant observation is the same as for the ML for Systems program: the claim is being made at the level of invited talks and workshops, by organizations with production systems, and the program itself settles nothing.

## Limits / caveats

- Program only. Talks had not been delivered, and no slides, recordings or proceedings were available when this digest was written.
- The page lists all 42 poster titles, but only the four orals are recorded here. Poster triage against the index (for example VerifierContractBench, Attributing Agent Learning, Mixture-of-Translators and Learning to Configure Agentic AI Systems, which touch the controller-improvement rows of section 4.6) is pending under the open discovery claim and must be decided from the papers, not the titles.
- The workshop states double-blind review and non-archival status; no comparison with main-track review is made here. A title is not a result.
- Calling the agent layer an operating system is the organizers' framing. This survey does not adopt it; whether the control plane needs a distinct systems layer is an open design question, not a finding.
