#!/usr/bin/env python3
"""Offline unit tests — no network, no API key, no credits.

Run:  python3 -m unittest discover -s tests -v
"""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import firecrawl_tool as ft  # noqa: E402


def args_for(argv):
    return ft.parse_args(argv)


class TestBuildRequest(unittest.TestCase):
    def test_scrape_payload(self):
        url, payload = ft.build_request("scrape", args_for(["scrape", "https://example.com"]))
        self.assertEqual(url, "https://api.firecrawl.dev/v2/scrape")
        self.assertEqual(payload, {"url": "https://example.com", "formats": ["markdown"]})

    def test_scrape_only_main_content(self):
        _, payload = ft.build_request(
            "scrape", args_for(["scrape", "https://example.com", "--only-main-content"]))
        self.assertTrue(payload["onlyMainContent"])

    def test_search_payload_with_scrape(self):
        url, payload = ft.build_request(
            "search", args_for(["search", "firecrawl agents", "--limit", "3", "--scrape-results"]))
        self.assertEqual(url, "https://api.firecrawl.dev/v2/search")
        self.assertEqual(payload["query"], "firecrawl agents")
        self.assertEqual(payload["limit"], 3)
        self.assertEqual(payload["scrapeOptions"], {"formats": ["markdown"]})

    def test_map_payload(self):
        url, payload = ft.build_request(
            "map", args_for(["map", "https://example.com", "--search", "blog"]))
        self.assertEqual(url, "https://api.firecrawl.dev/v2/map")
        self.assertEqual(payload, {"url": "https://example.com", "search": "blog"})


class TestShaping(unittest.TestCase):
    def test_trim_marks_cut(self):
        out = ft.trim("x" * 100, 10)
        self.assertTrue(out.startswith("x" * 10))
        self.assertIn("trimmed 90 chars", out)

    def test_shape_scrape(self):
        out = ft.shape_scrape(ft.MOCK_RESPONSES["scrape"], 12000)
        self.assertIn("# Example Domain", out)
        self.assertIn("Source: https://example.com", out)

    def test_shape_search_grouped_and_flat(self):
        grouped = ft.shape_search(ft.MOCK_RESPONSES["search"], 12000)
        self.assertIn("https://www.firecrawl.dev", grouped)
        flat = ft.shape_search({"data": [{"title": "T", "url": "https://a.b",
                                           "description": "d"}]}, 12000)
        self.assertIn("## 1. T", flat)

    def test_shape_map(self):
        out = ft.shape_map(ft.MOCK_RESPONSES["map"], 12000)
        self.assertEqual(out.splitlines(),
                         ["https://example.com/", "https://example.com/about"])


class TestCliOfflineModes(unittest.TestCase):
    def run_cli(self, argv, env=None):
        buf = io.StringIO()
        with patch.dict(os.environ, env or {}, clear=False):
            if env is not None and "FIRECRAWL_API_KEY" not in env:
                os.environ.pop("FIRECRAWL_API_KEY", None)
            with redirect_stdout(buf):
                code = ft.main(argv)
        return code, buf.getvalue()

    def test_dry_run_needs_no_key_and_redacts(self):
        code, out = self.run_cli(["scrape", "https://example.com", "--dry-run"], env={})
        self.assertEqual(code, 0)
        parsed = json.loads(out)
        self.assertTrue(parsed["dry_run"])
        self.assertIn("redacted", parsed["headers"]["Authorization"])
        self.assertNotIn("fc-", out)

    def test_mock_scrape(self):
        code, out = self.run_cli(["scrape", "https://example.com", "--mock"], env={})
        self.assertEqual(code, 0)
        self.assertIn("Example Domain", out)

    def test_missing_key_is_clean_error(self):
        code, _ = self.run_cli(["scrape", "https://example.com"], env={})
        self.assertEqual(code, 2)

    def test_real_call_uses_bearer_key(self):
        """Mock urlopen: verify auth header + endpoint without network."""
        captured = {}

        class FakeResp:
            def read(self):
                return json.dumps(ft.MOCK_RESPONSES["scrape"]).encode()
            def __enter__(self):
                return self
            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=0):
            captured["url"] = req.full_url
            captured["auth"] = req.headers.get("Authorization")
            captured["body"] = json.loads(req.data.decode())
            return FakeResp()

        with patch.object(ft.urllib.request, "urlopen", fake_urlopen):
            code, out = self.run_cli(
                ["scrape", "https://example.com"],
                env={"FIRECRAWL_API_KEY": "fc-test-only-not-real"})
        self.assertEqual(code, 0)
        self.assertEqual(captured["url"], "https://api.firecrawl.dev/v2/scrape")
        self.assertEqual(captured["auth"], "Bearer fc-test-only-not-real")
        self.assertEqual(captured["body"]["url"], "https://example.com")
        self.assertNotIn("fc-test-only-not-real", out)  # key never echoed


if __name__ == "__main__":
    unittest.main()
