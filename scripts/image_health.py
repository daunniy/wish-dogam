"""Check the actual remote image responses in the published catalog, without guessing replacements."""
import collections
import concurrent.futures
import json
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "data/bundle.js"
OUTPUT = ROOT / "image-health.json"
UA = "WishDogam image link health check (public merchandise catalog)"

def run():
    raw = BUNDLE.read_text(encoding="utf-8").strip()
    data = json.loads(raw.removeprefix("window.DOGAM_DATA=").removesuffix(";"))
    hidden = set(data.get("hidden", [])) | set(data.get("dup", {}))
    hosts = collections.defaultdict(dict)
    seen = set()
    absent = []
    for item in data["catalog"]["items"] + data.get("extra", []):
        iid = item["id"]
        if iid in seen or iid in hidden:
            continue
        seen.add(iid)
        image = item.get("img") or item.get("photo") or ""
        if not isinstance(image, str) or not image.startswith(("https://", "http://")):
            if not image and not item.get("spr"):
                absent.append({"id": iid, "name": item.get("name")})
            continue
        host = urllib.parse.urlparse(image).hostname
        hosts[host].setdefault(image, []).append({"id": iid, "name": item.get("name"),
            "link": item.get("link"), "fallback": item.get("imgFallback")})
    print("Catalog items:", len(seen), "unique remote images:", sum(map(len, hosts.values())), flush=True)
    def check_host(group):
        host, urls = group
        counts = collections.Counter()
        failures = []
        blocked = False
        for image, items in urls.items():
            if blocked:
                result = "not_checked_rate_limit"
            else:
                # At most 2 requests per second to an individual host; honor rate limits.
                start = time.monotonic()
                try:
                    request = urllib.request.Request(image, method="HEAD", headers={"User-Agent": UA, "Accept": "image/*"})
                    with urllib.request.urlopen(request, timeout=12) as resp:
                        content_type = resp.headers.get_content_type()
                        result = "ok" if content_type.startswith("image/") else "unexpected_content:" + content_type
                except urllib.error.HTTPError as e:
                    result = "http_" + str(e.code)
                    if e.code == 429:
                        blocked = True
                    # Servers may disallow HEAD; don't misclassify that as a missing image.
                    if e.code in (403, 405, 501): result = "unconfirmed_" + str(e.code)
                    e.close()
                except (OSError, ValueError):
                    result = "unconfirmed_network"
                time.sleep(max(0, 0.5 - (time.monotonic() - start)))
            counts[result] += 1
            if result != "ok":
                failures.append({"url": image, "status": result, "items": items})
            n = sum(counts.values())
            if n % 500 == 0:
                print(host, n, "/", len(urls), dict(counts), flush=True)
        print(host, dict(counts), flush=True)
        return host, dict(counts), failures
    totals = collections.Counter()
    checks = {}
    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for host, counts, bad in pool.map(check_host, hosts.items()):
            totals.update(counts)
            checks[host] = counts
            failures.extend(bad)
    report = {"checkedAt": datetime.now(timezone.utc).isoformat(), "catalogItems": len(seen),
        "uniqueRemoteUrls": sum(map(len, hosts.values())), "totals": dict(totals), "hosts": checks,
        "absent": absent, "needsReview": failures, "scope": "HEAD response check; blocked, rate limited and unsupported HEAD responses are unconfirmed"}
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("IMAGE_HEALTH", dict(totals), "missing image fields:", len(absent), flush=True)

if __name__ == "__main__":
    run()
