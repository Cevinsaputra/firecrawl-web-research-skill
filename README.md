# firecrawl-web-research-skill

A dependency-free **agent skill + CLI** that gives any AI agent three web
superpowers through the [Firecrawl](https://www.firecrawl.dev) v2 API:

| Command | Endpoint | What it does |
|---|---|---|
| `scrape` | `POST /v2/scrape` | One URL → clean markdown |
| `search` | `POST /v2/search` | Web search, optionally with each result scraped |
| `map` | `POST /v2/map` | Discover every URL on a site, without scraping them |

Built for builders starting from zero: no `pip install` (Python standard
library only), no framework lock-in, and you can test the whole thing
**before spending a single credit**.

## Why this exists

Agents don't need another SDK tutorial. They need a tool that:

1. **Runs anywhere** `python3` runs — a laptop, a VPS, a phone terminal.
2. **Never leaks your key** — the key comes from the environment, is never
   printed, logged, or written to disk.
3. **Respects the context window** — output is trimmed to `--max-chars`
   (default 12,000) with the cut clearly marked, so one huge page can't
   flood your agent.
4. **Is testable offline** — `--dry-run` shows the exact request that would
   be sent (key redacted); `--mock` runs the full pipeline on sample data.
   No key, no network, no credits.

## Quick start

```bash
git clone https://github.com/Cevinsaputra/firecrawl-web-research-skill
cd firecrawl-web-research-skill

# 1. Test offline first — no key needed:
python3 scripts/firecrawl_tool.py scrape https://example.com --dry-run
python3 scripts/firecrawl_tool.py scrape https://example.com --mock

# 2. Add your own key (free tier at https://www.firecrawl.dev):
export FIRECRAWL_API_KEY=fc-your-own-key

# 3. Real calls:
python3 scripts/firecrawl_tool.py scrape https://www.firecrawl.dev --only-main-content
python3 scripts/firecrawl_tool.py search "firecrawl agent skills" --limit 5
python3 scripts/firecrawl_tool.py search "best ramen jakarta" --scrape-results --max-chars 20000
python3 scripts/firecrawl_tool.py map https://docs.firecrawl.dev --search scrape
```

## Use it as an agent skill

`SKILL.md` in this repo is a ready-to-load skill definition: drop the folder
into your agent's skills directory (Claude Code, Codex, or any harness that
reads `SKILL.md` + shell tools) and the agent can scrape, search, and map
the web on its own, with instructions to dry-run first and keep output
trimmed.

## Options

```
--max-chars N    trim output to N chars (default 12000, 0 = no trim)
--dry-run        print the request that would be sent; no network/credits
--mock           canned sample response; no network/credits/key
--json           raw API JSON instead of shaped markdown
--output FILE    write output to FILE
```

Scrape: `--only-main-content` · Search: `--limit`, `--scrape-results` ·
Map: `--search TERM`, `--limit`

## Tests

Offline unit tests (mocked network, fake key) cover request building,
response shaping, trimming, dry-run redaction, and the auth header:

```bash
python3 -m unittest discover -s tests -v
```

## Credits & cost honesty

You bring your own Firecrawl key and spend your own credits: roughly
1 credit per scraped page, 1 per map call, search priced per result batch
plus scrape costs if you use `--scrape-results`. Check current pricing at
[firecrawl.dev/pricing](https://www.firecrawl.dev/pricing). The `--dry-run`
and `--mock` modes exist so you never pay to debug.

## Author

Kevin Saputra — [@PlinsId](https://x.com/PlinsId) ·
[github.com/Cevinsaputra](https://github.com/Cevinsaputra)
Building AI-agent tooling in public from Indonesia, phone-first.

MIT licensed. Not affiliated with Firecrawl.
