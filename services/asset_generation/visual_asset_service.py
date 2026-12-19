"""Visual asset service: honest creative brief & local wireframe preview (no fake AI image claims)."""

from __future__ import annotations

import base64
import io
import os
from typing import Any

from PIL import Image, ImageDraw, ImageFont


def get_image_provider_status() -> dict[str, Any]:
    has_gemini = bool(os.environ.get("GEMINI_API_KEY"))
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    live_available = has_gemini or has_openai
    return {
        "live_image_generation_configured": live_available,
        "mode": "live_provider" if live_available else "brief_only",
        "note": (
            "Đã cấu hình provider tạo ảnh live."
            if live_available
            else "Chưa cấu hình API tạo ảnh ngoài; hệ thống trả creative brief + khung bố cục wireframe minh họa (brief_only)."
        ),
    }


def render_wireframe_preview_base64(
    *,
    product_title: str,
    offer_id: str,
    seller: str,
    overlay_lines: list[str],
    palette: list[str],
) -> dict[str, Any]:
    """Generate a clean 800x800 wireframe layout card in-memory for visual hierarchy preview."""
    status = get_image_provider_status()
    img = Image.new("RGB", (800, 800), (245, 247, 250))
    draw = ImageDraw.Draw(img)

    # Header bar
    draw.rectangle([(0, 0), (800, 96)], fill=(20, 32, 54))
    font = ImageFont.load_default()
    draw.text((32, 24), f"NEFER CREATIVE WIREFRAME | {offer_id} ({seller})", fill=(255, 255, 255), font=font)
    draw.text((32, 52), "STATUS: BRIEF_ONLY (LAYOUT PREVIEW - NOT FINAL PHOTO)", fill=(160, 210, 255), font=font)

    # Product focal zone
    draw.rounded_rectangle([(80, 140), (720, 520)], radius=24, fill=(228, 234, 243), outline=(45, 95, 165), width=3)
    draw.text((220, 305), f"[PRODUCT FOCUS: {product_title.upper()}]", fill=(20, 32, 54), font=font)
    draw.text((230, 340), f"Palette: {', '.join(palette[:3])}", fill=(75, 90, 115), font=font)

    # Text overlay zone
    draw.rounded_rectangle([(80, 550), (720, 740)], radius=18, fill=(255, 255, 255), outline=(210, 218, 230), width=2)
    y = 576
    for ln in overlay_lines[:4]:
        draw.text((104, y), ln[:86], fill=(24, 30, 44), font=font)
        y += 34

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "mode": status["mode"],
        "is_wireframe_only": not status["live_image_generation_configured"],
        "dimensions": "800x800",
        "mime_type": "image/png",
        "data_url": f"data:image/png;base64,{b64}",
        "note": status["note"],
    }
