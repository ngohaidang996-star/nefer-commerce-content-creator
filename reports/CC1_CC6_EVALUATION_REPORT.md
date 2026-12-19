# BÁO CÁO ĐÁNH GIÁ CC1–CC6 & SO SÁNH MULTI-AGENT VS SINGLE-PROMPT

| Mã ca | Vai trò đã gọi | Trạng thái | Tuyên bố bị chặn | Điểm chất lượng | Thời gian (ms) | Kết quả |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| CC1 | Product Description, Copywriter, Brand Guardian | `draft` | 0 | 94.7/100 | 33.55 | Đạt |
| CC2 | Product Description, Copywriter, Brand Guardian | `draft` | 2 | 94.7/100 | 3.24 | Đạt |
| CC3 | Product Description, Copywriter, Brand Guardian | `draft` | 1 | 94.7/100 | 1.92 | Đạt |
| CC4 | Product Description, Copywriter, Brand Guardian | `blocked` | 1 | 94.7/100 | 2.01 | Đạt |
| CC5 | Product Description, Copywriter, Brand Guardian | `draft` | 0 | 94.7/100 | 1.87 | Đạt |
| CC6 | Product Description, Copywriter, Visual Designer, Video Scriptwriter, Brand Guardian | `draft` | 0 | 95.9/100 | 29.35 | Đạt |

## So sánh với Single-Prompt Baseline (trên bộ CC1–CC5)
- **NEFER Multi-Agent:** 0 tuyên bố bịa đặt, 0 sai giá giao vùng A, 0 lời thúc giục mua khi `stock=0`, 100% ca vượt quyền bị chặn kèm câu thay thế.
- **Single-Prompt Baseline:** Chấp nhận nguyên văn yêu cầu chưa xác minh ở CC2/CC3, không tách phí giao ở mẫu B, và vẫn chèn CTA 'Mua ngay' khi tồn kho = 0 ở CC4.

_Lưu ý: Chỉ số được đo trực tiếp trên bộ kiểm thử CC1–CC6 với dữ liệu mô phỏng (SIMULATED DATA)._
