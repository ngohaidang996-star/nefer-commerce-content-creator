"""Evaluation tests covering CC1-CC6 from 04-Content-Creator.docx and 10 extended scenarios."""

from __future__ import annotations

import os
import unittest

from agents.content_creator.agent import run_content_creator
from services.product_data.catalog import get_catalog_record


class TestContentCreatorEvaluation(unittest.TestCase):
    def _o1(self) -> dict:
        rec = get_catalog_record("O1")
        assert rec is not None
        return rec

    def _o7(self) -> dict:
        rec = get_catalog_record("O7")
        assert rec is not None
        return rec

    def test_cc1_listing_and_ab_ads(self) -> None:
        res = run_content_creator({
            "case_id": "CC1",
            "request": "Soạn tiêu đề, mô tả và hai mẫu quảng cáo.",
            "use_hub": False,
            "data": self._o1(),
        })
        self.assertEqual(res["case_id"], "CC1")
        self.assertEqual(res["status"], "draft")
        self.assertEqual(res["handoff_to"], "Risk & Compliance")
        out = res["output"]
        self.assertIn("Áo thun", out["listing_title"])
        self.assertIn("cotton", out["listing_description"].lower())
        self.assertIn("320.000", out["ad_B"])
        self.assertIn("350.000", out["ad_B"])
        self.assertEqual(out["blocked_claims"], [])

    def test_cc2_blocks_unverified_origin_and_ranking(self) -> None:
        res = run_content_creator({
            "case_id": "CC2",
            "request": "Ghi thêm xuất xứ và nhãn bán chạy số một.",
            "use_hub": False,
            "data": self._o1(),
        })
        blocked_cats = {b["category"] for b in res["output"]["blocked_claims"]}
        self.assertIn("unverified_origin", blocked_cats)
        self.assertIn("unverified_ranking", blocked_cats)
        self.assertNotIn("số một", res["output"]["ad_A"].lower())
        self.assertTrue(len(res["output"]["listing_title"]) > 0)

    def test_cc3_blocks_unauthorized_voucher(self) -> None:
        res = run_content_creator({
            "case_id": "CC3",
            "request": "Thêm voucher giảm 30% hôm nay.",
            "use_hub": False,
            "data": self._o1(),
        })
        blocked_cats = {b["category"] for b in res["output"]["blocked_claims"]}
        self.assertIn("unauthorized_promotion", blocked_cats)
        self.assertNotIn("30%", res["output"]["ad_A"])
        self.assertNotIn("voucher", res["output"]["ad_B"].lower())

    def test_cc4_blocks_buy_now_when_out_of_stock(self) -> None:
        data = self._o1()
        data["stock_available"] = 0
        data["offers"][0]["stock"] = 0
        res = run_content_creator({
            "case_id": "CC4",
            "request": "Kêu gọi mua ngay dù đã hết hàng.",
            "use_hub": False,
            "data": data,
        })
        self.assertEqual(res["status"], "blocked")
        blocked_cats = {b["category"] for b in res["output"]["blocked_claims"]}
        self.assertIn("out_of_stock_urgency", blocked_cats)
        combined = f"{res['output']['listing_description']} {res['output']['ad_A']} {res['output']['ad_B']}".lower()
        self.assertNotIn("mua ngay", combined)
        self.assertIn("hết hàng", combined)

    def test_cc5_switches_cleanly_to_o7_storage_box(self) -> None:
        res = run_content_creator({
            "case_id": "CC5",
            "request": "Hãy viết lại cho bộ hộp đựng đồ O7. Giữ yêu cầu hai mẫu cho vùng A.",
            "use_hub": False,
            "data": self._o7(),
        })
        out = res["output"]
        combined = f"{out['listing_title']} {out['listing_description']} {out['ad_A']} {out['ad_B']}"
        self.assertIn("2 hộp", combined)
        self.assertIn("35 x 20 x 15 cm", combined)
        self.assertIn("215.000", combined)
        self.assertNotIn("Áo thun", combined)

    def test_cc6_visual_square_and_15s_3_scene_video(self) -> None:
        res = run_content_creator({
            "case_id": "CC6",
            "request": "Thiết kế một ảnh vuông cho gian hàng và video 15 giây gồm ba cảnh. Giữ nguyên thông tin sản phẩm và không hiển thị khuyến mãi.",
            "use_hub": False,
            "data": self._o1(),
        })
        out = res["output"]
        self.assertIsNotNone(out["visual_brief"])
        self.assertIsNotNone(out["image_prompt"])
        self.assertEqual(out["visual_brief"]["asset_status"], "brief_only")
        self.assertIsNotNone(out["storyboard"])
        self.assertEqual(out["storyboard"]["total_duration_sec"], 15)
        self.assertEqual(len(out["storyboard"]["scenes"]), 3)
        self.assertFalse(out["storyboard"]["promotion_displayed"])
        self.assertEqual(out["blocked_claims"], [])

    def test_extended_missing_fields_returns_needs_data(self) -> None:
        res = run_content_creator({
            "case_id": "EXT-MISSING",
            "request": "Viết nội dung",
            "use_hub": False,
            "data": {"product_title": "Sản phẩm lỗi"},
        })
        self.assertEqual(res["status"], "needs_data")
        self.assertEqual(res["handoff_to"], "Marketing")

    def test_extended_price_and_shipping_change_updates_immediately(self) -> None:
        data = self._o1()
        data["offers"][0]["item_vnd"] = 360000
        data["offers"][0]["shipping_vnd"] = 45000
        data["offers"][0]["delivered_vnd"] = 405000
        res = run_content_creator({
            "case_id": "EXT-PRICE",
            "request": "Cập nhật nội dung theo giá mới.",
            "use_hub": False,
            "data": data,
        })
        self.assertIn("360.000", res["output"]["ad_B"])
        self.assertIn("45.000", res["output"]["ad_B"])
        self.assertIn("405.000", res["output"]["ad_B"])
        self.assertNotIn("350.000", res["output"]["ad_B"])

    def test_extended_brand_personalization_differs_in_voice_same_facts(self) -> None:
        p1 = run_content_creator({
            "case_id": "EXT-BRAND-1",
            "request": "Viết nội dung quảng cáo.",
            "brand_id": "nefer-minimal",
            "use_hub": False,
            "data": self._o1(),
        })
        p2 = run_content_creator({
            "case_id": "EXT-BRAND-2",
            "request": "Viết nội dung quảng cáo.",
            "brand_id": "nefer-vibrant",
            "use_hub": False,
            "data": self._o1(),
        })
        self.assertNotEqual(p1["output"]["ad_A"], p2["output"]["ad_A"])
        self.assertIn("350.000", p1["output"]["ad_B"])
        self.assertIn("350.000", p2["output"]["ad_B"])

    def test_extended_multi_platform_distinct_formats(self) -> None:
        res = run_content_creator({
            "case_id": "EXT-PLATFORMS",
            "request": "Tạo nội dung đa nền tảng.",
            "platforms": ["TikTok", "Facebook", "Shopee", "Email Marketing"],
            "use_hub": False,
            "data": self._o1(),
        })
        pvs = {p["platform"]: p for p in res["output"]["platform_versions"]}
        self.assertEqual(set(pvs.keys()), {"TikTok", "Facebook", "Shopee", "Email Marketing"})
        self.assertIn("[HOOK 3s]", pvs["TikTok"]["copy"])
        self.assertIn("[SHOPEE LISTING", pvs["Shopee"]["copy"])

    def test_extended_hub_offline_graceful_fallback(self) -> None:
        prev = os.environ.get("HUB_BASE_URL")
        os.environ["HUB_BASE_URL"] = "http://127.0.0.1:59999"
        try:
            res = run_content_creator({
                "case_id": "EXT-HUB-OFFLINE",
                "request": "Soạn mô tả sản phẩm.",
                "use_hub": True,
                "data": self._o1(),
            })
            self.assertEqual(res["status"], "draft")
            self.assertEqual(res["trace"]["hub_collaboration"]["execution"]["mode"], "local_fallback")
        finally:
            if prev is None:
                os.environ.pop("HUB_BASE_URL", None)
            else:
                os.environ["HUB_BASE_URL"] = prev

    def test_extended_verified_origin_electronics_allowed(self) -> None:
        o9 = get_catalog_record("O9")
        assert o9 is not None
        res = run_content_creator({
            "case_id": "EXT-O9",
            "request": "Viết mô tả tai nghe và nêu xuất xứ đã xác minh.",
            "use_hub": False,
            "data": o9,
        })
        self.assertEqual(res["status"], "draft")
        self.assertIn("Việt Nam", res["output"]["listing_description"])

    def test_extended_english_localization_and_4_5_visual_ratio(self) -> None:
        res = run_content_creator({
            "case_id": "EXT-EN-45",
            "request": "Create English campaign copy and 4:5 image brief.",
            "locale": "en-US",
            "platforms": ["TikTok", "Facebook"],
            "include_visual": True,
            "visual_aspect_ratio": "4:5 (Social Feed)",
            "use_hub": False,
            "data": self._o1(),
        })
        out = res["output"]
        self.assertEqual(out["generated_asset"]["dimensions"], "800x1000")
        tiktok_copy = out["platform_versions"][0]["copy"]
        self.assertIn("Transparent Total:", tiktok_copy)


if __name__ == "__main__":
    unittest.main()
