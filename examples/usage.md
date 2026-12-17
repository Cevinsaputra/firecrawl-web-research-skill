# Examples

All `--mock` / `--dry-run` examples run offline with no key and no credits.
Real calls need your own `FIRECRAWL_API_KEY` (free tier at firecrawl.dev).

## 1. See the exact request before spending credits

```bash
$ python3 scripts/firecrawl_tool.py scrape https://example.com --only-main-content --dry-run
{
  "dry_run": true,
  "method": "POST",
  "url": "https://api.firecrawl.dev/v2/scrape",
  "headers": {
    "Authorization": "Bearer <FIRECRAWL_API_KEY redacted>",
    "Content-Type": "application/json"
  },
  "payload": {
    "url": "https://example.com",
    "formats": ["markdown"],
    "onlyMainContent": true
  }
}
```

## 2. Mock run (full pipeline, sample data)

```bash
$ python3 scripts/firecrawl_tool.py scrape https://example.com --mock
# Example Domain
Source: https://example.com

# Example Domain

This domain is for use in illustrative examples in documents. (Mock response — no credits spent.)
```

## 3. Real research workflow for an agent

```bash
export FIRECRAWL_API_KEY=fc-your-own-key

# Find candidate pages cheaply (snippets only)
python3 scripts/firecrawl_tool.py search "firecrawl map endpoint" --limit 5

# Scrape the one page that matters, trimmed for context
python3 scripts/firecrawl_tool.py scrape https://docs.firecrawl.dev --only-main-content --max-chars 8000

# Inventory a docs site, then scrape only matching pages
python3 scripts/firecrawl_tool.py map https://docs.firecrawl.dev --search scrape --output urls.txt
```

## 4. Save big pages to a file instead of flooding context

```bash
python3 scripts/firecrawl_tool.py scrape https://example.com/long-guide \
  --max-chars 0 --output guide.md
```
