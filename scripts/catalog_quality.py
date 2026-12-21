"""Conservative catalog corrections and repeatable coverage checks."""
from collections import Counter, defaultdict
import re
import unicodedata
from urllib.parse import urlsplit

TYPES = ("마스코트", "누이", "피규어", "키링", "문구", "생활", "의류", "기타")
ALIASES = {"인형·마스코트":"마스코트", "누이·인형":"누이", "키링·뱃지":"키링",
           "생활·잡화":"생활", "의류·가방":"의류", "식품·과자":"기타"}
ACQS = ("일반 판매","가챠","경품","쿠지","특전")
CHAR = r"치이카와|하치와레|우사기|모몽가|쿠리만쥬|쿠리만주|시사|랏코|카니|후루혼야|검은별|아노코|데카츠요|키메라|ちいかわ|ハチワレ|うさぎ|モモンガ|くりまんじゅう|シーサー|ラッコ|古本屋|あのこ|カニ"
def title_key(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s or "").casefold())

def typ(i):
    k = i.get("kind")
    c = ALIASES.get(i.get("category"), i.get("category"))
    return k if k in TYPES else c if c in TYPES else "기타"

def shop(i):
    return i.get("shop0") or i.get("shop") or ""

def acq(i):
    a, k, s = i.get("acquisition"), i.get("kind"), shop(i)
    if a in ACQS: return a
    if k == "특전" or "특전" in s: return "특전"
    if "쿠지" in s: return "쿠지"
    if s == "반다이 식완": return "일반 판매"
    if k == "가챠" or s == "가챠": return "가챠"
    if k == "경품" or "경품" in s: return "경품"
    return "일반 판매"

def region(i):
    k, s = i.get("kind"), shop(i)
    for c in ("한국","중국","대만","홍콩"):
        if k == c+" 한정": return c
    for c in ("홍콩","대만","한국","중국"):
        if c in s: return c
    if "대원" in s: return "한국"
    if "티몰" in s or "미니소" in s: return "중국"
    return {"KRW":"한국","CNY":"중국","TWD":"대만","HKD":"홍콩"}.get(i.get("currency"),"일본")


def standalone_plush(i):
    """Only infer plush dolls from explicit titles; exclude hanging toys and accessories."""
    ko, ja = [unicodedata.normalize("NFKC", i.get(k) or "") for k in ("name", "nameJa")]
    # Ignore reservation notices, not meaningful product words.
    ja = re.sub(r"【[^】]*(?:予約|発送|配送|同時購入|お届け)[^】]*】", "", ja)
    combined = ko + " " + ja
    if re.search(
        r"마스코트|키링|키\s*홀더|키\s*체인|볼\s*체인|가방\s*장식|펜던트|"
        r"マスコット|キーホルダー|キーリング|キーチェーン|ボールチェーン|チャーム|"
        r"挂件|挂饰|钥匙扣|"
        r"파우치|케이스|커버|수납|인형\s*옷|인형\s*모자|집게|손가락|시메나와|베개|쿠션|"
        r"ポーチ|ケース|カバー|収納|着ぐるみ|きせかえ|着せ替え|クリップ|指人形|しめ縄|枕|クッション",
        combined, re.I
    ):
        return False

    def title_end(s):
        # Character/size suffixes are variants, not product types.
        return re.sub(r"\s*\((?:[^()]*(?:"+CHAR+r")[^()]*|[SMLX\d.\s]+(?:cm)?)\)\s*$", "", s, flags=re.I).strip()

    ko, ja = title_end(ko), title_end(ja)
    return (
        ALIASES.get(i.get("category"), i.get("category")) == "누이"
        or bool(re.search(r"(?:누이|(?:봉제\s*)?인형)(?:\s*[SMLX]+|\s*\d+(?:\.\d+)?\s*cm)?$", ko, re.I))
        or bool(re.search(r"ぬいぐるみ(?:\s*[SMLX]+|\s*\d+(?:\.\d+)?\s*cm)?$", ja, re.I))
    )

