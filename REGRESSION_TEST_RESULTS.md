# REGRESSION TEST RESULTS & BENCHMARK

**Ngày kiểm tra:** 2026-12-20  
**Lệnh thực thi:** `python3 -m unittest discover -s tests -p "test_*.py" -v`  
**Kết quả:** **32/32 tests PASS** (`0.916s`).

---

## 1. Phạm vi kiểm thử tự động

| Bộ kiểm thử | File | Kết quả |
| :--- | :--- | :--- |
| Unit Tests (Pricing, CSV `null` preservation, Sanitizer) | [test_product_and_compliance.py](file:///Users/dangngo/Documents/g8%20agent/tests/unit/test_product_and_compliance.py) | 4/4 PASS |
| CC1–CC6 Handbook & 8 Extended Scenarios | [test_cc_handbook_and_extended.py](file:///Users/dangngo/Documents/g8%20agent/tests/evaluation/test_cc_handbook_and_extended.py) | 14/14 PASS |
| API, Exports, SSRF, Inline Re-audit & Benchmark | [test_api_and_exports.py](file:///Users/dangngo/Documents/g8%20agent/tests/integration/test_api_and_exports.py) | 4/4 PASS |
| Continuous AI Learning, KB Versioning/Rollback, Scheduler & Observability | [test_learning_and_observability.py](file:///Users/dangngo/Documents/g8%20agent/tests/integration/test_learning_and_observability.py) | 3/3 PASS |
| Multi-Agent vs Single-Prompt Benchmark | [test_benchmark_vs_single_prompt.py](file:///Users/dangngo/Documents/g8%20agent/tests/regression/test_benchmark_vs_single_prompt.py) | 1/1 PASS |
| **Test Groups A–F (KB/Git Conflict, Shipping, Variant Stock, Promotion, Constraints, LLM Retry & Injection)** | [test_groups_a_to_f.py](file:///Users/dangngo/Documents/g8%20agent/tests/regression/test_groups_a_to_f.py) | **7/7 PASS** |

---

## 2. So sánh trước và sau nâng cấp (Trên bộ kiểm thử hiện có)

| Tiêu chí | Agent cũ (v1) | Upgraded LLM-Centered Agent (v3) |
| :--- | :--- | :--- |
| KB/Git đổi sang Dataset A vs B | Output giữ nguyên giống nhau (`knowledge_retrieved` chỉ ghi log) | Output & `context_hash` thay đổi đúng theo dữ liệu đã đối chiếu (`Black/Cotton/10` vs `White/Polyester/0`) |
| `shipping_fee = null` | Bị ép thành `0` trong CSV/DOCX parser | Giữ `UNKNOWN`, cấm tuyệt đối claim miễn phí vận chuyển |
| Biến thể White=0, Black=7 | Có nguy cơ hiển thị `7` từ tồn tổng | Dùng tồn biến thể White (`0`), chặn CTA mua ngay & chặn rò rỉ số `7` |
| `promotion_allowed = false / null / expired` | Chỉ kiểm tra boolean đơn giản | Kiểm tra 6 điều kiện `PromotionPolicy` trước và sau sinh nội dung |
| Yêu cầu `< 10 từ, không nhắc giá` | Mẫu B vẫn in giá hàng + phí giao | `ConstraintExtractor` + `OutputValidator` + LLM Retry đảm bảo `<= 9 từ`, 0 giá/tiền tệ |
| Vi phạm trên bộ CC1–CC5 vs Single-Prompt | — | **0** vi phạm (NEFER) vs **3** vi phạm (Single-Prompt Baseline) |
