"""Export utilities for DOCX, PDF, CSV, and JSON deliverables."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from docx import Document
from PIL import Image, ImageDraw, ImageFont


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
    """Render a clean multi-section summary PDF using Pillow without external binary dependencies."""
    output = result.get("output", {})
    lines: list[str] = [
        f"NEFER AI CONTENT STUDIO - CASE {result.get('case_id', '')}",
        f"Status: {result.get('status', '')} | Handoff: {result.get('handoff_to') or 'N/A'}",
        f"Decision: {result.get('decision', '')}",
        "",
        f"Listing Title: {output.get('listing_title') or 'N/A'}",
        f"Listing Description: {output.get('listing_description') or 'N/A'}",
        "",
        f"Ad Version A: {output.get('ad_A') or 'N/A'}",
        f"Ad Version B: {output.get('ad_B') or 'N/A'}",
        "",
        "Evidence Fields: " + ", ".join(result.get("evidence") or []),
    ]

    blocked = output.get("blocked_claims") or []
    lines.append(f"Blocked Claims ({len(blocked)}):")
    for b in blocked:
        lines.append(f"  * {b.get('claim', '')} -> {b.get('reason', '')}")

    qa = output.get("quality_assessment") or {}
    if qa:
        lines.append(f"Quality Score: {qa.get('overall_score', 0)}/100")

    width, height = 1240, 1754
    margin_x, margin_y = 70, 70
    line_height = 28
    max_chars = 92

    wrapped: list[str] = []
    for raw in lines:
        if not raw:
            wrapped.append("")
            continue
        words = raw.split(" ")
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= max_chars:
                cur = (cur + " " + w).strip()
            else:
                wrapped.append(cur)
                cur = w
        if cur:
            wrapped.append(cur)

    font = ImageFont.load_default()
    pages: list[Image.Image] = []
    y = margin_y
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    for line in wrapped:
        if y + line_height > height - margin_y:
            pages.append(img)
            img = Image.new("RGB", (width, height), (255, 255, 255))
            draw = ImageDraw.Draw(img)
            y = margin_y
        draw.text((margin_x, y), line, fill=(24, 30, 44), font=font)
        y += line_height
    pages.append(img)

    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:])
    return buf.getvalue()
