"""Manual, source-linked sold listings without a confirmed transaction date.
Keep these observations outside latest-sale and time-series calculations.
"""
import re
from datetime import date


def attach_observed_sales(prices, records, visible_ids):
    seen = set()
    count = 0
    for iid, rows in records.items():
        if iid not in visible_ids:
            continue
        clean = []
        for r in rows:
            lid, price = r.get("lid"), r.get("price")
            checked = r.get("checkedAt")
            if not (isinstance(lid, str) and re.fullmatch(r"m\d+", lid)
                    and type(price) is int and price > 0
                    and r.get("status") == "sold" and r.get("soldAt") is None
                    and r.get("url") == "https://jp.mercari.com/item/" + lid
                    and lid not in seen):
                continue
            try:
                date.fromisoformat(checked)
            except (TypeError, ValueError):
                continue
            seen.add(lid)
            clean.append({"url": r["url"], "price": price, "checkedAt": checked})
        if not clean:
            continue
        clean.sort(key=lambda r: (r["checkedAt"], r["price"]), reverse=True)
        low, high = min(r["price"] for r in clean), max(r["price"] for r in clean)
        prices.setdefault(iid, {"n30": 0, "nA": 0})["observed"] = {
            "price": low if low == high else None, "low": low, "high": high,
            "count": len(clean), "ambiguous": low != high, "date": None,
            "checkedAt": max(r["checkedAt"] for r in clean), "undated": True,
            "sources": clean,
        }
        count += len(clean)
    return count
