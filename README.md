# NEFER AI CONTENT STUDIO (`nefer-commerce-content-creator`)

> **NEFER CONTENT INTELLIGENCE** — AI-powered E-commerce Content Intelligence & Creative Production Agent for the **Nefer Commerce** multi-agent ecosystem.

## Tổng quan
**NEFER AI CONTENT STUDIO** biến dữ liệu sản phẩm và marketing brief thành bộ nội dung thương mại điện tử đa nền tảng hoàn chỉnh, được kiểm chứng nguồn dữ liệu từng tuyên bố và rà soát tuân thủ trước khi bàn giao cho **Risk & Compliance** và **Nefer Director**.

### Điểm khác biệt cốt lõi
- **5 Sub-Agents chuyên môn:** `Product Description`, `Copywriter` (A/B + Multi-Platform), `Visual Designer`, `Video Scriptwriter`, `Brand Guardian`.
- **Zero-Hallucination Claim Ledger:** Mọi tuyên bố thực tế (giá, phí giao, biến thể, xuất xứ, xếp hạng, khuyến mãi) đều gắn trường nguồn dữ liệu (`evidence`). Tuyên bố thiếu căn cứ bị chặn kèm câu thay thế.
- **Deterministic Commerce Guard:** Cộng giá hàng + phí giao theo vùng nhận (`delivered_vnd = item_vnd + shipping_vnd`) và khóa lời kêu gọi mua ngay khi `stock == 0` bằng hàm tất định.
- **Brand DNA Memory & Multi-Platform Adaptation:** Cá nhân hóa theo thương hiệu và điều chỉnh cấu trúc thực sự cho TikTok, Facebook, Instagram, YouTube, Shopee, Lazada, Website, Email.
- **AI Collaboration Hub Integration:** Tận dụng `antigravity-hub-bridge` (`127.0.0.1:3456`) và hệ thống Skills hiện có, minh bạch giữa chế độ `live` và `demo_sandbox`.
- **8-Screen AI Content Studio UI:** Giao diện trực quan phục vụ trình diễn và vận hành thực tế (Dashboard, Product Workspace, Campaign Studio, AI Content Studio, Creative Studio, AI Organization, Quality & Compliance, Export Center).

---

## Cấu trúc dự án

```text
nefer-commerce-content-creator/
├── .github/                  # CODEOWNERS, PR/Issue templates, GitHub Actions CI
├── agents/content_creator/   # Orchestrator chính (NEFER CONTENT INTELLIGENCE)
├── sub_agents/               # 5 sub-agents bắt buộc
├── services/                 # Market research, product data, brand DNA, optimization, assets, compliance
├── integrations/             # Adapter cho AI Collaboration Hub, Bridge, Global AI Intelligence, MCP
├── skills/                   # Domain skills nội bộ của Content Creator
├── shared/                   # Schemas, prompts, utilities (DOCX/PDF/CSV/JSON exporters)
├── apps/
│   ├── api/                  # Flask REST API
│   └── web/                  # NEFER AI CONTENT STUDIO (8 màn hình)
├── tests/                    # unit, integration, evaluation (CC1-CC6 + mở rộng), regression
├── examples/                 # Sản phẩm mẫu, brief mẫu, đầu ra mẫu
├── docs/                     # Tài liệu kiến trúc, data contract, API, testing, deployment
└── reports/                  # Báo cáo benchmark & đánh giá
```

---

## Chạy nhanh (Quick Start)

```bash
# 1. Cài đặt dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Chạy toàn bộ bộ kiểm thử (unit + integration + CC1-CC6 evaluation)
python3 -m unittest discover -s tests -p "test_*.py" -v

# 3. Khởi động NEFER AI CONTENT STUDIO (API + Web UI tại http://127.0.0.1:8000)
python3 -m apps.api.app
```

---

## Quy trình cộng tác & Bảo vệ nhánh `main`
- **Main Owner:** `@ngohaidang996-star`
- Mọi đóng góp từ thành viên phải đi qua nhánh `feature/*`, `fix/*`, hoặc `docs/*` và mở Pull Request.
- Không push trực tiếp vào `main`. Không tự động merge PR khi chưa đạt kiểm tra CI và chưa được Main Owner phê duyệt.
- Xem chi tiết tại [CONTRIBUTING.md](CONTRIBUTING.md) và [GITHUB_COLLABORATION_GUIDE.md](GITHUB_COLLABORATION_GUIDE.md).

---

## Kiến trúc LangGraph + CrewAI + Chroma RAG + HITL (`src/`)
- **Điều phối chính:** `src/graph.py` (`StateGraph`, `SqliteSaver` theo `thread_id`, `recursion_limit`, tóm tắt hội thoại dài).
- **Nhánh `complex`:** `src/crew/` (CrewAI 3 vai tuần tự: Nghiên cứu → Biên soạn → Kiểm duyệt, đầu ra Pydantic, `memory=False`, `max_iter=3`, `CREWAI_DISABLE_TELEMETRY=true`).
- **RAG:** `src/rag/chroma_store.py` (Chroma persistent local, chunk 500–800 token, top 4–5 đoạn có trích nguồn, embedding cục bộ offline không gửi dữ liệu ra ngoài, lọc prompt injection).
- **Duyệt hành động (HITL):** `interrupt()` + `Command(resume=True/False)` trước mọi hành động gửi/xóa/ghi.
- **API mới (opt-in):** `POST /api/langgraph/turn` và `POST /api/langgraph/resume`.
- **Quan sát (Observability):** `src/observability.py` ghi JSONL trace mỗi lượt (`logs/langgraph_traces.jsonl`) và tự kết nối Langfuse khi có `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY`.
- **Kiểm thử so sánh:** xem [LANGGRAPH_CREWAI_UPGRADE_REPORT.md](LANGGRAPH_CREWAI_UPGRADE_REPORT.md).

```bash
# Chạy toàn bộ bộ kiểm thử LangGraph + CrewAI + RAG + HITL trong .venv
.venv/bin/python tests/test_langgraph_upgraded.py
```
