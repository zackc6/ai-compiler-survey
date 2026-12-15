---
name: survey
description: >-
  Maintain this AI compiler survey and design guide. Use for any edit in this
  repository: read and refine SURVEY.md first, evaluate primary evidence,
  preserve the single narrative and source catalog, update claims and forecasts,
  validate, and rebuild the survey PDF. Stage evidence on agent branches;
  squash to main after two-agent agreement. Respect instructions not to push.
---

# AI compiler survey and design guide

## Follow the repository structure

Keep one narrative in `docs/SURVEY.md`. Preserve the main section order and place detailed evidence in `reference/`. Do not create separate roadmap, architecture, claims, conflicts, comparison, or design-guide documents that compete with the narrative.

| Location | Purpose |
|---|---|
| `docs/SURVEY.md` | Purpose, trends, alternatives, mechanisms, gaps, design guidance, forecasts, unresolved choices, evidence register, systems, and maintenance method. |
| `docs/SETUP_GITHUB.md` | Repository maintenance instructions. |
| `reference/publications/` | Source digests, publication index, and digest template. |
| `reference/products.md` and `reference/repos.md` | Product and implementation evidence maps. |
| `STATUS.md` | Current coverage, change history, and next research actions. |
| `publish/` | Survey PDF generation and downstream presentation sources. |
| `CLAUDE.md` and `AGENTS.md` | One-paragraph entry points that send every coding agent to this skill and to the open-batch block in `STATUS.md`. |

Keep the narrative's established section numbers from 0 through 9, including the alternatives section numbered 1b. Preserve material decisions, caveats, source coverage, and historical record identities when reorganizing. Preserve old heading links with invisible compatibility anchors where useful; do not make readers navigate through identifiers.

## Test the thesis instead of requiring evidence to support it

Use the central hypothesis that the compiler increasingly becomes an agentic optimization system. Survey the broader compiler field to test it. Include strong conventional optimizers, symbolic search, learned policies, compiler/runtime integration, and hardware-aware programming models. Separate optimization scope from the decision method. A larger coupled space motivates comparison; it does not prove agents necessary. Test causal claims with comparable headroom, actions, feedback, and resources.

Treat the division between agents and conventional compiler components as an architectural choice that can evolve. Do not require permanent layers, a fixed number of agent roles, a particular agent topology, or a universal representation. Evaluate retaining, generating, merging, or replacing components according to their results.

Distinguish necessary functions from current implementations. Executable realization and validation remain relevant, but they do not require today's fixed passes or lowering sequence. A generated component can execute deterministically. Retaining a checker or assembler does not disqualify a meaningful compiler replacement.

Treat current failures as challenges with possible solutions, not permanent ceilings. Separate confidence in direction, timeline, and architecture. Forecast at **1, 3, 5, and 10 years, plus beyond**, anchored to the survey date. For each horizon, state the central prediction, a more ambitious possibility, needed progress, and evidence that would change confidence. Assign separate qualitative confidence to direction, timing, and architectural form. Add a dated observable predicate, qualifying-evidence rules, and a review date; for an undated long-term scenario, use a dated precursor test. Treat numerical thresholds as declared assessment choices rather than calibrated forecasts. Preserve original calls and record misses explicitly.

## Apply the agreed objective order

Use runtime performance as the primary objective. Treat developer productivity and portability as secondary objectives of similar importance, while naming coverage constraints that prevent meaningful application evaluation. Measure search cost immediately. Prioritize cost reduction after demonstrating performance value when expected artifact reuse justifies that ordering; apply payback and deployment-latency constraints immediately when reuse is limited. Cheaper search at comparable runtime is a separate useful outcome. Count useful executions before invalidation, not merely search jobs, and separate campaign totals from per-artifact costs.

Define correctness, numerical or statistical acceptance criteria, model quality, supported inputs, and deployment constraints before comparing candidates. Stochastic execution can retain a deterministic mathematical reference; specify repeated sampling, confidence and tail requirements, noise assumptions, and drift conditions where relevant. Use application performance where possible; distinguish kernel speed, application throughput, tuning time, compilation time, and operator coverage.

Compare strong baselines. Include matched-budget experiments and a larger declared budget to distinguish search efficiency from attainable performance. Do not equate source reuse with performance portability. On new hardware, treat required workload coverage as an enabling condition for application-performance work.

## Write for human understanding and design use

