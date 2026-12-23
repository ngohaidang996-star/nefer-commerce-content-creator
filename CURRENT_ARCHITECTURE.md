# CURRENT ARCHITECTURE – NEFER AI CONTENT STUDIO

**Branch hiện tại:** `feature/content-creator-studio` (PR #1 chờ Main Owner duyệt vào `main`).

## 1. Tech Stack thực tế
- **Backend:** Python `3.12.5`, Flask `3.1.3`, `python-docx 1.2.0`, `Pillow >=13.0.0` (CI) / `12.2.0` (local), `sqlite3` (stdlib).
- **Frontend:** HTML5 + CSS3 + Vanilla ES JavaScript phục vụ trực tiếp qua Flask (`/static/*`), không yêu cầu build step Node/Vite phức tạp.
- **Testing & CI:** `unittest` / `pytest` (22 tests hiện có đều PASS), Ruff lint, secret pattern scan, `pip-audit` trên GitHub Actions.

## 2. Cấu trúc Module hiện tại
- `agents/content_creator/`: `agent.py`, `orchestrator.py`, `schemas.py`, `state.py`, `baseline.py`, `instructions.md`.
- `sub_agents/`: 5 sub-agents (`product_description`, `copywriter`, `visual_designer`, `video_scriptwriter`, `brand_guardian`).
- `services/`: `product_data`, `brand_management`, `market_research`, `content_optimization`, `asset_generation`, `compliance`.
- `integrations/`:
  - `ai_collaboration_hub/client.py`: kết nối `http://127.0.0.1:3456/api/bridge/*` bằng token tại `~/.gemini/ai-collab-bridge.token`.
  - `antigravity_hub_bridge/router.py`: điều phối model theo vai trò.
  - `global_ai_intelligence/connector.py`: đọc `reports/` & `config/` của `global-ai-intelligence` (chỉ đọc).
  - `mcp/director_contract.py`: đóng gói handoff sang `Risk & Compliance` / `Nefer Director`.
- `skills/registry.py`: kiểm kê 45 local skills + chọn lọc 7 domain skills.
- `shared/`: `schemas/contracts.py`, `prompts/templates.py`, `utilities/exporters.py`.
- `apps/`: `api/app.py` (REST API) và `web/` (SPA 8 màn hình).
- `tests/`: `unit/`, `evaluation/`, `integration/`, `regression/`.

## 3. Điểm nghẽn kiến trúc cần mở rộng
1. Thiếu tầng **Database Persistence (`services/storage/`)** cho Knowledge Base, Execution Traces, Recommendations, Scheduler Jobs, Brand DNA tùy chỉnh và Human Feedback.
2. Thiếu **Continuous Learning & Intelligence Package (`services/intelligence/`)** nối giữa `global-ai-intelligence` + nguồn web hợp lệ + Hub Bridge + Knowledge Retrieval của 6 Agents.
3. Thiếu **Observability Service (`services/observability/`)** để ghi nhận trace đầy đủ mọi lần chạy Agent/Tool và hiển thị xu hướng chất lượng thực tế.
