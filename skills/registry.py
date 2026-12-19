"""Skill discovery, selective routing, and safe proposal/rollback management."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from services.storage.nefer_db import get_conn, json_loads_safe
from shared.schemas.contracts import utc_now_iso

LOCAL_SKILLS_DIR = Path.home() / ".gemini" / "config" / "skills"

CONTENT_CREATOR_SKILLS: dict[str, dict[str, Any]] = {
    "content_research": {
        "domain": "Research Skills",
        "local_counterparts": ["market-research", "deep-research", "competitive-analysis", "customer-research", "global-ai-intelligence"],
        "purpose": "Phân tích bối cảnh thị trường, đối tượng và xu hướng nội dung có nguồn kiểm chứng.",
    },
    "product_copywriting": {
        "domain": "Copywriting Skills",
        "local_counterparts": ["humanizer", "doc-coauthoring"],
        "purpose": "Viết tiêu đề, mô tả theo ngành hàng và hai biến thể quảng cáo A/B.",
    },
    "social_media_content": {
        "domain": "Social Media & Marketing Skills",
        "local_counterparts": ["competitive-analysis"],
        "purpose": "Chuyển thể cấu trúc nội dung thực sự theo TikTok, Facebook, Instagram, YouTube, Shopee, Lazada, Website, Email.",
    },
    "visual_content": {
        "domain": "Image Generation & UI/UX Skills",
        "local_counterparts": ["frontend-design", "ui-ux-pro-max", "diagram-design"],
        "purpose": "Xây dựng creative brief, layout, text overlay và image prompt.",
    },
    "video_storytelling": {
        "domain": "Video Skills",
        "local_counterparts": ["ppt-master"],
        "purpose": "Thiết kế hook, bảng phân cảnh theo thời lượng (15s/30s/60s), voice-over và CTA.",
    },
    "brand_voice": {
        "domain": "Brand Governance Skills",
        "local_counterparts": ["writing-for-agents"],
        "purpose": "Áp dụng Brand DNA Memory (tone, từ vựng ưu tiên, từ cấm).",
    },
    "content_quality": {
        "domain": "Quality Assurance & Security Skills",
        "local_counterparts": ["verification-before-completion", "security-audit", "antigravity-collaboration-hub"],
        "purpose": "Đối chiếu tuyên bố với nguồn, tính tổng tiền tất định, kiểm tra tồn kho và chấm điểm 7 tiêu chí.",
    },
}


def inventory_installed_skills() -> dict[str, Any]:
    installed: list[dict[str, Any]] = []
    if LOCAL_SKILLS_DIR.exists():
        for p in sorted(LOCAL_SKILLS_DIR.iterdir(), key=lambda x: x.name):
            skill_md = p / "SKILL.md"
            if p.is_dir() and skill_md.exists():
                desc = ""
                try:
                    lines = skill_md.read_text(encoding="utf-8", errors="ignore").splitlines()[:12]
                    desc = " ".join(ln.strip() for ln in lines if ln.strip() and ln.strip() != "---")[:180]
                except OSError:
                    desc = ""
                mapped_agents = [
                    k for k, v in CONTENT_CREATOR_SKILLS.items()
                    if p.name in v["local_counterparts"]
                ]
                installed.append({
                    "slug": p.name,
                    "name": p.name,
                    "description": desc or "Installed local Antigravity skill",
                    "source": "Local Antigravity Skills",
                    "repo_url": "",
                    "version": "installed",
                    "updated_at": "verified-local",
                    "mapped_domains": mapped_agents,
                    "security_status": "verified_local_readonly",
                    "install_status": "installed",
                })

    with get_conn() as conn:
        proposals = conn.execute("SELECT * FROM skill_proposals ORDER BY updated_at DESC").fetchall()

    return {
        "local_skills_path": str(LOCAL_SKILLS_DIR),
        "installed_count": len(installed),
        "installed_skills": [s["slug"] for s in installed],
        "skills_detailed": installed,
        "content_creator_domains": CONTENT_CREATOR_SKILLS,
        "proposals": [
            {
                "slug": r["slug"],
                "name": r["name"],
                "repo_url": r["repo_url"],
                "version": r["version"],
                "security_risk_score": r["security_risk_score"],
                "utility_score": r["utility_score"],
                "target_agents": json_loads_safe(r["target_agents_json"], []),
                "status": r["status"],
                "updated_at": r["updated_at"],
            }
            for r in proposals
        ],
    }


def propose_skill_candidate(payload: dict[str, Any]) -> dict[str, Any]:
    """Record a vetted skill proposal in SQLite without touching ~/.gemini/config/skills/."""
    slug = str(payload.get("slug") or "").strip().lower().replace(" ", "-")
    name = str(payload.get("name") or slug).strip()
    repo_url = str(payload.get("repo_url") or "").strip()
    if not slug or not repo_url:
        raise ValueError("slug và repo_url là bắt buộc.")
    risk_score = int(payload.get("security_risk_score", 0))
    utility_score = int(payload.get("utility_score", 80))
    status = "rejected_security" if risk_score >= 55 else "proposed"
    now = utc_now_iso()

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO skill_proposals (
                slug, name, repo_url, version, security_risk_score, utility_score,
                target_agents_json, status, previous_state_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '{}', ?)
            ON CONFLICT(slug) DO UPDATE SET
                name = excluded.name,
                repo_url = excluded.repo_url,
                security_risk_score = excluded.security_risk_score,
                utility_score = excluded.utility_score,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (
                slug,
                name,
                repo_url,
                str(payload.get("version") or "candidate-v1"),
                risk_score,
                utility_score,
                json.dumps(payload.get("target_agents") or ["Content Creator Agent"], ensure_ascii=False),
                status,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM skill_proposals WHERE slug = ?", (slug,)).fetchone()
    return {
        "slug": row["slug"],
        "name": row["name"],
        "repo_url": row["repo_url"],
        "version": row["version"],
        "security_risk_score": row["security_risk_score"],
        "utility_score": row["utility_score"],
        "target_agents": json_loads_safe(row["target_agents_json"], []),
        "status": row["status"],
        "updated_at": row["updated_at"],
    }


def act_on_skill_proposal(slug: str, action: str) -> dict[str, Any] | None:
    if action not in ("approve", "rollback"):
        raise ValueError("action phải là approve hoặc rollback.")
    now = utc_now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM skill_proposals WHERE slug = ?", (slug,)).fetchone()
        if not row:
            return None
        if int(row["security_risk_score"]) >= 55 and action == "approve":
            raise ValueError("Skill vượt ngưỡng rủi ro bảo mật (>=55); bị từ chối phê duyệt.")

        prev_snap = {"status": row["status"], "version": row["version"]}
        new_status = "approved_staged" if action == "approve" else "rolled_back"
        conn.execute(
            "UPDATE skill_proposals SET status = ?, previous_state_json = ?, updated_at = ? WHERE slug = ?",
            (new_status, json.dumps(prev_snap), now, slug),
        )
        updated = conn.execute("SELECT * FROM skill_proposals WHERE slug = ?", (slug,)).fetchone()
    return {
        "slug": updated["slug"],
        "name": updated["name"],
        "status": updated["status"],
        "updated_at": updated["updated_at"],
    }


def select_skills_for_task(
    *,
    needs_research: bool,
    needs_visual: bool,
    needs_video: bool,
    has_platforms: bool,
) -> list[dict[str, Any]]:
    """Select ONLY the skills relevant to the current request (no blind invocation)."""
    selected_keys = ["product_copywriting", "brand_voice", "content_quality"]
    if needs_research:
        selected_keys.append("content_research")
    if has_platforms:
        selected_keys.append("social_media_content")
    if needs_visual:
        selected_keys.append("visual_content")
    if needs_video:
        selected_keys.append("video_storytelling")

    installed_set: set[str] = set()
    if LOCAL_SKILLS_DIR.exists():
        installed_set = {p.name for p in LOCAL_SKILLS_DIR.iterdir() if p.is_dir()}

    out: list[dict[str, Any]] = []
    for key in selected_keys:
        meta = CONTENT_CREATOR_SKILLS[key]
        available_local = [s for s in meta["local_counterparts"] if s in installed_set]
        out.append({
            "skill": key,
            "domain": meta["domain"],
            "purpose": meta["purpose"],
            "matched_local_skills": available_local,
        })
    return out
