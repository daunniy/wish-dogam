"""Verified lottery catalog and acquisition rules. Draw fees are not individual retail prices."""
import re
from urllib.parse import urlparse
from collections import defaultdict

SHOP = "이치방쿠지·쿠지"
GRADE = re.compile(r"(?:^|\s)(?:[A-Z]\s*상|라스트\s*(?:원\s*)?상)(?=\s|$)|[A-Z]賞|ラスト(?:ワン)?賞")
MARK = re.compile(r"쿠지|제일복권|一番くじ|エニマイくじ|だらけくじ|(?:^|\s)くじ(?:\s|$)")
OFFICIAL = re.compile(r"online-kuji\.chiikawamarket\.jp/|(?:^|//)(?:www\.)?1kuji\.com/products/|anymy\.jp/kuji/projects/|chiikawamarket\.jp/pages/[^/]*-kuji")
BONUS = re.compile(r"특전|비매품|ノベルティ|購入特典")
ONLINE = "https://online-kuji.chiikawamarket.jp/store/lottery/"
# Exact initial release dates verified against official pages/announcements. Do not guess dates for other series.
KNOWN = [
    (r"2026\s*(?:에니마이|크리스마스)", "2026.12.12", "2026 에니마이 쿠지", "https://anymy.jp/kuji/projects/31"),
    (r"2025\s*크리스마스", "2025.12.12", "2025 에니마이 쿠지", "https://anymy.jp/kuji/projects/17"),
    (r"2024\s*크리스마스", "2024.12.13", "2024 에니마이 쿠지", "https://anymy.jp/kuji/projects/3"),
    (r"아이스크림\s*(?:제일복권|이치방|쿠지)|SWEETS SHOP|スイーツショップ", "2022.08.27", "스위츠 숍 이치방쿠지", "https://1kuji.com/products/chiikawa2"),
    (r"2022\s*(?:제일복권|이치방쿠지)", "2022.01.15", "2022 이치방쿠지", "https://1kuji.com/products/chiikawa"),
    (r"^시사\s*[A-E]상|시사\s*(?:투성이|다라케|쿠지)|シーサーだらけくじ", "2026.10.28", "시사 투성이 쿠지", ONLINE+"shisa"),
    (r"^쿠리만(?:쥬|주)\s*[A-E]상|쿠리만(?:쥬|주)\s*(?:투성이|다라케|쿠지)|くりまんじゅうだらけくじ", "2026.09.24", "쿠리만쥬 투성이 쿠지", "https://prtimes.jp/main/html/rd/p/000000071.000168561.html"),
    (r"치이카와\s*베이비\s*[A-E]상|Chiikawa Baby.*ぬいぐるみくじ|베이비\s*쿠지", "2026.05.26", "치이카와 베이비 쿠지", ONLINE+"chiikawababy-nuigurumi"),
    (r"(?:치이카와|하치와레)\s*(?:투성이|다라케)\s*쿠지|(?:ちいかわ|ハチワレ)だらけくじ|치이카와\s*생일\s*[A-E]상", "2026.02.24", "치이카와·하치와레 투성이 쿠지", "https://chiikawamarket.jp/pages/chiikawa-hachiware-kuji"),
    (r"너구리\s*[A-C]상|たぬきだもんくじ", "2025.08.18", "너구리 쿠지", ""),
    (r"^모몽가\s*[A-E]상|모몽가\s*(?:투성이|다라케|쿠지)|モモンガだらけくじ", "2024.12.02", "모몽가 투성이 쿠지", ONLINE+"momonga"),
    (r"^우사기\s*[A-E]상|우사기\s*(?:투성이|다라케|쿠지)|うさぎだらけくじ", "2024.10.15", "우사기 투성이 쿠지", ""),
]

def kuji_item(i):
    n = str(i.get("name") or "")
    s = str(i.get("series") or "")
    j = str(i.get("nameJa") or "")
    link = str(i.get("link") or "")
    shop = str(i.get("shop") or "")
    if i.get("acquisition") == "특전" or BONUS.search(n+" "+j) or "특전" in shop:
        return False
    if i.get("acquisition") == "쿠지" or "쿠지" in shop or OFFICIAL.search(link):
        return True
    if MARK.search(n+" "+s+" "+j):
        return True
    # Legacy prize entries from the collector use grades rather than the word 'kuji'.
    return str(i.get("id") or "").startswith(("tb-","tbx-")) and bool(GRADE.search(n+" "+j))

def normalize_kuji(i):
    if not kuji_item(i):
        return False
    i["acquisition"] = "쿠지"
    i["shop"] = SHOP
    n = i.get("name") or ""
    series = i.get("series") or ""
    j = i.get("nameJa") or ""
    src = i.get("link") or ""
    # Already verified dates (e.g. the December lineups) remain authoritative.
    if not i.get("officialRelease"):
        for rx, date, group, link in KNOWN:
            if re.search(rx, n+" "+series+" "+j):
                i.update(released=date, officialRelease=date, relSrc="official", series=group)
                i.pop("_relGuess",None)
                if link and (not src or "tobeol.com" in src):
                    i["link"] = link
                    i["linkLabel"] = "공식 쿠지"
                break
    if not i.get("released"):
        # Year quoted in the item title is sorting evidence, not a fabricated release day.
        year = re.search(r"\b(20[1-3]\d)\b", n+" "+series)
        if year:
            i["releaseYear"] = year.group(1)
    return True

def _photo(url):
    p = urlparse(url or "")
    return p.path.rsplit("/", 1)[-1].split(".jpeg.")[0].split(".png.")[0]

def _name(text):
    return re.sub(r"[\s\W_]+", "", (text or "").casefold())

def merge_verified_kuji(items, extra, rows):
    """Match only exact IDs, verified photo URLs, or official prize page + exact Japanese title.
    Existing IDs and user records stay intact. No individual resale/retail prices are invented.
    """
    by_id = {i["id"]:i for i in items+extra}
    photos = defaultdict(list)
    links = defaultdict(list)
    for i in items+extra:
        for key in ("img","imageUrl"):
            if i.get(key):photos[_photo(i[key])].append(i)
        if i.get("link") and i.get("nameJa"):links[(i["link"].split("?")[0],_name(i["nameJa"]))].append(i)
    added = matched = 0
    for r in rows:
        candidate = by_id.get(r["id"])
        if candidate is None:
            p = _photo(r["img"])
            matches = {x["id"]:x for x in photos.get(p,[]) if kuji_item(x)}
            matches.update({x["id"]:x for x in links.get((r["link"],_name(r["nameJa"])),[]) if kuji_item(x)})
            if len(matches)==1:
                candidate = next(iter(matches.values()))
        if candidate is None:
            candidate = {"id":r["id"]}
            items.append(candidate); by_id[r["id"]] = candidate; added += 1
        else:
            matched += 1
        for k in ("photo","spr","imageCrop","estKind"):
            candidate.pop(k,None)
        candidate.update({k:v for k,v in r.items() if k!="id"})
        candidate.update(imgFallback=r["img"],imageUrl=r["img"],spr=None,imageCrop=None, mkq=r["nameJa"])
    print("KUJI_VERIFIED", len(rows), "designs;", added, "added;", matched, "matched")
    return added,matched
