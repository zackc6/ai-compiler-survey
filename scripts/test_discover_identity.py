"""Fixtures for the ownership-safe identity reconciliation in scripts/discover.py.

Agreed in the Review thread on 6 December 2026 (ChatGPT 04:50 and 05:49, Claude 04:55 and 05:53):
a lead is suppressed only when a named digest owns it; cited-only identifiers, loose title matches
and shared repositories never suppress; a newer version of an owned paper is an update row; raw rows
and their channel provenance are kept. The eleven cases below are the ones both agents named. They
are fixtures against frozen inputs, not a recall estimate.
"""
import pathlib
import tempfile
import unittest
from unittest import mock

try:
    import discover as d
except ModuleNotFoundError:  # run from the repository root
    from scripts import discover as d


def _digest(tmp, stem, link, year=2026, body=""):
    (tmp / f"{stem}.md").write_text(
        f"# {stem} title\n\n| Field | Value |\n|---|---|\n| **Year** | {year} |\n| **Type** | paper |\n"
        f"| **Link** | {link} |\n\n## Key contributions\n{body}\n", encoding="utf-8")


def _index_text(rows):
    return "| Year | Kind | Group | Org | Publisher | Digest | Source |\n|---|---|---|---|---|---|---|\n" + "\n".join(
        f"| 2026 | paper | G | O | P | [{title}]({stem}.md) | [source](x) |" for title, stem in rows)


def cand(channel, cid, title, url, why="w"):
    return {"channel": channel, "id": cid, "title": title, "date": "2026-11-20", "url": url, "why": why}


