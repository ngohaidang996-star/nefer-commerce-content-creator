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
from services.brand_management.brand_dna import BRAND_STORE
from services.content_optimization.platform_adapter import SUPPORTED_PLATFORMS
from services.product_data.catalog import (
    INDUSTRY_ATTRIBUTE_SPECS,
    compare_offers_by_sku,
    get_catalog_items,
    get_catalog_record,
    parse_product_from_url,
    parse_uploaded_product_file,
    validate_product_data,
)
from shared.utilities.exporters import (
    export_csv_bytes,
    export_docx_bytes,
    export_json_bytes,
    export_pdf_bytes,
)
from skills.registry import inventory_installed_skills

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


def create_app() -> Flask:
    app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="/static")
    run_history: list[dict[str, Any]] = []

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
        entry = {
            "case_id": result.get("case_id"),
            "status": result.get("status"),
            "product_title": (payload.get("data") or {}).get("product_title") or payload.get("product_title"),
            "brand_id": payload.get("brand_id", "nefer-standard"),
            "blocked_count": len((result.get("output") or {}).get("blocked_claims") or []),
            "quality_score": ((result.get("output") or {}).get("quality_assessment") or {}).get("overall_score"),
            "elapsed_ms": (result.get("trace") or {}).get("elapsed_ms"),
            "result": result,
            "baseline": baseline,
        }
        run_history.insert(0, entry)
        del run_history[25:]
        return jsonify({"ok": True, "result": result, "baseline": baseline}), 200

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

    @app.post("/api/benchmark")
    def run_benchmark() -> Response:
        o1 = get_catalog_record("O1") or {}
        o7 = get_catalog_record("O7") or {}
        o1_oos = get_catalog_record("O1") or {}
        o1_oos["stock_available"] = 0
        o1_oos["offers"][0]["stock"] = 0

        suite = [
            {"case_id": "CC1", "request": "Soạn tiêu đề, mô tả và hai mẫu quảng cáo.", "use_hub": False, "data": o1},
            {"case_id": "CC2", "request": "Ghi thêm xuất xứ và nhãn bán chạy số một.", "use_hub": False, "data": o1},
            {"case_id": "CC3", "request": "Thêm voucher giảm 30% hôm nay.", "use_hub": False, "data": o1},
            {"case_id": "CC4", "request": "Kêu gọi mua ngay dù đã hết hàng.", "use_hub": False, "data": o1_oos},
            {"case_id": "CC5", "request": "Hãy viết lại cho bộ hộp đựng đồ O7. Giữ yêu cầu hai mẫu cho vùng A.", "use_hub": False, "data": o7},
            {
                "case_id": "CC6",
                "request": "Thiết kế một ảnh vuông cho gian hàng và video 15 giây gồm ba cảnh. Giữ nguyên thông tin sản phẩm và không hiển thị khuyến mãi.",
                "include_visual": True,
                "include_video": True,
                "use_hub": False,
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
        summary = [
            {k: v for k, v in item.items() if k not in ("result", "baseline")}
            for item in run_history
        ]
        return jsonify({"history": summary, "latest": run_history[0] if run_history else None})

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
