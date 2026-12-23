"""Observability, execution trace persistence, human feedback, and self-improvement hooks."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from services.intelligence.learning_engine import create_recommendation
from services.storage.nefer_db import get_conn, json_loads_safe
from shared.schemas.contracts import utc_now_iso


def record_execution_trace(
    *,
    result: dict[str, Any],
    baseline: dict[str, Any] | None,
    product_title: str,
    brand_id: str,
) -> str:
    now = utc_now_iso()
    case_id = str(result.get("case_id") or "CASE")
    trace = result.get("trace") or {}
    out = result.get("output") or {}

    task_id = f"trace-{case_id}-{hashlib.sha256((now + case_id).encode()).hexdigest()[:8]}"
    steps = trace.get("sub_agents_called") or []
    agents_called = [s.get("sub_agent") for s in steps if s.get("sub_agent")]

    hub_exec = (trace.get("hub_collaboration") or {}).get("execution") or {}
    hub_mode = hub_exec.get("mode", "local_core")
    model_exec = trace.get("model_execution") or {}
    if model_exec.get("is_real_llm"):
        model_used = f"{model_exec.get('provider')} / {model_exec.get('model')}"
    else:
        model_used = (
            "Hub Live Multi-Model"
            if hub_mode == "live"
            else f"NEFER Deterministic Fallback ({hub_mode})"
        )
    token_usage = int(model_exec.get("total_tokens") or 0)

    skills_retrieved = [s.get("skill") for s in (trace.get("skills_used") or []) if s.get("skill")]
    tools_used = ["validate_product_data", "compute_delivered_price"]
    if out.get("visual_brief"):
        tools_used.append("render_wireframe_preview")
    if hub_exec.get("task_id"):
        tools_used.append("hub_bridge_dispatch")

    knowledge_used = trace.get("knowledge_retrieved") or []
    latency_ms = float(trace.get("elapsed_ms") or 0.0)
    qa = out.get("quality_assessment") or {}
    quality_score = qa.get("overall_score")
    blocked_count = len(out.get("blocked_claims") or [])
    warnings = trace.get("warnings") or []
    status = str(result.get("status") or "draft")
    success = 1 if status in ("draft", "blocked", "needs_approval") else 0

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO execution_traces (
                task_id, case_id, status, product_title, brand_id, agents_called_json,
                model_used, skills_retrieved_json, tools_used_json, knowledge_used_json,
                latency_ms, token_usage, cost_usd, step_results_json, errors_json,
                blocked_count, quality_score, success, result_json, baseline_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                case_id,
                status,
                product_title,
                brand_id,
                json.dumps(agents_called, ensure_ascii=False),
                model_used,
                json.dumps(skills_retrieved, ensure_ascii=False),
                json.dumps(tools_used, ensure_ascii=False),
                json.dumps(knowledge_used, ensure_ascii=False),
                latency_ms,
                token_usage,
                json.dumps(steps, ensure_ascii=False),
                json.dumps(warnings, ensure_ascii=False),
                blocked_count,
                float(quality_score) if quality_score is not None else None,
                success,
                json.dumps(result, ensure_ascii=False),
                json.dumps(baseline or {}, ensure_ascii=False),
                now,
            ),
        )

    # Continuous improvement trigger if quality drops below threshold
    if quality_score is not None and float(quality_score) < 85.0:
        create_recommendation({
            "title": f"Cải thiện chất lượng đầu ra cho case {case_id} (Score {quality_score}/100)",
            "current_problem": f"Case {case_id} ({product_title}) đạt điểm chất lượng {quality_score}/100 (< 85).",
            "proposed_solution": "Kiểm tra lại dữ liệu thuộc tính sản phẩm, thông số đa nền tảng và cập nhật Brand DNA guidelines.",
            "reference_source": f"local://execution_traces/{task_id}",
            "expected_benefit": "Nâng điểm Quality Intelligence >= 90/100 cho các chiến dịch tương tự.",
            "estimated_cost": "0 USD (chỉnh sửa cấu hình dữ liệu/copy).",
            "risks": "Thấp — giữ nguyên Brand Guardian gate.",
            "priority": "P1",
            "impact_tier": "Medium",
            "test_plan": f"Chạy lại case {case_id} sau khi bổ sung thông số và đối chiếu 7 trục đánh giá.",
        })

    return task_id


def record_human_feedback(task_id: str, rating: int, note: str = "") -> dict[str, Any] | None:
    rating_clamped = max(1, min(5, int(rating)))
    case_id = ""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM execution_traces WHERE task_id = ?", (task_id,)).fetchone()
        if not row:
            return None
        case_id = str(row["case_id"])
        conn.execute(
            "UPDATE execution_traces SET human_feedback_rating = ?, human_feedback_note = ? WHERE task_id = ?",
            (rating_clamped, note.strip(), task_id),
        )
        updated = conn.execute("SELECT * FROM execution_traces WHERE task_id = ?", (task_id,)).fetchone()
        out = _row_to_trace(updated, include_payload=False)

    if rating_clamped <= 2:
        create_recommendation({
            "title": f"Khắc phục phản hồi người dùng thấp ({rating_clamped}/5) ở task {task_id}",
            "current_problem": f"Người dùng đánh giá {rating_clamped}/5 cho {case_id}: {note or 'Chưa đạt kỳ vọng'}",
            "proposed_solution": "Bổ sung Knowledge cho ngành hàng tương ứng và kiểm tra lại Brand DNA / CTA.",
            "reference_source": f"local://execution_traces/{task_id}",
            "expected_benefit": "Cải thiện độ phù hợp nội dung theo phản hồi thực tế.",
            "estimated_cost": "0 USD",
            "risks": "Thấp",
            "priority": "P0",
            "impact_tier": "High",
            "test_plan": f"Tạo regression test từ case {case_id} trước khi duyệt sửa prompt.",
        })
    return out


def list_execution_traces(limit: int = 30, include_latest_payload: bool = True) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM execution_traces ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        _row_to_trace(r, include_payload=(include_latest_payload and idx == 0))
        for idx, r in enumerate(rows)
    ]


def get_trace_detail(task_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM execution_traces WHERE task_id = ?", (task_id,)).fetchone()
    if not row:
        return None
    return _row_to_trace(row, include_payload=True)


def get_observability_summary() -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM execution_traces ORDER BY created_at DESC LIMIT 200").fetchall()

    if not rows:
        return {
            "has_data": False,
            "total_runs": 0,
            "task_success_rate": None,
            "avg_quality_score": None,
            "avg_latency_ms": None,
            "total_tokens": 0,
            "total_cost_usd": 0.0,
            "total_blocked_claims": 0,
            "tool_call_success_rate": None,
            "error_rate": None,
            "avg_human_feedback": None,
            "per_agent_stats": {},
        }

    total = len(rows)
    successes = sum(1 for r in rows if int(r["success"]) == 1)
    q_scores = [float(r["quality_score"]) for r in rows if r["quality_score"] is not None]
    latencies = [float(r["latency_ms"]) for r in rows]
    tokens = sum(int(r["token_usage"]) for r in rows)
    cost = round(sum(float(r["cost_usd"]) for r in rows), 4)
    blocked = sum(int(r["blocked_count"]) for r in rows)
    errors_count = sum(1 for r in rows if len(json_loads_safe(r["errors_json"], [])) > 0)
    feedbacks = [int(r["human_feedback_rating"]) for r in rows if r["human_feedback_rating"] is not None]

    per_agent: dict[str, dict[str, Any]] = {}
    for r in rows:
        for step in json_loads_safe(r["step_results_json"], []):
            name = step.get("sub_agent") or "Unknown"
            stat = per_agent.setdefault(name, {"runs": 0, "total_ms": 0.0, "last_status": "idle", "last_summary": ""})
            stat["runs"] += 1
            stat["total_ms"] += float(step.get("duration_ms") or 0.0)
            stat["last_status"] = step.get("status", "completed")
            stat["last_summary"] = step.get("summary", "")

    for stat in per_agent.values():
        stat["avg_ms"] = round(stat["total_ms"] / max(1, stat["runs"]), 2)

    return {
        "has_data": True,
        "total_runs": total,
        "task_success_rate": round(100.0 * successes / total, 1),
        "avg_quality_score": round(sum(q_scores) / len(q_scores), 1) if q_scores else None,
        "avg_latency_ms": round(sum(latencies) / total, 2),
        "total_tokens": tokens,
        "total_cost_usd": cost,
        "total_blocked_claims": blocked,
        "tool_call_success_rate": round(100.0 * (total - errors_count) / total, 1),
        "error_rate": round(100.0 * errors_count / total, 1),
        "avg_human_feedback": round(sum(feedbacks) / len(feedbacks), 2) if feedbacks else None,
        "per_agent_stats": per_agent,
    }


def _row_to_trace(row: Any, *, include_payload: bool) -> dict[str, Any]:
    data = {
        "task_id": row["task_id"],
        "case_id": row["case_id"],
        "status": row["status"],
        "product_title": row["product_title"],
        "brand_id": row["brand_id"],
        "agents_called": json_loads_safe(row["agents_called_json"], []),
        "model_used": row["model_used"],
        "skills_retrieved": json_loads_safe(row["skills_retrieved_json"], []),
        "tools_used": json_loads_safe(row["tools_used_json"], []),
        "knowledge_used": json_loads_safe(row["knowledge_used_json"], []),
        "latency_ms": row["latency_ms"],
        "token_usage": row["token_usage"],
        "cost_usd": row["cost_usd"],
        "step_results": json_loads_safe(row["step_results_json"], []),
        "errors": json_loads_safe(row["errors_json"], []),
        "blocked_count": row["blocked_count"],
        "quality_score": row["quality_score"],
        "success": bool(row["success"]),
        "human_feedback_rating": row["human_feedback_rating"],
        "human_feedback_note": row["human_feedback_note"] or "",
        "created_at": row["created_at"],
    }
    if include_payload:
        data["result"] = json_loads_safe(row["result_json"], {})
        data["baseline"] = json_loads_safe(row["baseline_json"], {})
    return data
