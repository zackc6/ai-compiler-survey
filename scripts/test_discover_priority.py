"""Regressions for the reading-priority miss (maintainer, 15 December 2026).

KCert ("A Verified Optimizing Compiler for GPU Kernels", arXiv 2612.18795) was discovered by the
15 December replay and then left in automatic PENDING with the same template reason as 5,760 other
rows. The row existed, so no retrieval test would have caught it; what was missing was any order
for a primary-read session to read the queue in. These tests pin the ordering, not the relevance:

1. KCert's real title is banded P0 (the row that was missed).
2. A kernel-statistics paper that shares the word "kernel" is not banded, so the band does not
   collapse back into the keyword gate it is meant to rank.
3. A band never carries a disposition, and repository events are never banded.
4. The ledger names the P0 band as a reading list with the clearing rule, and says so even when
   the band is empty.
5. P1 fires only on a provenance that already owes a named check.
"""
import unittest

import discover as d


def row(title, *, why="arxiv · compiler, kernel", channel="arxiv",
        url="https://arxiv.org/abs/2612.18795", date="2026-12-11"):
    return {"title": title, "why": why, "channel": channel, "url": url, "date": date}


class BandsTheMissedRow(unittest.TestCase):
    def test_kcert_is_p0(self):
        band, reasons = d.priority_band(row(
            "KCert: A Verified Optimizing Compiler for GPU Kernels",
            why="arxiv · compiler, kernel, mlir, cuda, torch.compile, npu"))
        self.assertEqual(band, "P0")
        self.assertIn("correctness argument", reasons[0])
        self.assertIn("compiler", reasons[0])

    def test_p0_mark_names_the_clearing_rule(self):
        mark = d.priority_mark(row("KCert: A Verified Optimizing Compiler for GPU Kernels"))
        self.assertIn("P0 READ", mark)
        self.assertIn("named deferral reason", mark)

    def test_the_other_three_evidence_classes(self):
        for title, want in (
                ("Agentic kernel optimization end-to-end in a production serving stack",
                 "application denominator"),
                ("A budget-matched comparison of agent and Bayesian compiler autotuning",
                 "controlled comparison")):
            band, reasons = d.priority_band(row(title))
            self.assertEqual(band, "P0", title)
            self.assertIn(want, reasons[0], title)


class DoesNotCollapseIntoTheKeywordGate(unittest.TestCase):
    """A band that fires on everything is the ordering problem under a new name."""

    def test_kernel_statistics_paper_is_not_banded(self):
        # Same ledger, same day, same "kernel" tag as KCert; no evidence class in the title.
        self.assertEqual(d.priority_band(row(
            "Sharp Asymptotic Theory of Maximum Likelihood Estimation for Gaussian Processes "
            "with a Matern Kernel", why="arxiv · kernel"))[0], "")
        self.assertEqual(d.priority_mark(row("Kernel Dispersing Diffusion Sampling",
                                             why="arxiv · kernel")), "")

    def test_evidence_class_without_a_compiler_subject_is_not_p0(self):
        # "Verified" alone must not promote a robotics or proof-engineering paper.
        self.assertEqual(d.priority_band(row(
            "VeriTouch: Verified Visuo-Tactile World Models for Robot Policy Learning",
            why="arxiv · tile"))[0], "")

    def test_p0_band_stays_small_on_a_realistic_mix(self):
        titles = ["Kernel Dispersing Diffusion Sampling",
                  "Centered Kernel Distance: Dimension-Free Error Bounds",
                  "Forgetting in Continual Kernel Ridge Regression with a Fixed Coreset",
                  "Why Adaptive Optimizers Struggle with Large Convolution Kernels",
                  "Beyond the Gate: Contribution-Aware Expert Skipping for MoE LLMs",
                  "KCert: A Verified Optimizing Compiler for GPU Kernels"]
        banded = [t for t in titles if d.priority_band(row(t, why="arxiv · kernel"))[0] == "P0"]
        self.assertEqual(banded, ["KCert: A Verified Optimizing Compiler for GPU Kernels"])


