"""Source-backed novelty records. Do not mutate legacy product IDs or user history."""
import re
import unicodedata

def _norm(text):
    t = unicodedata.normalize("NFKC", str(text or "")).lower()
    t = re.sub(r"구매\s*특전|배송\s*특전|입장\s*특전|특전|비매품|限定特典|購入特典|特典|ノベルティ|非売品", "", t)
    return re.sub(r"[^\w]", "", t)

def _is_bonus(i):
    # Do not classify ordinary products whose title only says a bonus is included
    if i.get("acquisition") == "특전" or i.get("kind") == "특전" or "특전" in (i.get("shop") or ""):
        return True
    t = (i.get("name") or "") + " " + (i.get("nameJa") or "")
    if re.search(r"특전\s*(포함|증정|대상\s*외)|特典\s*(付き|付|対象外)|ノベルティキャンペーン対象外|キャンペーン対象外", t):
        return False
    return bool(re.search(r"특전|비매품|特典|ノベルティ|非売品", t))

def _match(candidate, item):
    if candidate["id"] == item.get("id"):
        return True
    # Same exact product/lineup name is safe; broad keywords require a
    # novelty signal AND the same release month or the same source campaign.
    cn = [_norm(candidate.get(k)) for k in ("name", "nameJa")]
    names = [_norm(item.get(k)) for k in ("name", "nameJa")]
    if _is_bonus(item) and any(x and x in names for x in cn):
        return True
    if not _is_bonus(item):
        return False
    cmonth = str(candidate.get("released") or "")[:7]
    imonth = str(item.get("released") or "")[:7]
    same_campaign = bool(candidate.get("link") and candidate["link"] == item.get("link"))
    if not (same_campaign or (cmonth and cmonth == imonth)):
        return False
    tokens = [_norm(t) for t in candidate.get("match", [])]
    return any(t and t in name for t in tokens for name in names)

def merge_bonus_catalog(items, extra, candidates, blocked=()):
    """Return count of newly appended and already represented campaigns.
    Existing character-specific records are retained instead of adding a
    grouped duplicate. All changes here are to the generated bundle only.
    """
    blocked = set(blocked)
    added = matched = 0
    all_items = items + extra
    for candidate in candidates:
        if candidate["id"] in blocked:
            continue
        existing = [i for i in all_items if _match(candidate, i)]
        if existing:
            for i in existing:
                i["acquisition"] = "특전"
                i.setdefault("bonusCondition", candidate.get("bonusCondition", ""))
            matched += 1
            continue
        record = {k: v for k, v in candidate.items() if k != "match"}
        items.append(record)
        all_items.append(record)
        added += 1
    return added, matched

def _selftest():
    a = {"id":"bonus-test","name":"클리닉 구매 특전 얼굴 뱃지","nameJa":"クリニック おかおバッジ","released":"2026.11.27","shop":"특전","match":["클리닉얼굴뱃지"],"bonusCondition":"8800엔"}
    old = {"id":"existing","name":"클리닉 얼굴 뱃지 (치이카와) 특전","released":"2026.11.27","shop":"한국 한정"}
    retail = {"id":"retail","name":"클리닉 얼굴 뱃지 특전 포함 세트","released":"2026.11.27","shop":"일본 공식몰"}
    items = [old, retail]
    assert merge_bonus_catalog(items, [], [a]) == (0,1)
    assert old["id"] == "existing" and old["acquisition"] == "특전"
    assert "acquisition" not in retail
    items = [retail]
    assert merge_bonus_catalog(items, [], [a]) == (1,0)
    assert merge_bonus_catalog(items, [], [a]) == (0,1)
    assert len(items) == 2 and "match" not in items[-1]
    assert merge_bonus_catalog([], [], [a], ["bonus-test"]) == (0,0)
    print("bonus catalog tests passed")

if __name__ == "__main__":
    _selftest()
