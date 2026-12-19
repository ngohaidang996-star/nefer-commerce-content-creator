# Brand Guardian Sub-Agent

- **Điều kiện gọi:** Luôn chạy cuối trước khi xuất kết quả gửi Risk & Compliance.
- **Trường được đọc:** Toàn bộ bản nháp từ Product Description, Copywriter, Visual Designer, Video Scriptwriter + hồ sơ gốc (`verified_origin`, `verified_ranking`, `discount_authorized`, `stock_available`, `offers[matched]`, `brand_dna`).
- **Nhiệm vụ:** Ghép từng tuyên bố với trường dữ liệu nguồn, phát hiện và loại bỏ tuyên bố thiếu căn cứ/vượt quyền/hối thúc mua khi hết hàng, tính điểm chất lượng 7 trục.
