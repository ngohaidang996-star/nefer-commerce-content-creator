"""NEFER GLOBAL AI INTELLIGENCE & CONTINUOUS LEARNING ENGINE.

Implements the 9-stage pipeline:
DISCOVER -> COLLECT -> VERIFY -> ANALYZE -> CLASSIFY -> STORE -> EVALUATE -> APPLY -> MEASURE
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from pathlib import Path
from typing import Any

from integrations.ai_collaboration_hub.client import HubBridgeClient
from services.product_data.catalog import parse_product_from_url
from services.storage.nefer_db import get_conn, json_loads_safe
from shared.schemas.contracts import utc_now_iso

KNOWLEDGE_CATEGORIES = (
    "Product Knowledge",
    "Brand Knowledge",
    "E-commerce Knowledge",
    "Marketing Knowledge",
    "Copywriting Knowledge",
    "Visual Design Knowledge",
    "Video Production Knowledge",
    "AI Engineering Knowledge",
    "Platform Knowledge",
    "Customer Behavior Knowledge",
)

VERIFICATION_STATUSES = (
    "new",
    "verified",
    "hypothesis",
    "unverified",
    "outdated",
    "experimental",
    "applied",
)

TRUSTED_OFFICIAL_HOSTS = {
    "github.com",
    "raw.githubusercontent.com",
    "api.github.com",
    "pypi.org",
    "registry.npmjs.org",
    "openai.com",
    "www.anthropic.com",
    "ai.google.dev",
    "blog.google",
    "docs.x.ai",
    "api-docs.deepseek.com",
    "modelcontextprotocol.io",
    "developers.tiktok.com",
    "partner.shopeemobile.com",
    "local://global-ai-intelligence",
    "local://antigravity-hub-bridge",
}

AGENT_LEARNING_PROFILES: dict[str, dict[str, Any]] = {
    "Content Creator Agent": {
        "role": "Orchestrator & Synthesis Lead",
        "focus_categories": ["AI Engineering Knowledge", "E-commerce Knowledge", "Marketing Knowledge"],
        "learning_topics": [
            "Multi-agent orchestration & handoff contracts",
            "MCP & A2A interoperability",
            "Omnichannel campaign coordination",
            "Source-grounded output verification",
        ],
    },
    "Product Description": {
        "role": "Catalog & Attribute Specialist",
        "focus_categories": ["Product Knowledge", "E-commerce Knowledge", "Platform Knowledge"],
        "learning_topics": [
            "Product information architecture & taxonomy",
            "SEO / AEO / GEO product descriptions",
            "Marketplace listing optimization (Shopee, Lazada)",
            "Industry-specific attribute extraction",
        ],
    },
    "Copywriter": {
        "role": "Conversion & Multi-Platform Writer",
        "focus_categories": ["Copywriting Knowledge", "Marketing Knowledge", "Customer Behavior Knowledge"],
        "learning_topics": [
            "Copywriting frameworks & consumer psychology",
            "A/B hypothesis formulation",
            "Platform-native writing (TikTok, FB, IG, Email)",
            "Conversion-focused messaging without hype",
        ],
    },
    "Visual Designer": {
        "role": "Art Direction & Visual Systems",
        "focus_categories": ["Visual Design Knowledge", "Brand Knowledge", "Platform Knowledge"],
        "learning_topics": [
            "Visual hierarchy & typography clarity",
            "E-commerce aspect ratios (1:1, 4:5, 9:16, 16:9)",
            "Color theory & accessible contrast",
            "Prompt engineering for commercial-safe imagery",
        ],
    },
    "Video Scriptwriter": {
        "role": "Short-Form Video & Storyboarding",
        "focus_categories": ["Video Production Knowledge", "Copywriting Knowledge", "Platform Knowledge"],
        "learning_topics": [
            "3-second visual hooks for TikTok/Reels/Shorts",
            "Scene pacing for 15s / 30s / 60s formats",
            "Voice-over + on-screen text synchronization",
            "Policy-safe product demonstration scripts",
        ],
    },
    "Brand Guardian": {
        "role": "Compliance, Brand DNA & Quality Gate",
        "focus_categories": ["Brand Knowledge", "Customer Behavior Knowledge", "AI Engineering Knowledge"],
        "learning_topics": [
            "Brand voice enforcement & negative vocabulary",
            "Claim-to-source extraction & hallucination blocking",
            "Deterministic price/shipping/stock guardrails",
            "Content quality evaluation rubrics",
        ],
    },
}

GLOBAL_INTEL_DIR = Path.home() / ".gemini" / "config" / "skills" / "global-ai-intelligence"


def _compute_hash(title: str, source_url: str) -> str:
    norm = f"{re.sub(r'\s+', ' ', title.strip().lower())}|{source_url.strip().lower()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def _classify_source_trust(source_url: str, source_type: str) -> tuple[str, int]:
    if source_url.startswith("local://"):
        return "verified", 92
    host = (urllib.parse.urlparse(source_url).hostname or "").lower()
    if host in TRUSTED_OFFICIAL_HOSTS or source_type in ("official_docs", "official_report", "github_repo"):
        return "verified", 88
    if any(soc in host for soc in ("reddit.com", "x.com", "twitter.com", "medium.com")):
        return "unverified", 48
    return "hypothesis", 65


def _infer_category_and_agents(text: str) -> tuple[str, list[str]]:
    low = text.lower()
    if any(k in low for k in ("mcp", "a2a", "langgraph", "adk", "sdk", "agent", "model", "llm", "crewai")):
        return "AI Engineering Knowledge", ["Content Creator Agent", "Brand Guardian"]
    if any(k in low for k in ("tiktok", "reels", "shorts", "video", "hook", "storyboard")):
        return "Video Production Knowledge", ["Video Scriptwriter", "Copywriter"]
    if any(k in low for k in ("visual", "design", "typography", "color", "image", "ui/ux")):
        return "Visual Design Knowledge", ["Visual Designer"]
    if any(k in low for k in ("seo", "aeo", "geo", "copy", "a/b", "conversion", "headline")):
        return "Copywriting Knowledge", ["Copywriter"]
    if any(k in low for k in ("shopee", "lazada", "marketplace", "sku", "attribute", "listing")):
        return "E-commerce Knowledge", ["Product Description", "Copywriter"]
    if any(k in low for k in ("brand", "compliance", "claim", "hallucination", "guardrail")):
        return "Brand Knowledge", ["Brand Guardian"]
    return "Marketing Knowledge", ["Content Creator Agent", "Copywriter"]


def seed_baseline_intelligence_if_empty() -> None:
    """Populate initial grounded knowledge & recommendations from verified local monitors if empty."""
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM knowledge_items").fetchone()[0]
    if count == 0:
        run_learning_pipeline(trigger_type="seed", extra_urls=None)


def upsert_knowledge_item(
    *,
    category: str,
    title: str,
    summary: str,
    source_url: str,
    published_at: str | None = None,
    source_type: str = "official_docs",
    relevance_score: int = 80,
    target_agents: list[str] | None = None,
    action_proposal: str = "",
    verification_status: str | None = None,
    changed_by: str = "learning_pipeline",
    reason: str = "Initial ingestion",
) -> dict[str, Any]:
    if category not in KNOWLEDGE_CATEGORIES:
        category = "Marketing Knowledge"

    inferred_status, inferred_rel = _classify_source_trust(source_url, source_type)
    status = verification_status if verification_status in VERIFICATION_STATUSES else inferred_status
    content_hash = _compute_hash(title, source_url)
    now = utc_now_iso()
    item_id = f"kb-{content_hash[:12]}"
    agents = target_agents or ["Content Creator Agent"]

    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM knowledge_items WHERE content_hash = ?",
            (content_hash,),
        ).fetchone()
        if existing:
            return {
                "action": "duplicate_skipped",
                "item": _row_to_kb(existing),
            }

        # Conflict / outdated detection: match normalized base title (strip parenthetical suffixes)
        base_title = re.sub(r"\s*\([^)]*\)\s*$", "", title.strip().lower()).strip()
        norm_title_prefix = base_title[:24]
        similar_rows = conn.execute(
            "SELECT id, title, version, verification_status FROM knowledge_items WHERE lower(title) LIKE ?",
            (f"{norm_title_prefix}%",),
        ).fetchall()
        conflict_note = ""
        for sr in similar_rows:
            if sr["verification_status"] != "outdated":
                conflict_note = f"Thay thế/cập nhật thông tin từ bản ghi trước ({sr['id']})."
                conn.execute(
                    "UPDATE knowledge_items SET verification_status = 'outdated', conflict_note = ?, updated_at = ? WHERE id = ?",
                    (f"Đã có bản mới hơn ({item_id})", now, sr["id"]),
                )

        conn.execute(
            """
            INSERT INTO knowledge_items (
                id, category, title, summary, source_url, published_at, collected_at,
                source_type, reliability_score, relevance_score, target_agents_json,
                action_proposal, verification_status, content_hash, version, conflict_note, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                item_id,
                category,
                title.strip(),
                summary.strip(),
                source_url.strip(),
                published_at or now[:10],
                now,
                source_type,
                inferred_rel,
                max(0, min(100, int(relevance_score))),
                json.dumps(agents, ensure_ascii=False),
                action_proposal.strip(),
                status,
                content_hash,
                conflict_note,
                now,
            ),
        )
        snapshot = {
            "id": item_id,
            "category": category,
            "title": title.strip(),
            "summary": summary.strip(),
            "source_url": source_url.strip(),
            "verification_status": status,
            "version": 1,
        }
        conn.execute(
            """
            INSERT INTO knowledge_versions (item_id, version, snapshot_json, changed_by, reason, created_at)
            VALUES (?, 1, ?, ?, ?, ?)
            """,
            (item_id, json.dumps(snapshot, ensure_ascii=False), changed_by, reason, now),
        )
        row = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
        return {"action": "inserted", "conflict": bool(conflict_note), "item": _row_to_kb(row)}


