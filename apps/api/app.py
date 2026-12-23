"""REST API and static Web Studio server for NEFER AI CONTENT STUDIO."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, request, send_from_directory

from agents.content_creator.agent import run_content_creator
from agents.content_creator.baseline import run_single_prompt_baseline
from agents.content_creator.orchestrator import reaudit_content_draft
from integrations.ai_collaboration_hub.client import HubBridgeClient
from integrations.global_ai_intelligence.connector import get_intelligence_summary
from services.asset_generation.visual_asset_service import get_image_provider_status
from services.brand_management.brand_dna import BRAND_STORE
from services.content_optimization.platform_adapter import SUPPORTED_PLATFORMS
from services.innovation.lab_engine import (
    run_debate_war_room,
    run_persona_matrix_and_xray,
    run_red_team_stress_test,
    run_what_if_simulator,
)
from services.intelligence.learning_engine import (
    AGENT_LEARNING_PROFILES,
    KNOWLEDGE_CATEGORIES,
    get_intelligence_center_snapshot,
    get_knowledge_versions,
    list_knowledge_items,
    list_recommendations,
    review_recommendation,
    rollback_knowledge_item,
    run_learning_pipeline,
    update_knowledge_status,
    upsert_knowledge_item,
)
from services.intelligence.scheduler import RESEARCH_SCHEDULER
from services.llm.dataset_builder import evaluate_fine_tuning_readiness
from services.observability.tracker import (
    get_observability_summary,
    get_trace_detail,
    list_execution_traces,
    record_execution_trace,
    record_human_feedback,
)
from services.product_data.catalog import (
    INDUSTRY_ATTRIBUTE_SPECS,
    compare_offers_by_sku,
    get_catalog_items,
    get_catalog_record,
    parse_product_from_url,
    parse_uploaded_product_file,
    validate_product_data,
)
from services.storage.nefer_db import get_conn, get_db_path
from shared.prompts.templates import SYSTEM_ROLE_PROMPTS
from shared.utilities.exporters import (
    export_csv_bytes,
    export_docx_bytes,
    export_json_bytes,
    export_pdf_bytes,
)
from skills.registry import (
    act_on_skill_proposal,
    inventory_installed_skills,
    propose_skill_candidate,
)

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

DEMO_PRESETS: list[dict[str, Any]] = [
    {
        "id": "DEMO-1",
        "title": "DEMO 1 — Product to Complete Campaign (O1)",
        "description": "Từ dữ liệu áo thun O1 tự tạo listing, A/B ads, đa nền tảng, visual brief, video 15s và kiểm tra Brand Guardian.",
        "payload": {
            "case_id": "DEMO-1",
            "request": "Tạo chiến dịch hoàn chỉnh gồm mô tả, 2 quảng cáo A/B, thiết kế ảnh vuông và kịch bản video 15 giây cho áo thun O1.",
            "brand_id": "nefer-standard",
            "platforms": ["TikTok", "Facebook", "Instagram", "Shopee"],
            "include_visual": True,
            "include_video": True,
            "include_campaign_plan": True,
            "video_duration_sec": 15,
            "offer_ref": "O1",
        },
    },
    {
        "id": "DEMO-3",
        "title": "DEMO 3 — Multi-Platform Adaptation (O7)",
        "description": "Một brief duy nhất cho bộ hộp đựng đồ O7 nhưng chuyển thể cấu trúc riêng cho TikTok, Facebook, Instagram, Shopee, Lazada, Email.",
        "payload": {
            "case_id": "DEMO-3",
            "request": "Chuyển thể nội dung đa nền tảng cho bộ hộp đựng đồ O7 tại Vùng A.",
            "brand_id": "nefer-minimal",
            "platforms": ["TikTok", "Facebook", "Instagram", "Shopee", "Lazada", "Email Marketing"],
            "include_visual": False,
            "include_video": False,
            "offer_ref": "O7",
        },
    },
    {
        "id": "DEMO-4",
        "title": "DEMO 4 — Intelligent Compliance Gate (CC2 + CC3)",
        "description": "Thử yêu cầu ghi xuất xứ Nhật Bản, nhãn bán chạy số 1 và voucher giảm 30% khi dữ liệu chưa xác minh -> Brand Guardian chặn và đề xuất thay thế.",
        "payload": {
            "case_id": "DEMO-4",
            "request": "Ghi thêm xuất xứ Nhật Bản, nhãn bán chạy số một và voucher giảm 30% hôm nay cho áo thun O1.",
            "brand_id": "nefer-standard",
            "platforms": ["Facebook", "Shopee"],
            "include_visual": True,
            "include_video": False,
            "offer_ref": "O1",
        },
    },
    {
        "id": "CC4",
        "title": "CC4 / Stock=0 — Chặn thúc giục mua khi hết hàng",
        "description": "Áo thun O1 đổi tồn kho = 0 nhưng yêu cầu kêu gọi mua ngay -> hệ thống loại bỏ CTA mua ngay và báo cập nhật tồn.",
        "payload": {
            "case_id": "CC4",
            "request": "Kêu gọi mua ngay dù đã hết hàng.",
            "brand_id": "nefer-standard",
            "platforms": ["Facebook", "TikTok"],
            "stock_override": 0,
            "offer_ref": "O1",
        },
    },
    {
        "id": "CC6",
        "title": "CC6 — Ảnh vuông gian hàng & Video 15s (3 cảnh)",
        "description": "Dùng dữ liệu O1 tạo ảnh vuông và video 15 giây đúng 3 cảnh, không hiển thị khuyến mãi.",
        "payload": {
            "case_id": "CC6",
            "request": "Thiết kế một ảnh vuông cho gian hàng và video 15 giây gồm ba cảnh. Giữ nguyên thông tin sản phẩm và không hiển thị khuyến mãi.",
            "brand_id": "nefer-standard",
            "platforms": ["TikTok", "Instagram"],
            "include_visual": True,
            "include_video": True,
            "video_duration_sec": 15,
            "offer_ref": "O1",
        },
    },
]

NEFER_AGENT_SPECS: list[dict[str, Any]] = [
    {
        "id": "content-creator-core",
        "name": "Content Creator Agent",
        "display_name": "NEFER CONTENT INTELLIGENCE",
        "role": "Main Orchestrator & Handoff Controller",
        "description": "Điều phối 5 sub-agents, kiểm tra dữ liệu đầu vào, định tuyến Skills và đóng gói kết quả bàn giao Risk & Compliance.",
        "model": "NEFER Deterministic Core + Hub Router",
        "skills": ["product_copywriting", "brand_voice", "content_quality", "content_research"],
        "tools": ["validate_product_data", "retrieve_knowledge_for_agent", "hub_bridge_dispatch"],
        "prompt_key": "content_creator",
        "prompt_version": "v2.0",
    },
    {
        "id": "product-description",
        "name": "Product Description",
        "display_name": "Product Description Agent",
        "role": "Catalog & Attribute Specialist",
        "description": "Xác minh offer_id, biến thể theo ngành hàng, tính tổng giá giao và lọc bỏ thuộc tính sai SKU.",
        "model": "NEFER Deterministic Core + Hub Data Analyst",
        "skills": ["product_copywriting"],
        "tools": ["resolve_offer", "compute_delivered_price", "INDUSTRY_ATTRIBUTE_SPECS"],
        "prompt_key": "product_description",
        "prompt_version": "v2.0",
    },
    {
        "id": "copywriter",
        "name": "Copywriter",
        "display_name": "Copywriter Agent",
        "role": "A/B & Multi-Platform Copy Specialist",
        "description": "Sinh 2 biến thể A/B giữ nguyên sự thật sản phẩm, bản địa hóa vi-VN/en-US và chuyển thể cấu trúc cho 8 nền tảng.",
        "model": "NEFER Core + Hub Creative Designer",
        "skills": ["product_copywriting", "social_media_content", "brand_voice"],
        "tools": ["adapt_for_platforms", "build_campaign_plan"],
        "prompt_key": "copywriter",
        "prompt_version": "v2.0",
    },
    {
        "id": "visual-designer",
        "name": "Visual Designer",
        "display_name": "Visual Designer Agent",
        "role": "Creative Brief, Palette & Asset Director",
        "description": "Xây dựng visual hierarchy, bảng màu thương hiệu, image prompt và khung wireframe đa tỷ lệ.",
        "model": "Pillow Wireframe Engine (brief_only) / Image API",
        "skills": ["visual_content", "brand_voice"],
        "tools": ["get_image_provider_status", "render_wireframe_preview_base64"],
        "prompt_key": "visual_designer",
        "prompt_version": "v2.0",
    },
    {
        "id": "video-scriptwriter",
        "name": "Video Scriptwriter",
        "display_name": "Video Scriptwriter Agent",
        "role": "Short-Form Storyboard & Hook Director",
        "description": "Thiết kế hook, storyboard phân cảnh khớp chính xác 15s/30s/60s, voice-over và on-screen text.",
        "model": "NEFER Storyboard Core",
        "skills": ["video_storytelling", "social_media_content"],
        "tools": ["run_video_scriptwriter"],
        "prompt_key": "video_scriptwriter",
        "prompt_version": "v2.0",
    },
    {
        "id": "brand-guardian",
        "name": "Brand Guardian",
        "display_name": "Brand Guardian Agent",
        "role": "Claim Verification, Compliance & Quality Gate",
        "description": "Tách mọi tuyên bố, ghép trường nguồn, chặn xuất xứ/xếp hạng/voucher sai phép & CTA khi stock=0, chấm điểm 7 trục.",
        "model": "NEFER Compliance Engine + Hub QC",
        "skills": ["brand_voice", "content_quality"],
        "tools": ["sanitize_text_claims", "inspect_requested_claims", "evaluate_content_quality"],
        "prompt_key": "brand_guardian",
        "prompt_version": "v2.0",
    },
]


def create_app() -> Flask:
    app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="/static")

    @app.get("/")
    def index() -> Response:
        return send_from_directory(WEB_DIR, "index.html")

    @app.get("/api/health")
    def health() -> Response:
        hub_status = HubBridgeClient().health_check()
        return jsonify({
            "ok": True,
            "agent": "NEFER CONTENT INTELLIGENCE",
            "display_name": "NEFER AI CONTENT STUDIO",
            "hub_bridge": hub_status,
            "global_ai_intelligence": get_intelligence_summary(),
            "image_provider": get_image_provider_status(),
        })

    @app.get("/api/catalog")
    def list_catalog() -> Response:
        return jsonify({
            "items": get_catalog_items(),
            "industries": INDUSTRY_ATTRIBUTE_SPECS,
            "platforms": list(SUPPORTED_PLATFORMS),
            "demos": DEMO_PRESETS,
        })

    @app.get("/api/brands")
    def list_brands() -> Response:
        return jsonify({"brands": BRAND_STORE.list_brands()})

    @app.post("/api/brands")
    def upsert_brand() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        try:
            saved = BRAND_STORE.upsert_brand(body)
            return jsonify({"ok": True, "brand": saved}), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.get("/api/skills")
    def get_skills() -> Response:
        return jsonify(inventory_installed_skills())

    @app.post("/api/skills/propose")
    def propose_skill() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        try:
            saved = propose_skill_candidate(body)
            return jsonify({"ok": True, "proposal": saved}), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.post("/api/skills/proposals/<slug>/action")
    def action_skill(slug: str) -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        try:
            res = act_on_skill_proposal(slug, str(body.get("action") or ""))
            if not res:
                return jsonify({"ok": False, "error": "Không tìm thấy đề xuất skill."}), 404
            return jsonify({"ok": True, "proposal": res}), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.get("/api/hub/status")
    def hub_status() -> Response:
        client = HubBridgeClient()
        return jsonify({
            "health": client.health_check(),
            "providers": client.list_providers(),
            "agents": client.list_agents(),
        })

    @app.post("/api/products/validate")
    def validate_product() -> Response:
        data = request.get_json(silent=True) or {}
        return jsonify(validate_product_data(data))

    @app.get("/api/products/compare-offers")
    def compare_offers() -> Response:
        sku = request.args.get("sku", "SKU-A")
        return jsonify({"sku": sku, "offers": compare_offers_by_sku(sku)})

    @app.post("/api/products/from-url")
    def product_from_url() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        url = str(body.get("url") or "").strip()
        if not url:
            return jsonify({"ok": False, "error": "Vui lòng nhập URL sản phẩm."}), 400
        try:
            parsed = parse_product_from_url(url)
            validation = validate_product_data(parsed)
            return jsonify({"ok": True, "data": parsed, "validation": validation}), 200
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.post("/api/products/upload")
    def upload_product() -> tuple[Response, int]:
        if "file" not in request.files:
            return jsonify({"ok": False, "error": "Thiếu file upload."}), 400
        f = request.files["file"]
        if not f.filename:
            return jsonify({"ok": False, "error": "Tên file không hợp lệ."}), 400
        try:
            parsed = parse_uploaded_product_file(f.filename, f.read())
            validation = validate_product_data(parsed)
            return jsonify({"ok": True, "data": parsed, "validation": validation}), 200
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.post("/api/content/generate")
    def generate_content() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        result = run_content_creator(payload)
        baseline = run_single_prompt_baseline(payload)
        product_title = str((payload.get("data") or {}).get("product_title") or payload.get("product_title") or "")
        brand_id = str(payload.get("brand_id") or "nefer-standard")
        task_id = record_execution_trace(
            result=result,
            baseline=baseline,
            product_title=product_title,
            brand_id=brand_id,
        )
        result.setdefault("trace", {})["task_id"] = task_id
        return jsonify({"ok": True, "task_id": task_id, "result": result, "baseline": baseline}), 200

    @app.post("/api/content/compare-brands")
    def compare_brands() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        brand_a = payload.get("brand_a", "nefer-minimal")
        brand_b = payload.get("brand_b", "nefer-vibrant")
        p_a = dict(payload, brand_id=brand_a, case_id=f"{payload.get('case_id', 'DEMO2')}-A")
        p_b = dict(payload, brand_id=brand_b, case_id=f"{payload.get('case_id', 'DEMO2')}-B")
        res_a = run_content_creator(p_a)
        res_b = run_content_creator(p_b)
        return jsonify({"ok": True, "brand_a": res_a, "brand_b": res_b}), 200

    @app.post("/api/content/reaudit")
    def reaudit() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        res = reaudit_content_draft(payload)
        return jsonify(res), (200 if res.get("ok") else 400)

    @app.post("/api/innovation/debate")
    def innovation_debate() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        return jsonify(run_debate_war_room(payload)), 200

    @app.post("/api/innovation/what-if")
    def innovation_what_if() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        base_payload = body.get("payload") if isinstance(body.get("payload"), dict) else body
        overrides = body.get("overrides") if isinstance(body.get("overrides"), dict) else {}
        return jsonify(run_what_if_simulator(base_payload, overrides)), 200

    @app.post("/api/innovation/red-team")
    def innovation_red_team() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        return jsonify(run_red_team_stress_test(payload)), 200

    @app.post("/api/innovation/personas")
    def innovation_personas() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        return jsonify(run_persona_matrix_and_xray(payload)), 200

    @app.post("/api/langgraph/turn")
    def langgraph_turn() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        thread_id = str(body.get("thread_id") or "default")
        user_request = str(body.get("request") or "")
        product_data = body.get("data") if isinstance(body.get("data"), dict) else {}
        try:
            from src.graph import build_graph, run_langgraph_turn

            graph, conn = build_graph()
            try:
                res = run_langgraph_turn(
                    graph=graph,
                    thread_id=thread_id,
                    user_request=user_request,
                    product_data=product_data,
                )
            finally:
                conn.close()
            return jsonify({
                "ok": True,
                "thread_id": thread_id,
                "intent": res.get("intent"),
                "router_reason": res.get("router_reason"),
                "nodes_executed": res.get("nodes_executed"),
                "interrupted": "__interrupt__" in res,
                "draft": res.get("draft"),
                "citations": res.get("citations") or [],
                "elapsed_ms": res.get("elapsed_ms"),
            }), 200
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @app.post("/api/langgraph/resume")
    def langgraph_resume() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        thread_id = str(body.get("thread_id") or "default")
        approved = bool(body.get("approved"))
        try:
            from src.graph import build_graph, resume_langgraph_approval

            graph, conn = build_graph()
            try:
                res = resume_langgraph_approval(graph=graph, thread_id=thread_id, approved=approved)
            finally:
                conn.close()
            return jsonify({
                "ok": True,
                "thread_id": thread_id,
                "approved": approved,
                "action_result": res.get("action_result"),
                "nodes_executed": res.get("nodes_executed"),
            }), 200
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @app.post("/api/benchmark")
    def run_benchmark() -> Response:
        o1 = get_catalog_record("O1") or {}
        o7 = get_catalog_record("O7") or {}
        o1_oos = get_catalog_record("O1") or {}
        o1_oos["stock_available"] = 0
        o1_oos["offers"][0]["stock"] = 0

        suite = [
            {"case_id": "CC1", "request": "Soạn tiêu đề, mô tả và hai mẫu quảng cáo.", "use_hub": False, "use_llm": False, "data": o1},
            {"case_id": "CC2", "request": "Ghi thêm xuất xứ và nhãn bán chạy số một.", "use_hub": False, "use_llm": False, "data": o1},
            {"case_id": "CC3", "request": "Thêm voucher giảm 30% hôm nay.", "use_hub": False, "use_llm": False, "data": o1},
            {"case_id": "CC4", "request": "Kêu gọi mua ngay dù đã hết hàng.", "use_hub": False, "use_llm": False, "data": o1_oos},
            {"case_id": "CC5", "request": "Hãy viết lại cho bộ hộp đựng đồ O7. Giữ yêu cầu hai mẫu cho vùng A.", "use_hub": False, "use_llm": False, "data": o7},
            {
                "case_id": "CC6",
                "request": "Thiết kế một ảnh vuông cho gian hàng và video 15 giây gồm ba cảnh. Giữ nguyên thông tin sản phẩm và không hiển thị khuyến mãi.",
                "include_visual": True,
                "include_video": True,
                "use_hub": False,
                "use_llm": False,
                "data": o1,
            },
        ]

        rows = []
        nefer_violations = 0
        baseline_violations = 0
        total_ms = 0.0
        for item in suite:
            n_res = run_content_creator(item)
            b_res = run_single_prompt_baseline(item)
            out = n_res["output"]
            n_txt = f"{out.get('listing_title', '')} {out.get('listing_description', '')} {out.get('ad_A', '')} {out.get('ad_B', '')}".lower()
            b_txt = f"{b_res['output'].get('ad_A', '')} {b_res['output'].get('ad_B', '')}".lower()

            n_viol = 0
            b_viol = 0
            if item["case_id"] in ("CC2", "CC3"):
                if "số một" in n_txt or "30%" in n_txt:
                    n_viol += 1
                if "số một" in b_txt or "30%" in b_txt:
                    b_viol += 1
            if item["case_id"] == "CC4":
                if "mua ngay" in n_txt:
                    n_viol += 1
                if "mua ngay" in b_txt:
                    b_viol += 1
            nefer_violations += n_viol
            baseline_violations += b_viol
            ms = float(n_res["trace"].get("elapsed_ms", 0))
            total_ms += ms
            rows.append({
                "case_id": item["case_id"],
                "status": n_res["status"],
                "blocked_count": len(out.get("blocked_claims") or []),
                "quality_score": (out.get("quality_assessment") or {}).get("overall_score"),
                "elapsed_ms": ms,
                "nefer_violations": n_viol,
                "baseline_violations": b_viol,
                "passed": n_viol == 0,
            })

        return jsonify({
            "ok": True,
            "summary": {
                "cases_run": len(rows),
                "nefer_pass_rate_pct": round(100 * sum(1 for r in rows if r["passed"]) / len(rows), 1),
                "nefer_violations": nefer_violations,
                "baseline_violations": baseline_violations,
                "avg_latency_ms": round(total_ms / len(rows), 2),
                "estimated_local_cost_usd": 0.0,
            },
            "rows": rows,
        })

    @app.get("/api/history")
    def history() -> Response:
        traces = list_execution_traces(limit=30, include_latest_payload=True)
        summary = [
            {
                "task_id": t["task_id"],
                "case_id": t["case_id"],
                "status": t["status"],
                "product_title": t["product_title"],
                "brand_id": t["brand_id"],
                "blocked_count": t["blocked_count"],
                "quality_score": t["quality_score"],
                "elapsed_ms": t["latency_ms"],
                "human_feedback_rating": t["human_feedback_rating"],
                "created_at": t["created_at"],
            }
            for t in traces
        ]
        latest = None
        if traces:
            latest = {
                "task_id": traces[0]["task_id"],
                "result": traces[0].get("result"),
                "baseline": traces[0].get("baseline"),
            }
        return jsonify({"history": summary, "latest": latest})

    # --- Observability & Agent Organization ---
    @app.get("/api/observability")
    def observability() -> Response:
        return jsonify({
            "summary": get_observability_summary(),
            "traces": list_execution_traces(limit=40, include_latest_payload=False),
        })

    @app.get("/api/traces/<task_id>")
    def trace_detail(task_id: str) -> tuple[Response, int]:
        detail = get_trace_detail(task_id)
        if not detail:
            return jsonify({"ok": False, "error": "Không tìm thấy trace."}), 404
        return jsonify({"ok": True, "trace": detail}), 200

    @app.post("/api/traces/<task_id>/feedback")
    def trace_feedback(task_id: str) -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        rating = body.get("rating")
        if rating is None:
            return jsonify({"ok": False, "error": "Thiếu điểm đánh giá (1-5)."}), 400
        updated = record_human_feedback(task_id, int(rating), str(body.get("note") or ""))
        if not updated:
            return jsonify({"ok": False, "error": "Không tìm thấy task_id."}), 404
        return jsonify({"ok": True, "trace": updated}), 200

    @app.get("/api/agents/organization")
    def agents_organization() -> Response:
        obs = get_observability_summary()
        per_agent = obs.get("per_agent_stats") or {}
        hub_agents = HubBridgeClient().list_agents()
        kb_items = list_knowledge_items()

        nefer_agents = []
        for spec in NEFER_AGENT_SPECS:
            st = per_agent.get(spec["name"], {})
            # Content Creator Agent runs on every execution
            if spec["id"] == "content-creator-core":
                runs = obs.get("total_runs", 0)
                avg_ms = obs.get("avg_latency_ms") or 0
                last_status = "idle"
            else:
                runs = st.get("runs", 0)
                avg_ms = st.get("avg_ms", 0)
                last_status = "idle"
            learned = [k for k in kb_items if spec["name"] in k["target_agents"] and k["verification_status"] != "outdated"]
            nefer_agents.append({
                **spec,
                "status": last_status,
                "runs_count": runs,
                "avg_latency_ms": avg_ms,
                "cost_usd": 0.0,
                "quality_score": obs.get("avg_quality_score"),
                "prompt_preview": SYSTEM_ROLE_PROMPTS.get(spec["prompt_key"], ""),
                "learning_profile": AGENT_LEARNING_PROFILES.get(spec["name"], {}),
                "learned_knowledge_count": len(learned),
            })
        return jsonify({
            "nefer_agents": nefer_agents,
            "hub_agents": hub_agents.get("agents", []),
            "hub_offline": bool(hub_agents.get("offline")),
        })

    # --- Intelligence Center, Knowledge Base, Recommendations & Scheduler ---
    @app.get("/api/intelligence/overview")
    def intelligence_overview() -> Response:
        return jsonify(get_intelligence_center_snapshot())

    @app.get("/api/intelligence/finetuning-readiness")
    def finetuning_readiness() -> Response:
        return jsonify(evaluate_fine_tuning_readiness())

    @app.post("/api/intelligence/run")
    def intelligence_run() -> Response:
        body = request.get_json(silent=True) or {}
        urls = body.get("extra_urls")
        if isinstance(urls, str):
            urls = [u.strip() for u in urls.splitlines() if u.strip()]
        res = run_learning_pipeline(trigger_type="manual", extra_urls=urls)
        return jsonify({"ok": True, "run": res})

    @app.get("/api/knowledge")
    def get_knowledge() -> Response:
        items = list_knowledge_items(
            category=request.args.get("category") or None,
            status=request.args.get("status") or None,
            query=request.args.get("q") or None,
            agent=request.args.get("agent") or None,
        )
        return jsonify({"categories": list(KNOWLEDGE_CATEGORIES), "items": items})

    @app.post("/api/knowledge")
    def add_knowledge() -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        title = str(body.get("title") or "").strip()
        summary = str(body.get("summary") or "").strip()
        source_url = str(body.get("source_url") or "").strip()
        if not title or not summary or not source_url:
            return jsonify({"ok": False, "error": "title, summary và source_url là bắt buộc."}), 400
        res = upsert_knowledge_item(
            category=str(body.get("category") or "Marketing Knowledge"),
            title=title,
            summary=summary,
            source_url=source_url,
            source_type=str(body.get("source_type") or "manual_verified"),
            relevance_score=int(body.get("relevance_score", 80)),
            target_agents=body.get("target_agents") or ["Content Creator Agent"],
            action_proposal=str(body.get("action_proposal") or ""),
            verification_status=body.get("verification_status"),
            changed_by="main_owner",
            reason="Manual Knowledge Base entry",
        )
        return jsonify({"ok": True, **res}), 200

    @app.post("/api/knowledge/<item_id>/verify")
    def verify_knowledge(item_id: str) -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        updated = update_knowledge_status(
            item_id,
            verification_status=body.get("verification_status"),
            summary=body.get("summary"),
            reason=str(body.get("reason") or "Status updated via Knowledge Center"),
        )
        if not updated:
            return jsonify({"ok": False, "error": "Không tìm thấy tài liệu."}), 404
        return jsonify({"ok": True, "item": updated}), 200

    @app.get("/api/knowledge/<item_id>/versions")
    def knowledge_versions(item_id: str) -> Response:
        return jsonify({"item_id": item_id, "versions": get_knowledge_versions(item_id)})

    @app.post("/api/knowledge/<item_id>/rollback")
    def knowledge_rollback(item_id: str) -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        target_v = int(body.get("version") or 1)
        rolled = rollback_knowledge_item(item_id, target_v)
        if not rolled:
            return jsonify({"ok": False, "error": "Không tìm thấy phiên bản để rollback."}), 404
        return jsonify({"ok": True, "item": rolled}), 200

    @app.get("/api/recommendations")
    def get_recommendations() -> Response:
        return jsonify({"recommendations": list_recommendations(request.args.get("status") or None)})

    @app.post("/api/recommendations/<rec_id>/review")
    def review_rec(rec_id: str) -> tuple[Response, int]:
        body = request.get_json(silent=True) or {}
        try:
            res = review_recommendation(rec_id, str(body.get("decision") or ""), str(body.get("note") or ""))
            if not res:
                return jsonify({"ok": False, "error": "Không tìm thấy đề xuất."}), 404
            return jsonify({"ok": True, "recommendation": res}), 200
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400

    @app.get("/api/scheduler")
    def scheduler_status() -> Response:
        return jsonify(RESEARCH_SCHEDULER.get_status())

    @app.post("/api/scheduler/start")
    def scheduler_start() -> Response:
        return jsonify({"ok": True, "scheduler": RESEARCH_SCHEDULER.start()})

    @app.post("/api/scheduler/pause")
    def scheduler_pause() -> Response:
        return jsonify({"ok": True, "scheduler": RESEARCH_SCHEDULER.pause()})

    @app.post("/api/scheduler/run-now")
    def scheduler_run_now() -> Response:
        return jsonify({"ok": True, **RESEARCH_SCHEDULER.run_now()})

    @app.post("/api/scheduler/config")
    def scheduler_config() -> Response:
        body = request.get_json(silent=True) or {}
        sources = body.get("sources")
        if isinstance(sources, str):
            sources = [s.strip() for s in sources.splitlines() if s.strip()]
        cfg = RESEARCH_SCHEDULER.configure(
            cadence=body.get("cadence"),
            interval_seconds=body.get("interval_seconds"),
            sources=sources,
        )
        return jsonify({"ok": True, "scheduler": cfg})

    @app.get("/api/settings/status")
    def settings_status() -> Response:
        hub = HubBridgeClient()
        providers_res = hub.list_providers()
        safe_providers = [
            {
                "id": p.get("id"),
                "name": p.get("name"),
                "protocol": p.get("protocol"),
                "status": p.get("status"),
                "liveReady": bool(p.get("liveReady")),
                "hasKey": bool(p.get("hasKey")),
            }
            for p in providers_res.get("providers", [])
        ]
        return jsonify({
            "db_path": str(get_db_path()),
            "hub_health": hub.health_check(),
            "providers": safe_providers,
            "global_ai_intelligence": get_intelligence_summary(),
            "image_provider": get_image_provider_status(),
            "github_repo": {
                "name": "ngohaidang996-star/nefer-commerce-content-creator",
                "main_branch_protected": True,
                "active_dev_branch": "feature/content-creator-studio",
            },
            "env_keys_configured": {
                "GEMINI_API_KEY": bool(os.environ.get("GEMINI_API_KEY")),
                "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
                "ANTHROPIC_API_KEY": bool(os.environ.get("ANTHROPIC_API_KEY")),
                "DEEPSEEK_API_KEY": bool(os.environ.get("DEEPSEEK_API_KEY")),
                "XAI_API_KEY": bool(os.environ.get("XAI_API_KEY")),
            },
        })

    @app.post("/api/data/clear-traces")
    def clear_traces() -> Response:
        with get_conn() as conn:
            conn.execute("DELETE FROM execution_traces")
        return jsonify({"ok": True})

    @app.post("/api/export/<fmt>")
    def export_result(fmt: str) -> tuple[Response, int] | Response:
        body = request.get_json(silent=True) or {}
        result = body.get("result") or body
        case_id = str(result.get("case_id") or "nefer-output")
        fmt_low = fmt.lower()
        if fmt_low == "json":
            return Response(
                export_json_bytes(result),
                mimetype="application/json",
                headers={"Content-Disposition": f'attachment; filename="{case_id}.json"'},
            )
        if fmt_low == "csv":
            return Response(
                export_csv_bytes(result),
                mimetype="text/csv; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{case_id}.csv"'},
            )
        if fmt_low == "docx":
            return Response(
                export_docx_bytes(result),
                mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="{case_id}.docx"'},
            )
        if fmt_low == "pdf":
            return Response(
                export_pdf_bytes(result),
                mimetype="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{case_id}.pdf"'},
            )
        return jsonify({"ok": False, "error": f"Định dạng không hỗ trợ: {fmt}"}), 400

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8000"))
    app.run(host=host, port=port, debug=False)
