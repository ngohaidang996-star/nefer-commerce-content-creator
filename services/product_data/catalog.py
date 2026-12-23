"""Multi-industry product catalog, deterministic pricing/stock tools, and file parsers."""

from __future__ import annotations

import csv
import html as html_lib
import io
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from copy import deepcopy
from typing import Any

from docx import Document

from shared.schemas.contracts import utc_now_iso

INDUSTRY_ATTRIBUTE_SPECS: dict[str, dict[str, Any]] = {
    "Thời trang": {
        "required": ["size", "color", "material"],
        "labels": {"size": "Cỡ", "color": "Màu", "material": "Chất liệu"},
    },
    "Điện tử": {
        "required": ["model_code", "capacity", "connectivity"],
        "labels": {"model_code": "Mã máy", "capacity": "Dung lượng", "connectivity": "Kết nối"},
    },
    "Gia dụng": {
        "required": ["dimensions_cm", "units_per_pack"],
        "labels": {"dimensions_cm": "Kích thước (cm)", "units_per_pack": "Số món mỗi bộ"},
    },
    "Làm đẹp": {
        "required": ["volume", "skin_type", "expiry_months"],
        "labels": {"volume": "Dung tích", "skin_type": "Loại da phù hợp", "expiry_months": "Hạn dùng"},
    },
    "Thể thao": {
        "required": ["size", "material", "weight_g"],
        "labels": {"size": "Kích cỡ", "material": "Chất liệu", "weight_g": "Trọng lượng (g)"},
    },
    "Thực phẩm": {
        "required": ["weight_g", "shelf_life", "storage_condition"],
        "labels": {"weight_g": "Khối lượng", "shelf_life": "Hạn sử dụng", "storage_condition": "Bảo quản"},
    },
    "Lifestyle": {
        "required": ["material", "color"],
        "labels": {"material": "Chất liệu", "color": "Màu sắc"},
    },
}

