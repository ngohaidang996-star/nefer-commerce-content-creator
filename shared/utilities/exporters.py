"""Export utilities for DOCX, PDF, CSV, and JSON deliverables with full Vietnamese Unicode support."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from docx import Document
from PIL import Image, ImageDraw, ImageFont

UNICODE_FONT_CANDIDATES = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


def load_unicode_font(size: int = 20) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for path in UNICODE_FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def export_json_bytes(result: dict[str, Any]) -> bytes:
    return json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")


def export_csv_bytes(result: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    output = result.get("output", {})
    writer.writerow(["case_id", "agent", "status", "handoff_to", "field", "content"])

    base_fields = [
        ("decision", result.get("decision", "")),
        ("listing_title", output.get("listing_title") or ""),
        ("listing_description", output.get("listing_description") or ""),
        ("ad_A", output.get("ad_A") or ""),
        ("ad_B", output.get("ad_B") or ""),
        ("image_prompt", output.get("image_prompt") or ""),
    ]
    for field_name, val in base_fields:
        writer.writerow([
            result.get("case_id", ""),
            result.get("agent", ""),
            result.get("status", ""),
            result.get("handoff_to") or "",
            field_name,
            val,
        ])

    for pv in output.get("platform_versions") or []:
        writer.writerow([
            result.get("case_id", ""),
            result.get("agent", ""),
            result.get("status", ""),
            result.get("handoff_to") or "",
            f"platform:{pv.get('platform', '')}",
            pv.get("copy", ""),
        ])

    for bc in output.get("blocked_claims") or []:
        writer.writerow([
            result.get("case_id", ""),
            result.get("agent", ""),
            result.get("status", ""),
            result.get("handoff_to") or "",
            "blocked_claim",
            f"{bc.get('claim', '')} | Ly do: {bc.get('reason', '')} | Thay the: {bc.get('replacement', '')}",
        ])

    return buf.getvalue().encode("utf-8-sig")


def export_docx_bytes(result: dict[str, Any]) -> bytes:
    doc = Document()
    output = result.get("output", {})
    doc.add_heading(f"NEFER AI CONTENT STUDIO - Case {result.get('case_id', '')}", level=1)
    doc.add_paragraph(
        f"Agent: {result.get('agent', '')} | Status: {result.get('status', '')} | "
        f"Handoff: {result.get('handoff_to') or 'N/A'}"
    )
    doc.add_paragraph(f"Decision: {result.get('decision', '')}")

    doc.add_heading("1. Product Listing & A/B Ads", level=2)
    doc.add_paragraph(f"Title: {output.get('listing_title') or 'N/A'}")
    doc.add_paragraph(f"Description: {output.get('listing_description') or 'N/A'}")
    doc.add_paragraph(f"Ad Version A: {output.get('ad_A') or 'N/A'}")
    doc.add_paragraph(f"Ad Version B: {output.get('ad_B') or 'N/A'}")

    platform_versions = output.get("platform_versions") or []
    if platform_versions:
        doc.add_heading("2. Multi-Platform Adaptation", level=2)
        for pv in platform_versions:
            doc.add_paragraph(f"[{pv.get('platform')}] ({pv.get('format')})\n{pv.get('copy')}")

    if output.get("visual_brief"):
        doc.add_heading("3. Visual Creative Brief", level=2)
        doc.add_paragraph(json.dumps(output["visual_brief"], ensure_ascii=False, indent=2))
        if output.get("image_prompt"):
            doc.add_paragraph(f"Image Prompt: {output['image_prompt']}")

    if output.get("video_storyboard"):
        doc.add_heading("4. Video Storyboard", level=2)
        sb = output["video_storyboard"]
        doc.add_paragraph(f"Concept: {sb.get('concept', '')} | Total: {sb.get('total_duration_sec', 0)}s")
        for sc in sb.get("scenes", []):
            doc.add_paragraph(
                f"Scene {sc.get('scene')} ({sc.get('duration_sec')}s) [{sc.get('shot_type')}]: "
                f"{sc.get('voice_over')} | Text: {sc.get('on_screen_text')}"
            )

    doc.add_heading("5. Claims, Sources & Blocked Claims", level=2)
    for cs in output.get("claims_and_sources") or []:
        if isinstance(cs, dict):
            doc.add_paragraph(f"- [VERIFIED] {cs.get('claim')}: {cs.get('value')} <- {cs.get('source')}")
    for bc in output.get("blocked_claims") or []:
        doc.add_paragraph(
            f"- [BLOCKED] {bc.get('claim')} | Reason: {bc.get('reason')} | Safe alt: {bc.get('replacement')}"
        )

    qa = output.get("quality_assessment")
    if qa:
        doc.add_heading("6. Content Quality Intelligence", level=2)
        doc.add_paragraph(f"Overall Score: {qa.get('overall_score')}/100")
        for k, v in (qa.get("dimensions") or {}).items():
            doc.add_paragraph(f"- {k}: {v.get('score')}/100 ({v.get('reason')})")

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def export_pdf_bytes(result: dict[str, Any]) -> bytes:
    """Render a crisp Vietnamese-Unicode multi-page PDF report using system TrueType fonts."""
    output = result.get("output", {})
    sections: list[tuple[str, bool]] = [
        (f"NEFER AI CONTENT STUDIO — CASE {result.get('case_id', '')}", True),
        (f"Status: {result.get('status', '')} | Handoff: {result.get('handoff_to') or 'N/A'}", False),
        (f"Quyết định: {result.get('decision', '')}", False),
        ("", False),
        ("1. SẢN PHẨM & QUẢNG CÁO A/B", True),
        (f"Tiêu đề: {output.get('listing_title') or 'N/A'}", False),
        (f"Mô tả: {output.get('listing_description') or 'N/A'}", False),
        (f"Mẫu A: {output.get('ad_A') or 'N/A'}", False),
        (f"Mẫu B: {output.get('ad_B') or 'N/A'}", False),
        ("", False),
    ]

    pvs = output.get("platform_versions") or []
    if pvs:
        sections.append(("2. ĐA NỀN TẢNG", True))
        for p in pvs:
            sections.append((f"[{p.get('platform')}] {p.get('copy', '').replace(chr(10), ' | ')}", False))
        sections.append(("", False))

    sections.append(("3. CHỨNG CỨ & KIỂM SOÁT TUÂN THỦ", True))
    sections.append(("Evidence: " + ", ".join(result.get("evidence") or []), False))
    for c in output.get("claims_and_sources") or []:
        if isinstance(c, dict):
            sections.append((f"✓ {c.get('claim')}: {c.get('value')} (Nguồn: {c.get('source')})", False))

    blocked = output.get("blocked_claims") or []
    sections.append((f"Tuyên bố bị chặn ({len(blocked)}):", True))
    for b in blocked:
        sections.append((f"✗ {b.get('claim', '')} — Lý do: {b.get('reason', '')} | Thay thế: {b.get('replacement', '')}", False))

    qa = output.get("quality_assessment") or {}
    if qa:
        sections.append(("", False))
        sections.append((f"4. QUALITY INTELLIGENCE: {qa.get('overall_score', 0)}/100", True))
        for k, v in (qa.get("dimensions") or {}).items():
            sections.append((f"• {k}: {v.get('score')}/100 — {v.get('reason')}", False))

    width, height = 1240, 1754
    margin_x, margin_y = 72, 72
    body_font = load_unicode_font(22)
    head_font = load_unicode_font(26)
    max_width_px = width - 2 * margin_x

    pages: list[Image.Image] = []
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = margin_y

    def new_page() -> None:
        nonlocal img, draw, y
        pages.append(img)
        img = Image.new("RGB", (width, height), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        y = margin_y

    for text, is_heading in sections:
        font = head_font if is_heading else body_font
        line_step = 38 if is_heading else 31
        if not text:
            y += 14
            continue

        words = text.split(" ")
        cur = ""
        wrapped_lines: list[str] = []
        for w in words:
            candidate = (cur + " " + w).strip()
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if bbox[2] - bbox[0] <= max_width_px or not cur:
                cur = candidate
            else:
                wrapped_lines.append(cur)
                cur = w
        if cur:
            wrapped_lines.append(cur)

        for wl in wrapped_lines:
            if y + line_step > height - margin_y:
                new_page()
            color = (15, 23, 42) if is_heading else (51, 65, 85)
            draw.text((margin_x, y), wl, fill=color, font=font)
            y += line_step

    pages.append(img)
    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:])
    return buf.getvalue()
