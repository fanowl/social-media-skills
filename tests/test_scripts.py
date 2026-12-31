"""Runs both scripts against a local fake API and saved files. No network, no key."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).parent.parent / "skills"
ADS = ROOT / "competitor-ad-watch/scripts/ads.py"
COMPARE = ROOT / "brand-compare/scripts/compare.py"


def meta_ad(key, text, start="2026-12-01"):
    return {"ad_archive_id": key, "url": f"https://example.com/{key}", "start_date_string": f"{start}T08:00:00Z",
            "snapshot": {"title": "Sale", "body": {"text": text}, "cta_text": "Shop now", "display_format": "IMAGE",
                         "link_url": "https://www.example.com/shop?utm=1", "cards": []}}


def meta(*ads, cursor=None):
    return {"success": True, "results": list(ads), "cursor": cursor, "credits_charged": 3}


GOOGLE = {"success": True, "ads": [{"creativeId": "CR1", "adUrl": "https://example.com/g", "format": "text",
          "firstShown": "2026-11-01T00:00:00Z"}], "number_of_ads_estimate": 1, "cursor": None, "credits_charged": 1}
LINKEDIN = {"success": True, "isLastPage": True, "paginationToken": None, "credits_charged": 1, "ads": [
    {"id": "1", "advertiser": "Example", "headline": "Ours", "url": "u1", "adType": "Video Ad"},
    {"id": "2", "advertiser": "Example Parts", "headline": "Theirs", "url": "u2", "adType": "Video Ad"}]}


def tiktok(name, views, days_ago=1):
    when = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_ago)
    return {"success": True, "user": {"nickname": name}, "stats": {"followerCount": 1_250_000}, "credits_charged": 1,
            "itemList": [{"desc": f"Post {i} #Run", "url": f"https://example.com/{name}/{i}",
                          "create_time_utc": when.isoformat().replace("+00:00", "Z"),
                          "statistics": {"play_count": v, "digg_count": v and v // 10, "comment_count": 0,
                                         "share_count": 0}} for i, v in enumerate(views)]}


YOUTUBE = {"success": True, "credits_charged": 1, "videos": [{"title": "Film", "url": "https://example.com/y",
           "publishedTime": "2020-01-01T00:00:00Z", "viewCountInt": None, "channel": {"title": "Example"}}]}


class Fake(BaseHTTPRequestHandler):
    seen = []

    def do_GET(self):
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        Fake.seen.append((url.path, query, self.headers["x-api-key"]))
        body, status = {
            "/v1/facebook/adLibrary/company/ads": (meta(meta_ad("1", "Hello")), 200),
            "/v1/google/company/ads": (GOOGLE, 200),
            "/v1/linkedin/ads/search": ({"error": "upstream_blocked", "message": "Try again later"}, 503),
            "/v1/tiktok/profile": (tiktok("Example", [100, 300]), 200),
            "/v1/youtube/channel-videos": (YOUTUBE, 200),
        }[url.path]
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *_):
        pass


class Scripts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def run_script(self, script, *args, ok=True, **env):
        base = {k: v for k, v in os.environ.items() if not k.startswith("FANOWL")}
        result = subprocess.run([sys.executable, str(script), *map(str, args)], cwd=self.dir, capture_output=True,
                                encoding="utf-8", env={**base, "PYTHONIOENCODING": "utf-8", **env})
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout, result.stderr

    def files(self, **responses):
        for name, body in responses.items():
            (self.dir / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")
        return [f"{name}.json" for name in responses]

    def server(self):
        server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        Fake.seen.clear()
        return {"FANOWL_API_URL": f"http://127.0.0.1:{server.server_port}", "FANOWL_API_KEY": "test"}

    def snapshots(self):
        return sorted((self.dir / ".fanowl/ads").rglob("*.json"))

    def rename_snapshot(self):
        path = self.snapshots()[-1]
        path.rename(path.with_name("2026-01-01T000000Z.json"))

    def test_ads_first_run_groups_the_same_message(self):
        out, _ = self.run_script(ADS, "Example", "--files", *self.files(
            meta=meta(meta_ad("1", "Hello"), meta_ad("2", "Hello"), meta_ad("3", "{{product.brand}}"))))
        self.assertIn("First snapshot", out)
        self.assertIn("| 2 | IMAGE | Sale · Hello | example.com/shop |", out)
        self.assertNotIn("{{", out)

    def test_ads_second_run_reports_new_and_gone(self):
        self.run_script(ADS, "Example", "--files", *self.files(meta=meta(meta_ad("1", "Old"), meta_ad("2", "Kept"))))
        self.rename_snapshot()
        out, _ = self.run_script(ADS, "Example", "--files", *self.files(meta=meta(meta_ad("2", "Kept"), meta_ad("3", "Fresh"))))
        self.assertIn("New since the last snapshot: 1", out)
        self.assertIn("No longer listed: 1", out)
        self.assertIn("Fresh", out)
        self.assertNotIn("Kept", out)
        self.assertIn("Compared with 2026-01-01", out)

    def test_ads_partial_list_does_not_claim_that_an_ad_stopped(self):
        self.run_script(ADS, "Example", "--files", *self.files(meta=meta(meta_ad("1", "Old"), cursor="x")))
        self.rename_snapshot()
        out, _ = self.run_script(ADS, "Example", "--files", *self.files(meta=meta(meta_ad("3", "Fresh"), cursor="x")))
        self.assertIn("Not on the first page any more (may still run): 1", out)
        self.assertNotIn("No longer listed", out)

    def test_ads_linkedin_keeps_the_exact_advertiser(self):
        out, _ = self.run_script(ADS, "example", "--files", *self.files(linkedin=LINKEDIN))
        self.assertIn("Ours", out)
        self.assertNotIn("Theirs", out)

    def test_ads_empty_library(self):
        out, _ = self.run_script(ADS, "Example", "--files", *self.files(linkedin={**LINKEDIN, "ads": []}))
        self.assertIn("None listed.", out)
        self.assertNotIn("| Newest |", out)

    def test_ads_calls_the_api_and_survives_a_blocked_library(self):
        out, err = self.run_script(ADS, "Example", "--domain", "example.com", "--country", "US", **self.server())
        self.assertIn("## Meta: 1 ads", out)
        self.assertIn("## Google: 1 ads", out)
        self.assertIn("4 credits", out)
        self.assertIn("503 Try again later", err)
        self.assertEqual(Fake.seen[0][1], {"companyName": "Example", "country": "US", "trim": "true"})
        self.assertEqual({key for *_, key in Fake.seen}, {"test"})

    def test_no_key(self):
        for script, args in ((ADS, ["Example"]), (COMPARE, ["example"])):
            _, err = self.run_script(script, *args, ok=False)
            self.assertIn("FANOWL_API_KEY", err)
        self.assertEqual(self.snapshots(), [])

    def test_compare_medians_and_order(self):
        out, _ = self.run_script(COMPARE, "--files", *self.files(
            a=tiktok("Small", [100, 200, 900_000]), b=tiktok("Big", [1000, 3000, None], days_ago=90)))
        self.assertLess(out.index("| Big |"), out.index("| Small |"))
        self.assertIn("| Big | 1.2M | 3 | 0 | 2K | 10.0% |", out)
        self.assertIn("| Small | 1.2M | 3 | 3+ | 200 | 10.0% |", out)
        self.assertIn("#run (3)", out)

    def test_compare_calls_the_api_with_both_handles(self):
        out, _ = self.run_script(COMPARE, "nike=nikefootball", **self.server())
        self.assertEqual([query["handle"] for _, query, _ in Fake.seen], ["nike", "nikefootball"])
        self.assertIn("## YouTube", out)
        self.assertIn("| Example | 1 | 0 | — | — |", out)


if __name__ == "__main__":
    unittest.main()
