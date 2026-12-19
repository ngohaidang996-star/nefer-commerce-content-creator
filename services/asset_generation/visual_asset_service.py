"""Visual asset service: crisp layout wireframe preview with Unicode typography & aspect ratios."""

from __future__ import annotations

import base64
import io
import os
from typing import Any

from PIL import Image, ImageDraw

from shared.utilities.exporters import load_unicode_font

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "1:1": (800, 800),
    "4:5": (800, 1000),
    "9:16": (720, 1280),
    "16:9": (1280, 720),
}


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


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    s = hex_color.lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except ValueError:
            return fallback
    return fallback


def render_wireframe_preview_base64(
    *,
    product_title: str,
    offer_id: str,
    seller: str,
    overlay_lines: list[str],
    palette: list[str],
    aspect_ratio_key: str = "1:1",
) -> dict[str, Any]:
    """Generate a crisp layout wireframe PNG with color swatches and Vietnamese Unicode labels."""
    status = get_image_provider_status()
    width, height = ASPECT_DIMENSIONS.get(aspect_ratio_key, (800, 800))

    bg_rgb = _hex_to_rgb(palette[0], (245, 247, 250)) if palette else (245, 247, 250)
    dark_rgb = _hex_to_rgb(palette[1], (20, 32, 54)) if len(palette) > 1 else (20, 32, 54)
    accent_rgb = _hex_to_rgb(palette[2], (37, 99, 235)) if len(palette) > 2 else (37, 99, 235)

    img = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)

    title_font = load_unicode_font(26)
    sub_font = load_unicode_font(18)
    body_font = load_unicode_font(20)

    # Top header zone
    header_h = 104
    draw.rectangle([(0, 0), (width, header_h)], fill=dark_rgb)
    draw.text((28, 20), f"NEFER CREATIVE WIREFRAME · {offer_id} ({seller})", fill=(255, 255, 255), font=title_font)
    draw.text((28, 58), f"RATIO {aspect_ratio_key} · STATUS: BRIEF_ONLY (LAYOUT PREVIEW)", fill=(165, 210, 255), font=sub_font)

    # Center product focal zone
    pad = 44
    focal_top = header_h + 28
    bottom_zone_h = 220
    focal_bottom = height - bottom_zone_h - 24
    draw.rounded_rectangle(
        [(pad, focal_top), (width - pad, focal_bottom)],
        radius=22,
        fill=(255, 255, 255),
        outline=accent_rgb,
        width=3,
    )
    mid_y = (focal_top + focal_bottom) // 2
    draw.text((pad + 36, mid_y - 36), f"[PRODUCT HERO: {product_title.upper()}]", fill=dark_rgb, font=title_font)
    draw.text((pad + 36, mid_y + 8), "Vùng đặt ảnh chụp sản phẩm thật (không che thông số)", fill=(90, 102, 122), font=sub_font)

    # Palette swatches inside top-right of focal zone
    swatch_x = width - pad - 150
    swatch_y = focal_top + 20
    for idx, hex_c in enumerate(palette[:3]):
        rgb = _hex_to_rgb(hex_c, accent_rgb)
        sx = swatch_x + idx * 42
        draw.rounded_rectangle([(sx, swatch_y), (sx + 32, swatch_y + 32)], radius=6, fill=rgb, outline=(180, 190, 205), width=1)

    # Bottom overlay card
    draw.rounded_rectangle(
        [(pad, focal_bottom + 16), (width - pad, height - 24)],
        radius=18,
        fill=(255, 255, 255),
        outline=(203, 213, 225),
        width=2,
    )
    y = focal_bottom + 34
    for ln in overlay_lines[:4]:
        draw.text((pad + 24, y), ln[:68], fill=dark_rgb, font=body_font)
        y += 38

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "mode": status["mode"],
        "is_wireframe_only": not status["live_image_generation_configured"],
        "dimensions": f"{width}x{height}",
        "aspect_ratio": aspect_ratio_key,
        "mime_type": "image/png",
        "data_url": f"data:image/png;base64,{b64}",
        "note": status["note"],
    }