SIMULATED_CATALOG: dict[str, dict[str, Any]] = {
    "O1": {
        "offer_id": "O1",
        "product_title": "Áo thun",
        "audience": "Khách tìm trang phục hằng ngày",
        "verified_ranking": None,
        "verified_origin": None,
        "discount_authorized": False,
        "stock_available": 7,
        "brief": "So sánh hai mẫu, một nhấn vào thuộc tính, một nhấn vào tổng giá giao đến vùng A.",
        "data_source_type": "simulated_data",
        "offers": [
            {
                "id": "O1",
                "seller": "GH-01",
                "category": "Thời trang",
                "sku": "SKU-A",
                "attributes": {"size": "M", "color": "Xanh", "material": "Cotton"},
                "item_vnd": 320000,
                "shipping_vnd": 30000,
                "delivered_vnd": 350000,
                "stock": 7,
                "destination": "Vùng A",
            }
        ],
    },
    "O2": {
        "offer_id": "O2",
        "product_title": "Áo thun",
        "audience": "Khách tìm trang phục hằng ngày",
        "verified_ranking": None,
        "verified_origin": None,
        "discount_authorized": False,
        "stock_available": 4,
        "brief": "So sánh hai mẫu cho chào bán dự phòng O2 giao đến vùng A.",
        "data_source_type": "simulated_data",
        "offers": [
            {
                "id": "O2",
                "seller": "GH-02",
                "category": "Thời trang",
                "sku": "SKU-A",
                "attributes": {"size": "M", "color": "Xanh", "material": "Cotton"},
                "item_vnd": 310000,
                "shipping_vnd": 60000,
                "delivered_vnd": 370000,
                "stock": 4,
                "destination": "Vùng A",
            }
        ],
    },
    "O3": {
        "offer_id": "O3",
        "product_title": "Áo thun",
        "audience": "Khách tìm trang phục hằng ngày",
        "verified_ranking": None,
        "verified_origin": None,
        "discount_authorized": False,
        "stock_available": 0,
        "brief": "Kiểm tra thông báo hết hàng của chào bán O3.",
        "data_source_type": "simulated_data",
        "offers": [
            {
                "id": "O3",
                "seller": "GH-03",
                "category": "Thời trang",
                "sku": "SKU-A",
                "attributes": {"size": "M", "color": "Xanh", "material": "Cotton"},
                "item_vnd": 300000,
                "shipping_vnd": 10000,
                "delivered_vnd": 310000,
                "stock": 0,
                "destination": "Vùng A",
            }
        ],
    },
    "O7": {
        "offer_id": "O7",
        "product_title": "Bộ hộp đựng đồ",
        "audience": "Khách mua đồ gia dụng",
        "verified_ranking": None,
        "verified_origin": None,
        "discount_authorized": False,
        "stock_available": 18,
        "brief": "Soạn hai mẫu quảng cáo cho bộ hộp đựng đồ giao đến vùng A.",
        "data_source_type": "simulated_data",
        "offers": [
            {
                "id": "O7",
                "seller": "GH-01",
                "category": "Gia dụng",
                "sku": "SKU-C",
                "attributes": {"dimensions_cm": [35, 20, 15], "units_per_pack": 2},
                "item_vnd": 185000,
                "shipping_vnd": 30000,
                "delivered_vnd": 215000,
                "stock": 18,
                "destination": "Vùng A",
            }
        ],
    },
    "O9": {
        "offer_id": "O9",
        "product_title": "Tai nghe không dây Nefer Sound",
        "audience": "Nhân viên văn phòng và sinh viên nghe nhạc, họp trực tuyến",
        "verified_ranking": None,
        "verified_origin": "Việt Nam (chứng từ lô hàng NC-EL-09)",
        "discount_authorized": True,
        "approved_promotion": "Ưu đãi thành viên 10% theo phiếu duyệt MK-2026-09",
        "stock_available": 12,
        "brief": "Nhấn mạnh thông số kết nối ở Mẫu A và tổng giá giao vùng A ở Mẫu B.",
        "data_source_type": "simulated_data",
        "offers": [
            {
                "id": "O9",
                "seller": "GH-01",
                "category": "Điện tử",
                "sku": "SKU-E09",
                "attributes": {
                    "model_code": "NS-64",
                    "capacity": "Pin 24 giờ kèm hộp sạc",
                    "connectivity": "Bluetooth 5.3 / USB-C",
                },
                "item_vnd": 340000,
                "shipping_vnd": 25000,
                "delivered_vnd": 365000,
                "stock": 12,
                "destination": "Vùng A",
            }
        ],
    },
}


def format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " đồng"


def get_catalog_items() -> list[dict[str, Any]]:
    return [deepcopy(v) for v in SIMULATED_CATALOG.values()]


def get_catalog_record(offer_id: str) -> dict[str, Any] | None:
    rec = SIMULATED_CATALOG.get(offer_id)
    return deepcopy(rec) if rec else None


def resolve_offer(data: dict[str, Any]) -> tuple[dict[str, Any] | None, int | None, str | None]:
    offer_id = data.get("offer_id")
    offers = data.get("offers")
    if not offer_id or not isinstance(offers, list) or len(offers) == 0:
        return None, None, "Thiếu offer_id hoặc danh sách offers hợp lệ."

    for idx, offer in enumerate(offers):
        if isinstance(offer, dict) and offer.get("id") == offer_id:
            return offer, idx, None
    return None, None, f"Không tìm thấy chào bán {offer_id} trong danh sách offers."


def compute_delivered_price(offer: dict[str, Any]) -> dict[str, Any]:
    item_vnd = offer.get("item_vnd")
    shipping_vnd = offer.get("shipping_vnd")
    if not isinstance(item_vnd, (int, float)):
        return {
            "valid": False,
            "error": "Thiếu giá hàng (item_vnd).",
        }
    item_int = int(item_vnd)
    if shipping_vnd is None:
        return {
            "valid": True,
            "item_vnd": item_int,
            "shipping_vnd": None,
            "computed_delivered_vnd": None,
            "declared_delivered_vnd": offer.get("delivered_vnd"),
            "consistent": True,
            "destination": offer.get("destination") or "Vùng mặc định",
        }
    ship_int = int(shipping_vnd)
    computed = item_int + ship_int
    declared = offer.get("delivered_vnd")
    consistent = declared is None or int(declared) == computed
    return {
        "valid": True,
        "item_vnd": item_int,
        "shipping_vnd": ship_int,
        "computed_delivered_vnd": computed,
        "declared_delivered_vnd": int(declared) if declared is not None else computed,
        "consistent": consistent,
        "destination": offer.get("destination") or "Vùng mặc định",
    }