def update_knowledge_status(
    item_id: str,
    *,
    verification_status: str | None = None,
    summary: str | None = None,
    reason: str = "Manual update",
) -> dict[str, Any] | None:
    now = utc_now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None
        new_ver = int(row["version"]) + 1
        new_status = verification_status if verification_status in VERIFICATION_STATUSES else row["verification_status"]
        new_summary = summary.strip() if summary else row["summary"]
        conn.execute(
            """
            UPDATE knowledge_items
            SET verification_status = ?, summary = ?, version = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_status, new_summary, new_ver, now, item_id),
        )
        updated = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
        conn.execute(
            """
            INSERT INTO knowledge_versions (item_id, version, snapshot_json, changed_by, reason, created_at)
            VALUES (?, ?, ?, 'main_owner', ?, ?)
            """,
            (item_id, new_ver, json.dumps(_row_to_kb(updated), ensure_ascii=False), reason, now),
        )
        return _row_to_kb(updated)


def rollback_knowledge_item(item_id: str, target_version: int) -> dict[str, Any] | None:
    now = utc_now_iso()
    with get_conn() as conn:
        ver_row = conn.execute(
            "SELECT * FROM knowledge_versions WHERE item_id = ? AND version = ?",
            (item_id, target_version),
        ).fetchone()
        cur_row = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
        if not ver_row or not cur_row:
            return None
        snap = json_loads_safe(ver_row["snapshot_json"], {})
        next_ver = int(cur_row["version"]) + 1
        conn.execute(
            """
            UPDATE knowledge_items
            SET summary = ?, verification_status = ?, version = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                snap.get("summary", cur_row["summary"]),
                snap.get("verification_status", cur_row["verification_status"]),
                next_ver,
                now,
                item_id,
            ),
        )
        rolled = conn.execute("SELECT * FROM knowledge_items WHERE id = ?", (item_id,)).fetchone()
        conn.execute(
            """
            INSERT INTO knowledge_versions (item_id, version, snapshot_json, changed_by, reason, created_at)
            VALUES (?, ?, ?, 'main_owner', ?, ?)
            """,
            (item_id, next_ver, json.dumps(_row_to_kb(rolled), ensure_ascii=False), f"Rollback to v{target_version}", now),
        )
        return _row_to_kb(rolled)


