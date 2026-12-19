"""Brand DNA Memory service with SQLite persistence for custom brands."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

from services.storage.nefer_db import get_conn, json_loads_safe
from shared.schemas.contracts import utc_now_iso

DEFAULT_BRAND_PROFILES: dict[str, dict[str, Any]] = {
    "nefer-standard": {
        "brand_id": "nefer-standard",
        "name": "Nefer Standard Commerce",
        "tone_of_voice": "rõ ràng, trung thực, tập trung dữ kiện và trải nghiệm thực tế",
        "brand_personality": ["Minh bạch", "Thực tế", "Đáng tin cậy"],
        "target_audience": "Người mua hàng thông thái ưu tiên thông số và tổng giá minh bạch",
        "preferred_vocabulary": ["chính xác", "tổng giá giao", "phù hợp", "thoáng nhẹ", "gọn gàng"],
        "forbidden_vocabulary": ["số 1 thế giới", "bán chạy nhất", "rẻ nhất thị trường", "cam kết chữa khỏi", "duy nhất hôm nay"],
        "brand_guidelines": "Luôn nêu rõ biến thể, giá hàng và phí giao theo vùng nhận. Không phóng đại công dụng.",
        "approved_examples": [
            "Áo thun cotton màu xanh, cỡ M — tổng giá giao đến Vùng A là 350.000 đồng."
        ],
    },
    "nefer-minimal": {
        "brand_id": "nefer-minimal",
        "name": "Nefer Minimalist Studio",
        "tone_of_voice": "tối giản, tinh tế, điềm đạm, tập trung chất liệu và công năng",
        "brand_personality": ["Tối giản", "Tinh gọn", "Chuẩn mực"],
        "target_audience": "Người dùng yêu thích thiết kế tối giản, bền vững và công năng rõ ràng",
        "preferred_vocabulary": ["tinh gọn", "chỉn chu", "cân đối", "ứng dụng hằng ngày", "dễ phối"],
        "forbidden_vocabulary": ["sốc", "cháy hàng", "rẻ bèo", "hủy diệt", "cực đỉnh", "số 1"],
        "brand_guidelines": "Câu ngắn gọn, không dùng dấu chấm than dồn dập, không dùng từ ngữ giật gân.",
        "approved_examples": [
            "Thiết kế tối giản cho nhịp sống hằng ngày, rõ từng thông số trước khi chọn."
        ],
    },
    "nefer-vibrant": {
        "brand_id": "nefer-vibrant",
        "name": "Nefer GenZ Pop",
        "tone_of_voice": "năng động, gần gũi, bắt nhịp xu hướng trẻ nhưng vẫn trung thực số liệu",
        "brand_personality": ["Năng động", "Trẻ trung", "Bắt trend có kiểm soát"],
        "target_audience": "Khách hàng trẻ 18-28 tuổi mua sắm nhanh qua mạng xã hội",
        "preferred_vocabulary": ["gọn nhẹ", "lên đồ", "tiện lợi", "chuẩn gu", "dễ dùng mỗi ngày"],
        "forbidden_vocabulary": ["số 1", "bán chạy nhất", "giảm giá ảo", "chắc chắn 100%"],
        "brand_guidelines": "Giữ nhịp câu ngắn, dễ đọc trên di động; mọi con số giá/phí/kích thước giữ nguyên từ hồ sơ.",
        "approved_examples": [
            "Lên đồ gọn nhẹ mỗi ngày với chất liệu cotton thoáng mát — giá rõ ràng tới tận tay."
        ],
    },
    "nefer-luxury": {
        "brand_id": "nefer-luxury",
        "name": "Nefer Atelier",
        "tone_of_voice": "trang nhã, chọn lọc, nhấn mạnh hoàn thiện và giá trị sử dụng dài lâu",
        "brand_personality": ["Trang nhã", "Chỉn chu", "Chọn lọc"],
        "target_audience": "Khách hàng trung-cao cấp quan tâm độ hoàn thiện và dịch vụ minh bạch",
        "preferred_vocabulary": ["hoàn thiện", "chọn lọc", "tinh tế", "đồng hành", "chuẩn xác"],
        "forbidden_vocabulary": ["giá rẻ", "xả kho", "bán tháo", "hot trend", "số 1"],
        "brand_guidelines": "Tránh ngôn ngữ hạ giá hoặc hối thúc quá mức; đặt trọng tâm vào chất lượng vật liệu đã xác minh.",
        "approved_examples": [
            "Hoàn thiện chỉn chu từ chất liệu đến quy cách đóng gói, minh bạch chi phí giao nhận."
        ],
    },
}


class BrandMemoryStore:
    def _load_custom(self) -> dict[str, dict[str, Any]]:
        profiles = deepcopy(DEFAULT_BRAND_PROFILES)
        with get_conn() as conn:
            rows = conn.execute("SELECT brand_id, profile_json FROM custom_brands").fetchall()
        for r in rows:
            parsed = json_loads_safe(r["profile_json"], None)
            if isinstance(parsed, dict):
                profiles[r["brand_id"]] = parsed
        return profiles

    def list_brands(self) -> list[dict[str, Any]]:
        return list(self._load_custom().values())

    def get_brand(self, brand_id: str | None) -> dict[str, Any]:
        profiles = self._load_custom()
        if brand_id and brand_id in profiles:
            return deepcopy(profiles[brand_id])
        return deepcopy(profiles["nefer-standard"])

    def upsert_brand(self, profile: dict[str, Any]) -> dict[str, Any]:
        brand_id = (profile.get("brand_id") or "").strip()
        if not brand_id:
            raise ValueError("brand_id là bắt buộc.")
        base = self.get_brand(brand_id)
        base.update({k: v for k, v in profile.items() if v is not None})
        base["brand_id"] = brand_id
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO custom_brands (brand_id, profile_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(brand_id) DO UPDATE SET profile_json = excluded.profile_json, updated_at = excluded.updated_at
                """,
                (brand_id, json.dumps(base, ensure_ascii=False), utc_now_iso()),
            )
        return deepcopy(base)


BRAND_STORE = BrandMemoryStore()