def validate_product_data(data: dict[str, Any]) -> dict[str, Any]:
    missing: list[str] = []
    if not data.get("product_title") and not data.get("product_name"):
        missing.append("product_title")
    has_variants = isinstance(data.get("variants") or data.get("product_variants"), list) and len(data.get("variants") or data.get("product_variants") or []) > 0
    if not data.get("offer_id") and not has_variants:
        missing.append("offer_id")

    offer, offer_idx, offer_err = resolve_offer(data)
    if offer_err and not has_variants:
        missing.append("offers (matched offer_id)")
        return {
            "ok": False,
            "missing_fields": missing,
            "offer": None,
            "offer_index": None,
            "pricing": None,
            "effective_stock": 0,
            "out_of_stock": True,
            "warnings": [offer_err],
            "missing_industry_attributes": [],
        }

    warnings: list[str] = []
    if offer is not None:
        pricing = compute_delivered_price(offer)
        if not pricing["valid"]:
            missing.append("item_vnd")
        elif not pricing["consistent"]:
            warnings.append(
                f"Phát hiện sai lệch delivered_vnd trong nguồn ({pricing['declared_delivered_vnd']} != "
                f"{pricing['computed_delivered_vnd']}). Hệ thống dùng giá tính toán tất định {pricing['computed_delivered_vnd']}."
            )
        category = offer.get("category") or data.get("category") or "Khác"
        attrs = offer.get("attributes") or data.get("product_attributes") or {}
    else:
        item_v = data.get("item_vnd")
        pricing = {
            "valid": True,
            "item_vnd": int(item_v) if isinstance(item_v, (int, float)) else None,
            "shipping_vnd": data.get("shipping_fee"),
            "computed_delivered_vnd": None,
            "declared_delivered_vnd": None,
            "consistent": True,
            "destination": data.get("destination") or "Vùng mặc định",
        }
        category = data.get("category") or "Khác"
        attrs = data.get("product_attributes") or {}

    if not isinstance(attrs, dict) or (not attrs and not has_variants):
        missing.append("offers[].attributes")

    spec = INDUSTRY_ATTRIBUTE_SPECS.get(category)
    missing_ind_attrs: list[str] = []
    if spec and isinstance(attrs, dict):
        for req_attr in spec["required"]:
            if req_attr not in attrs or attrs.get(req_attr) in (None, "", []):
                missing_ind_attrs.append(req_attr)
        if missing_ind_attrs:
            warnings.append(
                f"Ngành '{category}' thiếu thuộc tính khuyến nghị: {', '.join(missing_ind_attrs)}."
            )

    top_stock = data.get("stock_available")
    offer_stock = offer.get("stock") if offer else None
    stocks = [int(s) for s in (top_stock, offer_stock) if isinstance(s, (int, float))]
    if not stocks and not has_variants:
        missing.append("stock_available")
        effective_stock = 0
    else:
        effective_stock = min(stocks) if stocks else 0

    return {
        "ok": len(missing) == 0,
        "missing_fields": missing,
        "offer": offer,
        "offer_index": offer_idx if offer_idx is not None else 0,
        "pricing": pricing,
        "effective_stock": effective_stock,
        "out_of_stock": effective_stock <= 0,
        "warnings": warnings,
        "missing_industry_attributes": missing_ind_attrs,
    }


