"""Read-only connector to local global-ai-intelligence skill metadata and reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

GLOBAL_INTEL_DIR = Path.home() / ".gemini" / "config" / "skills" / "global-ai-intelligence"


def get_intelligence_summary() -> dict[str, Any]:
    """Read global-ai-intelligence status safely without altering any existing skill files."""
    if not GLOBAL_INTEL_DIR.exists():
        return {
            "available": False,
            "skill_name": "global-ai-intelligence",
            "note": "Thư mục skill global-ai-intelligence chưa có trên môi trường hiện tại.",
            "latest_reports": [],
        }

    reports_dir = GLOBAL_INTEL_DIR / "reports"
    report_files: list[str] = []
    if reports_dir.exists():
        for p in sorted(reports_dir.rglob("*")):
            if p.is_file() and p.suffix in (".md", ".json"):
                report_files.append(p.name)

    config_path = GLOBAL_INTEL_DIR / "config" / "intelligence-config.json"
    domains: list[str] = []
    if config_path.exists():
        try:
            cfg = json.loads(config_path.read_text(encoding="utf-8"))
            domains = list(cfg.get("domains", [])) if isinstance(cfg.get("domains"), list) else []
        except Exception:
            domains = []

    return {
        "available": True,
        "skill_name": "global-ai-intelligence",
        "path": str(GLOBAL_INTEL_DIR),
        "domains_tracked": domains,
        "latest_reports": report_files[-8:],
        "note": "Kết nối chỉ đọc (read-only) tới global-ai-intelligence.",
    }