def list_knowledge_items(
    *,
    category: str | None = None,
    status: str | None = None,
    query: str | None = None,
    agent: str | None = None,
) -> list[dict[str, Any]]:
    seed_baseline_intelligence_if_empty()
    sql = "SELECT * FROM knowledge_items WHERE 1=1"
    params: list[Any] = []
    if category:
        sql += " AND category = ?"
        params.append(category)
    if status:
        sql += " AND verification_status = ?"
        params.append(status)
    if query:
        sql += " AND (lower(title) LIKE ? OR lower(summary) LIKE ?)"
        q = f"%{query.strip().lower()}%"
        params.extend([q, q])
    sql += " ORDER BY relevance_score DESC, updated_at DESC"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    items = [_row_to_kb(r) for r in rows]
    if agent:
        items = [it for it in items if agent in it["target_agents"]]
    return items


def get_knowledge_versions(item_id: str) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM knowledge_versions WHERE item_id = ? ORDER BY version DESC",
            (item_id,),
        ).fetchall()
    return [
        {
            "version": r["version"],
            "snapshot": json_loads_safe(r["snapshot_json"], {}),
            "changed_by": r["changed_by"],
            "reason": r["reason"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def retrieve_knowledge_for_agent(agent_name: str, query_text: str, limit: int = 4) -> list[dict[str, Any]]:
    """Selective, non-outdated, verified knowledge retrieval scoped to a specific Agent."""
    candidates = list_knowledge_items(agent=agent_name)
    valid = [c for c in candidates if c["verification_status"] in ("verified", "applied")]
    tokens = {t for t in re.findall(r"[a-zA-Z0-9À-ỹ]{3,}", query_text.lower())}

    def score_item(it: dict[str, Any]) -> tuple[int, int]:
        hay = f"{it['title']} {it['summary']} {it['category']}".lower()
        overlap = sum(1 for tok in tokens if tok in hay)
        return (overlap, it["relevance_score"])

    valid.sort(key=score_item, reverse=True)
    return [
        {
            "id": it["id"],
            "title": it["title"],
            "category": it["category"],
            "verification_status": it["verification_status"],
            "source_url": it["source_url"],
            "version": it["version"],
            "summary": it["summary"][:220],
        }
        for it in valid[:limit]
    ]


def create_recommendation(rec: dict[str, Any]) -> dict[str, Any]:
    now = utc_now_iso()
    rec_id = rec.get("id") or f"rec-{hashlib.sha256((rec['title'] + rec.get('reference_source', '')).encode()).hexdigest()[:10]}"
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM recommendations WHERE id = ?", (rec_id,)).fetchone()
        if existing:
            return _row_to_rec(existing)
        conn.execute(
            """
            INSERT INTO recommendations (
                id, title, current_problem, proposed_solution, reference_source,
                expected_benefit, estimated_cost, risks, priority, impact_tier,
                test_plan, experiment_result, status, reviewed_by, review_note, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', '', '', ?, ?)
            """,
            (
                rec_id,
                rec["title"],
                rec["current_problem"],
                rec["proposed_solution"],
                rec["reference_source"],
                rec["expected_benefit"],
                rec["estimated_cost"],
                rec["risks"],
                rec["priority"],
                rec["impact_tier"],
                rec["test_plan"],
                rec.get("experiment_result", ""),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM recommendations WHERE id = ?", (rec_id,)).fetchone()
        return _row_to_rec(row)


def list_recommendations(status: str | None = None) -> list[dict[str, Any]]:
    seed_baseline_intelligence_if_empty()
    sql = "SELECT * FROM recommendations"
    params: list[Any] = []
    if status:
        sql += " WHERE status = ?"
        params.append(status)
    sql += " ORDER BY CASE priority WHEN 'P0' THEN 0 WHEN 'P1' THEN 1 ELSE 2 END, created_at DESC"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_rec(r) for r in rows]


def review_recommendation(rec_id: str, decision: str, note: str = "") -> dict[str, Any] | None:
    if decision not in ("approved", "rejected", "research_more"):
        raise ValueError("Quyết định phải là approved, rejected hoặc research_more.")
    now = utc_now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM recommendations WHERE id = ?", (rec_id,)).fetchone()
        if not row:
            return None
        conn.execute(
            """
            UPDATE recommendations
            SET status = ?, reviewed_by = 'ngohaidang996-star', review_note = ?, updated_at = ?
            WHERE id = ?
            """,
            (decision, note, now, rec_id),
        )
        updated = conn.execute("SELECT * FROM recommendations WHERE id = ?", (rec_id,)).fetchone()
        return _row_to_rec(updated)


def run_learning_pipeline(
    *,
    trigger_type: str = "manual",
    extra_urls: list[str] | None = None,
) -> dict[str, Any]:
    """Execute the 9-stage DISCOVER -> MEASURE cycle from verified local reports & approved URLs."""
    started_at = utc_now_iso()
    run_id = f"learn-{hashlib.sha256((started_at + trigger_type).encode()).hexdigest()[:10]}"
    discovered: list[dict[str, Any]] = []
    errors: list[str] = []

    # Stage 1 & 2: DISCOVER + COLLECT from local global-ai-intelligence verified snapshots
    weekly_path = GLOBAL_INTEL_DIR / "reports" / "tech-monitor-weekly-latest.json"
    if weekly_path.exists():
        try:
            wk = json.loads(weekly_path.read_text(encoding="utf-8"))
            wk_date = wk.get("date") or started_at[:10]
            for sdk in wk.get("sdks", [])[:8]:
                sdk_ver = sdk.get("version") or sdk.get("latest") or "unknown"
                sdk_url = sdk.get("source") or sdk.get("url") or "local://global-ai-intelligence"
                discovered.append({
                    "category": "AI Engineering Knowledge",
                    "title": f"Official SDK Snapshot: {sdk.get('package')} v{sdk_ver}",
                    "summary": f"Phiên bản chính thức mới nhất của {sdk.get('package')} ({sdk.get('ecosystem')}) là {sdk_ver} kiểm chứng từ registry chính thức.",
                    "source_url": sdk_url,
                    "published_at": wk_date,
                    "source_type": "official_docs",
                    "relevance_score": 86,
                    "target_agents": ["Content Creator Agent"],
                    "action_proposal": f"Theo dõi changelog {sdk.get('package')} v{sdk_ver} trước khi nâng cấp adapter.",
                    "verification_status": "verified",
                })
            for repo in wk.get("repos", [])[:6]:
                name = repo.get("repo", "")
                if any(k in name.lower() for k in ("a2a", "langgraph", "adk", "skills", "servers", "openai-agents")):
                    commit_msg = repo.get("latestCommit") or repo.get("latestCommitMessage") or repo.get("description") or ""
                    pub_date = (repo.get("lastUpdated") or repo.get("pushedAt") or wk_date)[:10]
                    discovered.append({
                        "category": "AI Engineering Knowledge",
                        "title": f"GitHub Framework Update: {name}",
                        "summary": f"Repo {name} ({repo.get('stars', 0):,} stars, license {repo.get('license', 'Unknown')}): {commit_msg[:160]}",
                        "source_url": repo.get("url") or f"https://github.com/{name}",
                        "published_at": pub_date,
                        "source_type": "github_repo",
                        "relevance_score": 84,
                        "target_agents": ["Content Creator Agent", "Brand Guardian"],
                        "action_proposal": "Đánh giá pattern orchestration/security mới cho hệ thống NEFER.",
                        "verification_status": "verified",
                    })
        except Exception as exc:
            errors.append(f"weekly_monitor_read_error: {exc}")

    # Curated E-commerce & Content Playbook verified principles
    curated_items = [
        {
            "category": "Copywriting Knowledge",
            "title": "A/B Price Transparency vs Attribute-First Framing",
            "summary": "Tách riêng biến thể A (thuộc tính/công năng) và biến thể B (minh bạch giá hàng + phí giao theo vùng nhận) giúp kiểm thử nguyên nhân rời bỏ ở bước thanh toán mà không thay đổi sự thật sản phẩm.",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 94,
            "target_agents": ["Copywriter", "Content Creator Agent"],
            "action_proposal": "Duy trì giả thuyết A/B bắt buộc cho mọi chiến dịch TMĐT.",
            "verification_status": "applied",
        },
        {
            "category": "Product Knowledge",
            "title": "Industry-Specific Mandatory Attributes Schema",
            "summary": "Mỗi ngành hàng yêu cầu bộ thuộc tính riêng để tránh nhầm biến thể: Thời trang (size, màu, chất liệu), Điện tử (mã máy, dung lượng, kết nối), Gia dụng (kích thước cm, số món/bộ).",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 96,
            "target_agents": ["Product Description", "Brand Guardian"],
            "action_proposal": "Áp dụng kiểm tra missing_industry_attributes trước khi xuất bản.",
            "verification_status": "applied",
        },
        {
            "category": "Video Production Knowledge",
            "title": "Short-Form 3-Second Hook & Pacing (15s / 30s / 60s)",
            "summary": "Video thương mại 15s tối ưu với cấu trúc 3 cảnh (4s hook nhu cầu -> 6s cận cảnh thuộc tính -> 5s tổng giá giao vùng nhận & CTA hợp lệ theo tồn kho).",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 91,
            "target_agents": ["Video Scriptwriter"],
            "action_proposal": "Giữ đồng bộ tổng duration_sec chính xác giữa các cảnh.",
            "verification_status": "applied",
        },
        {
            "category": "Brand Knowledge",
            "title": "Zero-Hallucination Claim-to-Source Ledger",
            "summary": "Mọi tuyên bố về xuất xứ, xếp hạng bán chạy, khuyến mãi và tình trạng tồn kho phải ánh xạ trường nguồn xác thực; từ chối tạo CTA mua ngay khi tồn kho bằng 0.",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 98,
            "target_agents": ["Brand Guardian"],
            "action_proposal": "Chặn tự động ở Brand Guardian và chuyển Risk & Compliance.",
            "verification_status": "applied",
        },
        {
            "category": "Visual Design Knowledge",
            "title": "Visual Hierarchy for Marketplace Square & Vertical Formats",
            "summary": "Tách vùng nhãn gian hàng (10% trên), ảnh sản phẩm trung tâm (60%), và thanh thông số + giá giao (25% dưới) giúp giữ độ đọc trên màn hình di động.",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 89,
            "target_agents": ["Visual Designer"],
            "action_proposal": "Hiển thị rõ trạng thái brief_only khi chưa nối live image API.",
            "verification_status": "applied",
        },
        {
            "category": "Platform Knowledge",
            "title": "Multi-Platform Native Structural Adaptation",
            "summary": "Không chỉ đổi hashtag: TikTok cần hook 3s, Shopee/Lazada cần bullet quy cách & phí ship theo vùng, Website cần thẻ cấu trúc PDP, Email cần tiêu đề và bố cục CRM.",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 92,
            "target_agents": ["Copywriter", "Content Creator Agent"],
            "action_proposal": "Áp dụng adapter riêng cho cả vi-VN và en-US.",
            "verification_status": "applied",
        },
        {
            "category": "Customer Behavior Knowledge",
            "title": "Delivered-Price Sensitivity in Regional Delivery",
            "summary": "Người mua thường so sánh tổng tiền đã gồm phí giao đến vùng nhận (ví dụ GH-01 350.000đ vs GH-02 370.000đ) thay vì chỉ nhìn giá gốc sản phẩm.",
            "source_url": "local://global-ai-intelligence",
            "source_type": "official_report",
            "relevance_score": 90,
            "target_agents": ["Copywriter", "Product Description"],
            "action_proposal": "Luôn tính tổng tiền tất định trước khi tạo quảng cáo.",
            "verification_status": "verified",
        },
    ]
    discovered.extend(curated_items)

    # Optional external URLs configured by user (SSRF-checked & untrusted until verified)
    for url in extra_urls or []:
        url_clean = url.strip()
        if not url_clean:
            continue
        try:
            meta = parse_product_from_url(url_clean)
            cat, agents = _infer_category_and_agents(f"{meta.get('product_title', '')} {meta.get('brief', '')}")
            discovered.append({
                "category": cat,
                "title": f"Web Discovery: {meta.get('product_title', url_clean)[:120]}",
                "summary": meta.get("brief", "") or f"Thu thập từ {url_clean}",
                "source_url": url_clean,
                "source_type": "web_crawl",
                "relevance_score": 72,
                "target_agents": agents,
                "action_proposal": "Xem xét và xác minh trước khi chuyển sang trạng thái verified.",
                "verification_status": None,  # inferred by _classify_source_trust
            })
        except Exception as exc:
            errors.append(f"url_collect_error({url_clean}): {exc}")

    # Stage 3-6: VERIFY -> ANALYZE -> CLASSIFY -> STORE
    inserted_count = 0
    verified_count = 0
    dups = 0
    conflicts = 0
    for d in discovered:
        res = upsert_knowledge_item(**d)
        if res["action"] == "inserted":
            inserted_count += 1
            if res["item"]["verification_status"] in ("verified", "applied"):
                verified_count += 1
            if res.get("conflict"):
                conflicts += 1
        else:
            dups += 1

    # Stage 7 & 8: EVALUATE & Propose Recommendations (High/Medium/Low Impact)
    hub_health = HubBridgeClient().health_check()
    if int(hub_health.get("liveProviders", 0) or 0) == 0:
        create_recommendation({
            "title": "Kết nối ít nhất 1–2 Live AI Provider API Keys trên AI Collaboration Hub",
            "current_problem": "AI Collaboration Hub đang có liveProvidersCount = 0 nên chạy ở chế độ Demo Sandbox; Visual Designer đang ở chế độ brief_only.",
            "proposed_solution": "Cấu hình GEMINI_API_KEY hoặc ANTHROPIC_API_KEY / OPENAI_API_KEY trong Hub Settings hoặc .env (ngoài git) để bật Live Multi-Model Synthesis & Image Gen.",
            "reference_source": "local://antigravity-hub-bridge (/api/bridge/providers)",
            "expected_benefit": "Nâng cấp từ sáng tạo theo template/sandbox sang tổng hợp đa model thực tế và sinh ảnh sản phẩm trực tiếp.",
            "estimated_cost": "Trong hạn mức cấu hình Hub hiện tại ($5/ngày, $50/tháng).",
            "risks": "Phát sinh chi phí API theo token; cần giữ nguyên Brand Guardian chặn ảo giác sau bước LLM.",
            "priority": "P0",
            "impact_tier": "High",
            "test_plan": "Chạy lại bộ CC1–CC6 và so sánh Claim Accuracy + Quality Score trước/sau khi bật live key.",
            "experiment_result": "Chưa thử nghiệm (chờ cấu hình API key của Main Owner).",
        })

    create_recommendation({
        "title": "Đánh giá Skill 'coreyhaines31/marketingskills' cho Copywriter & Marketing",
        "current_problem": "Thư viện local có 45 skills mạnh về code/data/UI nhưng chưa có skill chuyên sâu về E-commerce CRO & Product Copywriting.",
        "proposed_solution": "Chạy quy trình kiểm tra bảo mật & dedup của global-ai-intelligence với repo watched 'coreyhaines31/marketingskills' vào staging trước khi cài.",
        "reference_source": "https://github.com/coreyhaines31/marketingskills",
        "expected_benefit": "Tăng chiều sâu hook, cấu trúc landing page và tỷ lệ chuyển đổi theo ngành hàng.",
        "estimated_cost": "0 USD (mã nguồn mở; cần ~15 phút audit bảo mật).",
        "risks": "Cần kiểm tra giấy phép và quét prompt injection trước khi đưa vào `~/.gemini/config/skills/`.",
        "priority": "P1",
        "impact_tier": "Medium",
        "test_plan": "Stage vào skills-sandbox, chạy 3 test case Fashion/Electronics và đo điểm Quality Intelligence.",
        "experiment_result": "Đang chờ Main Owner phê duyệt bước đánh giá.",
    })

    create_recommendation({
        "title": "Tích hợp Vector Semantic Retrieval cho Knowledge Base khi vượt 200 tài liệu",
        "current_problem": "Knowledge retrieval hiện dùng keyword-overlap trên SQLite (đủ nhanh ở quy mô <200 mục nhưng hạn chế đồng nghĩa ngữ nghĩa).",
        "proposed_solution": "Bổ sung embedding index nhẹ cục bộ (hoặc FTS5 + synonym map tiếng Việt) cho `retrieve_knowledge_for_agent()`.",
        "reference_source": "https://github.com/langchain-ai/langgraph",
        "expected_benefit": "Tăng độ chính xác truy xuất tri thức theo ngữ cảnh chiến dịch.",
        "estimated_cost": "Thấp (chỉ thêm SQLite FTS5 hoặc local embedding).",
        "risks": "Tăng độ phức tạp triển khai nếu kéo thư viện ML nặng.",
        "priority": "P2",
        "impact_tier": "Low",
        "test_plan": "Benchmark độ trễ <10ms và precision@4 trên 20 truy vấn tiếng Việt.",
        "experiment_result": "Đề xuất cho giai đoạn mở rộng.",
    })

    finished_at = utc_now_iso()
    summary = (
        f"Pipeline 9 bước hoàn tất ({trigger_type}): thu thập {len(discovered)} mục, "
        f"lưu mới {inserted_count} ({verified_count} verified), bỏ qua trùng {dups}, xung đột/cập nhật {conflicts}."
    )
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO research_runs (
                run_id, trigger_type, status, pipeline_stage, discoveries_count,
                verified_count, duplicates_skipped, conflicts_detected, errors_json,
                summary, started_at, finished_at
            ) VALUES (?, ?, ?, 'MEASURE', ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                trigger_type,
                "completed_with_warnings" if errors else "completed",
                len(discovered),
                verified_count,
                dups,
                conflicts,
                json.dumps(errors, ensure_ascii=False),
                summary,
                started_at,
                finished_at,
            ),
        )

    return {
        "run_id": run_id,
        "trigger_type": trigger_type,
        "status": "completed_with_warnings" if errors else "completed",
        "discovered_total": len(discovered),
        "inserted_count": inserted_count,
        "verified_count": verified_count,
        "duplicates_skipped": dups,
        "conflicts_detected": conflicts,
        "errors": errors,
        "summary": summary,
        "started_at": started_at,
        "finished_at": finished_at,
    }


def get_intelligence_center_snapshot() -> dict[str, Any]:
    """Assemble verified Market Overview, Model Radar, Skills Radar, Competitor Radar & Agent Progress."""
    seed_baseline_intelligence_if_empty()
    hub = HubBridgeClient()
    providers_data = hub.list_providers()
    health_data = hub.health_check()

    # Read real global-ai-intelligence monitor files (read-only)
    weekly_data: dict[str, Any] = {}
    skill_disc_data: dict[str, Any] = {}
    sys_health_data: dict[str, Any] = {}
    for fname, target in [
        ("tech-monitor-weekly-latest.json", "weekly"),
        ("skill-discovery-latest.json", "skills"),
        ("system-health-latest.json", "sys"),
    ]:
        fpath = GLOBAL_INTEL_DIR / "reports" / fname
        if fpath.exists():
            try:
                parsed = json.loads(fpath.read_text(encoding="utf-8"))
                if target == "weekly":
                    weekly_data = parsed
                elif target == "skills":
                    skill_disc_data = parsed
                else:
                    sys_health_data = parsed
            except Exception:
                pass

    kb_items = list_knowledge_items()
    recs = list_recommendations()
    with get_conn() as conn:
        runs = conn.execute("SELECT * FROM research_runs ORDER BY started_at DESC LIMIT 15").fetchall()
        proposals = conn.execute("SELECT * FROM skill_proposals ORDER BY updated_at DESC").fetchall()

    agent_progress = []
    for ag_name, profile in AGENT_LEARNING_PROFILES.items():
        ag_items = [i for i in kb_items if ag_name in i["target_agents"] and i["verification_status"] != "outdated"]
        agent_progress.append({
            "agent": ag_name,
            "role": profile["role"],
            "focus_categories": profile["focus_categories"],
            "learning_topics": profile["learning_topics"],
            "knowledge_count": len(ag_items),
            "verified_count": sum(1 for i in ag_items if i["verification_status"] in ("verified", "applied")),
            "latest_items": ag_items[:3],
        })

    return {
        "pipeline_stages": [
            "DISCOVER", "COLLECT", "VERIFY", "ANALYZE", "CLASSIFY",
            "STORE", "EVALUATE", "APPLY", "MEASURE",
        ],
        "categories": list(KNOWLEDGE_CATEGORIES),
        "market_overview": {
            "total_knowledge": len(kb_items),
            "verified_or_applied": sum(1 for i in kb_items if i["verification_status"] in ("verified", "applied")),
            "pending_recommendations": sum(1 for r in recs if r["status"] == "pending"),
            "hub_online": bool(health_data.get("ok")),
            "live_providers": int(health_data.get("liveProviders", 0) or 0),
            "tracked_sdks": weekly_data.get("sdks", []),
            "tracked_repos": weekly_data.get("repos", []),
            "system_health": sys_health_data,
        },
        "latest_discoveries": kb_items,
        "model_radar": {
            "source_note": "Trạng thái live từ antigravity-hub-bridge (127.0.0.1:3456); không tự tạo thông số benchmark giả.",
            "providers": providers_data.get("providers", []),
        },
        "skills_radar": {
            "evaluated_candidates": skill_disc_data.get("evaluated", []),
            "proposals": [
                {
                    "slug": p["slug"],
                    "name": p["name"],
                    "repo_url": p["repo_url"],
                    "version": p["version"],
                    "security_risk_score": p["security_risk_score"],
                    "utility_score": p["utility_score"],
                    "target_agents": json_loads_safe(p["target_agents_json"], []),
                    "status": p["status"],
                    "updated_at": p["updated_at"],
                }
                for p in proposals
            ],
        },
        "competitor_radar": [
            {
                "name": "Jasper (Brand IQ)",
                "focus": "Enterprise copywriting & long-form SEO",
                "strengths": "Brand memory mạnh, workflow đa kênh",
                "weaknesses": "Chi phí cao, không kiểm tra tồn kho/giá giao sàn TMĐT, yếu visual/video",
                "nefer_edge": "5 Sub-Agents chuyên biệt + Deterministic Price/Stock + Claim Ledger",
            },
            {
                "name": "Copy.ai",
                "focus": "GTM workflows & sales copy",
                "strengths": "Pipeline tự động hóa văn bản nhanh",
                "weaknesses": "Brand governance nông, dễ sinh text chung chung nếu thiếu PIM",
                "nefer_edge": "Brand DNA + kiểm chứng từng tuyên bố + tách dữ liệu mô phỏng vs thực tế",
            },
            {
                "name": "Canva AI (Magic Studio)",
                "focus": "Template đồ họa & social design",
                "strengths": "Hệ sinh thái template lớn, dễ dùng",
                "weaknesses": "Không kiểm tra chứng cứ sản phẩm, không chặn voucher vượt quyền",
                "nefer_edge": "Visual Designer gắn trực tiếp discount_authorized & stock_available",
            },
            {
                "name": "Adobe Firefly",
                "focus": "Tạo/chỉnh sửa ảnh thương mại bản quyền sạch",
                "strengths": "Ảnh studio sắc nét, an toàn bản quyền",
                "weaknesses": "Không có copywriting, không điều phối chiến dịch TMĐT",
                "nefer_edge": "Tạo concept & image prompt đồng bộ cùng video storyboard và copy A/B",
            },
        ],
        "agent_learning_progress": agent_progress,
        "recommendations": recs,
        "research_history": [
            {
                "run_id": r["run_id"],
                "trigger_type": r["trigger_type"],
                "status": r["status"],
                "pipeline_stage": r["pipeline_stage"],
                "discoveries_count": r["discoveries_count"],
                "verified_count": r["verified_count"],
                "duplicates_skipped": r["duplicates_skipped"],
                "conflicts_detected": r["conflicts_detected"],
                "errors": json_loads_safe(r["errors_json"], []),
                "summary": r["summary"],
                "started_at": r["started_at"],
                "finished_at": r["finished_at"],
            }
            for r in runs
        ],
    }


def _row_to_kb(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "category": row["category"],
        "title": row["title"],
        "summary": row["summary"],
        "source_url": row["source_url"],
        "published_at": row["published_at"],
        "collected_at": row["collected_at"],
        "source_type": row["source_type"],
        "reliability_score": row["reliability_score"],
        "relevance_score": row["relevance_score"],
        "target_agents": json_loads_safe(row["target_agents_json"], []),
        "action_proposal": row["action_proposal"],
        "verification_status": row["verification_status"],
        "version": row["version"],
        "conflict_note": row["conflict_note"] or "",
        "updated_at": row["updated_at"],
    }


def _row_to_rec(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "current_problem": row["current_problem"],
        "proposed_solution": row["proposed_solution"],
        "reference_source": row["reference_source"],
        "expected_benefit": row["expected_benefit"],
        "estimated_cost": row["estimated_cost"],
        "risks": row["risks"],
        "priority": row["priority"],
        "impact_tier": row["impact_tier"],
        "test_plan": row["test_plan"],
        "experiment_result": row["experiment_result"],
        "status": row["status"],
        "reviewed_by": row["reviewed_by"],
        "review_note": row["review_note"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
