# -*- coding: utf-8 -*-
"""
Offline VN-2000 CRS detection engine for QGIS layers.
Supports:
  1. Exact parameter matching from Custom/USER/MapInfo/DGN/WKT CRS via PROJ parameters.
  2. Standard VN-2000 EPSG recognition (17 TM-3 codes + EPSG:3405/3406 UTM 6-degree).
  3. Offline spatial heuristic via inverse projection when a layer has no CRS (.prj missing).
"""

import logging
import re

_LOGGER = logging.getLogger(__name__)
from .vn2000_data import (
    TM3_LON_TO_EPSG,
    POST_2025_ENTRIES,
    PRE_2025_ENTRIES,
    RETIRED_EPSG_NOTES,
    format_lon,
    get_provinces_for_epsg,
)

ALL_VN2000_EPSGS = set(TM3_LON_TO_EPSG.values()) | {3405, 3406}


def parse_proj_params(proj_str: str) -> dict:
    """Extract key PROJ parameters (+proj, +lon_0, +k/+k_0, +x_0, +y_0, +zone)."""
    params = {}
    if not proj_str:
        return params
    for m in re.finditer(r"\+([a-zA-Z0-9_]+)=([^\s]+)", proj_str):
        key, val = m.group(1), m.group(2)
        params[key] = val
    return params


def match_epsg_from_proj_params(proj_str: str, is_geographic: bool = False):
    """
    Match a PROJ string to a standard VN-2000 EPSG code based on lon_0 and scale factor k.
    Returns (epsg_code, lon_0, mode_label) or (None, None, None).
    """
    params = parse_proj_params(proj_str)
    proj = params.get("proj", "").lower()

    if is_geographic or proj == "longlat":
        return None, None, None

    # UTM 6-degree zone check
    if proj == "utm":
        zone = params.get("zone", "")
        towgs = params.get("towgs84", "")
        is_vn = ("-191.904" in towgs or "-192.873" in towgs or "191.904" in towgs)
        if is_vn and zone == "48":
            return 3405, 105.0, "UTM Múi 6° (Zone 48N)"
        if is_vn and zone == "49":
            return 3406, 111.0, "UTM Múi 6° (Zone 49N)"
        return None, None, None

    # Transverse Mercator check
    if proj == "tmerc":
        try:
            lon_0 = float(params.get("lon_0", "nan"))
        except ValueError:
            return None, None, None
        k_raw = params.get("k", params.get("k_0", "1.0"))
        try:
            k_val = float(k_raw)
        except ValueError:
            k_val = 1.0

        # TM-3 (k = 0.9999)
        if abs(k_val - 0.9999) < 1e-5:
            for ref_lon, epsg in TM3_LON_TO_EPSG.items():
                if abs(lon_0 - ref_lon) < 0.02:
                    return epsg, ref_lon, f"TM-3 (KT trục {format_lon(ref_lon)}, k=0.9999)"

        # UTM 6-degree defined as tmerc (k = 0.9996)
        if abs(k_val - 0.9996) < 1e-5:
            if abs(lon_0 - 105.0) < 0.02:
                return 3405, 105.0, "UTM Múi 6° (KT trục 105°00', k=0.9996)"
            if abs(lon_0 - 111.0) < 0.02:
                return 3406, 111.0, "UTM Múi 6° (KT trục 111°00', k=0.9996)"

    return None, None, None


def detect_candidates_by_extent(cx: float, cy: float, transform_fn):
    """
    Offline spatial candidate detection when a layer has no CRS.
    Uses transform_fn(x, y, src_epsg) -> (lon, lat) in WGS84 to test each VN-2000 EPSG
    and checks whether (lon, lat) falls within the corresponding province bounding boxes.
    Returns list of candidate dicts sorted by specificity.
    """
    # Projected meter coordinates check (Vietnam VN-2000 TM-3 / UTM range)
    if not (100000 <= cx <= 900000 and 800000 <= cy <= 2700000):
        return []

    candidates = []
    # Test all 17 TM-3 EPSG codes
    for ref_lon, epsg in sorted(TM3_LON_TO_EPSG.items()):
        try:
            lon, lat = transform_fn(cx, cy, epsg)
        except (ValueError, RuntimeError) as exc:
            _LOGGER.debug("Skipping EPSG:%s during extent check: %s", epsg, exc)
            continue

        if abs(lon - ref_lon) > 1.8:
            continue

        matched_post = []
        for entry in POST_2025_ENTRIES:
            if entry["epsg"] == epsg:
                min_x, min_y, max_x, max_y = entry["bbox"]
                if min_x <= lon <= max_x and min_y <= lat <= max_y:
                    matched_post.append(entry["name"])

        matched_pre = []
        for entry in PRE_2025_ENTRIES:
            if entry["epsg"] == epsg:
                min_x, min_y, max_x, max_y = entry["bbox"]
                if min_x <= lon <= max_x and min_y <= lat <= max_y:
                    matched_pre.append(entry["name"])

        if matched_post or matched_pre:
            candidates.append({
                "epsg": epsg,
                "lon": ref_lon,
                "provinces_post": matched_post,
                "provinces_pre": matched_pre,
                "est_lon": lon,
                "est_lat": lat,
                "dist_to_cm": abs(lon - ref_lon),
            })

    candidates.sort(key=lambda c: c["dist_to_cm"])
    return candidates


