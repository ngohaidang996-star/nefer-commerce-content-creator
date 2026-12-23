# NEXT IMPROVEMENT ROADMAP – NEFER AI CONTENT STUDIO

## Giai đoạn 1 — Kích hoạt Live Multi-Model & Live Image Generation (Ngắn hạn)
- Cấu hình API keys trong Hub Settings hoặc `.env` (ngoài Git) cho Gemini / Anthropic / OpenAI để nâng Hub từ `demo_sandbox` sang `live` và kích hoạt sinh ảnh sản phẩm trực tiếp trong Creative Studio.
- Đo lường và so sánh token usage, cost per task, và Quality Score giữa chế độ `local_core` và `live_llm`.

## Giai đoạn 2 — Semantic Retrieval & Automated Skill Staging
- Nâng cấp `retrieve_knowledge_for_agent()` lên SQLite FTS5 + vector embeddings nhẹ cho tiếng Việt.
- Tích hợp quy trình audit bảo mật tự động đối với các repo trong `watchedRepositories` (như `coreyhaines31/marketingskills`) vào sandbox staging trước khi Main Owner phê duyệt.

## Giai đoạn 3 — Tích hợp toàn sàn Nefer Commerce (10 Agents)
- Kết nối event-bus thời gian thực với **Nefer Director**, **Marketing**, **Order Manager** (tự động khóa/cập nhật nội dung ngay khi `stock` về 0) và **Risk & Compliance** (luồng duyệt đăng bài trực tiếp trên UI).
