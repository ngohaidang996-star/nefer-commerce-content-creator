# TESTING & DEPLOYMENT & DEMO GUIDE

## 1. Chạy bộ kiểm thử tự động
```bash
python3 -m compileall -q agents sub_agents services integrations shared apps tests
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Bộ test bao gồm:
- `tests/unit/`: kiểm tra tính giá tất định, phát hiện sai lệch `delivered_vnd`, parser CSV, hàm lọc Brand Guardian.
- `tests/evaluation/`: toàn bộ `CC1`–`CC6` + 10 tình huống mở rộng (thiếu trường, đổi giá, đổi phí ship, hết hàng, đổi thương hiệu, đa nền tảng, Hub offline fallback, xuất xứ xác thực).
- `tests/integration/`: kiểm tra mọi endpoint Flask API và xuất file thực tế DOCX, PDF, CSV, JSON.
- `tests/regression/`: đối chiếu định lượng giữa NEFER Multi-Agent và Single-Prompt Baseline.

## 2. Khởi chạy Studio UI (Deployment Local)
```bash
python3 -m apps.api.app
# Mở trình duyệt tại http://127.0.0.1:8000
```

## 3. Kịch bản Demo 6 tình huống trước giảng viên
1. **DEMO 1 (Product to Complete Campaign):** Tại Dashboard, bấm **Chạy Demo này** ở thẻ `DEMO-1` -> xem Listing, A/B Ads, Multi-Platform (tab 4), Visual Brief & Video 15s (tab 5).
2. **DEMO 2 (Brand Personalization):** Vào **Campaign Studio**, bấm **So sánh 2 Thương hiệu (DEMO 2)** -> xem cùng sản phẩm `O1` với `Nefer Minimalist Studio` vs `Nefer GenZ Pop`.
3. **DEMO 3 (Multi-Platform):** Bấm `DEMO-3` ở Dashboard -> xem cấu trúc khác biệt hoàn toàn giữa TikTok, Facebook, Instagram, Shopee, Lazada, Email cho `O7`.
4. **DEMO 4 (Intelligent Compliance):** Bấm `DEMO-4` -> mở tab **Quality & Compliance** để xem Brand Guardian chặn xuất xứ Nhật Bản, nhãn #1, voucher 30% kèm câu thay thế.
5. **DEMO 5 (AI Collaboration):** Mở tab **AI Organization** sau khi chạy bất kỳ ca nào -> xem 5 Sub-Agents, Skills được chọn và Hub Bridge routing (`live` hoặc `demo_sandbox`).
6. **DEMO 6 (Real-Time Product Change):** Vào **Product Workspace**, bấm **Đặt tồn kho = 0** hoặc **Tăng giá +30.000đ & chạy lại** -> xác nhận Agent cập nhật ngay giá mới và loại lời mời mua khi hết hàng.
