#!/usr/bin/env python3
"""Regression fixtures for the sweep misses the maintainer reported (16 December 2026).

Every case here is a source the method actually lost, with the failure class it belongs to. The
three classes need different fixes and are tested apart:

  recall     - the source was never fetched. Sakana AI: the organization is in the index (Darwin
               Godel Machine) but had no line in reference/discovery/feeds.txt. sakana.ai serves a
               dated Atom feed at /feed.xml (corrected 16 December 2026; the first fix wrongly said
               it had none). Its /blog listing dates no post URL, so a listing line would have
               parsed to nothing before the undated listing pass.
  exclusion  - the source was fetched and then thrown away by a reason reused across rows. The
               Sakana Fugu Technical Report ("no compiler, kernel, optimization-search,
               verification or controller-mechanism term in the title", 29 Nov and 6 Dec ledgers)
               and devitocodes/devito, whose title does say "compiler framework ... stencil
               computation" (every ledger from 8 Nov on).
  ranking    - the source was fetched, kept, and buried. The 15 December ledger held 5,761
               automatic PENDING rows sharing a few bulk routing reasons, 4,235 of them the
               same general verification instruction.

Run: python3 scripts/test_discover_misses.py   (no network; exits non-zero on failure)
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import discover as d  # noqa: E402
import validate_survey as v  # noqa: E402

# sakana.ai/blog as it is served: posts at the site root, no date in any path. (The site also has
# an Atom feed at /feed.xml, which feeds.txt uses; this fixture tests the undated listing pass.)
SAKANA_LISTING = b"""<html><body>
<nav><a href="/about/">About</a><a href="/careers/">Careers</a></nav>
<main>
  <a href="/sakana-code-release/"><h2>Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents</h2>
     <time>December 15, 2026</time></a>
  <a href="/hitachi-sakanaai/"><h2>Hitachi and Sakana AI strategic alliance</h2></a>
  <a href="/namazu-small/"><h2>Sakana Namazu Small</h2></a>
