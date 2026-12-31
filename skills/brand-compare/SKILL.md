---
name: brand-compare
description: Compares what two or more brands publish on TikTok and YouTube, with posting pace, median views, engagement and best posts from their public accounts. Use when the user wants to benchmark brands or competitors on social media or find what content works for each.
license: MIT
compatibility: Python 3.9+ and a FanOwl API key (FANOWL_API_KEY or the FanOwl MCP server)
---

# Brand comparison

For brands and companies. Do not use it to rate or rank private individuals.

## Steps

1. Get the handle of each brand. If you are not sure that an account is the official one, check it with the user.
2. Tell the user the cost: 1 credit per brand and platform. Three brands on both platforms cost 6.
3. Run the script:

   ```bash
   python <this skill>/scripts/compare.py nike adidas puma
   python <this skill>/scripts/compare.py nike adidas=adidasfootball --platforms youtube
   ```

   - It needs `FANOWL_API_KEY`. Without it, call the MCP tools `tiktok_profile` (`handle`) and `youtube_channel_videos` (`handle`, `trim: true`) and pass the results saved to files with `--files`.
   - With no key and no MCP server, tell the user to create a key at https://fanowl.dev/app (100 free credits, no card).
4. Read the best posts of each brand and explain the differences.

## Report

- The table of the script, unchanged.
- **What works for each brand:** formats, topics and people that repeat among its most viewed posts, with links.
- **What to take from it:** two or three ideas for the user.

## Limits to respect

- It reads the latest 15 TikTok videos and 30 YouTube videos of each account. Say so next to the numbers.
- Medians, not averages: one viral video does not change them. Name the outliers.
- TikTok rounds views and likes from 10,000 up, and YouTube rounds the views in its lists. Do not read anything into small gaps.
- YouTube gives relative dates ("1 month ago"), so its count of recent videos is approximate.
- Recent videos are still collecting views. Compare brands that post at a similar pace, or say that it favors the slower one.
