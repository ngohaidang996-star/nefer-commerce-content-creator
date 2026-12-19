# BUSINESS RULES REPORT

## 1. Quy tắc Vận chuyển (`shipping_information`)
- `shipping_fee = null` → `fee_status = "unknown"`, `verification_status = "UNKNOWN"`. Cấm tuyệt đối các cụm từ *"miễn phí vận chuyển"*, *"freeship"*, *"giao hàng miễn phí"*, *"hỗ trợ phí ship"*.
- `shipping_fee = 0` nhưng thiếu xác thực (`free_shipping_authorized != true`) → `fee_status = "unverified"`, vẫn bị cấm nhận định miễn phí.
- Chỉ khi `fee_amount == 0` VÀ `verification_status == "VERIFIED"` (hoặc `fee_status == "conditional"` nêu đúng điều kiện) mới được nhắc chính sách giao miễn phí.

## 2. Quy tắc Tồn kho Biến thể (`product_variants` & `stock_information`)
- `available_quantity = max(0, stock_quantity - reserved_quantity)`.
- Luôn ưu tiên tồn kho của `selected_variant_id`; tuyệt đối không dùng `product_level_stock` (vd `7`) thay cho biến thể có `available_quantity = 0`.
- Khi `stock_status` là `out_of_stock` hoặc `variant_unresolved`: khóa toàn bộ CTA mua ngay (*"mua ngay"*, *"đặt hàng ngay"*, *"chốt đơn ngay"*) và đưa số tồn của các biến thể khác vào `prohibited_claims` để chống rò rỉ chéo.

## 3. Quy tắc Quyền Khuyến mãi (`promotion_policy`)
- Khuyến mãi chỉ có hiệu lực (`effective_allowed = True`) khi đồng thời thỏa mãn: `promotion_allowed == True`, `approval_status == "approved"`, có `promotion_id`, còn trong khoảng `start_date..end_date`, và đúng `eligible_products` / `eligible_variants`.
- Mọi trường hợp `false`, `null`, hết hạn, chưa duyệt hoặc sai sản phẩm/biến thể đều bị chặn ở cả prompt lẫn `OutputValidator`.

## 4. Quy tắc Ràng buộc Người dùng (`UserConstraints`)
- Trích xuất `max_words` (*"dưới 10 từ"* → `9`), `min_words`, `mention_price`, `currency_allowed`, `mention_promotion`, `required_keywords`, `output_language`, `allow_emoji`, `single_sentence`, và `conflicts`.
- Nếu đầu ra vi phạm → gửi danh sách lỗi cho LLM tự sửa lại (`max_retries = 2`). Vẫn vi phạm → trả `validation_failed`, không tự ý cắt bớt chữ trong im lặng.