</main></body></html>"""

# A dated listing, the shape parse_listing already handled; it must not change behaviour.
DATED_LISTING = b"""<html><body>
<a href="/blog/2026-11-30-megakernels/">Megakernel workloads on B300</a>
<a href="/blog/2026-10-08-vibeserve/">VibeServe</a>
<a href="/about/">About</a>
</body></html>"""

INDEX_FIXTURE = """| Year | Kind | Group | Org | Publisher | Digest | Source |
|---|---|---|---|---|---|---|
| 2026 | paper | Controller improvement | University of British Columbia · Vector Institute · Sakana AI | ICLR 2026 | [Darwin Godel Machine](darwin-godel-machine.md) | [source](https://arxiv.org/abs/2505.22954v3) |
| 2026 | paper | Kernel generation | NVIDIA | arXiv | [SOL-ExecBench](sol-execbench.md) | [source](https://arxiv.org/abs/2603.19173) |
"""


def ledger_row(title, why, decision, url="https://example.org/x"):
    return f"| 2026-06-19 | [{title}]({url}) | {why} | {decision} |"


def band_ledger(band_rows, declared):
    """A 250-row ledger with distinct candidate URLs and the given reading-band rows."""
    rows = [ledger_row(f"A compiler paper {i}", "arXiv cs.PL", "", f"https://example.org/p{i}")
            for i in range(250)]
    band = (f"## Top reading band ({declared} of 250 source leads)\n\n"
            "| # | Score | Date | Candidate | Why it scored |\n|---|---|---|---|---|\n" + band_rows + "\n")
    return "# Discovery ledger — 2026-12-20\n\n" + band + "\n".join(rows) + "\n\n## Channel diagnostics\n"


def ledger_row_undated(title, why, decision):
    return f"| undated | [{title}](https://example.org/x) | {why} | {decision} |"


class Recall(unittest.TestCase):
    """The source must reach the blogs channel at all."""

    def test_sakana_post_is_parsed_from_an_undated_listing(self):
        items = d.parse_listing(SAKANA_LISTING, base="https://sakana.ai/blog")
        by_title = {i["title"]: i for i in items}
        self.assertIn("Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents", by_title)
        # The date is printed beside the title, not in the path; it is recovered so the row sorts.
        self.assertEqual(by_title["Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents"]["date"],
                         "2026-12-15")
        self.assertEqual(by_title["Sakana Namazu Small"]["date"], "")

    def test_undated_listing_drops_navigation(self):
        urls = [i["url"] for i in d.parse_listing(SAKANA_LISTING, base="https://sakana.ai/blog")]
        self.assertNotIn("https://sakana.ai/about/", urls)
        self.assertNotIn("https://sakana.ai/careers/", urls)

    def test_undated_pass_is_bounded(self):
        many = b"<html>" + b"".join(
            f'<a href="/post-{i}/">A sufficiently long post title number {i}</a>'.encode()
            for i in range(200)) + b"</html>"
        self.assertEqual(len(d.parse_listing(many, base="https://example.org/blog")),
                         d.LISTING_UNDATED_CAP)

    def test_dated_listing_is_unchanged(self):
        items = d.parse_listing(DATED_LISTING, base="https://syfi.cs.washington.edu/blog")
        self.assertEqual([i["date"] for i in items], ["2026-11-30", "2026-10-08"])

    def test_the_repaired_listings_parse(self):
        """The four feed URLs that were 404ing on 16 December, in their real link shapes.

        --check-feeds found that 7 of 26 feeds were dead and had been failing one diagnostics line
        at a time. MLC's, TileFoundry's, AMD's and Hazy Research's feed URLs 404, so three are now
        read as HTML listings; these fixtures pin the two shapes those listings use."""
        mlc = b"""<html><body>
          <a href="https://blog.mlc.ai/2026/12/14/automated-checking-of-gpu-megakernels-with-task-decomposition">
            Automated checking of GPU megakernels with task decomposition</a>
          <a href="https://blog.mlc.ai/2026/09/29/tirx-harness-an-open-compiler-harness-for-agentic-gpu-programming">
            TIRx Harness: an open compiler harness</a></body></html>"""
        items = d.parse_listing(mlc, base="https://blog.mlc.ai/")
        self.assertEqual([i["date"] for i in items], ["2026-12-14", "2026-09-29"])

        hazy = b"""<html><body>
          <a href="https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key">Plato's key</a>
          <a href="https://hazyresearch.stanford.edu/blog/2026-10-12-ncm">NCM</a></body></html>"""
        self.assertEqual([i["date"] for i in d.parse_listing(hazy, base="https://hazyresearch.stanford.edu/blog")],
                         ["2026-11-25", "2026-10-12"])

        tf = b"""<html><body>
          <a href="https://tile-ai.github.io/TileFoundry.github.io/blog/AI-compilers-in-the-agentic-era/">
            AI compilers in the agentic era</a>
          <a href="https://tile-ai.github.io/TileFoundry.github.io/blog/schedule-built-for-agents-to-solve/">
            A schedule built for agents to solve</a></body></html>"""
        titles = [i["title"] for i in d.parse_listing(tf, base="https://tile-ai.github.io/TileFoundry.github.io/")]
        self.assertIn("AI compilers in the agentic era", titles)

    def test_org_scope_keeps_a_post_with_no_compiler_vocabulary(self):
        # The post's title carries no CORE term, which is why only scope "org" can admit it.
        title = "Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents"
        self.assertEqual(d._theme_hit(title, "theme"), [])
        self.assertEqual(d._theme_hit(title, "core"), [])

    def test_sakana_has_a_feed_line_with_org_scope(self):
        feeds = {url: (label, scope) for url, label, scope in d.load_feeds()}
        line = [u for u in feeds if "sakana.ai" in u]
        self.assertTrue(line, "sakana.ai is in the index but has no line in feeds.txt")
        self.assertEqual(feeds[line[0]][1], "org",
                         "an indexed organization's blog is scope org (discovery rule 3)")
        self.assertEqual(line[0], "https://sakana.ai/feed.xml",
                         "sakana.ai serves a dated Atom feed; prefer it to the undated /blog listing")


    def test_mixed_listing_keeps_dated_and_undated_posts(self):
        """ChatGPT/Codex round 1: one historical dated link must not hide current undated posts."""
        mixed = b"""<html><body>
          <a href="/sakana-code-release/"><h2>Sakana Code and Fugu Max v2: Closing the Loop</h2></a>
          <a href="/namazu-small/"><h2>Sakana Namazu Small release notes</h2></a>
          <a href="/blog/2024-08-13-ai-scientist/">The AI Scientist: towards automated discovery</a>
          <a href="https://sakana.ai/blog/2024-08-13-ai-scientist">The AI Scientist (duplicate link)</a>
          <a href="/about/">About Sakana AI and its people</a>
        </body></html>"""
        items = d.parse_listing(mixed, base="https://sakana.ai/blog")
        urls = [i["url"] for i in items]
        self.assertEqual(urls, ["https://sakana.ai/blog/2024-08-13-ai-scientist/",
                                "https://sakana.ai/sakana-code-release/",
                                "https://sakana.ai/namazu-small/"])
        self.assertEqual(items[0]["date"], "2024-08-13")
        self.assertTrue(any(m.startswith("listing mixed: https://sakana.ai/blog") for m in d.DIAG))

    def test_dated_link_outside_the_listing_path_is_not_readmitted_as_undated(self):
        page = b"""<html><body>
          <a href="/blog/2026-11-30-megakernels/">Megakernel workloads on B300</a>
          <a href="/news/2026-11-01-award/">A best paper award for the group</a></body></html>"""
        urls = [i["url"] for i in d.parse_listing(page, base="https://syfi.cs.washington.edu/blog")]
        self.assertEqual(urls, ["https://syfi.cs.washington.edu/blog/2026-11-30-megakernels/"])


class Exclusion(unittest.TestCase):
    """The source was fetched; triage must not be able to drop it with a reused reason."""

    def setUp(self):
        self.tokens = d.index_org_tokens(INDEX_FIXTURE)

    def test_fugu_report_is_marked_org_lane(self):
        row = {"channel": "cites", "title": "Sakana Fugu Technical Report"}
        self.assertIn("ORG LANE", d.org_lane_mark(row, self.tokens))

    def test_devito_is_marked_compiler_lane(self):
        row = {"channel": "ghsearch",
               "title": "devitocodes/devito: DSL and compiler framework for automated "
                        "finite-differences and stencil computation"}
        mark = d.compiler_lane_mark(row)
        self.assertIn("COMPILER LANE", mark)
        self.assertIn("compiler", mark)

    def test_mlir_stencil_paper_is_marked_compiler_lane(self):
        row = {"channel": "venue",
               "title": "A deterministic MLIR lowering pipeline for stencil computations"}
        self.assertIn("COMPILER LANE", d.compiler_lane_mark(row))

    def test_tile_is_not_matched_inside_a_word(self):
        # "Visuo-Tactile" read as "tile" before the word boundary (maintainer, 15 Dec 2026).
        self.assertEqual(d.strict_core_hits("Visuo-Tactile Policies for Robots"), [])

    def test_org_tokens_skip_generic_words(self):
        for generic in ("university", "research", "institute", "vector"):
            if generic == "vector":
                continue  # a real distinctive token here; the stoplist covers the generic ones
            self.assertNotIn(generic, self.tokens)

    def _errs(self, rows):
        return v.lane_exclude_errors(rows, "ledger")

    def test_vocabulary_exclude_on_a_lane_row_fails(self):
        rows = [(9, "sakana fugu technical report",
                 "**ORG LANE (sakana): organization already in the index**; cites ADAS",
                 "**EXCLUDE** — no compiler, kernel, optimization-search, verification or "
                 "controller-mechanism term in the title; outside the survey's scope by title.")]
        self.assertTrue(any("carrying no in-scope term" in e for e in self._errs(rows)))

    def test_carried_forward_exclude_on_a_lane_row_fails(self):
        rows = [(9, "devitocodes/devito: dsl and compiler framework",
                 "**COMPILER LANE (compiler): decide on this title**; GitHub search 'tensor compiler'",
                 "**EXCLUDE** — as in the 2026-11-15 ledger triage (same URL): compiler/runtime "
                 "backend port, binding, vendor stack component, tutorial, skill pack, awesome list.")]
        self.assertTrue(any("carries an earlier ledger's decision forward" in e for e in self._errs(rows)))

    def test_one_reason_reused_across_lane_rows_fails(self):
        reason = "**EXCLUDE** — vendor stack component without an evaluated optimization method."
        rows = [(9, "a compiler thing", "**COMPILER LANE (compiler): decide on this title**; x", reason),
                (10, "another compiler thing", "**COMPILER LANE (compiler): decide on this title**; y", reason)]
        errs = self._errs(rows)
        self.assertEqual(len(errs), 2, errs)
        self.assertTrue(all("reuses a reason" in e for e in errs))

    def test_a_row_specific_reason_passes(self):
        rows = [(9, "a compiler thing", "**COMPILER LANE (compiler): decide on this title**; x",
                 "**EXCLUDE** — devito compiles finite-difference stencils for CPU/GPU with no "
                 "search over schedules and no agent arm; its own README reports no optimization "
                 "experiment, so it bears on no row of §5.3."),
                (10, "another compiler thing", "**COMPILER LANE (compiler): decide on this title**; y",
                 "**EXCLUDE** — a Rust binding for an indexed runtime; no optimization method of "
                 "its own, and the runtime is already covered.")]
        self.assertEqual(self._errs(rows), [])

    def test_naming_the_indexed_owner_passes_even_when_carried_forward(self):
        rows = [(9, "sol-execbench mirror", "**ORG LANE (nvidia): organization already in the index**; x",
                 "**EXCLUDE** — as in the 2026-12-06 ledger triage (same URL): already indexed: "
                 "`sol-execbench.md`.")]
        self.assertEqual(self._errs(rows), [])

    def test_unmarked_rows_are_untouched(self):
        reason = "**EXCLUDE** — off topic."
        rows = [(9, "a robotics paper", "arXiv cs.AI", reason),
                (10, "another robotics paper", "arXiv cs.AI", reason)]
        self.assertEqual(self._errs(rows), [])

    def test_the_guard_only_applies_from_its_rule_date(self):
        line = ledger_row("devitocodes/devito: DSL and compiler framework",
                          "**COMPILER LANE (compiler): decide on this title**; GitHub search",
                          "**EXCLUDE** — as in the 2026-11-15 ledger triage (same URL): vendor stack component.")
        self.assertEqual(v.ledger_row_errors([line], "2026-12-13", [], "old"), [])
        self.assertTrue(v.ledger_row_errors([line], v.COMPILER_RULE_DATE, [], "new"))


    # Undated rows (ChatGPT/Codex round 1, 16 December 2026). An undated blog-listing row renders with
    # an empty date cell; the first guards matched "| 20" only, so these rows escaped every check.
    @staticmethod
    def _undated(title, why, decision):
        return f"|  | [{title}](https://sakana.ai/x) | {why} | {decision} |"

    def test_undated_org_lane_vocabulary_exclude_fails(self):
        line = self._undated("Sakana AI: Sakana Code and Fugu Max v2",
                             "**ORG LANE (sakana): organization already in the index**; org feed",
                             "**EXCLUDE** — no compiler, kernel or controller-mechanism term in the title.")
        errs = v.ledger_row_errors([line], v.COMPILER_RULE_DATE, [], "new")
        self.assertTrue(any("carrying no in-scope term" in e for e in errs), errs)

    def test_undated_rows_reusing_one_reason_fail(self):
        # Clause (c) is COMPILER LANE only since Codex 02:55 / Gemini 03:12; the ORG LANE form of
        # this case is now test_repeated_reasons_on_org_lane_rows_are_allowed.
        reason = "**EXCLUDE** — corporate announcement without an evaluated optimization method."
        why = "**COMPILER LANE (compiler): decide on this title**; org feed"
        lines = [self._undated("Sakana AI: a compiler announcement", why, reason),
                 self._undated("Sakana AI: another compiler announcement", why, reason)]
        errs = v.ledger_row_errors(lines, v.COMPILER_RULE_DATE, [], "new")
        self.assertEqual(len(errs), 2, errs)
        self.assertTrue(all("reuses a reason" in e for e in errs))

    def test_literal_undated_date_cell_is_a_source_row(self):
        self.assertTrue(v.is_source_row("| undated | [A post](https://x.org/a) | org feed | |"))
        self.assertFalse(v.is_source_row("| Date | Candidate | Why it surfaced | Decision |"))
        self.assertFalse(v.is_source_row("| 1 | 9 | undated | [A post](https://x.org/a) | score |"))


class Ranking(unittest.TestCase):
    """The source was kept and then buried among thousands of template rows."""

    def test_a_cited_compiler_lead_outranks_a_bare_one(self):
        strong = {"channel": "venue", "title": "KernelFoundry: evolutionary GPU kernel optimization",
                  "date": "2026-09-29", "why": "cited by 6 digests", "n": 6}
        weak = {"channel": "arxiv", "title": "A statistical study of kernel launch counts",
                "date": "2026-12-01", "why": "arXiv cs.PF"}
        self.assertGreater(d.lead_score(strong)[0], d.lead_score(weak)[0])

    def test_agentic_and_non_agent_titles_rank_level(self):
        """Matched compiler specificity, citations, organization and channel: equal scores
        (ChatGPT/Codex 05:01, 16 December 2026). Non-agent alternatives must not wait behind agents."""
        agentic = {"channel": "arxiv", "title": "A self-evolving agent harness for CUDA kernel autotuning",
                   "date": "2026-12-01", "why": "arXiv cs.PL", "n": 2}
        non_agent = {"channel": "arxiv", "title": "Learned policies for CUDA kernel autotuning",
                     "date": "2026-12-01", "why": "arXiv cs.PL", "n": 2}
        a, ra = d.lead_score(agentic, [])
        b, rb = d.lead_score(non_agent, [])
        self.assertEqual(a, b, (ra, rb))
        self.assertFalse(any("controller" in r for r in ra), ra)

    def test_every_point_is_explained(self):
        score, reasons = d.lead_score({"channel": "venue", "title": "An MLIR superoptimizer benchmark",
                                       "date": "2026-12-01", "why": "venue", "n": 3})
        self.assertGreater(score, 0)
        self.assertTrue(reasons)
        self.assertTrue(all("(+" in r for r in reasons), reasons)

    def test_band_is_bounded_and_ordered(self):
        rows = [{"channel": "arxiv", "title": f"A compiler paper number {i}", "date": "2026-12-01",
                 "why": "arXiv", "n": i % 7} for i in range(300)]
        band = d.reading_band(rows)
        self.assertEqual(len(band), d.READING_BAND_SIZE)
        self.assertEqual([b[1] for b in band], sorted((b[1] for b in band), reverse=True))

    def test_repository_events_never_enter_the_band(self):
        rows = [{"channel": "repoevent", "title": "add the megakernel blog workloads", "date": "2026-12-01",
                 "why": "commit"}]
        self.assertEqual(d.reading_band(rows), [])

    def test_a_big_ledger_without_a_band_fails_validation(self):
        lines = [ledger_row(f"A compiler paper {i}", "arXiv cs.PL", "") for i in range(250)]
        text = "# Discovery ledger — 2026-12-20\n\n" + "\n".join(lines) + "\n\n## Channel diagnostics\n"
        self.assertTrue(v.reading_band_errors(text, text.splitlines(), "ledger"))

    def test_a_big_ledger_with_a_named_band_passes(self):
        """Superseded in detail by CodexRound2.test_a_well_formed_band_passes; kept for the basic shape."""
        lines = [ledger_row(f"A compiler paper {i}", "arXiv cs.PL", "", f"https://example.org/p{i}")
                 for i in range(250)]
        band_rows = "".join(
            f"| {i} | 9 | 2026-06-19 | [A compiler paper {i}](https://example.org/p{i}) | compiler term (+4) |\n"
            for i in range(1, 13))
        text = ("# Discovery ledger — 2026-12-20\n\n"
                "## Top reading band (12 of 250 source leads)\n\n"
                "| # | Score | Date | Candidate | Why it scored |\n|---|---|---|---|---|\n"
                + band_rows + "\n" + "\n".join(lines) + "\n\n## Channel diagnostics\n")
        self.assertEqual(v.reading_band_errors(text, text.splitlines(), "ledger"), [])

    def test_a_small_ledger_needs_no_band(self):
        text = "# Discovery ledger — 2026-12-20\n\n" + ledger_row("A compiler paper", "arXiv", "") + "\n"
        self.assertEqual(v.reading_band_errors(text, text.splitlines(), "ledger"), [])


class UndatedRowsAreGuarded(unittest.TestCase):
    """Codex 02:55, 16 December 2026: the fix must not leave the motivating row outside its guards.

    An undated row rendered with an empty date cell matched none of the validator's row patterns, so
    an undated Sakana entry could still take an ORG LANE vocabulary EXCLUDE and a queue of undated
    rows could escape the reading-band rule."""

    def test_an_undated_row_is_recognised_as_a_source_row(self):
        self.assertTrue(v.is_source_row("| undated | [A post](https://sakana.ai/x/) | org feed | |"))
        self.assertTrue(v.is_source_row("| 2026-12-15 | [A post](https://sakana.ai/x/) | org feed | |"))
        # The reading band's rows are ranked, not dated, and are not source rows.
        self.assertFalse(v.is_source_row("| 1 | 12 | 2026-12-02 | [X](https://e.org) | scored |"))

    def test_an_undated_org_lane_exclude_fails(self):
        line = ledger_row_undated(
            "Sakana AI blog: Sakana Code and Fugu Max v2",
            "**ORG LANE (sakana): organization already in the index**; org feed",
            "**EXCLUDE** — no compiler, kernel or optimization-search term in the title.")
        errs = v.ledger_row_errors([line], v.COMPILER_RULE_DATE, [], "ledger")
        self.assertTrue(any("carrying no in-scope term" in e for e in errs), errs)

    def test_repeated_reasons_on_undated_compiler_lane_rows_fail(self):
        reason = "EXCLUDE — vendor announcement with no optimization method."
        lines = [ledger_row_undated(f"An MLIR lowering post {i}",
                                    "**COMPILER LANE (mlir, lowering): decide on this title**; org feed",
                                    reason) for i in range(2)]
        errs = v.ledger_row_errors(lines, v.COMPILER_RULE_DATE, [], "ledger")
        self.assertEqual(len(errs), 2, errs)
        self.assertTrue(all("reuses a reason" in e for e in errs))

    def test_repeated_reasons_on_org_lane_rows_are_allowed(self):
        """Codex 02:55 and Gemini 03:12: one honest reason may cover several out-of-scope papers
        from one indexed multi-disciplinary organization. Clause (c) is COMPILER LANE only."""
        reason = "**EXCLUDE** — speech-recognition work from an indexed organization; no compiler, kernel or optimization-search content."
        lines = [ledger_row_undated(f"Google: a speech paper {i}",
                                    "**ORG LANE (google): organization already in the index**; arXiv",
                                    reason) for i in range(3)]
        self.assertEqual(v.ledger_row_errors(lines, v.COMPILER_RULE_DATE, [], "ledger"), [])

    def test_a_queue_of_undated_rows_still_needs_a_band(self):
        lines = [ledger_row_undated(f"A compiler post {i}", "org feed", "") for i in range(250)]
        text = "# Discovery ledger — 2026-12-20\n\n" + "\n".join(lines) + "\n\n## Channel diagnostics\n"
        self.assertTrue(v.reading_band_errors(text, text.splitlines(), "ledger"))

    def test_the_ledger_renders_undated_rows_with_a_label(self):
        """End to end: an undated blog lead must come out of the writer as a guarded row."""
        import tempfile
        from unittest import mock
        # The lead must be one the index does not already cover, or dedup drops it
        # before the writer sees it and the guard is never exercised. The Sakana
        # Code release was the original fixture; it is indexed since 17 Dec 2026
        # (reference/publications/sakana-code-fugu-max-v2.md), so this uses an
        # undated placeholder post from the same indexed organization instead.
        rows = [{"channel": "blog", "id": "https://sakana.ai/undated-test-post/",
                 "title": "Sakana AI blog: an undated post used only by this test",
                 "date": "", "url": "https://sakana.ai/undated-test-post/",
                 "why": "org feed; terms: indexed org"}]
        out = Path(tempfile.mkdtemp()) / "l.md"
        with mock.patch.object(sys, "argv", ["discover.py", "--channels", "blogs", "--since",
                                             "2026-12-01", "--out", str(out)]), \
                mock.patch.object(d, "blog_candidates", return_value=rows), \
                mock.patch.object(d, "get", side_effect=AssertionError("no network in this test")):
            d.main()
        row = [ln for ln in out.read_text(encoding="utf-8").splitlines()
               if "undated-test-post" in ln and v.is_source_row(ln)]
        self.assertTrue(row, "the undated row is not a guarded source row")
        self.assertIn("ORG LANE", row[0])


class MixedListings(unittest.TestCase):
    """Codex 02:55: one archived dated link must not suppress the current undated posts."""

    MIXED = b"""<html><body>
      <a href="/blog/2024-01-01-an-archived-post/">An archived post from the dated era</a>
      <a href="/blog/current-post-one/">A current post with no date in its path</a>
      <a href="/blog/current-post-two/">Another current post with no date in its path</a>
    </body></html>"""

    def test_both_formats_are_recovered(self):
        items = d.parse_listing(self.MIXED, base="https://example.org/blog")
        urls = {i["url"] for i in items}
        self.assertEqual(urls, {"https://example.org/blog/2024-01-01-an-archived-post/",
                                "https://example.org/blog/current-post-one/",
                                "https://example.org/blog/current-post-two/"})

    def test_the_dated_entry_keeps_its_date(self):
        by_url = {i["url"]: i for i in d.parse_listing(self.MIXED, base="https://example.org/blog")}
        self.assertEqual(by_url["https://example.org/blog/2024-01-01-an-archived-post/"]["date"], "2024-01-01")
        self.assertEqual(by_url["https://example.org/blog/current-post-one/"]["date"], "")

    def test_one_post_is_not_counted_twice(self):
        both = b"""<html><body>
          <a href="/blog/2026-12-01-a-post/">A post with a date in its path</a>
          <a href="/blog/2026-12-01-a-post/">A post with a date in its path</a>
        </body></html>"""
        self.assertEqual(len(d.parse_listing(both, base="https://example.org/blog")), 1)


class CodexRound2(unittest.TestCase):
    """ChatGPT/Codex 03:26, 16 December 2026, on head 19a118f."""

    def test_probe_reports_each_site_separately(self):
        """A cumulative counter let a site that found nothing go unreported."""
        from unittest import mock
        import io
        import contextlib
        feed = b"""<?xml version="1.0"?><rss><channel><item>
          <title>A post</title><link>https://a.example/p</link></item></channel></rss>"""

        def fake_get(url, **kw):
            return feed if url.startswith("https://a.example") else None

        for sites in (["https://a.example", "https://b.example"],
                      ["https://b.example", "https://a.example"]):
            with self.subTest(order=sites):
                buf = io.StringIO()
                with mock.patch.object(d, "get", side_effect=fake_get), \
                        mock.patch.object(d, "PROBE_PATHS", ["/feed.xml"]), \
                        contextlib.redirect_stdout(buf):
                    rc = d.probe_feeds(sites)
                out = buf.getvalue()
                self.assertEqual(rc, 0, out)
                self.assertIn("no feed found under https://b.example", out)
                self.assertIn("FEED", out)

    def test_probe_fails_when_no_site_yields_a_feed(self):
        from unittest import mock
        import io
        import contextlib
        buf = io.StringIO()
        with mock.patch.object(d, "get", return_value=None), \
                mock.patch.object(d, "PROBE_PATHS", ["/feed.xml"]), contextlib.redirect_stdout(buf):
            self.assertEqual(d.probe_feeds(["https://b.example"]), 1)
        self.assertIn("no feed found under https://b.example", buf.getvalue())

    def test_short_organization_names_are_recognised(self):
        """AMD, IBM, Arm and MIT were dropped by the four-character length filter."""
        index = INDEX_FIXTURE + (
            "| 2026 | paper | Kernel generation | AMD · IBM · Arm · MIT CSAIL | arXiv | "
            "[MOAT](moat.md) | [source](https://example.org/moat) |\n")
        tokens = d.index_org_tokens(index)
        for short in ("AMD", "IBM", "ARM", "MIT"):
            self.assertIn(short, tokens)
        mark = d.org_lane_mark({"channel": "blog", "title": "MOAT: porting CUDA repositories (AMD)"}, tokens)
        self.assertIn("AMD", mark)

    def test_short_names_are_matched_case_sensitively(self):
        """"arm" is inside "warm", "mit" inside "transmit": lower-case matching would fire on both."""
        tokens = d.index_org_tokens(INDEX_FIXTURE + (
            "| 2026 | paper | X | Arm · MIT | arXiv | [A](a.md) | [source](https://e.org/a) |\n"))
        for title in ("A warm start for armed robots", "Transmit-side scheduling", "submit a patch"):
            self.assertEqual(d.org_lane_mark({"channel": "arxiv", "title": title}, tokens), "", title)

    def test_mixed_case_short_name_matches_as_indexed(self):
        """Arm writes its name "Arm"; an upper-cased-only token missed it (Claude, 16 Dec 2026)."""
        tokens = d.index_org_tokens(INDEX_FIXTURE + (
            "| 2026 | paper | X | Arm | arXiv | [A](a.md) | [source](https://e.org/a) |\n"))
        for title in ("Arm Neoverse V3 compiler tuning", "ARM SVE kernels"):
            self.assertIn("ORG LANE", d.org_lane_mark({"channel": "blog", "title": title}, tokens), title)
        self.assertEqual(d.org_lane_mark({"channel": "blog", "title": "An arm-length list"}, tokens), "")

    def test_hardware_vocabulary_is_not_an_organization(self):
        tokens = d.index_org_tokens(INDEX_FIXTURE + (
            "| 2026 | paper | X | GPU Systems Group · Red Hat | arXiv | [A](a.md) | [source](https://e.org/a) |\n"))
        for junk in ("GPU", "RED", "HAT"):
            self.assertNotIn(junk, tokens)

    def test_a_navigation_only_listing_yields_nothing(self):
        """A page whose only long anchor is documentation must not pass as a feed with one item."""
        nav = b"""<html><body>
          <a href="/documentation/">Developer documentation and guides</a>
          <a href="/resources/hub">Resources and learning hub</a>
          <a href="/events/summit">Events and the annual summit</a></body></html>"""
        self.assertEqual(d.parse_listing(nav, base="https://example.org"), [])

    def test_a_band_row_absent_from_the_tables_fails(self):
        rows = [ledger_row(f"A compiler paper {i}", "arXiv cs.PL", "") for i in range(250)]
        band = ("## Top reading band (1 of 250 source leads)\n\n"
                "| # | Score | Date | Candidate | Why it scored |\n|---|---|---|---|---|\n"
                "| 1 | 9 | 2026-12-01 | [A fabricated row](https://nowhere.example/x) | compiler term (+4) |\n\n")
        text = "# Discovery ledger — 2026-12-20\n\n" + band + "\n".join(rows) + "\n\n## Channel diagnostics\n"
        errs = v.reading_band_errors(text, text.splitlines(), "ledger")
        self.assertTrue(any("not candidates in this ledger" in e for e in errs), errs)

    def test_a_token_band_on_a_large_queue_fails(self):
        rows = [ledger_row(f"A compiler paper {i}", "arXiv cs.PL", "") for i in range(250)]
        band = ("## Top reading band (1 of 250 source leads)\n\n"
                "| # | Score | Date | Candidate | Why it scored |\n|---|---|---|---|---|\n"
                "| 1 | 9 | 2026-06-19 | [A compiler paper 1](https://example.org/x) | compiler term (+4) |\n\n")
        text = "# Discovery ledger — 2026-12-20\n\n" + band + "\n".join(rows) + "\n\n## Channel diagnostics\n"
        errs = v.reading_band_errors(text, text.splitlines(), "ledger")
        self.assertTrue(any("reading band of only 1" in e for e in errs), errs)

    def test_a_heading_count_that_disagrees_with_the_rows_fails(self):
        band_rows = "".join(
            f"| {i} | 9 | 2026-06-19 | [A compiler paper {i}](https://example.org/p{i}) | compiler term (+4) |\n"
            for i in range(1, 13))
        text = band_ledger(band_rows, 25)
        errs = v.reading_band_errors(text, text.splitlines(), "ledger")
        self.assertTrue(any("heading says 25 rows and lists 12" in e for e in errs), errs)

    def test_a_well_formed_band_passes(self):
        band_rows = "".join(
            f"| {i} | 9 | 2026-06-19 | [A compiler paper {i}](https://example.org/p{i}) | compiler term (+4) |\n"
            for i in range(1, 13))
        text = band_ledger(band_rows, 12)
        self.assertEqual(v.reading_band_errors(text, text.splitlines(), "ledger"), [])

    def test_a_band_repeating_one_candidate_fails(self):
        """ChatGPT/Codex 04:27: ten numbered rows all linking the first candidate passed."""
        band_rows = "".join(
            f"| {i} | 9 | 2026-06-19 | [A compiler paper 0](https://example.org/p0) | compiler term (+4) |\n"
            for i in range(1, 11))
        text = band_ledger(band_rows, 10)
        errs = v.reading_band_errors(text, text.splitlines(), "ledger")
        self.assertTrue(any("9 repeated row(s)" in e for e in errs), errs)

    def test_a_band_with_gapped_ranks_fails(self):
        band_rows = "".join(
            f"| {r} | 9 | 2026-06-19 | [A compiler paper {i}](https://example.org/p{i}) | compiler term (+4) |\n"
            for i, r in enumerate([1, 2, 3, 5, 6, 7, 8, 9, 10, 11], start=1))
        text = band_ledger(band_rows, 10)
        errs = v.reading_band_errors(text, text.splitlines(), "ledger")
        self.assertTrue(any("not 1..10 in order" in e for e in errs), errs)


class ListingCap(unittest.TestCase):
    """ChatGPT/Codex 04:27: the cap warning fired only when no parsed item had a date."""

    def setUp(self):
        d.DIAG.clear()
        d.LISTING_CAPPED.clear()

    def _posts(self, n, dated_text=False):
        return b"".join(
            (f'<a href="/post-{i}/">A sufficiently long post title number {i}'
             + (f' December {1 + i % 28}, 2026' if dated_text else '') + '</a>').encode()
            for i in range(n))

    def test_mixed_listing_with_one_dated_post_still_reports_the_cap(self):
        page = (b'<html><a href="/blog/2024-08-13-ai-scientist/">The AI Scientist: automated discovery</a>'
                + self._posts(40) + b"</html>")
        items = d.parse_listing(page, base="https://example.org/blog")
        self.assertTrue(any(i["date"] for i in items))
        self.assertEqual(len(items), 1 + d.LISTING_UNDATED_CAP)
        self.assertIn(d._listing_key("https://example.org/blog"), d.LISTING_CAPPED)
        self.assertTrue(any(m.startswith("listing possibly truncated: https://example.org/blog") for m in d.DIAG))

    def test_anchor_text_dates_do_not_hide_the_cap(self):
        items = d.parse_listing(b"<html>" + self._posts(40, dated_text=True) + b"</html>",
                                base="https://example.org/blog")
        self.assertEqual(len(items), d.LISTING_UNDATED_CAP)
        self.assertTrue(all(i["date"] for i in items), [i for i in items if not i["date"]][:2])
        self.assertIn(d._listing_key("https://example.org/blog"), d.LISTING_CAPPED)

    def test_the_cap_line_reaches_the_top_diagnostics_block(self):
        d.parse_listing(b"<html>" + self._posts(40) + b"</html>", base="https://example.org/blog")
        line = next(m for m in d.DIAG if m.startswith("listing possibly truncated:"))
        self.assertIn("truncated", line)  # the keyword render_diagnostics promotes to the top block
        self.assertIn("may have omitted", line)  # ChatGPT 05:27: the cap shows possible, not proven, omission

    def test_check_feeds_reports_a_mixed_capped_listing_as_degraded(self):
        page = (b'<html><a href="/blog/2024-08-13-ai-scientist/">The AI Scientist: automated discovery</a>'
                + self._posts(40) + b"</html>")
        import io, contextlib
        from unittest import mock
        out = io.StringIO()
        with mock.patch.object(d, "load_feeds", return_value=[("html:https://example.org/blog", "Ex", "org")]), \
             mock.patch.object(d, "get", return_value=page), mock.patch.object(d.time, "sleep"), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            d.check_feeds()
        self.assertIn("DEGRADED", out.getvalue())
        self.assertIn("cap: coverage may be truncated", out.getvalue())

    def test_a_short_listing_is_not_capped(self):
        d.parse_listing(b"<html>" + self._posts(5) + b"</html>", base="https://example.org/blog")
        self.assertEqual(d.LISTING_CAPPED, set())


class KnownPositives(unittest.TestCase):
    def test_the_sakana_misses_are_registered(self):
        titles = [t for t, _ in d.KNOWN_POSITIVES]
        self.assertIn("Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents", titles)
        self.assertIn("Sakana Fugu Technical Report", titles)


if __name__ == "__main__":
    unittest.main(verbosity=2)
