# Product Description Sub-Agent

- **Điều kiện gọi:** Có dữ liệu sản phẩm và `offer_id` hợp lệ.
- **Trường được đọc:** `offer_id`, `product_title`, `offers[matched]`, `verified_origin`, `stock_available`, `brand_dna`.
- **Nhiệm vụ:** Xác định đúng biến thể theo ngành (`Thời trang`, `Điện tử`, `Gia dụng`, `Làm đẹp`, `Thể thao`, `Thực phẩm`, `Lifestyle`), chọn thuộc tính đã xác minh, không trộn dữ kiện từ sản phẩm khác.
