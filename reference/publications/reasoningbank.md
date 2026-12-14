# ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory

| Field | Value |
|---|---|
| **Year** | 2026 |
| **Org** | Google Cloud AI Research · Google Cloud AI · University of Illinois Urbana-Champaign · Yale University |
| **Publisher** | ICLR 2026 |
| **Type** | paper |
| **Group** | Controller improvement |
| **Link** | [ICLR 2026 proceedings](https://proceedings.iclr.cc/paper_files/paper/2026/hash/980ea04d23d1f6908964eba2a74afe45-Abstract-Conference.html) |
| **Evidence tier** | **B** — a controlled measurement of the persistent-memory mechanism the survey's mechanism table depends on, with the memory effect separated from extra test-time sampling; no compiler or kernel task |
| **Version / reviewed** | ICLR 2026 camera-ready, published 20 April 2026; PDF reviewed 14 December 2026 |

## Key contributions

ReasoningBank stores **distilled reasoning strategies** rather than raw trajectories or only successful routines. Each memory item has a title, a one-sentence description and a content body; an LLM extractor distills up to three items per trajectory, and success or failure is labelled by an LLM judge without ground truth, so **failed** attempts become counterfactual pitfalls instead of being discarded. Retrieval is cosine similarity over `gemini-embedding-001` embeddings with top-k = 1 by default, and consolidation is deliberately minimal: new items are appended, with no pruning or merging.

The paper pairs this with memory-aware test-time scaling (MaTTS): spending more compute per task to produce more varied experiences, so the memory is built from contrasts. Parallel MaTTS runs k trajectories and selects with an LLM best-of-N; sequential MaTTS self-refines within one trajectory.

## Summary

Benchmarks are WebArena (684 tasks; the Map subset excluded), Mind2Web (cross-task, cross-website, cross-domain) and SWE-Bench-Verified, with Gemini-2.5-flash, Gemini-2.5-pro and Claude-3.7-sonnet as backbones. Against a no-memory agent, WebArena success rises by 8.3 points on flash (40.5 → 48.8), 7.2 on pro (46.7 → 53.9) and 4.6 on Claude (41.7 → 46.3); against the trajectory- and workflow-memory baselines on flash, 48.8 versus 42.1 (Synapse) and 44.1 (AWM). SWE-Bench-Verified resolve rate rises from 34.2 to 38.8 (flash) and 54.0 to 57.4 (pro). Interaction steps on WebArena fall from 9.7 to 8.3. With MaTTS, overall WebArena success reaches 51.8 (flash), 56.3 (pro) and 48.8 (Claude).

## Key takeaways

- **The memory effect is separated from the extra sampling**, which is the reason this digest exists. Scaling without memory gives small and inconsistent gains (best-of-N 39.0 → 42.2 on Shopping), while at k = 5 vanilla test-time scaling reaches 52.4 against 55.1 for MaTTS with ReasoningBank. Any claim that "memory helped" in a kernel-agent paper should be read against this control.
- **Failures carry the gain.** With success-only memories ReasoningBank scores 46.5 and with success-plus-failure 49.7, while the workflow-memory baseline *drops* from 44.4 to 42.2 when failures are added. Storing failures helps only if what is stored is a distilled strategy.
- **More retrieved memories hurt.** One retrieved item is best (49.7); two, three and four give 46.0, 45.5 and 44.4. The mechanism is not "more context is better".
- **Cost rises, modestly.** Per-task token counts in the visible table are about 50.8k with no memory, 58.5k with Synapse and 59.4k with AWM; Table 5's ReasoningBank row reads 49306.1 / 2186.3 / 1562.1 / 53054.5, about 53.1k tokens per trajectory in total, so its overhead is in the same band as the two memory baselines rather than below them; the column headers were outside the readable excerpt, so treat the split across the first three columns as unconfirmed.
- **Mind2Web absolute success stays very low** (roughly 1–5% task-level), so the consistent relative gains there are on a weak operating point.

## Why it matters for this survey

The mechanism table in the survey's controller section names persistent memory and experience as one of the ways a controller improves itself, and until now the index's memory entries ([MemGPT](memgpt.md), [Zep](zep.md), [CoALA](coala.md), [Reflexion](reflexion.md), [the agent-memory survey](agent-memory-storage-to-experience.md)) were architectural or survey material. ReasoningBank is the measured control: it shows a memory design beating both no-memory and two other memory designs on the same tasks, and it isolates memory from test-time compute.

That matters for reading kernel-agent results such as [AccelOpt](accelopt.md), whose self-improvement comes from an optimization memory: the right comparison is not "memory versus nothing" but "memory versus the same budget spent on more sampling". ReasoningBank is the clearest public template for that comparison, and the controller-research checkpoint should be read against it.

**Lineage:** Google Cloud AI Research with UIUC and Yale; code published as `google-research/reasoning-bank`. It cites and is positioned against Synapse and AWM (agent workflow memory), which the index does not yet carry.

## Limits / caveats

- **No compiler, kernel or optimization task.** Web browsing and software-engineering issues only. Transfer to kernel optimization, where the feedback is a measured runtime rather than a judged outcome, is untested.
- **The judge has no ground truth.** Success and failure labels come from an LLM judge, so the memory is built from the judge's opinion; on tasks with a hard oracle (a correctness check and a timing) the same design could behave differently, better or worse.
- **Consolidation is minimal by construction.** Items are appended and never pruned or merged; the authors say "more advanced consolidation mechanisms (e.g., merging, forgetting) can be incorporated in future work". Staleness over a long campaign is therefore not measured here.
- **The authors' own limitations (Appendix E, read 14 December).** They say the study "emphasizes how to curate and utilize memory content", that they "intentionally adopt simple embedding-based retrieval and straightforward consolidation", and — their strongest caveat — that "success and failure signals for trajectories are determined by an LLM-as-a-judge", which "may introduce noise when tasks are ambiguous or when the judge model itself errs".
- **Backbone-specific.** Two of three backbones are Gemini models from the authors' own organization.
