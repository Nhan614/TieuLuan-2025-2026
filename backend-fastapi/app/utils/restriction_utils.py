"""
restriction_utils.py
────────────────────
Các hàm tiện ích kiểm tra ràng buộc đường cấm (RegionRestriction)
cho bài toán VRP (Vehicle Routing Problem).

Logic kiểm tra Forbidden Arc:
  1. Đoạn đường xe đi (arc A → B) CÓ CẮT đoạn đường bị cấm (LineString) không?
     → Dùng thuật toán cross-product orientation (line-segment intersection).
  2. Khung giờ giao hàng CÓ GIAO VỚI khung giờ cấm không?
     → Overlap check đơn giản.
  3. Loại xe / Tải trọng có bị restriction áp dụng không?
     → So sánh vehicle_type và gross_weight.
"""

import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# 1. Line-segment Intersection (Cross-product)
# ─────────────────────────────────────────────

def _cross(o, a, b) -> float:
    """Cross product của vector OA và OB."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _on_segment(p, q, r) -> bool:
    """Kiểm tra điểm r có nằm trên đoạn p-q không (giả sử ba điểm thẳng hàng)."""
    return (
        min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and
        min(p[1], q[1]) <= r[1] <= max(p[1], q[1])
    )


def segments_intersect(p1, p2, p3, p4) -> bool:
    """
    Kiểm tra đoạn thẳng p1→p2 có cắt đoạn thẳng p3→p4 không.

    Tham số: p1, p2, p3, p4 là tuple (lat, lon) hoặc (x, y).
    Trả về True nếu hai đoạn giao nhau (kể cả giao ở đầu mút).

    Thuật toán: Orientation test dùng cross product.
    """
    d1 = _cross(p3, p4, p1)
    d2 = _cross(p3, p4, p2)
    d3 = _cross(p1, p2, p3)
    d4 = _cross(p1, p2, p4)

    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and \
       ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True

    # Trường hợp thẳng hàng — kiểm tra nằm trên đoạn
    if d1 == 0 and _on_segment(p3, p4, p1):
        return True
    if d2 == 0 and _on_segment(p3, p4, p2):
        return True
    if d3 == 0 and _on_segment(p1, p2, p3):
        return True
    if d4 == 0 and _on_segment(p1, p2, p4):
        return True

    return False


# ─────────────────────────────────────────────
# 2. Kiểm tra Arc cắt Restriction LineString
# ─────────────────────────────────────────────

def _parse_linestring_coords(geometry_str: str) -> Optional[list]:
    """
    Parse chuỗi GeoJSON geometry thành danh sách tọa độ (lat, lon).

    Hỗ trợ format:
      { "type": "LineString", "coordinates": [[lon, lat], ...] }

    Trả về None nếu parse lỗi hoặc không đủ điểm.
    """
    try:
        geo = json.loads(geometry_str)

        # Hỗ trợ cả GeoJSON Geometry và Feature
        if geo.get("type") == "Feature":
            geo = geo.get("geometry", {})

        if geo.get("type") != "LineString":
            return None

        coords = geo.get("coordinates", [])
        if len(coords) < 2:
            return None

        # GeoJSON lưu [lon, lat] → đổi thành (lat, lon) để nhất quán
        return [(c[1], c[0]) for c in coords]

    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return None


def arc_crosses_restriction(
    from_coord: tuple,
    to_coord: tuple,
    restriction,
) -> bool:
    """
    Kiểm tra đoạn đường xe đi từ from_coord → to_coord
    có CẮT bất kỳ đoạn nào của LineString trong restriction không.

    Tham số:
        from_coord: (lat, lon) — điểm xuất phát của arc
        to_coord:   (lat, lon) — điểm đích của arc
        restriction: RegionRestriction object (có thuộc tính .geometry)

    Trả về:
        True nếu arc đi qua (cắt) đường bị cấm.
    """
    if not hasattr(restriction, "_parsed_coords"):
        restriction._parsed_coords = _parse_linestring_coords(restriction.geometry)
    
    road_coords = restriction._parsed_coords
    
    if road_coords is None:
        logger.debug(
            f"Restriction {getattr(restriction, 'code', '?')}: "
            f"geometry không phải LineString, bỏ qua."
        )
        return False

    # Kiểm tra từng đoạn con của LineString
    for i in range(len(road_coords) - 1):
        seg_start = road_coords[i]
        seg_end   = road_coords[i + 1]
        if segments_intersect(from_coord, to_coord, seg_start, seg_end):
            return True

    return False


# ─────────────────────────────────────────────
# 3. Kiểm tra xe có bị cấm bởi restriction
# ─────────────────────────────────────────────

def vehicle_matches_restriction(
    vehicle_type: str,
    gross_weight: int,
    restriction,
) -> bool:
    """
    Xe có bị restriction này áp dụng không?

    Điều kiện:
      - vehicle_type khớp với restriction.vehicle_type
      - gross_weight của xe VƯỢT QUÁ max_gross_weight cho phép

    Tham số:
        vehicle_type: str — "TRUCK", "VAN", "MOTORBIKE"
        gross_weight: int — tổng trọng lượng xe (kg)
        restriction:  RegionRestriction object
    """
    res_type = (
        restriction.vehicle_type.value
        if hasattr(restriction.vehicle_type, "value")
        else str(restriction.vehicle_type)
    )
    return (
        vehicle_type.upper() == res_type.upper() and
        gross_weight > restriction.max_gross_weight
    )


# ─────────────────────────────────────────────
# 4. Kiểm tra overlap khung giờ
# ─────────────────────────────────────────────

def time_windows_overlap(
    tw_start: int,
    tw_end: int,
    res_start: int,
    res_end: int,
) -> bool:
    """
    Khung giờ giao hàng [tw_start, tw_end] có GIAO VỚI khung giờ cấm [res_start, res_end] không?

    Tất cả đơn vị là phút từ 00:00 (ví dụ: 8:00 = 480).

    Hai khoảng [A, B] và [C, D] giao nhau khi: A < D và B > C.
    """
    return tw_start < res_end and tw_end > res_start
