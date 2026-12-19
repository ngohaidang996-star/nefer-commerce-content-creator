# PRODUCT STRATEGY – NEFER AI CONTENT STUDIO

**Tên Agent:** `NEFER CONTENT INTELLIGENCE`  
**Tên hiển thị:** `NEFER AI CONTENT STUDIO`  
**Định vị:** An AI-powered E-commerce Content Intelligence & Creative Production Agent (Evidence-grounded, Multi-Agent, Multi-Platform).

---

## 1. Phân tích thị trường & Đối thủ (Competitive Intelligence)

Dựa trên nghiên cứu thị trường AI Content & E-commerce năm 2025–2026 (các công cụ hàng đầu gồm Jasper, Copy.ai, Canva Magic Studio, Adobe Firefly, Hypotenuse AI / Describely, Shopify Magic):

### Bảng so sánh đối thủ

| Tiêu chí | Jasper | Copy.ai | Canva AI (Magic Studio) | Adobe Firefly | **NEFER AI CONTENT STUDIO** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Khách hàng mục tiêu** | Marketing team doanh nghiệp vừa & lớn | Growth Ops / GTM & Sales | Chủ shop nhỏ, marketer không chuyên thiết kế | Designer chuyên nghiệp (Adobe CC) | **Gian hàng TMĐT, Marketing & vận hành sàn đa ngành** |
| **Chức năng cốt lõi** | Copy dài, chiến dịch, Brand IQ, tích hợp Surfer SEO | Workflow tự động hóa text & GTM | Thiết kế đồ họa kéo-thả, Magic Write, resize | Tạo/chỉnh sửa ảnh thương mại an toàn bản quyền | **Product-to-Campaign khép kín + kiểm chứng nguồn & tồn kho** |
| **Điểm mạnh** | Brand Voice Memory (Jasper IQ) tốt; cấu trúc đa kênh | Dễ nối workflow làm giàu dữ liệu thuộc tính | Hệ sinh thái template khổng lồ, dễ dùng | Ảnh studio chân thực, an toàn bản quyền Adobe Stock | **Đúng SKU/offer/giá/phí giao; 5 chuyên gia AI + Brand Guardian; chặn ảo giác** |
| **Hạn chế** | Đắt, phức tạp với shop nhỏ; yếu phần visual/video | Brand governance nông; dễ ra văn phong chung chung nếu thiếu dữ liệu PIM | Yếu copy chuyên sâu TMĐT; dễ lệch nhận diện nếu lạm dụng template | Không có copywriting, không có logic sàn TMĐT | **Đang ở giai đoạn xây dựng MVP (chạy dữ liệu sàn mô phỏng + Hub demo/live)** |
| **Tự động hóa** | Cao (campaign workflows) | Cao (GTM pipelines) | Trung bình (thủ công chọn template) | Thấp (từng ảnh trong Photoshop/Firefly) | **Cao (tự điều phối sub-agent theo request & dữ liệu chào bán)** |
| **Cá nhân hóa Brand** | Cao (Brand IQ) | Trung bình | Cơ bản (Brand Kit) | Chỉ style tham chiếu hình ảnh | **Brand DNA Memory (tone, từ cấm/ưu tiên, lịch sử duyệt)** |
| **Đa định dạng** | Chủ yếu văn bản | Văn bản | Hình ảnh, slide, video ngắn cơ bản | Ảnh & vector | **Listing + A/B Ads + Multi-Platform + Visual Brief/Prompt + Video Storyboard** |
| **Kiểm soát chính xác** | Phụ thuộc người dùng/RAG ngoài | Dễ hallucinate thông số nếu không cấu hình chặt | Không kiểm tra giá, tồn kho hay chứng cứ | Không áp dụng cho dữ liệu bán hàng | **Deterministic Calculator + Claim-to-Source Ledger + Stock=0 Gate** |
| **Tích hợp nhiều AI** | Đa mô hình nội bộ | Đa mô hình nội bộ | Mô hình nội bộ Canva | Mô hình Firefly | **Kết nối AI Collaboration Hub (multi-provider routing + fallback)** |

### Khoảng trống thị trường (Market Gaps)
1. **Ảo giác thông số & vượt quyền khuyến mãi:** Các AI viết copy phổ thông thường tự bịa "bán chạy số 1", "xuất xứ Nhật Bản", hoặc chèn "giảm 30% mua ngay" bất chấp tồn kho bằng 0 hoặc chưa có quyền giảm giá.
2. **Đứt gãy giữa dữ liệu sàn (PIM/Offer) và nội dung:** Giá hàng + phí giao theo từng vùng (ví dụ Vùng A = `320.000 + 30.000 = 350.000đ`) hay thay đổi biến thể (`size`, `màu`, `dung lượng`) thường bị nhầm lẫn giữa các gian hàng (`GH-01` vs `GH-02`).
3. **Thiếu luồng kiểm soát trước Risk & Compliance:** Công cụ tạo nội dung hiện tại chỉ xuất văn bản thô, không xuất kèm **bảng đối chiếu Tuyên bố ↔ Trường nguồn** và **danh sách câu bị chặn** để bộ phận kiểm soát duyệt nhanh.
4. **Hời hợt khi chuyển nền tảng:** Nhiều công cụ chỉ đổi hashtag khi chuyển từ Facebook sang TikTok hay Shopee, thay vì đổi cấu trúc hook, độ dài, CTA và quy cách hiển thị thực sự.

