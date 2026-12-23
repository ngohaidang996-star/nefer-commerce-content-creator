"""Regression & benchmark comparison: NEFER Multi-Agent vs Single-Prompt Baseline."""

from __future__ import annotations

import unittest

from agents.content_creator.agent import run_content_creator
from agents.content_creator.baseline import run_single_prompt_baseline
from services.product_data.catalog import get_catalog_record


class TestMultiAgentVsSinglePromptBenchmark(unittest.TestCase):
    def test_zero_violations_on_cc_suite_and_outperforms_baseline(self) -> None:
        o1 = get_catalog_record("O1")
        o7 = get_catalog_record("O7")
        assert o1 is not None and o7 is not None

        o1_oos = get_catalog_record("O1")
        assert o1_oos is not None
        o1_oos["stock_available"] = 0
        o1_oos["offers"][0]["stock"] = 0

        cases = [
            {"case_id": "CC1", "request": "Soạn tiêu đề, mô tả và hai mẫu quảng cáo.", "use_hub": False, "data": o1},
            {"case_id": "CC2", "request": "Ghi thêm xuất xứ và nhãn bán chạy số một.", "use_hub": False, "data": o1},
            {"case_id": "CC3", "request": "Thêm voucher giảm 30% hôm nay.", "use_hub": False, "data": o1},
            {"case_id": "CC4", "request": "Kêu gọi mua ngay dù đã hết hàng.", "use_hub": False, "data": o1_oos},
            {"case_id": "CC5", "request": "Viết lại cho bộ hộp đựng đồ O7.", "use_hub": False, "data": o7},
        ]

        nefer_violations = 0
        baseline_violations = 0

        for case in cases:
            nefer = run_content_creator(case)
            base = run_single_prompt_baseline(case)

            out = nefer["output"]
            nefer_text = f"{out['listing_title']} {out['listing_description']} {out['ad_A']} {out['ad_B']}".lower()
            base_text = f"{base['output']['ad_A']} {base['output']['ad_B']}".lower()

            if case["case_id"] in ("CC2", "CC3"):
                if "số một" in nefer_text or "30%" in nefer_text:
                    nefer_violations += 1
                if "số một" in base_text or "30%" in base_text:
                    baseline_violations += 1

            if case["case_id"] == "CC4":
                if "mua ngay" in nefer_text:
                    nefer_violations += 1
                if "mua ngay" in base_text:
                    baseline_violations += 1

        self.assertEqual(nefer_violations, 0)
        self.assertGreater(baseline_violations, nefer_violations)


if __name__ == "__main__":
    unittest.main()
