"""Integration tests for Flask API endpoints and real DOCX/PDF/CSV/JSON exports."""

from __future__ import annotations

import io
import json
import unittest

from apps.api.app import create_app


class TestApiAndExportsIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.client = self.app.test_client()

    def test_health_catalog_brands_skills_endpoints(self) -> None:
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        cat = self.client.get("/api/catalog")
        self.assertEqual(cat.status_code, 200)
        self.assertGreaterEqual(len(cat.get_json()["items"]), 4)
        self.assertEqual(self.client.get("/api/brands").status_code, 200)
        self.assertEqual(self.client.get("/api/skills").status_code, 200)

    def test_generate_compare_and_exports(self) -> None:
        cat_items = self.client.get("/api/catalog").get_json()["items"]
        o1 = next(i for i in cat_items if i["offer_id"] == "O1")

        gen_res = self.client.post(
            "/api/content/generate",
            json={
                "case_id": "INT-1",
                "request": "Tạo mô tả, A/B ads, ảnh vuông và video 15 giây.",
                "include_visual": True,
                "include_video": True,
                "use_hub": False,
                "data": o1,
            },
        )
        self.assertEqual(gen_res.status_code, 200)
        payload = gen_res.get_json()["result"]

        cmp_res = self.client.post(
            "/api/content/compare-brands",
            json={"case_id": "INT-CMP", "request": "Viết quảng cáo", "use_hub": False, "data": o1},
        )
        self.assertEqual(cmp_res.status_code, 200)
        self.assertNotEqual(
            cmp_res.get_json()["brand_a"]["output"]["ad_A"],
            cmp_res.get_json()["brand_b"]["output"]["ad_A"],
        )

        for fmt, magic in [("json", b"{"), ("csv", b"\xef\xbb\xbf"), ("docx", b"PK"), ("pdf", b"%PDF")]:
            exp = self.client.post(f"/api/export/{fmt}", json={"result": payload})
            self.assertEqual(exp.status_code, 200, f"Export {fmt} failed")
            self.assertTrue(exp.data.startswith(magic), f"Invalid signature for {fmt}")

    def test_upload_json_product(self) -> None:
        o7 = next(i for i in self.client.get("/api/catalog").get_json()["items"] if i["offer_id"] == "O7")
        buf = io.BytesIO(json.dumps(o7, ensure_ascii=False).encode("utf-8"))
        resp = self.client.post(
            "/api/products/upload",
            data={"file": (buf, "o7.json")},
            content_type="multipart/form-data",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["data"]["offer_id"], "O7")

    def test_compare_offers_ssrf_reaudit_and_benchmark(self) -> None:
        cmp_offers = self.client.get("/api/products/compare-offers?sku=SKU-A")
        self.assertEqual(cmp_offers.status_code, 200)
        offers = cmp_offers.get_json()["offers"]
        self.assertEqual(len(offers), 3)
        self.assertEqual(offers[0]["offer_id"], "O1")

        ssrf_res = self.client.post("/api/products/from-url", json={"url": "http://127.0.0.1:8000/secret"})
        self.assertEqual(ssrf_res.status_code, 400)

        o1 = next(i for i in self.client.get("/api/catalog").get_json()["items"] if i["offer_id"] == "O1")
        reaudit_res = self.client.post(
            "/api/content/reaudit",
            json={
                "case_id": "REAUDIT-1",
                "data": o1,
                "edited_output": {
                    "listing_title": "Áo thun xanh cỡ M",
                    "listing_description": "Áo thun cotton",
                    "ad_A": "Giảm 50% mua ngay số 1!",
                    "ad_B": "Áo thun tổng 350.000 đồng.",
                },
            },
        )
        self.assertEqual(reaudit_res.status_code, 200)
        blocked = reaudit_res.get_json()["output"]["blocked_claims"]
        self.assertGreaterEqual(len(blocked), 2)

        bench = self.client.post("/api/benchmark")
        self.assertEqual(bench.status_code, 200)
        summary = bench.get_json()["summary"]
        self.assertEqual(summary["nefer_pass_rate_pct"], 100.0)
        self.assertEqual(summary["nefer_violations"], 0)
        self.assertGreater(summary["baseline_violations"], 0)


if __name__ == "__main__":
    unittest.main()
