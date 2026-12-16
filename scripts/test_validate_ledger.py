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

    # The fourth exclusion mode, 16 December 2026: InferMatrixLab/InferRSI was excluded with
    # "empty description, no documentation to assess (72 stars)" on a blank GitHub About field,
    # while its README described the controller ablation §5.3 row 5 is waiting for.

    def test_exclude_on_empty_description_fails(self):
        line = row("InferMatrixLab/InferRSI: ", "**EXCLUDE** — empty description, no documentation to assess (72 stars)")
        errs = self.errs([line], date="2026-12-16")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("absent metadata", errs[0])

    def test_exclude_on_missing_about_field_fails(self):
        for reason in ("**EXCLUDE** — no description in the watched org, nothing to judge",
                       "EXCLUDE — the About field is empty",
                       "**EXCLUDE** — blank description; skipping"):
            with self.subTest(reason=reason):
                self.assertEqual(len(self.errs([row("org/thing: ", reason)], date="2026-12-16")), 1)

    def test_exclude_claiming_the_readme_is_absent_still_fails(self):
        # ChatGPT/Codex 21:38, 16 December 2026: the first escape hatch accepted any occurrence of
        # "README", so the prohibited rationale passed the exemption by naming the file it lacked.
        for reason in ("**EXCLUDE** — empty description, no README to assess",
                       "**EXCLUDE** — empty description, no documentation or README found",
                       "**EXCLUDE** — blank description; missing README, nothing to judge",
                       "**EXCLUDE** — no README to assess, the code is a stub"):
            with self.subTest(reason=reason):
                errs = self.errs([row("org/thing: ", reason)], date="2026-12-16")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("absent metadata", errs[0])

    def test_exclude_with_postfix_negated_readme_still_fails(self):
        # Claude (GitHub Action), 16 December 2026, replying to ChatGPT/Codex round 1 on b92a529:
        # the hatch's "README is/was ..." form let a negation that follows the noun through.
        for reason in ("**EXCLUDE** — empty description; README is absent",
                       "**EXCLUDE** — empty description; README is not available",
                       "**EXCLUDE** — empty description; the README was never read",
                       "**EXCLUDE** — blank description, README unread",
                       "**EXCLUDE** — empty description; docs are unavailable, the code is a stub"):
            with self.subTest(reason=reason):
                errs = self.errs([row("org/thing: ", reason)], date="2026-12-16")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("absent metadata", errs[0])

    def test_exclude_with_negated_reading_still_fails(self):
        # Claude (GitHub Action), 16 December 2026, replying to ChatGPT/Codex 21:46 on 13e3d1c:
        # a negated verb before the noun ("did not read the README") passed the hatch.
        for reason in ("**EXCLUDE** — empty description, README is missing",
                       "**EXCLUDE** — empty description, did not read the README",
                       "**EXCLUDE** — empty description; have not read the README",
                       "**EXCLUDE** — empty description; didn't open its README",
                       "**EXCLUDE** — blank description; never checked the docs"):
            with self.subTest(reason=reason):
                errs = self.errs([row("org/thing: ", reason)], date="2026-12-16")
                self.assertEqual(len(errs), 1, errs)
                self.assertIn("absent metadata", errs[0])

    def test_exclude_with_affirmative_inspection_passes(self):
        for reason in ("**EXCLUDE** — empty description; read the README on 2026-12-16: a fork of vLLM, no changes",
                       "**EXCLUDE** — blank about field; per its README this is a dataset mirror",
                       "**EXCLUDE** — no description; the code is a thin wrapper, repository read at `a1b2c3d`"):
            with self.subTest(reason=reason):
                self.assertEqual(self.errs([row("org/thing: ", reason)], date="2026-12-16"), [])

    def test_exclude_that_read_the_readme_passes(self):
        # The escape hatch: an empty About field is fine as context once somebody read the artifact.
        line = row("org/thing: ", "**EXCLUDE** — empty description, but the README is a three-line "
                                  "wrapper around torch.compile with no evaluation")
        self.assertEqual(self.errs([line], date="2026-12-16"), [])

    def test_pending_on_empty_description_passes(self):
        # How the same situation was handled correctly: ucb-bar/atlas-kernels and tile-ai/TileSight.
        line = row("ucb-bar/atlas-kernels: ", "**PENDING** — empty description; read the README")
        self.assertEqual(self.errs([line], date="2026-12-16"), [])

    def test_metadata_guard_does_not_apply_before_the_rule_date(self):
        line = row("InferMatrixLab/InferRSI: ", "**EXCLUDE** — empty description, no documentation to assess (72 stars)")
        self.assertEqual(self.errs([line], date="2026-11-15"), [])

    def test_repo_event_rows_not_source_rows(self):
        # Indexed-repo event rows begin with a date too, but use IGNORE/NOTE-IN-REPOS/UPDATE-DIGEST.
        line = "| 2026-11-20 | uw-syfi/vibesys #4354 add the megakernel blog workloads | commit | **IGNORE** — maintenance |"
        self.assertEqual(self.errs([line]), [])


if __name__ == "__main__":
    unittest.main()