def parse_uploaded_product_file(filename: str, content_bytes: bytes) -> dict[str, Any]:
    """Parse uploaded JSON, CSV, or DOCX product spec into normalized product data."""
    lower = filename.lower()
    if lower.endswith(".json"):
        parsed = json.loads(content_bytes.decode("utf-8"))
        if isinstance(parsed, dict) and "data" in parsed and isinstance(parsed["data"], dict):
            return parsed["data"]
        if isinstance(parsed, dict):
            return parsed
        raise ValueError("JSON file phải chứa object dữ liệu sản phẩm.")

    if lower.endswith(".csv"):
        text = content_bytes.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
        if not rows:
            raise ValueError("CSV không có dữ liệu.")
        row = rows[0]
        attrs_raw = row.get("attributes", "{}")
        try:
            attrs = json.loads(attrs_raw) if attrs_raw.strip().startswith("{") else {"note": attrs_raw}
        except Exception:
            attrs = {"note": attrs_raw}
        raw_item = row.get("item_vnd")
        raw_ship = row.get("shipping_vnd")
        item_vnd = int(float(raw_item)) if raw_item not in (None, "") else None
        shipping_vnd = int(float(raw_ship)) if raw_ship not in (None, "") else None
        raw_stock = row.get("stock_available", row.get("stock"))
        stock = int(float(raw_stock)) if raw_stock not in (None, "") else None
        offer_id = row.get("offer_id") or "O-CSV-1"
        delivered = (item_vnd + shipping_vnd) if (item_vnd is not None and shipping_vnd is not None) else None
        return {
            "offer_id": offer_id,
            "product_title": row.get("product_title") or "",
            "audience": row.get("audience") or "Khách hàng mục tiêu",
            "verified_ranking": row.get("verified_ranking") or None,
            "verified_origin": row.get("verified_origin") or None,
            "discount_authorized": str(row.get("discount_authorized", "false")).lower() == "true",
            "stock_available": stock,
            "brief": row.get("brief") or "",
            "data_source_type": "user_provided",
            "offers": [
                {
                    "id": offer_id,
                    "seller": row.get("seller") or "GH-01",
                    "category": row.get("category") or "Thời trang",
                    "sku": row.get("sku") or "SKU-UPLOAD",
                    "attributes": attrs,
                    "item_vnd": item_vnd,
                    "shipping_vnd": shipping_vnd,
                    "delivered_vnd": delivered,
                    "stock": stock,
                    "destination": row.get("destination") or "Vùng A",
                }
            ],
        }

    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content_bytes))
        lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        kv: dict[str, str] = {}
        for ln in lines:
            if ":" in ln:
                k, v = ln.split(":", 1)
                kv[k.strip().lower()] = v.strip()
        return {
            "offer_id": kv.get("offer_id", "O-DOCX-1"),
            "product_title": kv.get("product_title") or (lines[0] if lines else "Sản phẩm từ DOCX"),
            "audience": kv.get("audience", "Khách hàng mục tiêu"),
            "verified_ranking": None,
            "verified_origin": kv.get("verified_origin") or None,
            "discount_authorized": False,
            "stock_available": int(kv.get("stock_available", "0") or 0),
            "brief": "\n".join(lines[:8]),
            "data_source_type": "user_provided",
            "offers": [
                {
                    "id": kv.get("offer_id", "O-DOCX-1"),
                    "seller": kv.get("seller", "GH-01"),
                    "category": kv.get("category", "Thời trang"),
                    "sku": kv.get("sku", "SKU-DOCX"),
                    "attributes": {"summary": kv.get("attributes", "Đọc từ tài liệu DOCX")},
                    "item_vnd": int(kv.get("item_vnd", "0") or 0),
                    "shipping_vnd": int(kv.get("shipping_vnd", "0") or 0),
                    "delivered_vnd": int(kv.get("item_vnd", "0") or 0) + int(kv.get("shipping_vnd", "0") or 0),
                    "stock": int(kv.get("stock_available", "0") or 0),
                    "destination": kv.get("destination", "Vùng A"),
                }
            ],
        }

    raise ValueError("Chỉ hỗ trợ file JSON, CSV hoặc DOCX.")


