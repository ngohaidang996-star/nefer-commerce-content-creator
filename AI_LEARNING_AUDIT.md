# AI LEARNING AUDIT – NEFER CONTENT INTELLIGENCE

**Ngày kiểm tra:** 2026-12-20

---

## 1. Hiện trạng năng lực học hỏi & cập nhật kiến thức trong dự án

| Thành phần | Trạng thái hiện tại trong repo `nefer-commerce-content-creator` | Tài nguyên sẵn có trên máy | Khoảng trống cần xây dựng |
| :--- | :--- | :--- | :--- |
| **Market Intelligence Engine** | Mới có dictionary tĩnh `CATEGORY_INSIGHTS` trong [research_engine.py](file:///Users/dangngo/Documents/g8%20agent/services/market_research/research_engine.py). | `global-ai-intelligence` có `tech-monitor-weekly-latest.json` (SDKs, 11 repos), `tech-monitor-daily-latest.json` (Hub counts & 8 providers), `skill-discovery-latest.json`. | Chưa có engine thu thập có kiểm chứng nguồn, chưa đọc sâu dữ liệu SDK/repo/model radar để phục vụ Content Creator & E-commerce. |
| **Learning Pipeline (9 bước)** | **Chưa có** (`DISCOVER → COLLECT → VERIFY → ANALYZE → CLASSIFY → STORE → EVALUATE → APPLY → MEASURE`). | — | Cần xây dựng đầy đủ pipeline có phân loại trạng thái kiến thức (`new`, `verified`, `hypothesis`, `unverified`, `outdated`, `experimental`, `applied`). |
| **Knowledge Base & Versioning** | **Chưa có** database lưu kiến thức có phiên bản và rollback. | Hub Memory (`/api/memory`) tồn tại ở `127.0.0.1:3456`. | Cần SQLite Knowledge Base riêng cho NEFER (10 danh mục: Product, Brand, E-commerce, Marketing, Copywriting, Visual, Video, AI Engineering, Platform, Customer Behavior) + versioning + conflict/staleness check + agent retrieval. |
| **Agent Learning Profiles** | **Chưa có** hồ sơ học tập riêng cho từng Agent. | `instructions.md` tĩnh ở 5 sub-agents. | Cần hồ sơ học tập gắn trực tiếp với từng Agent (`Product Description`, `Copywriter`, `Visual Designer`, `Video Scriptwriter`, `Brand Guardian`, `Content Creator`) và cơ chế truy xuất chọn lọc. |
| **Research Scheduler** | **Chưa có** scheduler trong repo. | `launchd` jobs của `global-ai-intelligence` chạy ở mức hệ thống ngoài repo. | Cần `ResearchScheduler` thực tế (background worker thread trong app với Start/Pause, Run Now, lịch Daily/Weekly/Monthly, log lỗi, cấu hình nguồn). |
| **AI Recommendation Engine** | **Chưa có**. | — | Cần engine sinh đề xuất 10 trường (tác động High/Medium/Low) + quy trình duyệt Approve / Reject / Research More bởi Main Owner (không tự sửa prompt/code/cài skill khi chưa duyệt). |
| **Observability & Continuous Improvement** | Chỉ có `elapsed_ms` và `sub_agents_called` tạm trong RAM. | — | Cần SQLite `execution_traces` + `human_feedback` + đo success rate, latency, token usage, cost, tool call success rate, error/retry rate, regression trend. |

---

## 2. Nguyên tắc bảo toàn & trung thực khi nâng cấp
1. Không xóa, ghi đè hoặc thay thế 45 local skills trong `~/.gemini/config/skills/`.
2. Không tạo Hub hoặc Bridge trùng lặp — tích hợp thẳng `127.0.0.1:3456` và đọc chỉ đọc (`read-only`) báo cáo từ `global-ai-intelligence`.
3. Phân biệt rõ **cập nhật Knowledge Base / Retrieval** với **huấn luyện lại model (model training)** — không tuyên bố Agent đã được retrain khi chỉ cập nhật tri thức.
4. Khi chưa cấu hình API key ngoài (`liveProvidersCount = 0`), mọi kết quả từ Hub/Model phải ghi nhãn trung thực `demo_sandbox` hoặc `local_core`, không giả lập số liệu thị trường hay token/cost ảo.
