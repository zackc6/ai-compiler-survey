# Why the sweep kept missing sources

Written 16 December 2026, after the maintainer asked why sources go missing "again and again".
Each miss on record is classified here by the mechanism that lost it, with the evidence in the repo
and the change that would now catch it. The classes need different fixes, so they are kept apart.

The short answer: **November improved recall, and the method kept losing sources anyway, because the
two later stages — exclusion and ranking — had no guard at all, and acquisition itself was never
checked.** Of the first four misses below, one is a recall hole and three are rows the script found
and the triage then discarded or buried. Misses 6 to 8 were added later the same day, after the
maintainer read the first post-fix ledger: they add a **fourth exclusion mode** (a row dropped on
what its metadata omits rather than on what it is), and they show that the feed repair fixed one
channel while the venue channel had been failing the same way, under a diagnostic line that
asserted the opposite of what had happened. Recall was not finished in November: every ledger from
`reference/discovery/2026-11-05.md` to `2026-12-13.md` records six to eight feed problems in its own
diagnostics (7, 6, 6, 7, 7, 8 across the six sweeps in that range), the same six feeds appearing in
all of them, and `reference/discovery/feed_watch.txt` still carries five organizations with no feed.
So the claim here is narrow — the enumerated feed list existed and was read every run from November
on, while exclusion, ranking and feed health were unguarded.

## 1. Sakana AI, "Sakana Code and Fugu Max v2" (15 December 2026) — recall

The post is at <https://sakana.ai/sakana-code-release/>, listed on <https://sakana.ai/blog/>. The
survey has no digest of it. On pre-repair `main` (`f933a47`), the only occurrences of "Fugu" under
`reference/` are the two excluded rows for the June *Fugu Technical Report*
(`reference/discovery/2026-11-29.md:4586` and `reference/discovery/2026-12-06.md:4717`, miss 2
below) — a different source. The December release announcement itself appears nowhere. This branch
adds four further occurrences of the word, in `reference/discovery/feeds.txt` and
`reference/discovery/feed_watch.txt`, so the count above is reproducible only at that revision.

One acquisition failure and one latent parser defect were identified and repaired:

1. **The organization had no feed line.** `reference/discovery/feeds.txt` carried 24 active feed and
   listing entries on `main` (27 on this branch, counted as non-comment lines), and none
   of them was Sakana AI's, although the organization has been in the index since
   `reference/publications/darwin-godel-machine.md` and `AGENTS.md` discovery rule 3 says a system
   from an indexed organization is in scope the day it ships. The file grew only when somebody
   noticed a miss — the UW SyFI and LangChain lines each say which miss added them — and nothing
   ever compared it against the index. No channel other than `blogs` could have caught the post:
   it is not on arXiv, in a venue listing, in a GitHub organization the sweep watches, or in any
   digest's references.