class BandsDecideNothing(unittest.TestCase):
    def test_no_band_text_carries_a_disposition(self):
        for title in ("KCert: A Verified Optimizing Compiler for GPU Kernels",
                      "Agentic kernel optimization end-to-end in production serving"):
            mark = d.priority_mark(row(title))
            for verdict in ("INCLUDE", "EXCLUDE", "PENDING", "UPDATE-DIGEST", "IGNORE"):
                self.assertNotIn(verdict, mark, f"{verdict} in band text for {title}")

    def test_repository_events_are_never_banded(self):
        ev = row("indexed-repo COMMIT event: add the verified megakernel compiler benchmark",
                 why="indexed-repo COMMIT event abc123; family x", channel="repoevent")
        self.assertEqual(d.priority_band(ev), ("", []))
        self.assertEqual(d.priority_mark(ev), "")


class P1NeedsAnOwedCheck(unittest.TestCase):
    def test_indexed_update_and_ambiguous_identity(self):
        self.assertEqual(d.priority_band(row(
            "KernelShift: Benchmarking Kernel Optimization Across Evolving Hardware",
            why="INDEXED UPDATE: arXiv 2611.29590v2 is newer than `kernelshift.md`"))[0], "P1")
        self.assertEqual(d.priority_band(row(
            "Some Paper", why="AMBIGUOUS TITLE: exact title of `tvm-osdi18.md`"))[0], "P1")

    def test_citing_an_indexed_work_is_not_enough(self):
        # Measured on the 15 December ledger: a cites signal fires on 2,601 of 4,225 source rows,
        # which is the unordered queue again with a label on it. P1 means a *named* owed check.
        self.assertEqual(d.priority_band(row(
            "QiMeng-KernelAgent: Closing the Feedback-Action Loop",
            why="arxiv · kernel, cuda / cites · 2602.24286 (CUDA Agent)"))[0], "")

    def test_a_plain_keyword_row_is_unbanded(self):
        self.assertEqual(d.priority_band(row("Pudding: A Retargetable Compiler for PUD Systems",
                                             why="arxiv · compiler, mlir"))[0], "")


class LedgerNamesTheReadingList(unittest.TestCase):
    def test_section_lists_p0_rows_and_the_clearing_rule(self):
        rows = [row("KCert: A Verified Optimizing Compiler for GPU Kernels"),
                row("Kernel Dispersing Diffusion Sampling", why="arxiv · kernel"),
                row("KernelShift v2", why="INDEXED UPDATE: newer than `kernelshift.md`")]
        text = "\n".join(d.reading_list_section(rows))
        self.assertIn("## Reading list — P0 band (1)", text)
        self.assertIn("KCert", text)
        self.assertIn("record in its batch why it deferred", text)
        self.assertIn("A template PENDING reason does not clear a P0 row.", text)
        self.assertIn("1 further", text)          # the P1 count is reported
        self.assertNotIn("Dispersing", text)      # unbanded rows stay out of the reading list

    def test_empty_band_still_says_triage_is_unfinished(self):
        text = "\n".join(d.reading_list_section([row("Kernel Dispersing Diffusion Sampling",
                                                     why="arxiv · kernel")]))
        self.assertIn("P0 band (0)", text)
        self.assertIn("not a finished triage", text)


class BiometricVerificationIsNotACorrectnessArgument(unittest.TestCase):
    """Measured false positive on the 15 December ledger."""

    def test_face_verification_is_not_banded(self):
        self.assertEqual(d.priority_band(row(
            "Uncertainty Gated Quantum Kernel Residuals for Face Verification",
            why="arxiv · kernel"))[0], "")

    def test_kernel_verification_still_is(self):
        self.assertEqual(d.priority_band(row(
            "TensorLean: Formal Verification of Production GPU Kernels"))[0], "P0")


class RenderedTextMatchesTheRule(unittest.TestCase):
    """Codex 08:56 and 08:57, 15 Dec: the rendered P1 explanation still listed citations."""

    def test_reading_list_does_not_call_citation_a_p1_signal(self):
        text = "\n".join(d.reading_list_section(
            [row("KCert: A Verified Optimizing Compiler for GPU Kernels")]))
        self.assertNotIn("citation to an indexed work", text)
        self.assertIn("citing an indexed work alone does not make a row P1", text)

    def test_docstring_does_not_call_citation_a_p1_signal(self):
        self.assertNotIn("cites something the index holds", d.priority_band.__doc__)


if __name__ == "__main__":
    unittest.main()
