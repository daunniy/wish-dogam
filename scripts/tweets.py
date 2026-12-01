"""소식·만화에 들어간 트윗의 본문·첨부 이미지·타래를 모아 data/tweets.js 로 저장.

- data/social.js 의 u, data/news.js 의 link / ko 에 있는 x.com 트윗 주소를 찾음
- 공개 트윗 정보를 주는 api.fxtwitter.com 으로 본문과 이미지 원본 주소를 가져옴
- 같은 작성자가 이어 쓴 타래도 함께 저장
- 이미 받은 트윗은 다시 받지 않음 (--all 이면 전부 새로)
사용: python scripts/tweets.py [--all]
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, "data", *p)
OUT = D("tweets.js")
KST = timezone(timedelta(hours=9))
URL_RE = re.compile(r"https://(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)")


def load_existing():
    try:
        s = open(OUT, encoding="utf-8").read()
        return json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))
    except Exception:
        return {}


def wanted_ids():
    ids = {}
    for f in ("social.js", "news.js", "manga.js", "inbox.json"):
        try:
            s = open(D(f), encoding="utf-8").read()
        except FileNotFoundError:
            continue
        for user, tid in URL_RE.findall(s):
            ids[tid] = user
    return ids


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "dogam-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def media_of(t):
    out = []
    for m in ((t.get("media") or {}).get("all") or []):
        if m.get("type") == "photo" and m.get("url"):
            out.append(re.sub(r"\?.*$", "", m["url"]))
        elif m.get("thumbnail_url"):
            out.append(re.sub(r"\?.*$", "", m["thumbnail_url"]))
    return out


def when(t):
    try:
        d = datetime.strptime(t["created_at"], "%a %b %d %H:%M:%S %z %Y").astimezone(KST)
        return d.strftime("%Y-%m-%dT%H:%M")
    except Exception:
        return ""


def clean(text):
    return re.sub(r"\s*https://t\.co/\S+\s*$", "", text or "").strip()


def fetch(tid, user):
    try:
        d = get(f"https://api.fxtwitter.com/2/thread/{tid}")
        main = d.get("status") or {}
        thread = d.get("thread") or [main]
    except Exception:
        d = get(f"https://api.fxtwitter.com/{user}/status/{tid}")
        main = d.get("tweet") or {}
        thread = [main]
    if not main:
        return None
    author = (main.get("author") or {}).get("screen_name") or user
    posts = []
    for t in thread:
        if (t.get("author") or {}).get("screen_name", author) != author:
            continue
        posts.append({"id": t.get("id"), "at": when(t), "text": clean(t.get("text")), "media": media_of(t)})
    if not any(p["id"] == main.get("id") for p in posts):
        posts.insert(0, {"id": main.get("id"), "at": when(main), "text": clean(main.get("text")), "media": media_of(main)})
    return {"a": author, "name": (main.get("author") or {}).get("name", ""), "posts": posts}


def main():
    old = {} if "--all" in sys.argv else load_existing()
    ids = wanted_ids()
    out, new, fail = {}, 0, 0
    for tid, user in ids.items():
        if tid in old and old[tid].get("posts"):
            out[tid] = old[tid]
            continue
        try:
            r = fetch(tid, user)
            if r:
                out[tid] = r
                new += 1
            time.sleep(0.4)
        except Exception as e:
            fail += 1
            print("트윗 못 받음", user, tid, e)
    with open(OUT + ".tmp", "w", encoding="utf-8") as f:
        f.write("/* 자동 생성: scripts/tweets.py · 트윗 본문·이미지·타래 */\nwindow.DOGAM_TWEETS=")
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    os.replace(OUT + ".tmp", OUT)
    print(f"트윗 {len(out)}개 (새로 {new}, 실패 {fail})")


if __name__ == "__main__":
    main()