2. **A listing line would have parsed to nothing; a feed line would not.** The first version of
   this account said sakana.ai publishes no RSS or Atom feed. That was wrong (corrected 16 December
   2026, Claude's reply to Gemini 05:34): <https://sakana.ai/feed.xml> is a dated Jekyll Atom feed,
   and the existing `parse_feed` reads 10 entries from it, the newest being the 15 December post.
   What is true is narrower. Had someone added the *listing* `html:https://sakana.ai/blog`,
   `parse_listing` — added on 2 December for blogs with no feed — required a date in the link path
   (`/blog/2026-11-30-megakernels/`). Sakana links its posts at the site root with no date
   (`/sakana-code-release/`), so the dated pass returns zero items, and the run would have written
   one "feed empty or unparsable" line into the channel diagnostics, below a thousand rows. So the
   miss had one cause, the missing line (cause 1). The second is a latent defect that the first
   fix on this branch would have hit, because it chose the listing over the feed.

Fix: `parse_listing` falls back to an undated pass over same-host links in document order, bounded
by `LISTING_UNDATED_CAP`, recovering the date printed beside the title where there is one (kept for
blogs that really have no feed); `feeds.txt` gains the Sakana Atom feed and the Tenstorrent line; `feed_watch.txt` records which organization each
feed covers, with a reason and a date for every organization that has none; and
`scripts/discover.py --check-feeds` turns a feed that fetches nothing or parses to no item into a
failure instead of a diagnostics line.

## 2. Sakana AI, "Sakana Fugu Technical Report" (19 June 2026) — exclusion

This one the script *did* find, through the `cites` channel, and it is still in the repository:

> `reference/discovery/2026-11-29.md:4586` — **EXCLUDE** — no compiler, kernel,
> optimization-search, verification or controller-mechanism term in the title; outside the survey's
> scope by title.

and again at `reference/discovery/2026-12-06.md:4717`, carried forward with "as in the 2026-11-29
ledger triage (same URL)". The reason is a vocabulary rule applied to a row from an organization the
index already carries, which is the one thing discovery rule 3 says not to do. Nothing checked for
it: the validator's only triage guard covered §4.6 controller vocabulary.

Fix: ORG LANE. A row naming an indexed organization is marked in the ledger, and an EXCLUDE on it
must name the digest that owns the work or say why this work is outside that family.

## 3. The ASPLOS 2026 MLIR stencil paper and `devitocodes/devito` — exclusion

Recorded by the maintainer on 15 December: a paper with "MLIR lowering pipeline" in its title was
EXCLUDEd by a family rule on every ledger since 8 November. The same thing is visible in the repo
for devito, whose title reads "DSL and compiler framework for automated finite-differences and
stencil computation":

> `reference/discovery/2026-11-08.md:327` — **EXCLUDE** — compiler/runtime backend port, binding,
> vendor stack component, tutorial, skill pack, awesome list, or empty/early repository without an
> evaluated optimization method

One reason, seven alternatives joined by "or", applied to many rows at once and then carried
forward by URL to 15 November, 29 November and 13 December. A reason that lists seven grounds
states none of them.

Fix: COMPILER LANE. A row whose own title carries a compiler-specific term is marked, and on a
marked row the validator rejects an EXCLUDE that (a) says the title has no in-scope term, (b) only
carries an earlier ledger's decision forward without naming an owner, or (c) repeats, word for word,
a reason another excluded row in the same ledger also uses — **unless the decision names an indexed
digest that exists**, in which case it is exempt, because a row the index already owns needs no
fresh argument (`scripts/validate_survey.py`: each clause is tested after `named_owner`).

## 4. The 15 December queue — ranking

The 15 December ledger held 5,761 automatic PENDING rows, many carrying repeated routing reasons:
counted on `bde1c3f:reference/discovery/2026-12-15.md`, **4,235** carry the same general
verification instruction ("verify primary scope, comparison arm and evaluation denominator"), 689
"check §4.6 mechanism, ablation and held-out benefit", 87 "verify foundational role and overlap with
cited mechanism", and the organization/baseline/hardware template 404. So the reasons were not
uniform — there were several, each applied in bulk — and the effect was the same: a reason that
routes a row says nothing about how it ranks against the row above it, so a P0 paper and a
kernel-statistics paper were indistinguishable and the queue went unread. Keep the distinction:
automatic routing is not individual scientific review. Recall was not the problem here; the sources
were in the file.

Fix: every ledger opens with a named top reading band — the highest-scoring leads by `lead_score`,
each with every point it was awarded, so the order can be argued with. The band is a reading order,
not a decision: a row outside it is triaged like any other and is not excluded by being outside it.
The score gives no points for controller or agent vocabulary: a +3 for it would put an agentic
kernel paper above a non-agent autotuning, cost-model or superoptimization paper with an equally
compiler-specific title, which orders attention toward the evidence the thesis predicts. The
CONTROLLER LANE mark and its exclusion rule are unaffected (ChatGPT/Codex and Claude, 16 December
2026). Whether the band helps at all is an empirical question: the resolving experiment is a replay
of the same frozen candidates through the old and new rankings, with blind adjudication of a
stratified sample of low-ranked, excluded and PENDING rows, non-agent rows included, and the old
ranking kept as the control. It is a follow-up batch, not part of this one.

## 5. Seven of twenty-six feeds returned nothing usable — recall, found by the fix itself

The first run of `--check-feeds` in CI (run 49704843891, 16 December 2026) reported **19 of 26 feeds
healthy**: **six fetches failed** (five answering HTTP 404 and one 403) and **one successful fetch
yielded no parsed item**. The distinction matters and the code keeps it (`scripts/discover.py`
reports the two separately): an HTTP error response can still carry a body, and zero parsed items can
mean an unsupported format rather than an empty feed, so neither is a claim about what the server
sent.

**This was not a one-week outage, and the history is in the repository.** Each failure wrote one
`- feed failed:` or `- feed empty or unparsable:` line into the sweep's own diagnostics instead of an
error, so nothing stopped and nobody looked. Counted across the ledgers: `2026-11-05.md` 7,
`2026-11-08.md` 6, `2026-11-15.md` 6, `2026-11-29.md` 7, `2026-12-06.md` 7 (lines 5114–5120),
`2026-12-13.md` 8. The MLC, TileFoundry, AMD ROCm, Hazy Research, Anthropic and maderix feeds appear
in **every one of those six sweeps**; the Google DeepMind feed appears in three of them, consistent
with an intermittent parse rather than a dead URL. The two lines found only in `2026-12-13.md` have
different histories: the LangChain blog was added to `feeds.txt` on 10 December, so 13 December was
its first sweep; SemiAnalysis has been listed since 5 November and logged no failure before
13 December. So the per-feed record existed all along — what was
missing was anything that read it:

| Feed | Result | Now |
|---|---|---|
| `blog.mlc.ai/feed.xml` | 404 | read as the listing `https://blog.mlc.ai/` |
| `tile-ai.github.io/TileFoundry.github.io/feed.xml` | 404 | read as the listing at the project root |
| `rocm.blogs.amd.com/feed.xml` | 404 | the real feed is `/blog/atom.xml` |
| `hazyresearch.stanford.edu/blog/feed.xml` | 404 | read as the dated listing `/blog` |
| `anthropic.com/news/rss.xml` | 404 | open row in `feed_watch.txt`, no replacement found |
| `deepmind.google/blog/rss.xml` | fetches, parses to no item | open row, shape not diagnosed |
| `maderix.substack.com/feed` | 403 to this user agent | open row |

The MLC one is the costliest. Its blog carries "Automated checking of GPU megakernels with task
decomposition" (14 December), KCoral (5 October) and "TIRx Harness: an open compiler harness for
agentic GPU programming" (29 September) — subjects the survey tracks by name — and none of them
could reach the blogs channel. TileFoundry is the project the maintainer himself named on
5 November when he asked for blog coverage.

This is the same class as the Sakana miss and it was invisible for the same reason: a feed list that
nothing checked. It is the first thing the new check found.

## 6. Sixteen venue-year listings reported "source unresolved" — recall, and a diagnostic that lied

Found 16 December 2026 by the maintainer, hours after the fixes above merged, in a channel they did
not touch. The 16 December ledger's status line reads `HPCA 2026 source unresolved; HPCA 2025 source
unresolved; PPoPP 2026/2025 source unresolved; SOSP 2026/2025 source unresolved …`, sixteen
venue-year listings in all. His question was the right one: HPCA is nominally tracked, so why has it
never returned anything?

It had. Two separate defects, and neither matches what the diagnostic said.

1. **Eight venues were never asked for.** `_openalex_sources` resolved each venue to its OpenAlex
   source id with one `/sources?search=` call at run time. A search costs $0.001 against the keyless
   daily budget and a list request $0.0001, the soft cap is $0.08, and the seventeen resolution
   searches ran in `OPENALEX_VENUES` order. The cap was reached at the tenth venue:
   `reference/discovery/2026-12-16.md:4915` logs `openalex search cap: estimated spend $0.0799
   reached the $0.08 soft cap`, and lines 4998–5005 then show `[]` for PPoPP, HPCA, SOSP, OOPSLA,
   ICML, NeurIPS, ICLR and EMNLP in that exact order. Every one of those eight venues has an
   OpenAlex source — all eight were resolved by hand on 16 December and are now pinned in
   `reference/discovery/venue_sources.txt`. The guard against the misleading wording tested
   `OA["breaker"]`, and the cap is a different state, so a request that was never made was reported
   as a venue that does not exist. **This is the only miss on record where the sweep's own
   diagnostics asserted the opposite of what happened.**
2. **Of the nine venues that were asked for, several resolved to the wrong source.** The filter kept
   any source whose display name contained the search term's first three words, so "International
   Symposium on Computer Architecture" (ISCA) also kept HPCA, SBAC-PAD, SBAC-PADW and CADS. **So
   HPCA's papers were in the ledger all along, labelled ISCA** —
   `reference/discovery/2026-12-16.md:1464–1468` lists five HPCA 2026 papers with
   `10.1109/hpca68181.2026…` DOIs under `ISCA 2026 via OpenAlex`. The same rule made the ICML term
   keep ICMLA and ICMLC, which is how the ICMLC paper *Unmasking AI-Written Content* entered four
   ledgers as "ICML 2025". In the other direction CGO kept only "Symposium on Code Generation and
   Optimization" (30 works) and dropped "Proceedings of the CGO" (799 works), so about 96% of the
   venue was invisible; `STATUS.md:13039` recorded "six OpenAlex venues 0 works (PLDI, CGO, …)" on
   15 November and the cause was never found. And when nothing matched, `ids = keep or ids[:1]`
   took the top hit anyway, turning a miss into a confident wrong answer.

So this is a recall hole *and* a provenance corruption, under a diagnostic line that said neither.
The fixes are in `reference/discovery/venue_sources.txt` (a pinned source id per venue, which also
removes seventeen searches per run from a budget that was exhausting itself), a skipped resolution
reported as "not asked for" rather than "unresolved", a complete uncapped venue audit section in
every ledger, `discover.py --check-venues`, and nine tests.

**The pattern to take from it.** The blog-feed repair of 15 December gave the blogs channel a
coverage file and a check that fails the build. The venue channel had neither, and it had been
degraded in the same way for at least five weeks. Every channel that resolves a name to an external
identifier needs its own coverage file and its own failing check; `arxiv`, `refs`, `cites`,
`github` and `ghsearch` still have neither, and the 16 December ledger reports 19 refs seeds and 8
cites seeds incomplete.

## 7. `InferMatrixLab/InferRSI` excluded on a blank GitHub About field — exclusion, a fourth mode

`reference/discovery/2026-11-15.md:595` excluded <https://github.com/InferMatrixLab/InferRSI> with
the reason **"empty description, no documentation to assess (72 stars)"**. The repository has a
substantial README: a CLI workbench that runs coding agents against inference engines under a frozen
protocol, with quality gates, and — the part that matters here — a stated **paired campaign with the
knowledge library enabled and disabled**, which is the ablation §5.3 row 5 has been waiting for. It
is now digested at [reference/publications/inferrsi.md](../reference/publications/inferrsi.md).

The reason is false on its face: the GitHub About field was empty, the documentation was not. This
is a distinct failure mode from the three above, because the row was neither buried nor judged on
its subject — **it was judged on the absence of metadata, when the artifact itself was one fetch
away**. It is a pattern, not one row. The 15 November ledger carries three such exclusions
(`:595` InferRSI, `:1285` `anthropics/single-agent-loop-kit`, `:1286` `flagos-ai/kaldi-triton`) and
two rows where the same situation was handled correctly (`:1288` `ucb-bar/atlas-kernels` and, on
6 December, `:740` `tile-ai/TileSight`, both PENDING with "read the README" as the next step). Two of
the three exclusions also sit inside watched organizations, which rule 3 says are in scope the day
they ship.

The rule this adds: **an EXCLUDE may not rest on what a source's metadata omits.** If the
description is empty, the decision is PENDING with "read the README" until someone has, exactly as
the two correctly handled rows did. The absence of a description is a reason to look, not a reason
to drop. This is stated in `AGENTS.md` rule 6 under **Exclusion** and checked by
`scripts/validate_survey.py`.

## 8. InferGen, "No More Engine Support Required" (11 December 2026) — arXiv-channel gate rejection; recovered by `cites` on 16 December, awaiting triage

Found by the maintainer on 16 December, the day after the three-class repair. arXiv
[2612.18018](https://arxiv.org/abs/2612.18018), v1 submitted Fri 11 December 2026 06:04:05 UTC,
cs.DC primary with cs.LG and cs.PL — InferGen, "a compiler and runtime" that turns a model's
training-time forward computation into incremental inference and lowers it to vLLM, SGLang,
HuggingFace Transformers or a native runtime.

**Correction (17 December, after ChatGPT's 01:27 review).** An earlier version of this section said
no ledger holds a row for it. That was wrong. The 16 December ledger on the discovery branch
(`reference/discovery/2026-12-16.md:1723` at commit `ae4ce12222a27bc40c2d70b36af872625eedfd9f`,
script `6ef12a3cff01`, run started 06:32 UTC) carries it with the exact title and arXiv ID. It came
in through the `cites` channel because it cites Mirage (arXiv 2405.05751, an indexed digest), and its
Decision cell is still blank. So on the 16 December sweep the **union of channels recalled it**. The
source is owed triage and a primary read. It was never lost to recall across the union. The failure that does
remain belongs to the `arxiv` channel, and an earlier sweep cannot be blamed for it:

- **The 13 December sweep could not have seen it.** Submission is not announcement. arXiv's
  [availability schedule](https://info.arxiv.org/help/availability.html) normally announces
  submissions received between Thursday 14:00 and Friday 14:00 Eastern on Sunday at 20:00 Eastern.
  For this paper that is Monday 14 December 01:00 UTC at the earliest, and moderation can make it later. The 13 December ledger's
  run (script `7b3896002b29`) started at 09:39 UTC on 13 December, before that. Its absence there is
  not a demonstrated miss. The exact announcement timestamp has not been recovered independently.
- **The arXiv admission gate rejects it even when the abstract is fetched.** The title contains no
  CORE term, and `keyword_hit` and `controller_hit` on it both return empty. For the abstract, ChatGPT
  applied the literal case-insensitive substring tests in `arxiv_candidates` to the authors' v1 abstract
  (first 1,500 characters; the abstract is shorter). The logic is unchanged across script refs
  `7b3896002b29`, `6ef12a3cff01` and this branch. The result: CORE hits in the abstract =
  [compiler], keyword hits on title plus abstract = [compiler, inference engine], controller hits =
  none. Claude re-checked the abstract on 17 December and found the same two terms and no other CORE or
  keyword term. The gate needs a CORE term in the title, or at least two CORE terms in the abstract
  together with three keyword hits, or controller admission, so it rejects this compiler paper.
  This settles what the gate does with the abstract. It does not show what the live Atom endpoint
  returned on 16 December, and the 16 December ledger has no `arxiv` row for the paper.

The title stays in `KNOWN_POSITIVES` against the `arxiv` channel, so every ledger reports whether
that channel recovers it. A recovery by `cites` alone does not count as an arXiv recovery.
**Not fixed here, and tracked as a separate owned follow-up:** a broader explicit admission rule for
strong compiler or serving semantics (for example "compiler" together with "inference engine",
"runtime" or "serving"). It needs an offline fixture built from this real title and abstract,
positive and negative fixtures, and the extra triage volume measured on a past ledger. Venue pinning
does not fix it. Recovering one known positive is a regression check, not a recall estimate. Future
miss accounts should record the announced or eligible date beside the submitted date, and the
known-positive denominator should count a source only from its announcement.

The general lesson is the one the title makes plainly: **a compiler paper need not use compiler
vocabulary in its title**, and this one deliberately does not — its selling point is that no engine
support is required, so the title is written in the language of the problem, not the method. A
title-term gate is a recall rule disguised as a relevance rule. The same is true of
*Accelerating Distributed Digital Ising Machines* (arXiv 2611.23883, 19 November), the maintainer's
other find of the day, which has no row in any ledger on `main`, the discovery branches or the replay branches (checked
17 December, unlike InferGen) and whose title carries no CORE term; it is
now digested at
[reference/publications/distributed-digital-ising.md](../reference/publications/distributed-digital-ising.md)
and listed in `KNOWN_POSITIVES` beside InferGen.

## What this does not fix

- **`feed_watch.txt` has five open rows** (Google DeepMind, Anthropic, Cerebras, Groq and maderix).
  SambaNova, d-Matrix, Together AI and Tenstorrent were open earlier on 16 December and are now
  covered by verified feeds. The five are counted and printed by the test, not silent, but they are
  still holes.
- **The lane marks will make triage slower.** About a quarter of the rows in a ledger the size of
  13 December's carry an organization or compiler mark. An excluded COMPILER LANE row now needs a
  reason of its own. An excluded ORG LANE row may share a reason with other rows, but it may not be
  excluded for lacking in-scope vocabulary or by a bare carry-forward. That is the intended cost:
  every exclusion miss on record happened because one reason covered many rows. Whether the cost is
  worth paying is measured, not assumed: for the next three sweeps, record the number of distinct
  EXCLUDE reasons against the number of excluded lane rows, per lane, how many lane rows were
  INCLUDEd (Gemini, 16 December 2026), and how many lane rows were still PENDING when the sweep
  closed, per lane, with each lane's row count as the denominator. A row in both lanes is counted
  once in each lane and once in a separate both-lanes figure, so totals are not double-counted
  (ChatGPT/Codex and Claude, 16 December 2026). Without the PENDING count, deferring a lane row
  would hide an exclusion miss as backlog. If COMPILER LANE reasons multiply while no lane row is
  INCLUDEd and the PENDING count does not grow, loosen clause (c); three quiet sweeps alone are not
  grounds for it.
- **Undated listings have no date window, so their leads recur.** This applies to the `html:`
  listing lines only, and **Sakana AI is no longer one of them**: its configured source is the dated
  Atom feed `https://sakana.ai/feed.xml` (10 dated entries, newest 2026-12-15), so the window filter
  applies to it normally. The claim was measured against the *historical* `html:https://sakana.ai/blog`
  probe this batch first configured and has since replaced; it is kept here only as the record of
  that probe. The listings still affected are **TileFoundry and LangChain**, where the date is
  printed outside the post link, so `_listing_text_date` does not recover it. An undated row skips
  the window filter by design — that is what makes the post reachable at all — so each such listing
  contributes up to `LISTING_UNDATED_CAP` rows to every ledger until the rows are indexed or
  excluded. Bounded and visible, but it is repeated triage work, and recovering the date from the
  markup around the link would remove it.
- **Organization eligibility is still URL-derived, and this batch does not repair it**
  (ChatGPT/Codex, 16 December 2026). `scripts/discover.py` builds the GitHub organization watch set
  from `github.com/<org>/<repo>` strings scraped out of the index, so an organization the index
  carries *without* a GitHub URL is not watched by the `github` channel at all. Sakana AI is exactly
  that case: `darwin-godel-machine.md` links arXiv and `sakana.ai/dgm/` and no repository, so
  `SakanaAI/SakanaCode` (created 10 December) was never watched either. Adding the blog feed closes
  the blog hole, not the repository hole. The ORG LANE mark is also a *title* match: a tracked
  organization's paper whose title does not name it is not marked. So read the coverage claim
  narrowly — the feed channel now has a coverage check, and organization eligibility in general does
  not. A canonical organization list with aliases, used by both the watch set and the lane, is the
  fix, and it is its own batch.
- **Nothing here tests recall against sources nobody has noticed yet.** The known-positive list and
  the frozen-corpus job measure recovery of sources the method once missed. A source no one has
  named is still invisible, and the only defence is the feed and organization coverage above.
