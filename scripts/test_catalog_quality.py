"""Regression checks for plush vs. mascot and rigid keyring types."""
import unittest
from catalog_quality import normalize_catalog_types, typ, acq, remove_mapped_duplicates

class PrizeDuplicateTest(unittest.TestCase):
    def test_verified_aliases_only(self):
        items = [{"id": k} for k in ("old1", "old2", "shared", "missing", "cycle", "cycle2", "distinct1", "distinct2")]
        extra = [{"id": "canonical"}]
        mapping = {"old1": "old2", "old2": "canonical", "shared": "canonical",
                   "missing": "nonexistent", "cycle": "cycle2", "cycle2": "cycle"}
        a, b = remove_mapped_duplicates(items, extra, mapping)
        self.assertEqual([i["id"] for i in a], ["missing", "cycle", "cycle2", "distinct1", "distinct2"])
        self.assertEqual(b, extra)

class CatalogTypeTest(unittest.TestCase):
    def test_plush_and_mascot(self):
        positives = [
  {
    "id": "live-0",
    "name": "치이카와 뚱띠 누이",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-1",
    "name": "치이카와 산리오 시나모롤 누이",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-2",
    "name": "치이카와 포테타마 점쟁이 누이",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰",
    "nameJa": "ちいかわ ぽてたま 占い師 ぬいぐるみ（ちいかわ）"
  },
  {
    "id": "live-3",
    "name": "하치와레 울어버렸다 앉은 누이",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-4",
    "name": "우사기 뚱뚱 인형",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-5",
    "name": "우사기 산타 인형",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-6",
    "name": "코끼리 시리즈 누이 (치이카와)",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-7",
    "name": "코끼리 시리즈 누이 (하치와레)",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-8",
    "name": "코끼리 시리즈 누이 (우사기)",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "일본 공식몰"
  },
  {
    "id": "live-9",
    "name": "하치와레 베이비 쿠지 D상 인형",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "이치방쿠지·쿠지"
  },
  {
    "id": "live-10",
    "name": "쿠리만쥬 베이비 쿠지 D상 인형",
    "category": "마스코트",
    "kind": "마스코트",
    "shop": "이치방쿠지·쿠지"
  },
  {
    "id": "ja",
    "name": "치이카와 점쟁이",
    "nameJa": "ちいかわ ぽてたま ぬいぐるみ（ちいかわ）",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "typed",
    "name": "치이카와 애기",
    "category": "누이",
    "kind": "마스코트"
  }
]
        negatives = [
  {
    "id": "control-0",
    "name": "영화 치이카와 귀가 늘어나 버린 치이카와 마스코트 인형",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-1",
    "name": "치이카와 파크 마스코트 사이즈 인형 옷 (데카츠요)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-2",
    "name": "초밥 시리즈 앉은 누이 키링 (치이카와)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-3",
    "name": "집게 누이 (하치와레)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-4",
    "name": "누이 수납 파우치 (치이카와)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-5",
    "name": "치이카와 시메나와 인형",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-6",
    "name": "치이카와 손목 베개 인형 (치이카와)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "control-7",
    "name": "미니소×치이카와 곰 시리즈 인형 마스코트 (치이카와)",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "ja-chain",
    "name": "귀여운 누이",
    "nameJa": "ちいかわ ぬいぐるみキーホルダー",
    "category": "마스코트",
    "kind": "마스코트"
  },
  {
    "id": "ja-mascot",
    "name": "귀여운 누이",
    "nameJa": "ちいかわ ぬいぐるみマスコット",
    "category": "마스코트",
    "kind": "마스코트"
  }
]
        before = [dict(i) for i in positives + negatives]
        normalize_catalog_types(positives + negatives)
        self.assertTrue(all(typ(i) == "누이" for i in positives))
        self.assertTrue(all(typ(i) == "마스코트" for i in negatives))
        for a,b in zip(positives + negatives, before):
            self.assertEqual(acq(a), acq(b))
            self.assertEqual({k:v for k,v in a.items() if k not in ("category","kind")},
                             {k:v for k,v in b.items() if k not in ("category","kind")})
        self.assertFalse(normalize_catalog_types(positives + negatives))

    def test_rigid_tabemono_keyring(self):
        item = {"name":"치이카와 타베모노 잇파이 마스코트", "category":"마스코트", "kind":"가챠", "shop":"가챠"}
        normalize_catalog_types([item])
        self.assertEqual(typ(item), "키링")
        self.assertEqual(acq(item), "가챠")

if __name__ == "__main__":
    unittest.main()
