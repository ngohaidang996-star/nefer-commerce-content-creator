# PROJECT OVERVIEW – NEFER CONTENT CREATOR

**NEFER AI CONTENT STUDIO** (`NEFER CONTENT INTELLIGENCE`) là module sáng tạo nội dung thương mại điện tử chuyên sâu thuộc hệ sinh thái **Nefer Commerce** (gồm 10 agent chính, trong đó 4 bộ phận chuyên môn là Customer Service, Product Analyst, Marketing và Content Creator).

## Vai trò trong luồng vận hành
1. Nhận dữ liệu sản phẩm đã xác minh từ danh mục (`offer_id`, `offers[]`, `stock_available`, thuộc tính theo ngành) và yêu cầu từ **Marketing** / người dùng.
2. Điều phối có điều kiện 5 Sub-Agents (`Product Description`, `Copywriter`, `Visual Designer`, `Video Scriptwriter`, `Brand Guardian`).
3. Tự rà soát mọi tuyên bố với nguồn dữ liệu, tính tổng tiền giao tất định và chặn nội dung sai/vượt quyền/hối thúc mua khi hết hàng.
4. Bàn giao cho **Risk & Compliance** (hoặc **Order Manager** khi tồn kho bằng 0) và báo cáo về **Nefer Director**. Không tự động đăng bài lên sàn thật khi chưa được người có quyền duyệt.
