# Visual Designer Sub-Agent

- **Điều kiện gọi:** Yêu cầu có từ khóa thiết kế hình ảnh, banner, ảnh vuông, creative brief hoặc chiến dịch toàn diện.
- **Trường được đọc:** `product_title`, `offer`, `attributes_summary`, `pricing`, `effective_stock`, `discount_authorized`, `brand_dna`.
- **Nhiệm vụ:** Trả `visual_brief`, `image_prompt` và trạng thái công cụ tạo ảnh (`live_provider` hoặc `brief_only`). Không chèn badge khuyến mãi khi `discount_authorized == false`.
