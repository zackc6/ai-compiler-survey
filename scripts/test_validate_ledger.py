"""Fixtures for the discovery-ledger triage guard in validate_survey.py.

The 30 November sweep excluded 437 controller-lane rows with one bulk "title-level" rule and lost
Harness² (3 Dec 2026); the first guard caught only that literal label, and ChatGPT/Codex showed that
a controller-keyword title with a generic EXCLUDE still passed (3 and 6 Dec 2026). These cases pin
both guards. They test the lint, not the triage: a passing ledger can still be wrong."""
import unittest

try:
    import validate_survey as v
except ModuleNotFoundError:  # run from the repository root
    from scripts import validate_survey as v

KW = v._controller_keywords()


def row(title, decision):
    return f"| 2026-11-20 | [{title}](https://arxiv.org/abs/2611.00001) | cites: Reflexion | {decision} |"


class LedgerGuard(unittest.TestCase):
    def errs(self, lines, date="2026-11-29"):
        return v.ledger_row_errors(lines, date, KW, "ledger")

    def test_keywords_loaded_from_discover(self):
        self.assertIn("self-improv", KW)
        self.assertIn("harness", KW)

    def test_literal_title_level_fails_any_date(self):
        line = row("Harness2: Recursive Agent Harnessing", "**EXCLUDE (title-level)** — generic")
        self.assertEqual(len(self.errs([line], date="2026-11-08")), 1)

    def test_generic_exclude_on_controller_title_fails(self):
        line = row("StarHarness: Evolving Harnesses with Stratified Search",
                   "**EXCLUDE** — no compiler, kernel, optimization-search, verification or controller-mechanism term")
        self.assertEqual(len(self.errs([line])), 1)

    def test_exclude_naming_a_46_row_passes(self):
        line = row("RoboRSI: robot self-evolution",
                   "**EXCLUDE** — domain application of a controller mechanism (RSI) to robotics; bears on no §4.6 row beyond its indexed family")
        self.assertEqual(self.errs([line]), [])

    def test_exclude_naming_indexed_owner_passes(self):
        line = row("Kernel Forge: An Agent Harness for CUDA kernels", "**EXCLUDE** — already indexed: kernel-forge.md")
        self.assertEqual(self.errs([line]), [])

    def test_bare_46_reference_fails(self):
        # Codex 7 Dec 01:48: "§4.6" alone is a citation, not a disposition
        line = row("Self-Evolving Harness for X", "**EXCLUDE** — see §4.6")
        self.assertEqual(len(self.errs([line])), 1)

    def test_bare_already_indexed_fails(self):
        line = row("Kernel Forge: An Agent Harness", "**EXCLUDE** — already indexed")
        self.assertEqual(len(self.errs([line])), 1)

    def test_46_with_named_row_passes(self):
        line = row("MemoHarness: Agent Harnesses That Learn from Experience",
                   "**EXCLUDE** — the §4.6 row \"persistent memory and experience\" concerns retained optimization experience; this is a domain application")
        self.assertEqual(self.errs([line]), [])

    def test_46_with_bare_measurement_word_fails(self):
        # Codex 7 Dec 01:54: "§4.6 measurement" is not a disposition either
        line = row("Self-Improving Agents for Y", "**EXCLUDE** — §4.6 measurement")
        self.assertEqual(len(self.errs([line])), 1)

    def test_unresolvable_owner_fails(self):
        line = row("Kernel Forge: An Agent Harness", "**EXCLUDE** — already indexed: missing-digest.md")
        self.assertEqual(len(self.errs([line])), 1)

    def test_resolvable_owner_passes(self):
        line = row("Kernel Forge: An Agent Harness", "**EXCLUDE** — already indexed: `kernel-forge.md`")
        self.assertEqual(self.errs([line]), [])

    def test_domain_application_with_named_mechanism_passes(self):
        line = row("RoboRSI: robot self-evolution",
                   "**EXCLUDE** — domain application of a controller mechanism (recursive self-improvement) to robotics; the title claims no held-out measurement, so it bears on no §4.6 row beyond its indexed family")
        self.assertEqual(self.errs([line]), [])

    def test_pending_and_include_pass(self):
        lines = [row("Self-Improving X", "**PENDING** — controller-mechanism lead, §4.6 row memory; primary unread"),
                 row("Self-Improving Y", "**INCLUDE** — digest it")]
        self.assertEqual(self.errs(lines), [])

    def test_non_controller_title_generic_exclude_passes(self):
        line = row("Multiple Kernel Learning for Gaussian Processes", "**EXCLUDE** — statistical kernel, not a GPU kernel")
        self.assertEqual(self.errs([line]), [])

    def test_pre_rule_ledger_only_literal_guard(self):
        line = row("StarHarness", "**EXCLUDE** — generic")
        self.assertEqual(self.errs([line], date="2026-11-15"), [])

    def test_repo_event_rows_not_source_rows(self):
        # Indexed-repo event rows begin with a date too, but use IGNORE/NOTE-IN-REPOS/UPDATE-DIGEST.
        line = "| 2026-11-20 | uw-syfi/vibesys #4354 add the megakernel blog workloads | commit | **IGNORE** — maintenance |"
        self.assertEqual(self.errs([line]), [])


if __name__ == "__main__":
    unittest.main()