1. Lead each major section with its decision, conclusion, or purpose. Explain enough locally that the reader does not need to jump elsewhere to understand the paragraph.
2. For substantial design guidance, state the **recommended starting point, reason, benefit, tradeoff, conditions for choosing differently, and validation experiment**. Label recommendations as recommendations.
3. Use full terms at first use for necessary abbreviations. Keep familiar system names, but avoid strings such as `e2e F-admit / T1+T6 / C6-B / M1` in running prose. Prefer “measure application performance and validate the candidate” where that is the intended meaning.
4. Use descriptive links such as “the forecast” or “the evidence register.” Avoid symbol-led section references, arrow chains, and bare record codes as explanations. Place old identifiers only in the evidence register, source-maintenance metadata, or invisible anchors.
5. Use complete sentences, short paragraphs, and concrete examples. Replace slogans such as “money-grade,” “hard replace,” and “production truth” with the actual requirement or decision.
6. Keep tables readable: generally three or four columns, short cells, one comparison per table. Split long tables by topic. Move source catalogs and detailed results into digests rather than packing them into every recommendation.
7. Preserve technical substance when simplifying. Keep decision alternatives, measurements, conditions, disagreements, and caveats. Condense repeated explanation rather than deleting an inconvenient alternative.
8. Separate observed capability, author evaluation, industry report, corroborated direction, design recommendation, and forecast. Never label a future prediction “Supported” without identifying its evidence scope and uncertainty.
9. Count evidence families rather than papers. A paper, blog, repository, and talk about the same system are not independent confirmations. Shared organizations or research lineages must be visible when they affect confidence.
10. Read the result from beginning to end. A compiler engineer should be able to explain the recommended choices, tradeoffs, and next experiments without decoding a private vocabulary.

Use the same style in the README, current status, source-guide introductions, PDF cover, and future presentation updates. Historical changelog entries can retain their original wording.

## Read and record primary evidence

Prefer papers, official documentation, repositories, and first-party engineering reports. Use secondary discussion for context and source discovery; identify it as secondary. Check the version and publication date before updating numerical claims or forecasting from a source.

For each result, record the baseline, measured object, hardware, workload coverage, search budget when available, and validation scope. State what the result cannot establish. Distinguish measured application results from projections based on runtime fractions and assumed local gains. Addressable runtime depends on workload, actions, and classification; do not transfer a profile to a different organization’s private workloads or turn a library share into a universal performance ceiling. Distinguish the effect of a whole environment from an isolated representation or model effect. Avoid comparing unrelated headline speedups.

Keep relevance separate from evidence quality:

- **Tier A:** directly informs or challenges a design decision, including non-agent alternatives.
- **Tier B:** infrastructure or adjacent mechanisms that could support an implementation.
- **Tier C:** background or discussion without direct decision evidence.

A star in the publication index marks a decision-relevant reading priority, not independent replication or peer-review quality. Every digest needs organization, publisher, type, group, primary link, relevance, and limitations. Use the full source title in the index. Keep original filenames when a paper is renamed, but clearly identify the new title and version.

## Search broadly enough to avoid biased coverage

Start every sweep from the newest mechanical discovery ledger in `reference/discovery/` (produced by `scripts/discover.py`; see `AGENTS.md`, "Discovery"), triage every row, and only then search the web for leads the channels cannot see. A rule may decide many rows at once only if each cell names the rule; never apply a family-level rule to an indexed-repository event marked EVIDENCE SIGNAL (a commit whose title names a blog, paper, benchmark, results, workloads or a megakernel), which is decided on its own title. The 30 November sweep ignored four `uw-syfi/vibesys` commits announcing the VibeSys megakernel results that way. The ledger's **P0 band** is a reading list, not a disposition: every row the band names gets a primary read in the batch that triages that ledger, or that batch records, per row, why it deferred that specific row. A template PENDING reason does not clear a P0 row. The 15 December replay left KCert (a Rocq-verified GPU kernel compiler) in automatic PENDING beside 5,760 template rows, and the maintainer found it by hand later that day; the band exists so that a queue too large to read whole still has an order a batch can be held to. Follow the organization to its blog as well as its repositories: an organization with an indexed digest gets its blog in `reference/discovery/feeds.txt` at scope `org`, as an `html:` index page when it publishes no feed. Search vendor kernel languages, compiler interfaces, documentation launches, distributed execution, runtime behavior, and mature stacks with stale coverage. Do not restrict searches to titles containing “LLM” and “compiler.” If the narrative uses a language as evidence, maintain its own digest as well as the agent paper built on it.