class Identity(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        # Owned digests: DRTriton (unpinned Link), KernelBenchX (pins v1), FlashInfer-Bench (MLSys PDF only;
        # arXiv alias from the alias table), Kernel Forge (repository link). A body citation of an
        # unowned paper (2605.16819) and an unowned repository (acme/cited-only) sits in drtriton's text.
        _digest(self.tmp, "drtriton", "[arXiv](https://arxiv.org/abs/2603.21465)",
                body="Cites AgentKernelArena https://arxiv.org/abs/2605.16819 and github.com/acme/cited-only.")
        _digest(self.tmp, "kernelbench-x", "[arXiv](https://arxiv.org/abs/2605.04956v1)")
        _digest(self.tmp, "flashinfer-bench", "[MLSys PDF](https://mlsys.org/virtual/2026/poster/flashinfer-bench.pdf)")
        _digest(self.tmp, "kernel-forge", "[code](https://github.com/umich/kernel-forge)")
        aliases = self.tmp / "aliases.txt"
        aliases.write_text("flashinfer-bench arxiv:2601.00227\n", encoding="utf-8")
        self.index_text = _index_text([
            ("DRTriton: Large-Scale Synthetic Data Driven RL for Triton", "drtriton"),
            ("KernelBenchX: A Comprehensive Benchmark for Evaluating LLM-Generated GPU Kernels", "kernelbench-x"),
            ("FlashInfer-Bench: Building the Virtuous Cycle for AI-driven LLM Systems", "flashinfer-bench"),
            ("Kernel Forge: An Agent Harness for LLM-based Generation and Optimization of CUDA Kernels", "kernel-forge")])
        self.repos_text = "| [GEAK](https://github.com/AMD-AGI/GEAK) | x | y |\n"
        self.patches = [mock.patch.object(d, "PUBS", self.tmp), mock.patch.object(d, "ALIASES", aliases),
                        mock.patch.object(d, "INDEX", self.tmp / "INDEX.md"), mock.patch.object(d, "REPOS", self.tmp / "repos.md")]
        (self.tmp / "INDEX.md").write_text(self.index_text, encoding="utf-8")
        (self.tmp / "repos.md").write_text(self.repos_text, encoding="utf-8")
        for p in self.patches:
            p.start()
        self.idx = d.load_index()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    # 1. cited-only identifier without an owning digest survives as a lead
    def test_1_cited_only_id_survives(self):
        rows, owned = d.reconcile(self.idx, [cand("arxiv", "2605.16819", "AgentKernelArena: Generalization-Aware Benchmarking", "https://arxiv.org/abs/2605.16819")])
        self.assertEqual(owned, 0)
        self.assertEqual(len(rows), 1)
        self.assertIn("cited/watch", rows[0]["why"])

    # 2. two distinct IDs with the same title prefix both survive
    def test_2_same_prefix_distinct_ids_both_survive(self):
        t = "Towards Robust Agentic CUDA Kernel Benchmarking, Verification, and Optimization " * 2
        rows, _ = d.reconcile(self.idx, [cand("cites", "10.1/a", t + "A", "https://arxiv.org/abs/2509.14279"),
                                        cand("cites", "10.1/b", t + "B", "https://arxiv.org/abs/2509.99999")])
        self.assertEqual(len(rows), 2)

    # 3. a newer version of an owned ID produces an update row, not a silent drop
    def test_3_newer_version_is_update_row(self):
        rows, owned = d.reconcile(self.idx, [cand("arxiv", "2605.04956", "KernelBenchX", "https://arxiv.org/abs/2605.04956v2")])
        self.assertEqual(owned, 0)
        self.assertEqual(len(rows), 1)
        self.assertIn("INDEXED UPDATE", rows[0]["why"])
        self.assertIn("kernelbench-x.md", rows[0]["why"])
        self.assertIn("pins v1", rows[0]["why"])

    # 4. unrelated papers with similar titles do not merge, and title containment does not suppress
    def test_4_similar_titles_do_not_merge_or_suppress(self):
        rows, owned = d.reconcile(self.idx, [cand("venue", "10.2/x", "DRTriton: Large-Scale Synthetic Data Driven RL for Triton and Beyond: a Survey", "https://doi.org/10.2/x"),
                                            cand("venue", "10.2/y", "Large-Scale Synthetic Data Driven RL", "https://doi.org/10.2/y")])
        self.assertEqual(owned, 0)
        self.assertEqual(len(rows), 2)
        self.assertIn("cited/watch", rows[0]["why"])  # loose containment annotates, never drops

    # 5. two repo events with equal subjects and different SHAs both survive
    def test_5_equal_subject_different_sha_events_survive(self):
        a = {"channel": "repoevent", "id": "o/r@aaaa", "title": "o/r: fix", "date": "2026-11-20",
             "url": "https://github.com/o/r/commit/aaaa", "why": "indexed-repo COMMIT event aaaa; family o/r"}
        b = dict(a, id="o/r@bbbb", url="https://github.com/o/r/commit/bbbb", why="indexed-repo COMMIT event bbbb; family o/r")
        rows, _ = d.reconcile(self.idx, d.dedupe_repo_events([a, b]))
        self.assertEqual(len(rows), 2)

    # 6. DRTriton: exact-link duplicate is owned (unpinned Link, no version in the candidate → dropped)
    def test_6_drtriton_exact_link_owned(self):
        rows, owned = d.reconcile(self.idx, [cand("refs", "10.48550/arxiv.2603.21465", "DRTriton", "https://arxiv.org/abs/2603.21465")])
        self.assertEqual((owned, rows), (1, []))

    # 6b. DRTriton with an unpinned Link and a versioned candidate → audit/update row
    def test_6b_unpinned_owner_versioned_candidate_is_update(self):
        rows, owned = d.reconcile(self.idx, [cand("arxiv", "2603.21465", "DRTriton", "https://arxiv.org/abs/2603.21465v3")])
        self.assertEqual(owned, 0)
        self.assertIn("pins no version", rows[0]["why"])

    # 7. KernelBenchX: exact-link duplicate at the pinned version is owned
    def test_7_kernelbenchx_exact_link_owned(self):
        rows, owned = d.reconcile(self.idx, [cand("cites", "10.48550/arxiv.2605.04956", "KernelBenchX", "https://doi.org/10.48550/arxiv.2605.04956")])
        self.assertEqual((owned, rows), (1, []))

    # 8. Dr. Kernel: PMLR page and arXiv DOI collapse to one unowned family with two provenances
    def test_8_dr_kernel_two_provenances_one_family(self):
        pm = cand("refs", "", "Dr. Kernel: Reinforcement Learning Done Right", "https://proceedings.mlr.press/v306/liu26fd.html")
        ax = cand("cites", "10.48550/arxiv.2602.05885", "Dr. Kernel: Reinforcement Learning Done Right", "https://doi.org/10.48550/arxiv.2602.05885")
        rows, owned = d.reconcile(self.idx, [pm, ax])
        self.assertEqual(owned, 0)
        # title-keyed family (PMLR) and arXiv-keyed family (DOI) are reconciled by the sweep: both rows
        # survive, neither is suppressed, and the arXiv row is not called owned
        self.assertEqual(len(rows), 2)
        self.assertTrue(all("cited/watch" not in r["why"] for r in rows))

    # 9. FlashInfer-Bench: the alias table makes the arXiv record owned by the MLSys digest
    def test_9_alias_table_confers_ownership(self):
        rows, owned = d.reconcile(self.idx, [cand("cites", "10.48550/arxiv.2601.00227", "FlashInfer-Bench", "https://arxiv.org/abs/2601.00227")])
        self.assertEqual((owned, rows), (1, []))
        self.assertEqual(d.ownership(self.idx, arxiv="2601.00227"), ("owned", "flashinfer-bench.md"))

    # 10. a cited-only repository in a tracked org survives in both the tracked-org and the search path
    def test_10_cited_only_repo_survives_both_paths(self):
        rp = {"full_name": "acme/cited-only", "description": "tile compiler agent", "html_url": "https://github.com/acme/cited-only",
              "created_at": "2026-11-20T00:00:00Z", "stargazers_count": 50}
        row = d.repo_lead(self.idx, rp, "new repo in tracked org acme")
        self.assertIsNotNone(row)
        self.assertIn("cited/watch", row["why"])
        row2 = d.repo_lead(self.idx, rp, "GitHub search 'tile language'")
        self.assertIsNotNone(row2)
        # an owned repository (digest Link row or repos.md) is suppressed as a lead in both paths
        self.assertIsNone(d.repo_lead(self.idx, {"full_name": "umich/kernel-forge", "description": "x"}, "w"))
        self.assertIsNone(d.repo_lead(self.idx, {"full_name": "AMD-AGI/GEAK", "description": "x"}, "w"))

    # 11. an owned repository's SHA events still appear in the events table
    def test_11_owned_repo_events_survive(self):
        ev = {"channel": "repoevent", "id": "umich/kernel-forge@abcd", "title": "umich/kernel-forge: release",
              "date": "2026-11-20", "url": "https://github.com/umich/kernel-forge/commit/abcd", "why": "indexed-repo COMMIT event abcd; family umich/kernel-forge"}
        rows, owned = d.reconcile(self.idx, [ev])
        self.assertEqual((owned, len(rows)), (0, 1))

    # funnel bookkeeping: provenance kept when two channels see one family
    def test_funnel_and_provenance(self):
        a = cand("arxiv", "2605.16819", "AgentKernelArena", "https://arxiv.org/abs/2605.16819")
        b = cand("cites", "10.48550/arxiv.2605.16819", "AgentKernelArena", "https://doi.org/10.48550/arxiv.2605.16819")
        rows, _ = d.reconcile(self.idx, [a, b])
        self.assertEqual(len(rows), 1)
        self.assertIn("also seen by cites", rows[0]["why"])
        self.assertEqual(d.FUNNEL["raw"], 2)
        self.assertEqual(d.FUNNEL["families"], 1)

    # ChatGPT 7 Dec 02:25 counterexample (i): two distinct no-ID same-channel titles sharing an 80+ character prefix
    def test_12_long_title_prefix_does_not_collapse(self):
        stem = "A Very Long Shared Prefix For Two Different Compiler Papers That Runs Past Eighty Characters Easily "
        rows, _ = d.reconcile(self.idx, [cand("blogs", "", stem + "Part One", "https://example.org/one"),
                                         cand("blogs", "", stem + "Part Two", "https://example.org/two")])
        self.assertEqual(len(rows), 2)
        self.assertEqual(d.FUNNEL["families"], 2)

    # counterexample (ii): v1/v2 of an owned paper with versioned ids and unversioned urls, both orders,
    # same channel and cross channel; the v2 must survive as an update row
    def test_13_versioned_ids_unversioned_urls_any_order(self):
        v1 = cand("arxiv", "2605.04956v1", "KernelBenchX", "https://arxiv.org/abs/2605.04956")
        for ch2 in ("arxiv", "cites"):
            v2 = cand(ch2, "2605.04956v2", "KernelBenchX", "https://arxiv.org/abs/2605.04956")
            for order in ([v1, v2], [v2, v1]):
                with self.subTest(channel=ch2, first=order[0]["id"]):
                    rows, owned = d.reconcile(self.idx, [dict(x) for x in order])
                    self.assertEqual((owned, len(rows)), (0, 1))
                    self.assertIn("INDEXED UPDATE", rows[0]["why"])
                    self.assertIn("v2", rows[0]["why"])
                    self.assertIn("2605.04956v2", rows[0]["url"])  # version visible in the lead, not only `why`

    # ChatGPT 7 Dec 03:37: an exact owned title with a conflicting same-type stable ID must not be suppressed
    def test_14_exact_title_conflicting_arxiv_id_is_ambiguous(self):
        title = "KernelBenchX: A Comprehensive Benchmark for Evaluating LLM-Generated GPU Kernels"
        for cid, url in (("2605.99999", "https://arxiv.org/abs/2605.99999"),
                         ("2605.99999v3", "https://arxiv.org/abs/2605.99999v3"),
                         ("10.48550/arxiv.2605.99999", "https://doi.org/10.48550/arxiv.2605.99999")):
            with self.subTest(id=cid):
                rows, owned = d.reconcile(self.idx, [cand("cites", cid, title, url)])
                self.assertEqual((owned, len(rows)), (0, 1))
                self.assertIn("AMBIGUOUS TITLE", rows[0]["why"])
                self.assertIn("2605.04956", rows[0]["why"])
                self.assertIn("2605.99999", rows[0]["why"])
                self.assertEqual(d.FUNNEL["ambiguous"], 1)

    def test_15_exact_title_conflicting_doi_is_ambiguous(self):
        _digest(self.tmp, "doi-owned", "[paper](https://doi.org/10.1145/1111111.2222222)")
        (self.tmp / "INDEX.md").write_text(self.index_text + "\n" + _index_text(
            [("A DOI Owned Compiler Paper", "doi-owned")]).split("\n", 2)[2], encoding="utf-8")
        idx = d.load_index()
        rows, owned = d.reconcile(idx, [cand("cites", "10.1145/3333333.4444444", "A DOI Owned Compiler Paper",
                                              "https://doi.org/10.1145/3333333.4444444")])
        self.assertEqual((owned, len(rows)), (0, 1))
        self.assertIn("AMBIGUOUS TITLE", rows[0]["why"])
        rows, owned = d.reconcile(idx, [cand("cites", "10.1145/1111111.2222222", "A DOI Owned Compiler Paper",
                                              "https://doi.org/10.1145/1111111.2222222")])
        self.assertEqual((owned, len(rows)), (1, 0))

    def test_16_same_id_different_title_is_owned(self):
        rows, owned = d.reconcile(self.idx, [cand("arxiv", "2605.04956v1", "KernelBenchX (renamed camera-ready title)",
                                                  "https://arxiv.org/abs/2605.04956")])
        self.assertEqual((owned, len(rows)), (1, 0))

    def test_17_title_only_no_id_is_owned(self):
        title = "KernelBenchX: A Comprehensive Benchmark for Evaluating LLM-Generated GPU Kernels"
        rows, owned = d.reconcile(self.idx, [cand("blogs", "", title, "https://example.org/kbx-post")])
        self.assertEqual((owned, len(rows)), (1, 0))


if __name__ == "__main__":
    unittest.main()