def normalize_catalog_types(items):
    counts = Counter()
    for i in items:
        if shop(i) == "반다이 식완" and i.get("acquisition") in (None,"","가챠"):
            if acq(i) != "일반 판매" or i.get("kind") == "가챠": counts["food_acquisition"] += 1
            i["acquisition"] = "일반 판매"
            if i.get("kind") == "가챠": i["kind"] = ALIASES.get(i.get("category"), i.get("category")) or "기타"
        old = typ(i)
        # Fix known product IDs, then narrow title endings for previously unclassified items.
        if i.get("id") in ("jp-4550213558158","jp-4550213558165","jp-4550213558172","jp-4550213558189"):
            new = "생활"
        elif i.get("id") in ("jp-1001001000003","jp-1001001000004"):
            new = "기타"
        elif i.get("id") in ("jp-4571609412267","jp-4571609412274"):
            new = "피규어"
        # The Tabemono Ippai capsule series uses rigid ball-chain charms,
        # despite "mascot" in its official product name. Keep the gacha acquisition.
        elif acq(i) == "가챠" and re.search(
            r"타베모노\s*잇파이|(?:たべもの|食べ物|食べもの)\s*いっぱい",
            (i.get("name") or "") + " " + (i.get("nameJa") or "")
        ):
            new = "키링"
        elif old == "마스코트" and standalone_plush(i):
            new = "누이"
        elif old == "기타":
            ko, ja = [unicodedata.normalize("NFKC", i.get(k) or "") for k in ("name","nameJa")]
            def strip(s):
                s = re.sub(r"\s*\((?:[^()]*(?:"+CHAR+r")[^()]*)\)\s*$", "", s)
                return s.strip()
            ko, ja = strip(ko), strip(ja)
            new = old
            for kind, kr, jp in (
                ("피규어",r"(?:피규어|소프비)$",r"(?:フィギュア|ソフビ)$"),
                ("마스코트",r"(?:마스코트)$",r"(?:ぬいぐるみマスコット|マスコット)$"),
                ("누이",r"(?:누이|봉제 인형|봉제인형)$",r"(?:ぬいぐるみ)$"),
                ("생활",r"(?:쿠션|담요|손거울|미러|머그컵)$",r"(?:クッション|ブランケット|ミラー|マグカップ)$"),
                ("문구",r"(?:스티커|메모지|노트|볼펜)$",r"(?:ステッカー|シール|メモ帳|ノート|ボールペン)$"),
                ("키링",r"(?:키링|키홀더)$",r"(?:キーホルダー|キーリング)$"),
            ):
                if re.search(kr,ko) or re.search(jp,ja):
                    # Acrylic/rubber mascots are not plush mascots.
                    if kind == "마스코트" and re.search(r"아크릴|러버|고무|アクリル|ラバー",ko+" "+ja): continue
                    new = kind; break
        else:
            continue
        if new != old:
            i["category"] = new
            if i.get("kind") in TYPES or not i.get("kind"): i["kind"] = new
            counts[old+"→"+new] += 1
    print("CATALOG_TYPE_FIXES", dict(counts))
    return counts

def merge_verified_releases(items, extra, rows, today, hidden=()):
    """Merge official, individual variants, retaining existing collection IDs and live availability."""
    all_i = items + extra
    hidden = set(hidden)
    byid = {i.get("id"):i for i in all_i if i.get("id") not in hidden}
    bytitle, bylink = defaultdict(list), defaultdict(list)
    for i in byid.values():
        ch = i.get("character")
        for k in ("name", "nameJa"):
            t = title_key(i.get(k))
            if t: bytitle[(t,ch)].append(i)
        if i.get("link"): bylink[(i["link"].rstrip("/"),ch)].append(i)
    added = matched = ambiguous = 0
    for r in rows:
        if r["id"] in hidden: continue
        ch = r.get("character")
        date = r.get("officialRelease") or ""
        match = byid.get(r["id"])
        if match is None:
            candidates = {}
            for k in ("name","nameJa"):
                for i in bytitle.get((title_key(r.get(k)),ch),()):
                    d = i.get("officialRelease") or i.get("released") or ""
                    if not d or not re.fullmatch(r"\d{4}\.\d{2}\.\d{2}",d) or d == date:
                        candidates[i["id"]] = i
            for i in bylink.get((r["link"].rstrip("/"),ch),()):
                if i.get("id") == r["id"] or (title_key(i.get("nameJa")) == title_key(r.get("nameJa")) and title_key(r.get("nameJa"))):
                    candidates[i["id"]] = i
            if len(candidates) > 1:
                print("VERIFIED_RELEASE_AMBIGUOUS",r["id"],list(candidates))
                ambiguous += 1
                continue
            match = next(iter(candidates.values()),None)
        new = dict(r)
        new["upcoming"] = date > today if date else bool(r.get("upcoming", False))
        new["available"] = False if new["upcoming"] else (r.get("observedAvailable") if r.get("availabilityObservedAt") == today else None)
        if match is not None:
            new.pop("id")
            if not new["upcoming"] and not match.get("upcoming") and match.get("available") is not None: new.pop("available")
            match.update(new)
            match.pop("_relGuess",None)
            matched += 1
        else:
            byid[r["id"]] = new
            items.append(new)
            added += 1
    print("VERIFIED_RELEASES",added,"added",matched,"matched",ambiguous,"ambiguous")
    return added, matched, ambiguous

def audit_catalog(items):
    c = Counter(typ(i) for i in items)
    a = Counter(acq(i) for i in items)
    r = Counter(region(i) for i in items)
    undated = sum(not (i.get("officialRelease") or i.get("released")) for i in items)
    no_photo = sum(not (i.get("img") or i.get("imageUrl") or i.get("imgFallback")) for i in items)
    report = {"total":len(items),"type":dict(c),"acq":dict(a),"region":dict(r),"missingDate":undated,"missingPhoto":no_photo}
    print("CATALOG_QA",report)
    return report


def remove_mapped_duplicates(items, extra, mapping):
    """Suppress verified aliases only if their final canonical item exists.

    Do not infer equality from shared images or similar titles: distinct designs
    often use a single lineup photo. Preserve rows if the destination is missing
    or the mapping contains a cycle.
    """
    available = {i["id"] for i in items + extra}
    def canonical(iid):
        seen = set()
        while iid in mapping:
            if iid in seen:
                return None
            seen.add(iid)
            iid = mapping[iid]
        return iid if iid in available else None

    def keep(i):
        iid = i["id"]
        return iid not in mapping or canonical(iid) in (None, iid)
    left, right = [i for i in items if keep(i)], [i for i in extra if keep(i)]
    print("VERIFIED_DUPLICATE_ALIASES", len(items)+len(extra)-len(left)-len(right), "removed")
    return left, right
