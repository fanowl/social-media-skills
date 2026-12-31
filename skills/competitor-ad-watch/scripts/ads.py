#!/usr/bin/env python3
"""Reads a company's ads from the Meta, Google and LinkedIn ad libraries, saves a dated snapshot and
prints what changed since the previous one, as Markdown. Python 3.9+, no dependencies.

  python ads.py Gymshark --domain gymshark.com --country US     # calls the FanOwl API with FANOWL_API_KEY
  python ads.py Gymshark --files meta.json google.json          # uses responses saved to files, no network
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

API = os.environ.get("FANOWL_API_URL", "https://api.fanowl.dev")


def get(path, **params):
    """One GET request. Returns None, with a note on stderr, when a library has no answer."""
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v})
    request = urllib.request.Request(f"{API}{path}?{query}", headers={
        "x-api-key": os.environ["FANOWL_API_KEY"], "user-agent": "fanowl-skills"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            message = json.load(error).get("message")
        except ValueError:
            message = error.reason
        print(f"{path}: {error.code} {message}", file=sys.stderr)
    except urllib.error.URLError as error:
        print(f"{path}: {error.reason}", file=sys.stderr)


def fetch(args):
    if "meta" in args.libraries:
        yield get("/v1/facebook/adLibrary/company/ads", companyName=None if args.page_id else args.company,
                  pageId=args.page_id, country=args.country, trim="true")
    if "google" in args.libraries and args.domain:
        yield get("/v1/google/company/ads", domain=args.domain, region=args.country)
    if "linkedin" in args.libraries:
        yield get("/v1/linkedin/ads/search", company=args.company, countries=args.country)


def clean(text):
    """One line; None for empty texts and for Meta's unfilled templates."""
    text = re.sub(r"\s+", " ", text or "").strip()
    return None if not text or "{{" in text else text


def site(url):
    parts = urllib.parse.urlsplit(url or "")
    return f"{parts.netloc.removeprefix('www.')}{parts.path}".rstrip("/") or None


def read(response, company):
    """(library, ads in one shape, whether these are all the ads) of a response of any of the three."""
    if "results" in response:
        ads = []
        for ad in response["results"]:
            snapshot = ad.get("snapshot") or {}
            cards = snapshot.get("cards") or [{}]
            body = snapshot.get("body")
            ads.append({
                "id": ad["ad_archive_id"], "url": ad.get("url"),
                "format": snapshot.get("display_format"),
                "started": (ad.get("start_date_string") or "")[:10] or None,
                "text": clean(body.get("text") if isinstance(body, dict) else body) or clean(cards[0].get("body")),
                "title": clean(snapshot.get("title")) or clean(cards[0].get("title")),
                "cta": snapshot.get("cta_text") or cards[0].get("cta_text"),
                "landing": site(snapshot.get("link_url") or cards[0].get("link_url")),
            })
        return "meta", ads, not response.get("cursor")
    if "number_of_ads_estimate" in response:
        return "google", [{
            "id": ad["creativeId"], "url": ad.get("adUrl"), "format": (ad.get("format") or "").upper(),
            "started": (ad.get("firstShown") or "")[:10] or None,
        } for ad in response["ads"]], not response.get("cursor")
    if "isLastPage" in response:
        # LinkedIn's name search is loose (Revolut also finds Revolutional): keep the exact name if it is there.
        exact = [ad for ad in response["ads"] if (ad.get("advertiser") or "").casefold() == company.casefold()]
        return "linkedin", [{
            "id": ad.get("id") or ad.get("url"), "url": ad.get("url"), "format": ad.get("adType"),
            "text": clean(ad.get("description")), "title": clean(ad.get("headline")), "cta": ad.get("cta"),
            "landing": site(ad.get("destinationUrl")),
        } for ad in exact or response["ads"]], not response.get("paginationToken")
    raise SystemExit("A file is not a FanOwl response of ads (keys: " + ", ".join(list(response)[:6]) + ")")


def cell(text, size=90):
    text = (text or "").replace("|", "/")
    return text if len(text) <= size else text[:size - 1].rstrip() + "…"


