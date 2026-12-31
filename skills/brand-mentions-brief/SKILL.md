---
name: brand-mentions-brief
description: Finds recent public posts that name a brand on YouTube, TikTok, Threads and Bluesky and turns them into a short brief with themes, questions, complaints and posts to answer. Use when the user wants to know what people are saying about a brand or product, or a weekly mentions report.
license: MIT
compatibility: A FanOwl API key (FANOWL_API_KEY or the FanOwl MCP server)
---

# Brand mentions brief

## How to call FanOwl

- **MCP:** use the FanOwl tools if you have them (their names end in the ones below). Pass `max_credits`.
- **REST:** otherwise, if `FANOWL_API_KEY` is set, call the paths below on `https://api.fanowl.dev` with the header `x-api-key: $FANOWL_API_KEY`. Never print the key.
- **Neither:** stop and tell the user to create a key at https://fanowl.dev/app (100 free credits, no card) and follow https://fanowl.dev/docs/mcp.

## Steps

1. Get the brand as people write it. If it is also an everyday word (Apple, Gap), use a more specific name, such as the product. Ask for the brand's own handles, so that its posts are left out.
2. Tell the user the cost: up to 10 credits with YouTube, Threads and Bluesky, and up to 14 with TikTok, which also takes up to a minute.
3. Call `brand_mentions` (`GET /v1/brand/mentions`) with `brand`, `handles`, `days: 7`, `platforms: "youtube,threads,bluesky"` (add `tiktok` if it matters), `max_per_platform: 20` and `max_credits: 14`.
4. Read every mention before writing. Drop the ones that are not about the brand, and say how many you dropped.

## Brief

- **The week in one line.**
- **Themes:** two to five, each with how many mentions it has and one or two links.
- **Questions and complaints:** the real ones, with links.
- **Worth answering:** up to five posts and why. Draft replies only if the user asks, and never post them.
- **Noise:** resellers, coupons and spam, in one line.

## Limits to respect

- The labels come from an AI model and miss irony. Check `complaint` and `purchase_intent` against the text before you use them, and correct the counts.
- `truncated: true` means that the platform chose what to show or there are more: write "at least", and do not compare brands by volume.
- X, Facebook, Instagram and LinkedIn are not covered by default. Say which platforms you looked at.
- Report on what is said about the brand. Do not build profiles of the people who say it.
