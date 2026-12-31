---
name: video-to-notes
description: Turns public videos from YouTube, TikTok, Instagram, X, Facebook or LinkedIn into notes with key ideas, timestamps and quotes, from their transcript. Use when the user shares a video URL to summarize, study or repurpose, or wants the ideas of the latest videos of a channel.
license: MIT
compatibility: A FanOwl API key (FANOWL_API_KEY or the FanOwl MCP server)
---

# Video to notes

## How to call FanOwl

- **MCP:** use the FanOwl tools if you have them (their names end in the ones below). Pass `max_credits`.
- **REST:** otherwise, if `FANOWL_API_KEY` is set, call the paths below on `https://api.fanowl.dev` with the header `x-api-key: $FANOWL_API_KEY`. Never print the key.
- **Neither:** stop and tell the user to create a key at https://fanowl.dev/app (100 free credits, no card) and follow https://fanowl.dev/docs/mcp.

## Steps

1. Get the video URLs. For a channel, list its videos first with `youtube_channel_videos` (`handle`, `trim: true`) or `tiktok_profile_videos` (1 credit) and agree on which ones: three to five is a good start.
2. Call the transcript tool of the platform with `format: "text"`, `timestamps: true` and `trim: true`, which returns only the text:

   | Platform | Tool | Path | Credits |
   |---|---|---|---|
   | YouTube | `youtube_video_transcript` | `/v1/youtube/video/transcript` | 1 |
   | TikTok | `tiktok_transcript` | `/v1/tiktok/video/transcript` | 1 |
   | Instagram | `instagram_transcript` | `/v2/instagram/media/transcript` | from 2 |
   | X | `twitter_tweet_transcript` | `/v1/twitter/tweet/transcript` | from 2 |
   | Facebook | `facebook_post_transcript` | `/v1/facebook/post/transcript` | from 1 |
   | LinkedIn | `linkedin_post_transcript` | `/v1/linkedin/post/transcript` | from 1 |

   "From" means that AI transcription charges long videos by the minute: quote the cost with `dry_run: true` first.
3. If the transcript is `null`, the video has no captions or no speech. It costs nothing. Say so instead of guessing from the title.

## Notes

- **The video in two sentences.**
- **Key ideas:** each one with its timestamp, linked on YouTube (`&t=83s`).
- **Quotes worth keeping:** few and short, copied literally.
- **What to do with it:** what the user asked for (study notes, a brief, post ideas).
- With several videos, add what they agree on and where they differ.

## Limits to respect

- Automatic captions get names, numbers and brands wrong. Mark the doubtful ones.
- You have what is said, not what is shown.
- Notes, not a copy: do not republish the whole transcript, and credit the author when the user reuses an idea.
