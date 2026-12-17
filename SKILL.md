---
name: firecrawl-web-research
description: Search the web, scrape pages to clean markdown, and map a site's URLs using the Firecrawl v2 API. Use when the agent needs current web content, a page's full text, or a site's URL inventory. Requires FIRECRAWL_API_KEY in the environment (bring your own key); supports --dry-run and --mock for zero-credit testing.
---

# Firecrawl Web Research

One stdlib-only Python CLI wraps the three Firecrawl endpoints agents need.
No installs. The user's key is read from `FIRECRAWL_API_KEY` and must never
be printed, echoed, or committed.

## Commands

```bash
# Scrape one page to markdown (add --only-main-content to drop nav/footer)
python3 scripts/firecrawl_tool.py scrape <url> --only-main-content

# Search the web (add --scrape-results to also fetch each page's markdown;
# that costs extra credits — only when snippets are not enough)
python3 scripts/firecrawl_tool.py search "<query>" --limit 5

# Discover a site's URLs without scraping them (cheap way to plan a crawl)
python3 scripts/firecrawl_tool.py map <url> --search <term>
```

## Rules for the agent

1. **Dry-run first** when unsure about parameters or cost:
   append `--dry-run` to see the exact request (key redacted), no credits spent.
2. **Keep output trimmed.** Default `--max-chars 12000` fits a context
   window; raise it only when the task truly needs the full page, and
   prefer `--output file.md` + reading slices for very large pages.
3. **Map before you crawl.** To cover a whole docs site, `map` first,
   pick the URLs that matter, then `scrape` only those.
4. **Search snippets first.** Only add `--scrape-results` when you need
   full page content; it multiplies credit cost.
5. **Missing key?** If the CLI exits with code 2, tell the user to get a
   key at https://www.firecrawl.dev and `export FIRECRAWL_API_KEY=fc-...`.
   Never ask them to paste the key into chat. Offer `--mock` to demo the
   workflow meanwhile.
6. **Cite sources.** Shaped output includes the source URL — keep it when
   summarizing scraped content for the user.

## Offline demo

```bash
python3 scripts/firecrawl_tool.py scrape https://example.com --mock
python3 scripts/firecrawl_tool.py search "anything" --mock
python3 scripts/firecrawl_tool.py map https://example.com --mock
```
