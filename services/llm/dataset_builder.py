"""Fine-tuning dataset readiness inspector & JSONL builder from verified execution traces."""

from __future__ import annotations

import hashlib
from typing import Any

from services.storage.nefer_db import get_conn, json_loads_safe


def evaluate_fine_tuning_readiness(min_recommended_examples: int = 200) -> dict[str, Any]:
    """Inspect persisted execution traces and assess whether fine-tuning is justified & feasible."""
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM execution_traces ORDER BY created_at DESC LIMIT 500").fetchall()

    seen_hashes: set[str] = set()
    high_quality_samples: list[dict[str, Any]] = []
    negative_feedback_samples: list[dict[str, Any]] = []
    duplicates_removed = 0

    for r in rows:
        res = json_loads_safe(r["result_json"], {})
        out = res.get("output") or {}
        trace = res.get("trace") or {}
        key_raw = f"{r['case_id']}|{r['product_title']}|{out.get('ad_A', '')}"
        h = hashlib.sha256(key_raw.encode("utf-8")).hexdigest()[:16]
        if h in seen_hashes:
            duplicates_removed += 1
            continue
        seen_hashes.add(h)

        sample = {
            "task_id": r["task_id"],
            "case_id": r["case_id"],
            "product_context": trace.get("product_context"),
            "user_constraints": trace.get("user_constraints"),
            "output": {
                "listing_title": out.get("listing_title"),
                "listing_description": out.get("listing_description"),
                "ad_A": out.get("ad_A"),
                "ad_B": out.get("ad_B"),
            },
            "quality_score": r["quality_score"],
            "human_feedback_rating": r["human_feedback_rating"],
        }
        if (r["human_feedback_rating"] or 0) >= 4 or (float(r["quality_score"] or 0) >= 90 and int(r["success"]) == 1):
            high_quality_samples.append(sample)
        elif (r["human_feedback_rating"] or 5) <= 2 or r["status"] in ("validation_failed", "blocked"):
            negative_feedback_samples.append(sample)

    total_unique = len(high_quality_samples) + len(negative_feedback_samples)
    ready = len(high_quality_samples) >= min_recommended_examples
    return {
        "fine_tuning_executed": False,
        "ready_for_fine_tuning": ready,
        "recommendation": (
            "Đủ dữ liệu để thử nghiệm SFT/DPO trên tập validation riêng."
            if ready
            else "CHƯA NÊN fine-tune: tiếp tục giai đoạn Foundation Model + RAG + Business Rules và thu thập thêm mẫu được duyệt."
        ),
        "dataset_stats": {
            "raw_traces": len(rows),
            "duplicates_removed": duplicates_removed,
            "unique_candidates": total_unique,
            "high_quality_approved_count": len(high_quality_samples),
            "negative_or_boundary_count": len(negative_feedback_samples),
            "recommended_minimum": min_recommended_examples,
        },
        "planned_split": {"train": "80%", "validation": "10%", "test": "10%"},
        "sample_preview": high_quality_samples[:2],
    }
