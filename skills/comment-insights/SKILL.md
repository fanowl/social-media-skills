---
name: comment-insights
description: Summarizes what people say in the comments of a public TikTok, YouTube, Instagram, Facebook or Threads post, with topics, questions, complaints, buying intent and literal quotes. Use when the user shares a post URL and wants to know how it was received or what the audience asks for.
license: MIT
compatibility: A FanOwl API key (FANOWL_API_KEY or the FanOwl MCP server)
---

# Comment insights

## How to call FanOwl

- **MCP:** use the FanOwl tools if you have them (their names end in the ones below). Pass `max_credits`.
- **REST:** otherwise, if `FANOWL_API_KEY` is set, call the paths below on `https://api.fanowl.dev` with the header `x-api-key: $FANOWL_API_KEY`. Never print the key.
- **Neither:** stop and tell the user to create a key at https://fanowl.dev/app (100 free credits, no card) and follow https://fanowl.dev/docs/mcp.

## Steps

1. Get the URL of the post. X is not supported: its replies are not public without logging in.
2. Tell the user the cost: 100 comments usually cost 7 to 9 credits and never more than 12. Posts with fewer comments cost less.
3. Call `comments_analysis` (`GET /v1/comments/analysis`) with `url`, `max_comments: 100`, `language` (the user's, from en, es, pt, fr, de, it) and `max_credits: 12`.
   - `_meta.status: empty` with the note `too_few_comments` means there were fewer than 5 comments with text. It is free. Say so and stop.
4. Only if the user wants to go deeper into a topic, read the comments themselves with `comments_list` (`GET /v1/comments`, 1 credit per page).

## Report

- **In one line:** how the post was received.
- **Sentiment:** the three counts, over `comments_analyzed` of `total_comments`.
- **What they talk about**, **what they ask** and **what they complain about:** each group with its count and one or two literal quotes.
- **What to do:** replies to write, product or content ideas. Tie each one to a group.

## Limits to respect

- The labels come from an AI model, and jokes get mislabelled. Read the quotes, and correct a group in the report when they do not support it.
- It is a sample of the top comments, not a survey: do not turn it into "customers think".
- Quotes come without names. Do not look up who wrote them or profile commenters.
