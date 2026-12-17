#!/usr/bin/env python3
"""firecrawl-web-research-skill: a dependency-free Firecrawl v2 CLI for AI agents.

Wraps three Firecrawl endpoints agents actually need:
  scrape  POST /v2/scrape   one URL -> clean markdown
  search  POST /v2/search   web search, optionally with page content
  map     POST /v2/map      discover URLs on a site without scraping them

Design rules:
  - Python standard library only. No pip install, works anywhere python3 runs.
  - Bring your own key: reads FIRECRAWL_API_KEY from the environment.
    The key is never printed, logged, or written to disk.
  - --dry-run prints the exact request that WOULD be sent (key redacted)
    and makes no network call and spends no credits.
  - --mock returns a canned sample response, so the whole pipeline can be
    tested offline before you have a key at all.
  - Output is trimmed to --max-chars (default 12000) so a scraped page
    fits an agent's context window instead of flooding it.

Get a key: sign up at https://www.firecrawl.dev and copy your API key
(it starts with "fc-"), then:  export FIRECRAWL_API_KEY=fc-...
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API_BASE = "https://api.firecrawl.dev/v2"
DEFAULT_MAX_CHARS = 12000


# --------------------------------------------------------------------------
# Request building (pure functions, unit-tested offline)
# --------------------------------------------------------------------------

def build_request(command, args):
    """Return (url, payload dict) for a command. Pure: no I/O, no key."""
    if command == "scrape":
        payload = {"url": args.url, "formats": ["markdown"]}
        if args.only_main_content:
            payload["onlyMainContent"] = True
        return f"{API_BASE}/scrape", payload
    if command == "search":
        payload = {"query": args.query, "limit": args.limit}
        if args.scrape_results:
            payload["scrapeOptions"] = {"formats": ["markdown"]}
        return f"{API_BASE}/search", payload
    if command == "map":
        payload = {"url": args.url}
        if args.search:
            payload["search"] = args.search
        if args.limit:
            payload["limit"] = args.limit
        return f"{API_BASE}/map", payload
    raise ValueError(f"unknown command: {command}")


def trim(text, max_chars):
    """Trim text to max_chars, marking the cut so agents know it happened."""
    if text is None:
        return ""
    if max_chars and len(text) > max_chars:
        return text[:max_chars] + f"\n\n[... trimmed {len(text) - max_chars} chars ...]"
    return text


# --------------------------------------------------------------------------
# Response shaping: turn API JSON into compact, agent-readable markdown
# --------------------------------------------------------------------------

def shape_scrape(data, max_chars):
    doc = data.get("data", data)
    md = doc.get("markdown", "")
    meta = doc.get("metadata", {}) or {}
    title = meta.get("title") or meta.get("sourceURL") or "Untitled"
    source = meta.get("sourceURL", "")
    head = f"# {title}\n"
    if source:
        head += f"Source: {source}\n"
    return head + "\n" + trim(md, max_chars)


def shape_search(data, max_chars):
    payload = data.get("data", data)
    # v2 groups results by source: {"web": [...], "news": [...], ...}
    # Older/flat shapes return a plain list. Handle both.
    if isinstance(payload, dict):
        results = []
        for group in payload.values():
            if isinstance(group, list):
                results.extend(group)
    elif isinstance(payload, list):
        results = payload
    else:
        results = []
    if not results:
        return "No results."
    per_result = max(500, max_chars // len(results)) if max_chars else 0
    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"## {i}. {r.get('title', 'Untitled')}")
        if r.get("url"):
            lines.append(r["url"])
        body = r.get("markdown") or r.get("description") or r.get("snippet") or ""
        if body:
            lines.append(trim(body.strip(), per_result))
        lines.append("")
    return "\n".join(lines).strip()


def shape_map(data, max_chars):
    payload = data.get("data", data)
    links = payload.get("links", []) if isinstance(payload, dict) else payload
    urls = []
    for item in links or []:
        urls.append(item.get("url") if isinstance(item, dict) else str(item))
    urls = [u for u in urls if u]
    if not urls:
        return "No URLs found."
    return trim("\n".join(urls), max_chars)


SHAPERS = {"scrape": shape_scrape, "search": shape_search, "map": shape_map}


# --------------------------------------------------------------------------
# Mock responses (offline testing / demos without a key or credits)
# --------------------------------------------------------------------------

MOCK_RESPONSES = {
    "scrape": {
        "success": True,
        "data": {
            "markdown": "# Example Domain\n\nThis domain is for use in illustrative "
                        "examples in documents. (Mock response — no credits spent.)",
            "metadata": {"title": "Example Domain",
                         "sourceURL": "https://example.com"},
        },
    },
    "search": {
        "success": True,
        "data": {"web": [
            {"title": "Firecrawl", "url": "https://www.firecrawl.dev",
             "description": "The API to search, scrape, and interact with the web. "
                            "(Mock response — no credits spent.)"},
        ]},
    },
    "map": {
        "success": True,
        "data": {"links": [
            {"url": "https://example.com/"},
            {"url": "https://example.com/about"},
        ]},
    },
}


# --------------------------------------------------------------------------
# Network (only reached with a real key and without --dry-run/--mock)
# --------------------------------------------------------------------------

def call_api(url, payload, api_key, timeout=60):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"Firecrawl API error {e.code}: {body}") from None
    except urllib.error.URLError as e:
        raise SystemExit(f"Network error calling Firecrawl: {e.reason}") from None


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog="firecrawl_tool.py",
        description="Firecrawl v2 CLI for AI agents (scrape / search / map). "
                    "Bring your own FIRECRAWL_API_KEY.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS,
                        help=f"trim output to this many chars (default {DEFAULT_MAX_CHARS}, 0 = no trim)")
        sp.add_argument("--dry-run", action="store_true",
                        help="print the request that would be sent; no network, no credits")
        sp.add_argument("--mock", action="store_true",
                        help="use a canned sample response; no network, no credits, no key needed")
        sp.add_argument("--json", action="store_true",
                        help="print raw API JSON instead of shaped markdown")
        sp.add_argument("--output", metavar="FILE",
                        help="write output to FILE instead of stdout")

    sp = sub.add_parser("scrape", help="scrape one URL to markdown")
    sp.add_argument("url")
    sp.add_argument("--only-main-content", action="store_true",
                    help="strip nav/footer boilerplate (onlyMainContent)")
    common(sp)

    sp = sub.add_parser("search", help="search the web")
    sp.add_argument("query")
    sp.add_argument("--limit", type=int, default=5, help="max results (default 5)")
    sp.add_argument("--scrape-results", action="store_true",
                    help="also scrape each result page to markdown (costs more credits)")
    common(sp)

    sp = sub.add_parser("map", help="discover URLs on a site")
    sp.add_argument("url")
    sp.add_argument("--search", help="only return URLs matching this term")
    sp.add_argument("--limit", type=int, default=0, help="max URLs (0 = API default)")
    common(sp)

    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    url, payload = build_request(args.command, args)

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "method": "POST",
            "url": url,
            "headers": {"Authorization": "Bearer <FIRECRAWL_API_KEY redacted>",
                        "Content-Type": "application/json"},
            "payload": payload,
        }, indent=2))
        return 0

    if args.mock:
        data = MOCK_RESPONSES[args.command]
    else:
        api_key = os.environ.get("FIRECRAWL_API_KEY", "").strip()
        if not api_key:
            print("error: FIRECRAWL_API_KEY is not set.\n"
                  "Get a key at https://www.firecrawl.dev, then:\n"
                  "  export FIRECRAWL_API_KEY=fc-your-key\n"
                  "Or test offline first:  --dry-run   or   --mock",
                  file=sys.stderr)
            return 2
        data = call_api(url, payload, api_key)

    out = json.dumps(data, indent=2) if args.json else SHAPERS[args.command](data, args.max_chars)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out + "\n")
        print(f"wrote {len(out)} chars to {args.output}", file=sys.stderr)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
