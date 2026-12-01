"""치이카와 소식 자동 수집 (GitHub Actions 에서 매일 10:00 · 19:00 · 23:30 한국 시간)

하는 일
1. data/sources.json 의 X 계정 최근 글을 api.fxtwitter.com 으로 확인 (트윗 ID 로 중복 제외)
2. 나가노 연재(@ngnchiikawa) 새 만화 → data/manga.js 에 바로 등록 (번역 없으면 '번역 대기 중')
3. 신책방(@lwlwlwchj) 'M/D 치이카와 번역' → 같은 날 만화에 번역 링크만 추가
4. 그 밖의 새 글 → data/inbox.json 에 '정리 대기'로 저장 (Claude 예약 작업이 한국어로 정리해서 소식·일정에 반영)
5. data/status.js 에 마지막 실행·다음 실행·건수·실패 내역 기록 (관리자 페이지에서 확인)

사용
  python scripts/collect.py                 수집
  python scripts/collect.py --add URL [--as official|info]   트윗 하나 수동 등록 (정리 대기에 넣음)
  python scripts/collect.py --add URL --as manga|trans        만화 원본 / 번역 수동 등록
  python scripts/collect.py --hide 트윗ID    소식·만화에서 숨기기
  python scripts/collect.py --render        status.js 만 다시 만들기
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, "data", *p)
KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST)
RUN_TIMES = ((10, 0), (19, 0), (23, 30))   # 한국 시간 (만화는 밤 10시 40분쯤 올라오고 번역은 그 뒤)
KEEP_DAYS = 45
CHI_RX = re.compile(r"ちいかわ|チイカワ|치이카와|먼작귀|chiikawa|ナガノ|나가노|ハチワレ|하치와레|うさぎ|모몽가|モモンガ|くりまんじゅう|ラッコ|랏코", re.I)
TRANS_RX = re.compile(r"(\d{1,2})\s*/\s*(\d{1,2})\s*치이카와\s*번역")
URL_RX = re.compile(r"https://(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)")


# ---------- 파일 ----------
def jload(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            s = f.read()
        if path.endswith(".js"):
            s = s[s.index("=") + 1:].rstrip().rstrip(";")
        return json.loads(s)
    except Exception:
        return default


def jsave(path, obj, var=None, note=""):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if var:
            f.write(f"/* 자동 생성: scripts/collect.py{(' · ' + note) if note else ''} */\nwindow.{var}=")
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
            f.write(";\n")
        else:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
    os.replace(tmp, path)


# ---------- fxtwitter ----------
def get(url, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "dogam-bot"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            if d.get("code", 200) == 200:
                return d
            last = f"code {d.get('code')}"
        except Exception as e:
            last = str(e)[:80]
        time.sleep(6 * (k + 1))
    raise RuntimeError(last)


def kst(t):
    ts = t.get("created_timestamp")
    if ts:
        return datetime.fromtimestamp(ts, KST)
    return datetime.strptime(t["created_at"], "%a %b %d %H:%M:%S %z %Y").astimezone(KST)


def media(t):
    out = []
    for m in ((t.get("media") or {}).get("all") or []):
        u = m.get("url") if m.get("type") == "photo" else m.get("thumbnail_url")
        if u:
            out.append(re.sub(r"\?.*$", "", u))
    return out


def clean(text):
    return re.sub(r"\s*https://t\.co/\S+", "", text or "").strip()


def slim(t, src):
    au = t.get("author") or {}
    return {
        "id": t["id"], "a": au.get("screen_name", src["a"]), "n": au.get("name", ""),
        "url": f"https://x.com/{au.get('screen_name', src['a'])}/status/{t['id']}",
        "at": kst(t).strftime("%Y-%m-%dT%H:%M"), "text": clean(t.get("text")), "media": media(t),
        "via": src["a"] if t.get("reposted_by") else "", "reply": bool(t.get("replying_to")),
        "kind": src.get("kind", "official"), "src": src["a"],
    }


def timeline(a):
    d = get(f"https://api.fxtwitter.com/2/profile/{a}/statuses?count=20")
    return d.get("results") or []


def one(tid, user="i"):
    d = get(f"https://api.fxtwitter.com/{user}/status/{tid}")
    return d.get("tweet") or {}


# ---------- 만화 ----------
def is_manga(t, src):
    if src.get("kind") != "manga" or t.get("reposted_by") or t.get("replying_to"):
        return False
    au = (t.get("author") or {}).get("screen_name", "")
    if au.lower() != src["a"].lower():
        return False
    txt = clean(t.get("text"))
    return bool(media(t)) and len(txt) <= 30 and "http" not in txt


def manga_entry(t):
    d = kst(t)
    return {"id": t["id"], "d": d.strftime("%Y-%m-%d"), "at": d.strftime("%Y-%m-%dT%H:%M"),
            "title": f"치이카와 {d.month}월 {d.day}일 연재", "link": f"https://x.com/ngnchiikawa/status/{t['id']}",
            "media": media(t), "ko": "", "kosrc": "", "kmedia": []}


def link_trans(manga, t):
    m = TRANS_RX.search(clean(t.get("text")))
    if not m or not media(t):
        return None
    mo, dy = int(m.group(1)), int(m.group(2))
    cand = [x for x in manga if int(x["d"][5:7]) == mo and int(x["d"][8:]) == dy]
    if not cand:
        return None
    x = sorted(cand, key=lambda x: x["at"])[-1]
    url = f"https://x.com/{(t.get('author') or {}).get('screen_name', 'lwlwlwchj')}/status/{t['id']}"
    if x.get("ko") == url:
        return None
    x["ko"], x["kosrc"], x["kmedia"] = url, "신책방", media(t)
    return x


# ---------- 다음 실행 ----------
def next_run():
    for add in range(0, 2):
        day = (NOW + timedelta(days=add)).date()
        for h, m in RUN_TIMES:
            t = datetime(day.year, day.month, day.day, h, m, tzinfo=KST)
            if t > NOW:
                return t.strftime("%Y-%m-%dT%H:%M")
    return ""


def render(status=None):
    status = status or jload(D("status.json"), {})
    inbox = jload(D("inbox.json"), {"items": []})
    manga = jload(D("manga.js"), [])
    reports = jload(D("reports.json"), [])
    status["next_run"] = next_run()
    status["pending"] = [{k: x.get(k) for k in ("id", "a", "at", "text", "url", "kind")} | {"media": len(x.get("media") or [])}
                         for x in inbox["items"] if x.get("status") == "new"]
    status["skipped"] = [{k: x.get(k) for k in ("id", "a", "at", "url", "note")} for x in inbox["items"] if x.get("status") == "skip"][-30:]
    status["no_trans"] = [{"id": x["id"], "d": x["d"], "link": x["link"]} for x in manga if not x.get("ko")]
    status["reports"] = reports[-20:]
    status["hide"] = jload(D("news_hidden.json"), [])
    jsave(D("status.json"), status)
    jsave(D("status.js"), status, "DOGAM_STATUS", "관리자 페이지용 상태")


# ---------- 메인 ----------
def collect():
    src = jload(D("sources.json"), {}).get("accounts", [])
    inbox = jload(D("inbox.json"), {"items": [], "seen": []})
    manga = jload(D("manga.js"), [])
    hidden = set(jload(D("news_hidden.json"), []))
    seen = set(inbox.get("seen", [])) | {x["id"] for x in inbox["items"]} | {x["id"] for x in manga} | hidden
    # 소식에 이미 들어간 트윗도 중복으로 침
    for f in ("social.js", "news.js"):
        try:
            seen |= {m[1] for m in URL_RX.findall(open(D(f), encoding="utf-8").read())}
        except FileNotFoundError:
            pass
    since = NOW - timedelta(hours=48)
    last = jload(D("status.json"), {}).get("last_run")
    if last:
        try:
            since = min(since, datetime.fromisoformat(last).replace(tzinfo=KST) - timedelta(hours=48))
        except Exception:
            pass
    run = {"at": NOW.strftime("%Y-%m-%dT%H:%M"), "new_inbox": [], "new_manga": [], "trans": [], "dup": 0, "fail": [], "checked": 0}
    trans_posts = []
    kinds = {x["a"].lower(): x.get("kind", "official") for x in src}
    lines, todo = [], list(src)
    for rnd in range(2):  # 못 읽은 계정은 마지막에 한 번 더
        failed = []
        for s in todo:
            try:
                lines.append((s, timeline(s["a"])))
                run["checked"] += 1
            except Exception as e:
                failed.append((s, str(e)))
            time.sleep(3)
        todo = [f[0] for f in failed]
        if not todo:
            break
        time.sleep(30)
    run["fail"] = [{"a": s["a"], "why": f"타임라인 못 읽음 ({why})"} for s, why in failed]
    for s, tl in lines:
        for t in tl:
            if kst(t) < since:
                continue
            if s.get("kind") == "trans":
                trans_posts.append(t)
                continue
            if t["id"] in seen:
                run["dup"] += 1
                continue
            if is_manga(t, s):
                manga.append(manga_entry(t))
                seen.add(t["id"])
                run["new_manga"].append(t["id"])
                continue
            if s.get("kind") == "manga":
                continue  # 연재 계정의 만화 외 글(애니 RT 등)은 넘김
            txt = clean(t.get("text"))
            if s.get("filter") and not CHI_RX.search(txt):
                continue
            if t.get("replying_to") and not media(t) and len(txt) < 20:
                continue
            item = slim(t, s)
            orig = item["a"].lower()
            if item["via"]:  # 리트윗: 원래 작성자 기준 (공식 계정이 리트윗한 협력사 글은 공식)
                item["kind"] = kinds.get(orig, "official" if s.get("kind") == "official" else kinds.get(orig, "info"))
            inbox["items"].append(item | {"status": "new"})
            seen.add(t["id"])
            run["new_inbox"].append(t["id"])
    # 번역: 새 만화가 먼저 들어간 다음에 연결 (최근 48시간 재확인 포함)
    for t in trans_posts:
        x = link_trans(manga, t)
        if x:
            run["trans"].append(x["id"])
    finish(inbox, manga, run)


def finish(inbox, manga, run):
    cut = (NOW - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    old = [x for x in inbox["items"] if x["at"][:10] < cut and x.get("status") != "new"]
    inbox["seen"] = sorted(set(inbox.get("seen", [])) | {x["id"] for x in old})[-3000:]
    inbox["items"] = [x for x in inbox["items"] if x not in old]
    manga.sort(key=lambda x: x["at"], reverse=True)
    jsave(D("inbox.json"), inbox)
    jsave(D("manga.js"), manga, "DOGAM_MANGA", "나가노 연재 + 신책방 번역")
    st = jload(D("status.json"), {})
    st["last_run"] = run["at"]
    st["runs"] = (st.get("runs") or [])[-29:] + [run]
    render(st)
    print(f"계정 {run['checked']}개 확인 · 정리 대기 +{len(run['new_inbox'])} · 만화 +{len(run['new_manga'])} · 번역 연결 {len(run['trans'])} · 중복 {run['dup']} · 실패 {len(run['fail'])}")
    for f in run["fail"]:
        print("  실패:", f["a"], f["why"])


def manual_add(url, kind):
    m = URL_RX.search(url)
    if not m:
        sys.exit("트윗 주소가 아니야: " + url)
    user, tid = m.groups()
    t = one(tid, user)
    if not t:
        sys.exit("트윗을 못 읽었어: " + url)
    inbox = jload(D("inbox.json"), {"items": [], "seen": []})
    manga = jload(D("manga.js"), [])
    run = {"at": NOW.strftime("%Y-%m-%dT%H:%M"), "new_inbox": [], "new_manga": [], "trans": [], "dup": 0, "fail": [], "checked": 0, "manual": url}
    if kind == "manga":
        if any(x["id"] == tid for x in manga):
            run["dup"] = 1
        else:
            manga.append(manga_entry(t))
            run["new_manga"].append(tid)
    elif kind == "trans":
        x = link_trans(manga, t)
        if x:
            run["trans"].append(x["id"])
        else:
            run["fail"].append({"a": user, "why": "같은 날짜 만화를 못 찾았거나 이미 연결됨"})
    else:
        if any(x["id"] == tid for x in inbox["items"]):
            run["dup"] = 1
        else:
            inbox["items"].append(slim(t, {"a": user, "kind": kind}) | {"status": "new", "manual": True})
            run["new_inbox"].append(tid)
    finish(inbox, manga, run)


def hide(tid):
    h = jload(D("news_hidden.json"), [])
    if tid not in h:
        h.append(tid)
    jsave(D("news_hidden.json"), h)
    manga = [x for x in jload(D("manga.js"), []) if x["id"] != tid]
    jsave(D("manga.js"), manga, "DOGAM_MANGA", "나가노 연재 + 신책방 번역")
    render()
    print("숨김:", tid)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--render" in a:
        render()
    elif "--add" in a:
        url = a[a.index("--add") + 1]
        kind = a[a.index("--as") + 1] if "--as" in a else "official"
        manual_add(url, kind)
    elif "--hide" in a:
        hide(a[a.index("--hide") + 1].strip())
    else:
        collect()