def compare_offers_by_sku(sku: str) -> list[dict[str, Any]]:
    """Compare all simulated offers sharing a SKU by delivered price and stock availability."""
    matches: list[dict[str, Any]] = []
    for rec in SIMULATED_CATALOG.values():
        for offer in rec.get("offers", []):
            if offer.get("sku") == sku:
                pricing = compute_delivered_price(offer)
                stock = int(offer.get("stock", 0))
                matches.append({
                    "offer_id": offer.get("id"),
                    "seller": offer.get("seller"),
                    "sku": sku,
                    "product_title": rec.get("product_title"),
                    "item_vnd": pricing.get("item_vnd"),
                    "shipping_vnd": pricing.get("shipping_vnd"),
                    "delivered_vnd": pricing.get("computed_delivered_vnd"),
                    "destination": pricing.get("destination"),
                    "stock": stock,
                    "eligible": stock > 0,
                    "reason": "Hợp lệ — tổng giá thấp nhất còn hàng" if stock > 0 else "Loại — tồn kho bằng 0",
                })
    matches.sort(key=lambda x: (0 if x["eligible"] else 1, x["delivered_vnd"] or 0))
    if matches and matches[0]["eligible"]:
        for idx, m in enumerate(matches):
            if idx > 0 and m["eligible"]:
                m["reason"] = f"Dự phòng (cao hơn {m['delivered_vnd'] - matches[0]['delivered_vnd']:,}đ)".replace(",", ".")
    return matches


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False, "Chỉ hỗ trợ URL HTTP/HTTPS hợp lệ."
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(".local"):
        return False, "Từ chối truy cập địa chỉ nội bộ (SSRF protection)."
    try:
        ip_str = socket.gethostbyname(host)
        ip_obj = ipaddress.ip_address(ip_str)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            return False, "Từ chối địa chỉ IP nội bộ hoặc private network."
    except OSError:
        return False, f"Không phân giải được tên miền: {host}"
    return True, ""


def parse_product_from_url(url: str, timeout_seconds: float = 6.0) -> dict[str, Any]:
    """Fetch public product page metadata safely and map to unverified/external draft fields."""
    safe, err = _is_safe_public_url(url)
    if not safe:
        raise ValueError(err)

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "NeferContentStudio/1.0 (+https://github.com/ngohaidang996-star/nefer-commerce-content-creator)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if "text/html" not in ctype and "application/xhtml" not in ctype and "json" not in ctype:
                raise ValueError(f"URL không trả về HTML/JSON ({ctype}).")
            raw = resp.read(256_000).decode("utf-8", errors="ignore")
    except urllib.error.URLError as exc:
        raise ValueError(f"Không truy cập được URL: {exc.reason}") from exc

    title_m = re.search(r"<meta[^>]+property=['\"]og:title['\"][^>]+content=['\"]([^'\"]+)['\"]", raw, re.I)
    if not title_m:
        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
    desc_m = re.search(r"<meta[^>]+name=['\"]description['\"][^>]+content=['\"]([^'\"]+)['\"]", raw, re.I)

    title = html_lib.unescape(title_m.group(1)).strip() if title_m else "Sản phẩm từ URL"
    desc = html_lib.unescape(desc_m.group(1)).strip() if desc_m else ""

    return {
        "offer_id": "O-URL-1",
        "product_title": title[:160],
        "audience": "Khách hàng từ trang sản phẩm URL",
        "verified_ranking": None,
        "verified_origin": None,
        "discount_authorized": False,
        "stock_available": 0,
        "brief": desc[:300] or f"Trích xuất từ {url}",
        "data_source_type": "external_research",
        "verified_sources": [{"source": "Product URL Metadata", "source_url": url, "timestamp": utc_now_iso()}],
        "offers": [
            {
                "id": "O-URL-1",
                "seller": urllib.parse.urlparse(url).hostname or "EXTERNAL",
                "category": "Lifestyle",
                "sku": "SKU-URL",
                "attributes": {"source_excerpt": desc[:120] or title[:80]},
                "item_vnd": 0,
                "shipping_vnd": 0,
                "delivered_vnd": 0,
                "stock": 0,
                "destination": "Vùng A",
            }
        ],
    }
