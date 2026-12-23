# UI/UX REDIRECTION PLAN – NEFER AI CONTENT STUDIO

## Mục tiêu chuyển đổi
Chuyển đổi giao diện từ prototype 8 tab rời rạc thành **nền tảng AI SaaS hoàn chỉnh gồm 8 Workspace tích hợp**, hỗ trợ **Light/Dark Mode**, điều hướng responsive (mobile drawer + desktop rail) và liên thông trực tiếp với **Continuous Learning & Observability Engine**.

## Thứ tự ưu tiên triển khai
1. **P0 – Nền tảng dữ liệu & Backend (Persistence + Learning + Observability):**
   - Tạo SQLite store (`services/storage/nefer_db.py`) giữ toàn bộ Knowledge Base (có versioning), Research Scheduler state/history, Recommendations (có Approve/Reject), Execution Traces (kèm token/cost/latency/errors), Human Feedback và Custom Brands.
   - Tạo `services/intelligence/` triển khai 9 bước `DISCOVER → MEASURE`, 6 Agent Learning Profiles, đọc dữ liệu thật từ `global-ai-intelligence` + thu thập nguồn web an toàn (SSRF-protected) + tích hợp vào retrieval của Orchestrator.
   - Tạo `services/observability/tracker.py` ghi trace thực tế cho từng lần chạy Agent/Sub-Agent/Tool/Hub.
2. **P1 – Design System & Core Components (`apps/web/design-system.css`, `apps/web/components.js`):**
   - Biến token Light/Dark Mode, SVG icon library, modal/drawer, skeleton loaders, empty/error states, WCAG 2.2 AA (`:focus-visible`, ARIA roles, keyboard Tab/Esc).
3. **P2 – Tái cấu trúc 8 Workspace chính (`apps/web/index.html`, `apps/web/app.js`):**
   - `A. Overview Dashboard` (trả lời 3 câu hỏi vận hành từ dữ liệu thật, không KPI giả)
   - `B. AI Content Studio` (hợp nhất Product + Campaign + Content + Creative + Export thành workflow 10 bước liền mạch với tabs con sạch sẽ, không ép nhảy tab rời rạc)
   - `C. Agent Organization` (danh sách 6+ Agents + Drawer/Detail view đủ 11 trường thông tin, trạng thái thực tế)
   - `D. AI Intelligence Center` (8 sub-views: Market Overview, Latest Discoveries, AI Model Radar, Skills Radar, Competitor Radar, Agent Learning Progress, Improvement Recommendations với nút Approve/Reject/Research More, Research History)
   - `E. Skills Library` (tìm kiếm, lọc lĩnh vực, chi tiết skill, kiểm tra bảo mật, đề xuất cài đặt an toàn, rollback bản ghi đề xuất — không ghi đè `~/.gemini/config/skills/`)
   - `F. Knowledge Center` (10 danh mục tri thức, versioning, trạng thái xác minh, tìm kiếm & rollback version)
   - `G. Workflow & Automation` (trình xem pipeline 8 giai đoạn, logs chi tiết từng task, Research Scheduler Start/Pause/Run Now/Configure)
   - `H. Settings & Integrations` (quản lý AI Providers, Hub Bridge, Antigravity Bridge, MCP, GitHub status, Theme/Preferences, Data Management, tuyệt đối che secrets).
4. **P3 – Kiểm thử tự động & Trình duyệt thực tế:**
   - Giữ 100% 22 test hiện tại (`CC1`–`CC6`, exports, SSRF, benchmark), bổ sung đầy đủ AI Learning tests, Knowledge versioning/dedup tests, Recommendation approval tests, Observability trace tests, Scheduler tests và Browser UI verification trên Desktop + Mobile.