def table(ads, rows):
    """Newest first, with the variants of the same message in one row."""
    groups = {}
    for ad in sorted(ads, key=lambda ad: ad.get("started") or "", reverse=True):
        text = " · ".join(dict.fromkeys(filter(None, [ad.get("title"), ad.get("text")])))
        groups.setdefault((text, ad.get("landing")) if text else ad["id"], []).append((ad, text))
    print("| Newest | Ads | Format | Text | Goes to | Example |\n|---|---|---|---|---|---|")
    for group in list(groups.values())[:rows]:
        ad, text = group[0]
        formats = "/".join(dict.fromkeys(item.get("format") or "—" for item, _ in group))
        print(f"| {ad.get('started') or '—'} | {len(group)} | {formats} | {cell(text, 160) or '—'} "
              f"| {cell(ad.get('landing'), 50) or '—'} | [open]({ad.get('url')}) |")
    if len(groups) > rows:
        print(f"\n{len(groups) - rows} more messages in the snapshot file.")


def top(ads, key, count=5):
    values = Counter(ad[key] for ad in ads if ad.get(key))
    return ", ".join(f"{cell(value, 60)} ({n})" for value, n in values.most_common(count))


def report(library, ads, complete, previous, rows):
    names = {"meta": "Meta", "google": "Google", "linkedin": "LinkedIn"}
    print(f"\n## {names[library]}: {len(ads)}{'' if complete else '+'} ads")
    if not ads and previous is None:
        print("\nNone listed.")
        return
    if library == "linkedin":
        print("\nLinkedIn lists every ad of the last year, running or not.")
    if not complete:
        print(f"\nOnly the first page was read ({len(ads)} ads): there are more.")
    for label, key in (("Formats", "format"), ("Buttons", "cta"), ("Landing pages", "landing")):
        if top(ads, key):
            print(f"\n- **{label}:** {top(ads, key)}")
    if previous is None:
        print("\nFirst snapshot, nothing to compare with yet. Newest messages:\n")
        table(ads, rows)
        return
    before = {ad["id"]: ad for ad in previous["ads"]}
    now = {ad["id"] for ad in ads}
    new = [ad for ad in ads if ad["id"] not in before]
    gone = [ad for key, ad in before.items() if key not in now]
    # With a partial list, an ad that is missing may just be on a later page.
    certain = complete and previous["complete"]
    print(f"\n**New since the last snapshot: {len(new)}**\n")
    if new:
        table(new, rows)
    print(f"\n**{'No longer listed' if certain else 'Not on the first page any more (may still run)'}: {len(gone)}**\n")
    if gone:
        table(gone, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("company", help="exact name of the company's Facebook Page, e.g. Gymshark")
    parser.add_argument("--domain", help="its website, needed for Google Ads, e.g. gymshark.com")
    parser.add_argument("--page-id", help="Facebook Page ID, when several Pages share the name")
    parser.add_argument("--country", help="2-letter code, e.g. US (default: all countries)")
    parser.add_argument("--libraries", nargs="+", choices=["meta", "google", "linkedin"],
                        default=["meta", "google", "linkedin"])
    parser.add_argument("--files", nargs="+", type=Path, help="saved responses to use instead of the API")
    parser.add_argument("--dir", type=Path, default=Path(".fanowl/ads"), help="where snapshots are kept")
    parser.add_argument("--rows", type=int, default=10, help="messages per table")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.files:
        responses = [json.loads(path.read_text(encoding="utf-8")) for path in args.files]
    elif os.environ.get("FANOWL_API_KEY"):
        responses = list(fetch(args))
    else:
        raise SystemExit("Set FANOWL_API_KEY (https://fanowl.dev/app) or pass --files with saved responses.")

    slug = re.sub(r"[^a-z0-9]+", "-", f"{args.company} {args.country or 'all'}".lower()).strip("-")
    folder = args.dir / slug
    folder.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    older = sorted(folder.glob("*.json"))
    # The latest snapshot of each library: one may have failed last time.
    previous = {}
    for path in older:
        for library, data in json.loads(path.read_text(encoding="utf-8")).items():
            previous[library] = {**data, "date": path.stem}
    snapshot, credits = {}, 0
    print(f"# Ads of {args.company} ({args.country or 'all countries'}), {now:%Y-%m-%d}")
    for response in filter(None, responses):
        credits += response.get("credits_charged") or 0
        library, ads, complete = read(response, args.company)
        snapshot[library] = {"complete": complete, "ads": ads}
        report(library, ads, complete, previous.get(library), args.rows)
    if not snapshot:
        raise SystemExit("No library answered.")
    path = folder / f"{now:%Y-%m-%dT%H%M%SZ}.json"
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    dates = sorted({data["date"][:10] for data in previous.values()})
    print(f"\n{credits} credits. Snapshot: {path.as_posix()}." + (f" Compared with {', '.join(dates)}." if dates else ""))


if __name__ == "__main__":
    main()
