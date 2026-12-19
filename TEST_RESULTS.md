# TEST RESULTS – NEFER AI CONTENT STUDIO

**Lần chạy xác minh cuối:** 2026-12-20  
**Lệnh kiểm thử:** `python3 -m unittest discover -s tests -p "test_*.py" -v`

---

## 1. Automated Tests Summary
- **Tổng số test cases:** **25/25 PASS** (`OK`)
  - **Evaluation (`CC1`–`CC6` + 8 ca mở rộng):** 14/14 PASS ([test_cc_handbook_and_extended.py](file:///Users/dangngo/Documents/g8%20agent/tests/evaluation/test_cc_handbook_and_extended.py)).
  - **API, Exports, URL SSRF, Re-audit & Benchmark:** 4/4 PASS ([test_api_and_exports.py](file:///Users/dangngo/Documents/g8%20agent/tests/integration/test_api_and_exports.py)).
  - **Continuous AI Learning, KB Versioning/Dedup/Conflict/Rollback, Recommendations, Scheduler & Observability:** 3/3 PASS ([test_learning_and_observability.py](file:///Users/dangngo/Documents/g8%20agent/tests/integration/test_learning_and_observability.py)).
  - **Regression Benchmark (NEFER Multi-Agent vs Single-Prompt):** 1/1 PASS (`0` vi phạm NEFER vs `3` vi phạm Single-Prompt) ([test_benchmark_vs_single_prompt.py](file:///Users/dangngo/Documents/g8%20agent/tests/regression/test_benchmark_vs_single_prompt.py)).
  - **Unit Tests (Pricing, Mismatch, CSV Parser, Sanitizer):** 4/4 PASS ([test_product_and_compliance.py](file:///Users/dangngo/Documents/g8%20agent/tests/unit/test_product_and_compliance.py)).

## 2. Live Browser UI/UX Verification (`http://127.0.0.1:8000`)
- **Console errors:** 0 | **Failed network requests:** 0 | **Broken images:** 0.
- **Desktop (`1114×962`) & Mobile (`390×844`):** Light/Dark mode hoạt động mượt mà; toàn bộ 8 workspace, modal Agent detail, Benchmark CC1–CC6 (`100%` đạt), Mobile navigation drawer (`0` horizontal overflow) đều đã được kiểm chứng trực tiếp.
- **Bug phát hiện trong lúc test và đã sửa ngay:**
  1. Lỗi `database is locked` do mở connection SQLite lồng nhau khi seed KB & ghi feedback → đã tách transaction và bật WAL + `busy_timeout=5000`.
  2. Lỗi `vNone` ở SDK version do đọc sai tên khóa trong `tech-monitor-weekly-latest.json` (`version`/`source` thay vì `latest`/`url`) → đã sửa và xác minh hiển thị đúng `1.32.2`, `1.22.0`, `3.11.1`, `7.77.0`...
  3. Tràn bảng Knowledge Center ở viewport 1114px → đã thêm `overflow-wrap: anywhere` để hiển thị trọn vẹn cột `Agents` và nút `Thao tác`.