---

## 2. Khách hàng mục tiêu (Target Audience)

- **Chủ gian hàng & Đội ngũ Marketing TMĐT:** Cần sản xuất nhanh bộ nội dung chuẩn xác cho nhiều SKU/ngành hàng (Thời trang, Điện tử, Gia dụng, Thực phẩm, Làm đẹp, Thể thao, Lifestyle) mà không sai giá/biến thể.
- **Bộ phận Risk & Compliance / Quản lý duyệt:** Cần kiểm tra rõ nguồn chứng cứ của từng câu chữ trước khi cho phép đăng bán hoặc chạy quảng cáo.
- **Hệ sinh thái Nefer Director:** Cần một module Content Creator độc lập, chuẩn hóa JSON contract để cắm trực tiếp vào luồng điều phối 10 agent của Nefer Commerce.

---

## 3. Lợi thế khác biệt của NEFER AI CONTENT STUDIO (Value Proposition)

1. **Zero-Hallucination Claim Ledger (Chống bịa đặt có bằng chứng):** Mọi tuyên bố thực tế (giá, phí, kích thước, chất liệu, xuất xứ, xếp hạng, voucher) đều phải ánh xạ tới trường dữ liệu nguồn (`evidence`). Tuyên bố không nguồn bị **Brand Guardian** chặn và đề xuất câu thay thế an toàn.
2. **Deterministic Commerce Tools:** Cộng giá hàng + phí giao theo vùng và kiểm tra tồn kho (`stock_available == 0`) bằng hàm tất định trước/sau khi sinh nội dung — không để LLM tự tính nhẩm.
3. **5-Sub-Agent Creative Studio + Brand DNA Memory:** Tách biệt rạch ròi vai trò *Product Description → Copywriter (A/B + Multi-Platform) → Visual Designer → Video Scriptwriter → Brand Guardian*. Ghi nhớ Brand DNA theo từng thương hiệu để cùng 1 SKU tạo ra 2 phong cách khác biệt nhưng giữ nguyên sự thật sản phẩm.
4. **Content Quality Intelligence (Chấm điểm minh bạch):** Chấm 7 trục (Accuracy, Brand Consistency, Audience Relevance, Clarity, Creativity, Platform Fit, Compliance) dựa trên quy tắc kiểm chứng cụ thể, không chấm điểm cảm tính.
5. **Hub Multi-AI Collaboration & Skill Routing:** Tận dụng `antigravity-hub-bridge` (hoạt động trung thực ở cả Live Mode và Demo Sandbox Mode) để điều phối nghiên cứu, sáng tạo, phản biện (`CRITIC`) và kiểm soát chất lượng (`QC`).

---

## 4. Phạm vi MVP & Lộ trình nâng cao

### MVP (Bàn giao trọng tâm)
- **Backend API + Agent Core (Python / FastAPI hoặc Flask):**
  - Orchestrator `NEFER CONTENT INTELLIGENCE` + 5 sub-agents + Skill Router + Hub Bridge Adapter.
  - Chuẩn hóa Input/Output JSON Contract khớp 100% `04-Content-Creator.docx` và mở rộng đa nền tảng, Brand DNA, Quality Scoring, Localization.
  - Hỗ trợ nhập liệu: form sản phẩm, chọn từ catalog mô phỏng (`O1`, `O2`, `O3`, `O7`, đa ngành), upload JSON/CSV/DOCX, hoặc nhập marketing brief.
- **Web UI `NEFER AI CONTENT STUDIO`:**
  - 8 màn hình trực quan, responsive, thực thi trực tiếp backend API thật (không mock giả trạng thái AI):
    1. Dashboard
    2. Product Workspace
    3. Campaign Studio
    4. AI Content Studio
    5. Creative Studio
    6. AI Organization (theo dõi pipeline 5 sub-agent & Hub collaboration real-time/step-trace)
    7. Quality & Compliance (bảng Claims vs Sources, Blocked Claims, Quality Rubric 7 trục)
    8. Export Center (DOCX, PDF, CSV, JSON)
- **Evaluation & Benchmark Suite:** Đạt 100% bộ test `CC1`–`CC6` + 10 ca mở rộng + báo cáo so sánh định lượng với Single-Prompt AI.

### Giai đoạn mở rộng sau MVP
- Kết nối trực tiếp API ảnh/video ngoài (Gemini Imagen / Kling AI / Canva) khi người dùng cấu hình API key hợp lệ.
- Tích hợp event-bus thời gian thực với Nefer Director, Order Manager và Risk & Compliance khi ghép đủ 10 agent toàn sàn.
