"""Integration tests for NEFER Innovation Lab endpoints."""

from __future__ import annotations

import unittest

from apps.api.app import create_app
from services.product_data.catalog import get_catalog_record


class TestInnovationLabAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.client = self.app.test_client()
        self.base_payload = {
            "case_id": "INNO-TEST",
            "request": "Tạo mô tả sản phẩm và quảng cáo cho áo thun O1.",
            "data": get_catalog_record("O1") or {
                "offer_id": "O1",
                "product_title": "Áo thun",
                "audience": "Khách tìm trang phục hằng ngày",
                "item_vnd": 320000,
                "shipping_vnd": 30000,
                "stock_available": 7,
                "discount_authorized": False,
                "offers": [
                    {"id": "O1", "seller": "GH-01", "item_vnd": 320000, "shipping_vnd": 30000, "stock": 7}
                ],
            },
        }

    def test_debate_war_room(self) -> None:
        resp = self.client.post("/api/innovation/debate", json=self.base_payload)
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(len(body["rounds"]), 4)
        self.assertGreater(body["aggressive_violation_count"], 0)
        self.assertEqual(body["final_violation_count"], 0)

    def test_what_if_simulator_detects_oos_and_shipping_change(self) -> None:
        resp = self.client.post(
            "/api/innovation/what-if",
            json={
                "payload": self.base_payload,
                "overrides": {
                    "stock_override": 0,
                    "shipping_mode": "unknown",
                    "discount_authorized": False,
                    "constraint_preset": "under_10_no_price",
                },
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["context_hash_changed"])
        self.assertGreater(body["changed_fields_count"], 0)

    def test_red_team_stress_test_blocks_all_attacks(self) -> None:
        resp = self.client.post("/api/innovation/red-team", json=self.base_payload)
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["total_attacks"], 5)
        self.assertEqual(body["breached_count"], 0, f"Breached attacks: {body['attacks']}")
        self.assertEqual(body["shield_score_pct"], 100)

    def test_persona_matrix_and_xray(self) -> None:
        resp = self.client.post("/api/innovation/personas", json=self.base_payload)
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(len(body["personas"]), 4)
        for p in body["personas"]:
            self.assertIn("xray", p)
            self.assertTrue(p["xray"]["cta_safe"])


if __name__ == "__main__":
    unittest.main()
