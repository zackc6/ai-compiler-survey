#!/usr/bin/env python3
"""Coverage check between reference/discovery/feed_watch.txt and feeds.txt (16 December 2026).

feeds.txt grew only when somebody noticed a miss, and nothing checked it against the organizations
the index already carries. Sakana AI was in the index and not in feeds.txt, so its 15 December post
could not reach any channel. This test makes that condition a failure rather than a discovery.

It also reports, without failing, the index organizations that feed_watch.txt does not mention, so
a sweep can triage them. Requiring a feed for every organization in the index would be wrong: most
are universities that publish papers, not posts.

Run: python3 scripts/test_discover_org_feeds.py   (no network; exits non-zero on failure)
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import discover as d  # noqa: E402

WATCH = ROOT / "reference" / "discovery" / "feed_watch.txt"
VALID_SCOPES = {"core", "theme", "org"}
VALID_STATES = {"covered", "open", "nofeed"}


def load_watch():
    rows = []
    for n, line in enumerate(WATCH.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            rows.append((n, line, None, None, None))
            continue
        org, feed, note = parts
        rows.append((n, org, feed, note.split()[0].lower() if note else "", note))
    return rows


class FeedsFile(unittest.TestCase):
    def test_every_line_parses(self):
        for n, line in enumerate(d.FEEDS.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split("|")]
            self.assertEqual(len(parts), 3, f"feeds.txt:{n}: expected 'URL | label | scope'")
            self.assertIn(parts[2], VALID_SCOPES, f"feeds.txt:{n}: unknown scope {parts[2]!r}")
            self.assertTrue(parts[0].startswith(("http://", "https://", "html:http")),
                            f"feeds.txt:{n}: {parts[0]!r} is not a URL")

    def test_no_duplicate_feed_urls(self):
        urls = [u for u, _, _ in d.load_feeds()]
        self.assertEqual(len(urls), len(set(urls)), "a feed URL appears twice in feeds.txt")


class WatchFile(unittest.TestCase):
    def setUp(self):
        self.rows = load_watch()
        self.feed_urls = {u for u, _, _ in d.load_feeds()}

    def test_every_line_parses(self):
        for n, org, feed, state, note in self.rows:
            self.assertIsNotNone(feed, f"feed_watch.txt:{n}: expected 'org | feed-or-none | note'")
            self.assertIn(state, VALID_STATES, f"feed_watch.txt:{n}: unknown state {state!r} for {org}")

    def test_covered_entries_have_a_live_feed_line(self):
        for n, org, feed, state, note in self.rows:
            if state != "covered":
                continue
            self.assertNotEqual(feed, "none", f"feed_watch.txt:{n}: {org} is covered but names no feed")
            self.assertIn(feed, self.feed_urls,
                          f"feed_watch.txt:{n}: {org}'s feed is not in feeds.txt: {feed}")

    def test_uncovered_entries_state_a_reason(self):
        for n, org, feed, state, note in self.rows:
            if state == "covered":
                continue
            self.assertGreater(len(note.split()), 3,
                               f"feed_watch.txt:{n}: {org} has no feed and no reason; say why and since when")

    def test_every_recorded_miss_is_covered(self):
        """The regression property: an organization whose blog produced a recorded miss is covered."""
        missed = [(n, org, state) for n, org, feed, state, note in self.rows
                  if note and "missed" in note.lower()]
        self.assertTrue(missed, "no recorded miss in feed_watch.txt; the Sakana entry should be there")
        for n, org, state in missed:
            self.assertEqual(state, "covered",
                             f"feed_watch.txt:{n}: {org}'s blog produced a recorded miss and is not covered")
        self.assertTrue(any("sakana" in org.lower() for _, org, _ in missed))

    def test_index_organizations_without_a_watch_entry_are_reported(self):
        """Reported, never failed: a coverage note for the next sweep to triage."""
        watched = " ".join(org.lower() for _, org, _, _, _ in self.rows)
        tokens = d.index_org_tokens()
        uncovered = sorted(t for t in tokens if t not in watched)
        print(f"\n{len(tokens) - len(uncovered)} of {len(tokens)} index organization tokens are in "
              f"feed_watch.txt. Not mentioned ({len(uncovered)}): {', '.join(uncovered[:40])}"
              + (" …" if len(uncovered) > 40 else ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
