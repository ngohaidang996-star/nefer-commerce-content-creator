# PRODUCT REQUIREMENTS – NEFER AI CONTENT STUDIO

## Yêu cầu chức năng cốt lõi
1. **Đa ngành hàng:** Hỗ trợ Thời trang, Điện tử, Gia dụng, Làm đẹp, Thể thao, Thực phẩm, Lifestyle; tách biệt thuộc tính từng mã chào bán (`offer_id`).
2. **5 Sub-Agents bắt buộc:** Product Description, Copywriter (A/B + Multi-Platform), Visual Designer, Video Scriptwriter, Brand Guardian.
3. **Kiểm chứng nguồn & Anti-Hallucination:** 0 tuyên bố bịa đặt về xuất xứ, xếp hạng, voucher, review giả; 0 sai giá/phí giao; 0 lời mời mua khi `stock == 0`.
4. **Brand DNA Memory:** Lưu trữ và áp dụng tone of voice, từ vựng ưu tiên, từ cấm theo từng thương hiệu.
5. **AI Collaboration Hub Integration:** Dùng `antigravity-hub-bridge` (`127.0.0.1:3456`) với cơ chế fallback tự động và phân biệt rõ `live` vs `demo_sandbox`.
6. **8-Screen Studio UI + Export Center:** Dashboard, Product Workspace, Campaign Studio, AI Content Studio, Creative Studio, AI Organization, Quality & Compliance, Export Center (DOCX, PDF, CSV, JSON).