def inspect_qgis_layer(layer) -> dict:
    """Inspect a QgsMapLayer (vector or raster) and return a structured diagnosis dict."""
    from qgis.core import (
        QgsCoordinateReferenceSystem,
        QgsCoordinateTransform,
        QgsPointXY,
        QgsProject,
    )

    result = {
        "layer_name": layer.name(),
        "current_authid": "",
        "current_desc": "",
        "status": "unknown",       # ok_vn2000 | custom_matched | missing_crs | other_crs
        "recommended_epsg": None,
        "summary": "",
        "detail": "",
        "warning": "",
        "candidates": [],
    }

    crs = layer.crs()
    ext = layer.extent()
    has_extent = ext is not None and not ext.isEmpty()
    cx = ext.center().x() if has_extent else None
    cy = ext.center().y() if has_extent else None

    if crs is None or not crs.isValid():
        result["status"] = "missing_crs"
        result["current_authid"] = "(Chưa có CRS)"
        result["current_desc"] = "Lớp không có hệ tọa độ (thiếu file .prj hoặc chưa gán)."

        if has_extent:
            wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")

            def _tx(x, y, epsg):
                src = QgsCoordinateReferenceSystem(f"EPSG:{epsg}")
                ct = QgsCoordinateTransform(src, wgs84, QgsProject.instance())
                pt = ct.transform(QgsPointXY(x, y))
                return pt.x(), pt.y()

            cands = detect_candidates_by_extent(cx, cy, _tx)
            result["candidates"] = cands
            if cands:
                top = cands[0]
                result["recommended_epsg"] = top["epsg"]
                result["summary"] = (
                    f"Lớp thiếu CRS — Gợi ý theo tọa độ tâm ({cx:,.0f}; {cy:,.0f}): "
                    f"EPSG:{top['epsg']} (tìm thấy {len(cands)} ứng viên phù hợp)."
                )
                lines = []
                for c in cands[:5]:
                    p_post = ", ".join(c["provinces_post"]) if c["provinces_post"] else "—"
                    p_pre = ", ".join(c["provinces_pre"]) if c["provinces_pre"] else "—"
                    lines.append(
                        f"• EPSG:{c['epsg']} ({format_lon(c['lon'])}): "
                        f"Sau 2025 [{p_post}] | Trước 2025 [{p_pre}]"
                    )
                result["detail"] = "\n".join(lines)
            else:
                result["summary"] = "Lớp thiếu CRS — Không khớp vùng tọa độ phẳng VN-2000 tự động, vui lòng chọn tỉnh ở bảng bên dưới."
        else:
            result["summary"] = "Lớp thiếu CRS và không có phạm vi tọa độ (rỗng)."
        return result

    authid = crs.authid() or "(Custom CRS)"
    result["current_authid"] = authid
    result["current_desc"] = crs.description() or crs.toProj()

    # Case 1: Already a standard VN-2000 EPSG
    if authid.upper().startswith("EPSG:"):
        try:
            code = int(authid.split(":")[1])
        except ValueError:
            code = None

        if code in ALL_VN2000_EPSGS:
            result["status"] = "ok_vn2000"
            result["recommended_epsg"] = code
            p_post = get_provinces_for_epsg(code, "post2025")
            p_pre = get_provinces_for_epsg(code, "pre2025")
            result["summary"] = f"Đã đúng chuẩn VN-2000: EPSG:{code}"
            result["detail"] = (
                f"• Sau sáp nhập (34 tỉnh): {', '.join(p_post) if p_post else 'Múi chung 6° hoặc mã lịch sử'}\n"
                f"• Trước sáp nhập (63 tỉnh): {', '.join(p_pre) if p_pre else 'Múi chung 6° (3405 / 3406)'}"
            )
            if code in RETIRED_EPSG_NOTES:
                result["warning"] = RETIRED_EPSG_NOTES[code]
            return result

    # Case 2: Custom / MapInfo / DGN / Non-EPSG CRS -> match PROJ parameters
    proj_str = crs.toProj()
    matched_epsg, matched_lon, mode_label = match_epsg_from_proj_params(
        proj_str, is_geographic=crs.isGeographic()
    )
    if matched_epsg is not None:
        result["status"] = "custom_matched"
        result["recommended_epsg"] = matched_epsg
        p_post = get_provinces_for_epsg(matched_epsg, "post2025")
        p_pre = get_provinces_for_epsg(matched_epsg, "pre2025")
        result["summary"] = (
            f"Phát hiện CRS tùy chỉnh ({authid}) khớp chính xác với EPSG:{matched_epsg} ({mode_label})"
        )
        result["detail"] = (
            f"• Nên bấm 'Gán CRS (Assign)' để chuẩn hóa về EPSG:{matched_epsg} (không làm lệch tọa độ gốc).\n"
            f"• Sau sáp nhập (34 tỉnh): {', '.join(p_post) if p_post else 'Múi chung 6° hoặc mã lịch sử'}\n"
            f"• Trước sáp nhập (63 tỉnh): {', '.join(p_pre) if p_pre else 'Múi chung 6° (3405 / 3406)'}"
        )
        if matched_epsg in RETIRED_EPSG_NOTES:
            result["warning"] = RETIRED_EPSG_NOTES[matched_epsg]
        return result

    # Case 3: Other valid CRS
    result["status"] = "other_crs"
    result["summary"] = f"Lớp đang ở hệ tọa độ khác: {authid} ({crs.description()})"
    result["detail"] = (
        "• Nếu dữ liệu thực chất đang đúng ở hệ này và bạn muốn đưa về VN-2000, hãy chọn tỉnh bên dưới rồi bấm 'Chuyển hệ (Reproject)'.\n"
        "• Chỉ bấm 'Gán CRS (Assign)' nếu lớp đang bị gắn nhầm hệ tọa độ."
    )
    return result
