"""Offline checks for the December 15 replay."""
import datetime as dt
import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import discover as d


class Followup(unittest.TestCase):
    def test_owner_does_not_inherit_related_paper(self):
        text = "# Source paper\n| **Link** | https://example.org/paper |\nSee https://arxiv.org/abs/2601.12345"
        self.assertEqual(d._digest_keys(text), ("", "Source paper"))
        self.assertEqual(d._digest_keys(text.replace("example.org/paper", "doi.org/10.1234/original"))[0],
                         "10.1234/original")

    def test_hn_date_and_provenance(self):
        seen = []
        def fetch(url, **kwargs):
            seen.append(url)
            return json.dumps(dict(nbPages=1, hits=[
                dict(title="MLIR compiler", objectID=i, url="https://example.org/compiler")
                for i in ("10", "11")
            ])).encode()
        with patch.object(d, "load_feeds", return_value=[]), patch.object(d, "HN_QUERIES", ["MLIR", "compiler"]), \
                patch.object(d, "get", fetch), patch.object(d.time, "sleep"):
            rows = d.blog_candidates(dt.date(2026, 11, 22))
        self.assertIn("created_at_i%3E", seen[0])
        self.assertEqual(parse_qs(urlsplit(seen[0]).query)["numericFilters"], ["created_at_i>1795305599"])
        self.assertEqual(len(rows), 2)
        merged, _ = d.reconcile(d.load_index(), rows)
        self.assertEqual(len(merged), 1)
        for story in ("10", "11"):
            self.assertIn("item?id=" + story, merged[0]["why"])

    def test_blog_targets(self):
        one = dict(channel="blog", id="one", title="Release", url="https://a.org/news")
        self.assertNotEqual(d.family_key(one), d.family_key(dict(one, url="https://b.org/news")))
        self.assertEqual(d.family_key(one), d.family_key(dict(one, title="Renamed", url=one["url"]+"#part")))

    def test_overlay_listing(self):
        data = b'<a href="/blog/the-agent-lake"></a><a href="https://elsewhere.org/blog/not-ours"></a>'
        rows = d.parse_listing(data, "https://www.langchain.com/blog")
        self.assertEqual([(x["title"], x["date"]) for x in rows], [("the agent lake", "")])

    def test_thread_fallback(self):
        def fetch(url):
            if "/discussions?" in url:
                raise ValueError("disabled")
            return [dict(title="Design", updated_at="2026-12-13T12:00:00Z",
                         html_url="https://github.com/a/b/pull/1", pull_request={}),
                    dict(title="Old", updated_at="2026-11-01", html_url="https://github.com/a/b/issues/2")]
        with patch.object(d, "DIAG", []):
            result = d.repository_threads("a/b", dt.date(2026, 11, 22), fetch)
            self.assertEqual(len(result), 1)
            self.assertIn("PR", result[0]["title"])
            self.assertIn("discussions", d.DIAG[0])

    def test_undated_listing(self):
        data = b'<a href="../">Back</a><a href="post/">A</a><a href="post/">A</a><a href="https://other.org/">Offsite</a>'
        self.assertEqual([x["url"] for x in d.child_posts(data, "https://site.org/blog/")],
                         ["https://site.org/blog/post/"])

    def test_org_and_dated_listing(self):
        feeds = {label: (url, scope) for url, label, scope in d.load_feeds()}
        self.assertEqual(feeds["Modular blog"][1], "org")
        self.assertEqual(feeds["MLC blog"], ("html:https://blog.mlc.ai/", "org"))
        posts = d.parse_listing(b'<a href="/2026/12/14/test">New work</a>', "https://blog.mlc.ai/")
        self.assertEqual(posts[0]["date"], "2026-12-14")


if __name__ == "__main__":
    unittest.main()