Disambiguate TritorX, TVM TIRx, and Triton Low-level Language Extensions. Likewise distinguish ForgeMegakernel, AMD KernelForge, the Kernel Forge harness (University of Michigan) and ForgeKernel (OpenBMB), and different papers sharing the SkillSmith name. FlashKDA's "KDA" is Kimi Delta Attention, not NVIDIA's Kernel Design Agents. ptxv (Meta's Blackwell binary verifier) is neither `francois141/ptx_verifier` (the Volta analyzer) nor PTX Gym; ModelBlaster is KernelBlaster's model-and-backend successor, not a benchmark.

For agent skills, distinguish vendor optimization packs, the Agent Skills packaging specification, skill compilation, and explicit runtime-state systems. These are adjacent infrastructure until evaluated in a compiler context. Foundational agent-mechanism work that a narrative section relies on (for example the memory, reflection and skill-library papers behind §4.6) still gets a Tier C background digest, so readers can see what the compiler evidence builds on; it never counts as compiler evidence. Do not promote generic coding, customer-service, or security-challenge benchmarks into evidence of compiler optimization.

**Controller-improvement sources are in scope even without a compiler task (maintainer, 25 November 2026).** The controller row in §4.6 and §5.3 is evidenced from outside compilers, so "general agent or self-improvement work, no compiler task" is **not** an exclusion reason by itself. Before writing EXCLUDE on a self-improvement, harness-evolution, prompt-optimization, agent-memory or self-modifying-agent lead, check the §4.6 table and the Controller-improvement group in `reference/publications/INDEX.md`, then apply:
- **Tier B** if it measures whether controller changes hold up: held-out or out-of-distribution transfer, gain attribution (overfitting, test-time compute), selection noise, grader or verifier validity, poisoning of self-evaluation sets, regression on older tasks. These decide how the survey reads every controller result, compiler ones included.
- **Tier B** if it is a new controller mechanism with a held-out evaluation (harness editing at runtime, harness-versus-weights choice, editable improvement procedure).
- **Tier C** for taxonomies, surveys and environments of recursive self-improvement, and for production loops outside compilers.
- **EXCLUDE** only with a named reason why it bears on no §4.6 row, for example training-recipe automation with no controller change.
An EXCLUDE that contradicts an indexed digest of the same family (for example excluding a Meta-Harness successor while Meta-Harness is indexed) is a triage error. A bulk or title-level EXCLUDE of controller-lane rows is also a triage error, whatever the ledger's size; the 30 November sweep excluded 437 cites rows that way, including Harness² (Google Research), and `scripts/validate_survey.py` now rejects such cells. If a ledger is too large to read, mark rows PENDING with the §4.6 row named; never EXCLUDE them unread. The 2026-11-08 and 2026-11-15 ledgers excluded *The Last AI Built by Humans* this way.

Include hardware research when executable workloads, representations, simulation, or compiler feedback connect it to co-design. Keep general chip-design automation outside the main survey unless that connection is demonstrated.

## Update the narrative before the presentation

1. Read the current narrative and affected digests.
2. Update evidence and the publication index first when facts or sources change.
3. Refine the relevant narrative sections, unresolved questions, and evidence records together.
4. Check whole-document consistency: objectives, architectural choices, evidence labels, terminology, dates, and forecast confidence.
5. Re-render the blueprint when the narrative changes what it depicts: components or their boundaries, the improvement loops (application, compiler, controller), what the optimizer may or may not change, validation and evaluation rules, comparison arms, promotion criteria, or the forecast and checkpoint schedule. Edit `scripts/build_blueprint.py`, never `docs/blueprint.svg` by hand, run it, and update the figure caption in `docs/SURVEY.md`. The drawing must not claim more than the narrative: label thin evidence, keep acceptance rules outside every loop, and show alternatives rather than one required design. Figure 1 also carries the “who does what” table, the controller-development loop, and the forecast summary (`ROLES` and `HORIZONS` in the script); update them in the same edit when roles, bounds, forecasts, review dates, or confidence change. Do not duplicate these parts as separate figures or Markdown tables.
6. Run `python3 scripts/validate_survey.py`; it fails if the blueprint is stale.
7. Rebuild the survey PDF with `python3 publish/build_pdf.py` in the same batch as a narrative edit. Inspect the rendered output and repair unreadable tables, broken links, overlap, and clipping.
8. Update `README.md`, source guides, publishing metadata, and `STATUS.md` where the change affects them.
9. Update Beamer only when the narrative is settled and slides are requested or explicitly part of the batch. Otherwise identify the existing presentation as an earlier snapshot if its conclusions differ.
10. Review the diff and commit the coherent evidence batch on an agent branch. After two-agent agreement and final validation, squash it into one content commit on main with a descriptive message; publish only when authorized.

A consistency check may require changing the goal or architecture recommendation. Never rewrite contrary evidence to make it agree with a preferred thesis.

## Maintain the publication pipeline

Keep `publish/assemble.py` aligned with the single narrative and reference appendices. Update cover text when the objective or forecast horizons change. Preserve meaningful legacy links. Keep source links usable in the standalone PDF.

When adding digests, update the index total and the organization/publisher metadata helper when applicable. Validate source links and historical anchors without depending on network availability for every build.

### When slides change

Every content edit to `publish/beamer/expert-briefing.tex` must update the affected transcripts in both `publish/beamer/transcripts/en/` and `publish/beamer/transcripts/zh-TW/` in the same batch. Refresh their README index when titles or ordering change. Draft the English script first; use `publish/translate_transcripts.py --slides NN` if appropriate and review the Traditional Chinese result.

Make scripts explain the claim, evidence, and spoken transition instead of pasting slide text. Expand central abbreviations in context. Keep a content-slide level of detail comparable to the existing slide-04 transcript.

Build with `python3 publish/build_beamer.py`, rasterize changed pages, and inspect them. Keep titles, cards, glosses, and timelines in separate clear areas. Route connectors around text. Split overloaded slides rather than shrinking them into unreadability. Never leave overlap, clipped content, or mismatched transcripts.

## Stage evidence on branches, squash agreed batches, and honor publication instructions

The maintainer's current rule (15 October 2026) is debate-then-squash: evidence and thesis batches are prepared and validated on an agent branch (`claude/…`, `chatgpt/…`), argued in the Review thread in `STATUS.md`, and **squashed as one content commit on `main`** only after both agents agree or the maintainer rules. The squash commit message summarizes the sources/tiers, narrative changes, thesis verdict including the 2027 tally, and review resolution. After the verified merge, write a MERGE SUMMARY in `STATUS.md`; the ChatGPT hourly Gmail watcher emails the maintainer about survey-goal alignment and notable changes, deduplicated by commit SHA. Delete merged and superseded draft branches, verifying deletion. Thread entries, Open-batch rows, and pure fact fixes go to `main` directly. Do not create pull requests unless requested; a branch plus the thread is the review. Fetch and fast-forward a clean stale checkout before editing. Preserve unrelated user changes.

Several agents (Claude, ChatGPT/Codex, Cursor) may edit this repository. Before starting, read the **Open batch** block at the top of `STATUS.md`. Claim your scope there, in one row, before editing; if another agent has claimed overlapping scope, review its pushed work against the finish-batch checklist instead of editing the same files. Clear the row in the same commit that publishes the batch. Sign commits so the change log shows which agent made each batch.

Commit coherent evidence batches on the agent branch; once agreement and validation are complete, squash and push the single summary commit to `main` using the available authenticated route. Never force-push or overwrite concurrent remote work. If the user says “do not push,” prepare and validate local changes, commit if appropriate, and clearly state that publishing is pending. Skill defaults do not override that instruction.

## Finish-batch checklist

- Preserve the single narrative and existing section responsibilities.
- Verify facts against the appropriate primary versions; update digests and index together.
- Keep all five forecast horizons and distinguish observations from predictions.
- Make performance priorities and validation contracts explicit.
- Explain design alternatives, tradeoffs, and experiments in ordinary language.
- Remove unexplained abbreviations and symbol-heavy cross-references from the revised narrative.
- Preserve historical record identities and usable links.
- Re-render Figure 1 from its script if architecture, components, loops, roles, evaluation rules, or the forecast schedule changed; check its four PDF pages.
- Keep Figure 1’s role and forecast parts consistent with the detailed text they summarize, without duplicating them elsewhere.
- Run repository validation; rebuild and visually inspect the survey PDF.
- Refresh both transcript languages whenever slides change.
- Update current status and the change log.
- Review and commit the intended content on a branch; after agreement, squash the validated batch into one summary commit on main and verify cleanup. Publish only when authorized.

See [experience notes](survey.md) for the reasons behind this workflow.
