---
name: competitor-ad-watch
description: Lists the ads a company runs in the Meta, Google and LinkedIn ad libraries and reports what is new and what is gone since the last check. Use when the user wants to watch a competitor's ads, see its current offers, messages and landing pages, or run a recurring ad report.
license: MIT
compatibility: Python 3.9+ and a FanOwl API key (FANOWL_API_KEY or the FanOwl MCP server)
---

# Competitor ad watch

One page of Meta ads is about 180 KB of JSON. The script reads it, keeps a snapshot and prints a report of about 3 KB, so do not load the raw responses into the conversation.

## Steps

1. Get the company's exact Facebook Page name, its website and, if the user cares about one market, the country. Ask only for what you cannot infer.
2. Tell the user the cost: up to 5 credits per check (Meta 3, Google 1, LinkedIn 1). Libraries without ads cost 0.
3. Run the script from the user's project, so that the snapshots stay in `.fanowl/ads` for the next check:

   ```bash
   python <this skill>/scripts/ads.py "Gymshark" --domain gymshark.com --country US
   ```

   - It needs `FANOWL_API_KEY`. Without it, call the MCP tools `facebook_ad_library_company_ads` (`companyName`, `country`, `trim: true`), `google_company_ads` (`domain`, `region`) and `linkedin_ad_library_search` (`company`). Your client saves long results to files: pass them with `--files a.json b.json`. If it does not, stop and ask the user to set `FANOWL_API_KEY`.
   - With no key and no MCP server, tell the user to create a key at https://fanowl.dev/app (100 free credits, no card).
   - If Meta finds no Page with that name, the error lists similar ones. Confirm the right one and use `--page-id`.
4. Write the report.

## Report

- **What changed:** new messages and the ones no longer listed. On the first run, say that it is the baseline.
- **What they are pushing:** offers, audiences and landing pages, grouped by message, with a link to one example of each.
- **Worth testing:** two or three ideas for the user, each tied to an ad you link to.

## Limits to respect

- The script reads the first page of each library. When it says there are more ads, call the numbers a sample, and do not say that a missing ad has stopped.
- The libraries do not say how well an ad works. A long-running ad is a hint, not proof: never invent spend, reach or results.
- Google gives the format and the dates of an ad, not its text. Open the link for the creative.
- LinkedIn lists every ad of the last year, running or not.

To repeat it, run the same command again: it compares with the latest snapshot.
