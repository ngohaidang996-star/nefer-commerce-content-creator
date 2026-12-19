"""Skill discovery and selective task-based routing (never overwrites existing skills)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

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
    installed: list[str] = []
    if LOCAL_SKILLS_DIR.exists():
        installed = sorted(
            p.name for p in LOCAL_SKILLS_DIR.iterdir()
            if p.is_dir() and (p / "SKILL.md").exists()
        )
    return {
        "local_skills_path": str(LOCAL_SKILLS_DIR),
        "installed_count": len(installed),
        "installed_skills": installed,
        "content_creator_domains": CONTENT_CREATOR_SKILLS,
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
