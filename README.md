# Social media skills for AI agents

Five research skills for Claude Code, Cursor and other agents that support [Agent Skills](https://agentskills.io). They work on public data from TikTok, YouTube, Instagram, Threads, Bluesky, X, Facebook, LinkedIn and the ad libraries.

They run on the [FanOwl](https://fanowl.dev) API, which we make. It is a paid API: new accounts get 100 free credits with no card, enough to try all five.

| Skill | Ask for | You get | Cost of the example |
|---|---|---|---|
| [competitor-ad-watch](skills/competitor-ad-watch) | "What ads is Gymshark running? Check again every Monday." | New and removed ads in the Meta, Google and LinkedIn libraries, offers and landing pages | [4 credits](examples/competitor-ad-watch.md) |
| [comment-insights](skills/comment-insights) | "How did people take this video?" | Topics, questions and complaints, with literal quotes | [4 credits](examples/comment-insights.md) |
| [video-to-notes](skills/video-to-notes) | "Turn this video into notes." | Key ideas with timestamps, from the transcript | [1 credit](examples/video-to-notes.md) |
| [brand-compare](skills/brand-compare) | "Compare Nike, adidas and PUMA on TikTok." | Pace, median views, engagement and best posts | [3 credits](examples/brand-compare.md) |
| [brand-mentions-brief](skills/brand-mentions-brief) | "What are people saying about Liquid Death this week?" | Themes, real complaints and posts worth answering | [9 credits](examples/brand-mentions-brief.md) |

The examples are real runs from December 31, 2026. 1,000 credits cost between $1.19 and $2.38, depending on the plan or pack: see [pricing](https://fanowl.dev/pricing).

## Install

**Any agent** (Claude Code, Cursor, Codex and others):

```bash
npx skills add fanowl/social-media-skills
```

Then create a key at [fanowl.dev/app](https://fanowl.dev/app) and set it in `FANOWL_API_KEY`. If you prefer tools to HTTP calls, [connect the MCP server](https://fanowl.dev/docs/mcp).

**Claude Code, as a plugin.** It connects the FanOwl MCP server too:

```bash
claude plugin marketplace add fanowl/social-media-skills
claude plugin install fanowl@fanowl
```

Then run `/plugin configure fanowl@fanowl` inside Claude Code and paste your key.

The two skills with a script, competitor-ad-watch and brand-compare, need Python 3.9 or later and work best with `FANOWL_API_KEY` set. They call the API themselves, so that the raw data stays out of the conversation: 183 KB of ads become a 3 KB report.

## What they will not do

- Read anything that needs a login: no private accounts, follower lists or stories.
- Rate, rank or profile people, or look up who wrote a comment.
- Post, reply or spend money. Every skill tells you the cost before it runs.

An agent can call an API in a loop. Give it its own key with a daily credit cap, which you set when you create the key.

## Development

```bash
python -m unittest discover -s tests   # no network, no key
claude plugin validate .
```

Ideas and fixes are welcome in [issues](https://github.com/fanowl/social-media-skills/issues), or at hello@fanowl.dev.

## License

[MIT](LICENSE). FanOwl is not affiliated with the platforms or brands named here.
