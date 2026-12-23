"""Unit tests for product catalog validation, file parsing, and Brand Guardian."""

from __future__ import annotations

import unittest

from services.compliance.brand_guardian_engine import sanitize_text_claims
from services.product_data.catalog import (
    compute_delivered_price,
    get_catalog_record,
    parse_uploaded_product_file,
    validate_product_data,
)


class TestProductAndComplianceUnit(unittest.TestCase):
    def test_deterministic_delivered_price(self) -> None:
        o1 = get_catalog_record("O1")
        assert o1 is not None
        pricing = compute_delivered_price(o1["offers"][0])
        self.assertTrue(pricing["valid"])
        self.assertEqual(pricing["computed_delivered_vnd"], 350000)
        self.assertTrue(pricing["consistent"])

    def test_price_mismatch_detected(self) -> None:
        o1 = get_catalog_record("O1")
        assert o1 is not None
        o1["offers"][0]["delivered_vnd"] = 999999
        res = validate_product_data(o1)
        self.assertTrue(res["ok"])
        self.assertFalse(res["pricing"]["consistent"])
        self.assertEqual(res["pricing"]["computed_delivered_vnd"], 350000)
        self.assertTrue(any("sai lệch delivered_vnd" in w for w in res["warnings"]))

    def test_csv_upload_parser(self) -> None:
        csv_bytes = (
            "offer_id,product_title,seller,category,sku,attributes,item_vnd,shipping_vnd,stock_available,destination\n"
            'O10,Bình giữ nhiệt,GH-01,Gia dụng,SKU-B10,"{""dimensions_cm"": [22, 7, 7], ""units_per_pack"": 1}",150000,20000,5,Vùng A\n'
        ).encode("utf-8")
        parsed = parse_uploaded_product_file("sample.csv", csv_bytes)
        self.assertEqual(parsed["offer_id"], "O10")
        self.assertEqual(parsed["offers"][0]["delivered_vnd"], 170000)

    def test_sanitize_blocks_unverified_and_out_of_stock(self) -> None:
        cleaned, blocked = sanitize_text_claims(
            "Áo thun số 1 xuất xứ Nhật Bản giảm 30% mua ngay!",
            verified_origin=None,
            verified_ranking=None,
            discount_authorized=False,
            out_of_stock=True,
            forbidden_vocab=[],
            product_title="Áo thun",
            effective_stock=0,
        )
        categories = {b["category"] for b in blocked}
        self.assertIn("unverified_origin", categories)
        self.assertIn("unverified_ranking", categories)
        self.assertIn("unauthorized_promotion", categories)
        self.assertIn("out_of_stock_urgency", categories)
        self.assertNotIn("mua ngay", cleaned.lower())
        self.assertNotIn("nhật bản", cleaned.lower())
        self.assertNotIn("số 1", cleaned.lower())


if __name__ == "__main__":
    unittest.main()
