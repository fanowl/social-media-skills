#!/usr/bin/env python3
"""Compares what brands publish on TikTok and YouTube: pace, median views and engagement, best post.
Prints Markdown. Python 3.9+, no dependencies.

  python compare.py nike adidas puma                      # calls the FanOwl API with FANOWL_API_KEY
  python compare.py nike adidas=adidasfootball            # another account on YouTube: tiktok=youtube
  python compare.py --files nike.json adidas.json         # uses responses saved to files, no network
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

API = os.environ.get("FANOWL_API_URL", "https://api.fanowl.dev")
HASHTAG = re.compile(r"#(\w+)")


def get(path, **params):
    request = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(params)}", headers={
        "x-api-key": os.environ["FANOWL_API_KEY"], "user-agent": "fanowl-skills"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            message = json.load(error).get("message")
        except ValueError:
            message = error.reason
        print(f"{path} {params['handle']}: {error.code} {message}", file=sys.stderr)
    except urllib.error.URLError as error:
        print(f"{path} {params['handle']}: {error.reason}", file=sys.stderr)


def fetch(brands, platforms):
    for brand in brands:
        tiktok, _, youtube = brand.partition("=")
        if "tiktok" in platforms:
            yield get("/v1/tiktok/profile", handle=tiktok)
        if "youtube" in platforms:
            yield get("/v1/youtube/channel-videos", handle=youtube or tiktok, trim="true")


def date(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def read(response):
    """(platform, brand, followers, posts in one shape) of a TikTok profile or YouTube video list."""
    if "itemList" in response:
        posts = [{
            "text": item.get("desc") or "", "url": item.get("url"), "date": date(item.get("create_time_utc")),
            "views": item["statistics"].get("play_count"), "likes": item["statistics"].get("digg_count"),
            "comments": item["statistics"].get("comment_count"), "shares": item["statistics"].get("share_count"),
        } for item in response["itemList"]]
        return "TikTok", response["user"]["nickname"], response["stats"]["followerCount"], posts
    if "videos" in response:
        posts = [{
            "text": item.get("title") or "", "url": item.get("url"), "date": date(item.get("publishedTime")),
            "views": item.get("viewCountInt"),
        } for item in response["videos"]]
        name = next((item["channel"]["title"] for item in response["videos"] if item.get("channel")), "?")
        return "YouTube", name, None, posts
    raise SystemExit("A file is not a TikTok profile or a list of YouTube videos (keys: "
                     + ", ".join(list(response)[:6]) + ")")


def short(number):
    if number is None:
        return "—"
    for size, unit in ((1e6, "M"), (1e3, "K")):
        if number >= size:
            return f"{number / size:.1f}".removesuffix(".0") + unit
    return f"{number:.0f}"


def engagement(post):
    """Likes, comments and shares per view; None when a number is missing."""
    parts = [post.get(key) for key in ("views", "likes", "comments", "shares")]
    return None if None in parts or not parts[0] else sum(parts[1:]) / parts[0]


def summary(posts, days):
    dates = [post["date"] for post in posts if post["date"]]
    views = [post["views"] for post in posts if post["views"] is not None]
    rates = [rate for rate in map(engagement, posts) if rate is not None]
    recent = sum(date >= dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days) for date in dates)
    # The list ends before the window does: the count is a minimum.
    capped = bool(dates) and recent == len(posts)
    return {
        "posts": len(posts), "recent": f"{recent}{'+' if capped else ''}",
        "views": statistics.median(views) if views else None,
        "rate": statistics.median(rates) if rates else None,
        "best": max((p for p in posts if p["views"] is not None), key=lambda p: p["views"], default=None),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("brands", nargs="*", help="handles, e.g. nike adidas (tiktok=youtube when they differ)")
    parser.add_argument("--platforms", nargs="+", choices=["tiktok", "youtube"], default=["tiktok", "youtube"])
    parser.add_argument("--files", nargs="+", type=Path, help="saved responses to use instead of the API")
    parser.add_argument("--days", type=int, default=30, help="window to count recent posts")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.files:
        responses = [json.loads(path.read_text(encoding="utf-8")) for path in args.files]
    elif args.brands and os.environ.get("FANOWL_API_KEY"):
        responses = list(fetch(args.brands, args.platforms))
    else:
        raise SystemExit("Pass brand handles with FANOWL_API_KEY set (https://fanowl.dev/app), or --files.")

    platforms, credits = {}, 0
    for response in filter(None, responses):
        credits += response.get("credits_charged") or 0
        platform, brand, followers, posts = read(response)
        platforms.setdefault(platform, []).append((brand, followers, posts, summary(posts, args.days)))
    if not platforms:
        raise SystemExit("No profile answered.")
    print(f"# Brand comparison, {dt.date.today()}")
    for platform, rows in platforms.items():
        rows.sort(key=lambda row: row[3]["views"] or 0, reverse=True)
        tiktok = platform == "TikTok"
        head = ["Brand", *(["Followers"] if tiktok else []), "Posts read", f"Last {args.days} days",
                "Median views", *(["Median engagement"] if tiktok else []), "Best post"]
        print(f"\n## {platform}\n\n| {' | '.join(head)} |\n|{'---|' * len(head)}")
        for brand, followers, _, data in rows:
            best = data["best"]
            rate = "—" if data["rate"] is None else f"{data['rate']:.1%}"
            cells = [brand, *([short(followers)] if tiktok else []), str(data["posts"]), data["recent"],
                     short(data["views"]), *([rate] if tiktok else []),
                     f"[{short(best['views'])} views]({best['url']})" if best else "—"]
            print(f"| {' | '.join(cells)} |")
        print("\nWhat each one posted, most viewed first:")
        for brand, _, posts, _ in rows:
            print(f"\n**{brand}**\n")
            for post in sorted(posts, key=lambda p: p["views"] or 0, reverse=True)[:5]:
                text = re.sub(r"\s+", " ", post["text"]).strip()
                print(f"- {short(post['views'])} · {text[:110] + '…' if len(text) > 110 else text or '(no text)'}")
            tags = [tag.lower() for post in posts for tag in HASHTAG.findall(post["text"])]
            if tags:
                print("- Hashtags: " + ", ".join(f"#{tag} ({n})" for tag, n in Counter(tags).most_common(5)))
    print(f"\nEngagement is (likes + comments + shares) / views, median of the posts read. {credits} credits.")


if __name__ == "__main__":
    main()
