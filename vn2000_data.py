# -*- coding: utf-8 -*-
"""
Offline VN-2000 EPSG reference dataset for Vietnam provinces/cities:
- Post-2025 administrative reorganization: 34 provinces/cities (Thong tu 24/2025/TT-BNNMT, effective 01/07/2025)
- Pre-2025 administrative units: 63 provinces/cities (Thong tu 25/2014/TT-BTNMT)
- National 6-degree UTM zones: EPSG:3405 (Zone 48N) and EPSG:3406 (Zone 49N)

Includes approximate geographic bounding boxes (min_lon, min_lat, max_lon, max_lat)
for offline spatial candidate detection when a layer has no CRS (.prj missing).
"""

import unicodedata


def normalize_text(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics for fast accent-insensitive search."""
    if not text:
        return ""
    text = text.replace("Đ", "D").replace("đ", "d")
    nfkd = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return stripped.lower().strip()


def format_lon(lon: float) -> str:
    """Format decimal longitude (e.g. 104.75 -> 104°45')."""
    if lon is None:
        return "—"
    deg = int(lon)
    mins = int(round((lon - deg) * 60))
    return f"{deg}°{mins:02d}'"


# National 6-degree UTM zones (ONLY EPSG:3405 and EPSG:3406)
GENERAL_CRS = [
    {
        "name": "VN-2000 / UTM Zone 48N (Múi 6° - Tây 108°E)",
        "group": "general",
        "group_label": "Múi chung 6°",
        "lon": 105.0,
        "scale": 0.9996,
        "epsg": 3405,
        "bbox": (102.1, 8.3, 108.1, 23.4),
        "note": "Phép chiếu múi 6° toàn quốc (KT trục 105°00', k = 0.9996) dùng cho bản đồ tỷ lệ trung bình - nhỏ.",
    },
    {
        "name": "VN-2000 / UTM Zone 49N (Múi 6° - Đông 108°E)",
        "group": "general",
        "group_label": "Múi chung 6°",
        "lon": 111.0,
        "scale": 0.9996,
        "epsg": 3406,
        "bbox": (107.9, 10.4, 109.6, 21.6),
        "note": "Phép chiếu múi 6° toàn quốc (KT trục 111°00', k = 0.9996) dùng cho bản đồ tỷ lệ trung bình - nhỏ.",
    },
]

# All 17 TM-3 EPSG codes (lon_0 -> epsg)
TM3_LON_TO_EPSG = {
    103.00: 9205,
    104.00: 9206,
    104.50: 9207,
    104.75: 9208,
    105.00: 5897,
    105.50: 9209,
    105.75: 9210,
    106.00: 9211,
    106.25: 9212,
    106.50: 9213,
    107.00: 9214,
    107.25: 9215,
    107.50: 9216,
    107.75: 5899,
    108.00: 5898,
    108.25: 9217,
    108.50: 9218,
}

# Retired EPSG codes after 01/07/2025 reorganization
RETIRED_EPSG_NOTES = {
    9212: "Mã lịch sử (106°15') không còn trong danh mục 34 tỉnh sau 01/07/2025: Quảng Trị → 106°00' (EPSG:9211); Bình Phước → Đồng Nai 107°45' (EPSG:5899).",
    9216: "Mã lịch sử (107°30') không còn trong danh mục 34 tỉnh sau 01/07/2025: Kon Tum cũ → Quảng Ngãi 108°00' (EPSG:5898).",
}

# 34 Provinces/Cities AFTER 2025 merger (Thong tu 24/2025/TT-BNNMT, effective 01/07/2025)
_POST_2025_RAW = [
    ("An Giang", 104.75, 9208, (103.4, 9.2, 105.6, 10.95), "Gồm An Giang + Kiên Giang cũ."),
    ("Bắc Ninh", 107.00, 9214, (105.9, 20.95, 107.05, 21.65), "Đổi KT trục từ 105°30' (9209) → 107°00' (9214) sau sáp nhập với Bắc Giang."),
    ("Cà Mau", 104.50, 9207, (104.65, 8.55, 105.9, 9.65), "Gồm Cà Mau + Bạc Liêu cũ."),
    ("Cao Bằng", 105.75, 9210, (105.3, 22.35, 106.85, 23.15), ""),
    ("Đắk Lắk", 108.50, 9218, (107.45, 12.15, 109.48, 13.7), "Gồm Đắk Lắk + Phú Yên cũ."),
    ("Điện Biên", 103.00, 9205, (102.14, 20.89, 103.6, 22.55), ""),
    ("Đồng Nai", 107.75, 5899, (106.45, 10.55, 107.6, 12.3), "Gồm Đồng Nai + Bình Phước cũ (9212 → 5899)."),
    ("Đồng Tháp", 105.00, 5897, (105.15, 10.1, 106.8, 10.98), "Gồm Đồng Tháp + Tiền Giang cũ."),
    ("Gia Lai", 108.25, 9217, (107.3, 13.0, 109.35, 14.7), "Đổi KT trục từ 108°30' (9218) → 108°15' (9217) sau sáp nhập với Bình Định."),
    ("Hà Tĩnh", 105.50, 9209, (105.1, 17.9, 106.5, 18.75), ""),
    ("Hưng Yên", 105.50, 9209, (105.88, 20.28, 106.68, 21.02), "Gồm Hưng Yên + Thái Bình cũ."),
    ("Khánh Hòa", 108.25, 9217, (108.6, 11.3, 109.48, 12.9), "Gồm Khánh Hòa + Ninh Thuận cũ."),
    ("Lai Châu", 104.75, 9208, (102.3, 21.65, 103.99, 22.82), "Đổi KT trục từ 103°00' (9205) → 104°45' (9208)."),
    ("Lâm Đồng", 107.75, 5899, (107.2, 10.55, 108.95, 12.85), "Gồm Lâm Đồng + Đắk Nông + Bình Thuận cũ."),
    ("Lạng Sơn", 107.25, 9215, (106.1, 21.3, 107.4, 22.45), ""),
    ("Lào Cai", 104.75, 9208, (103.5, 21.3, 105.15, 22.85), "Gồm Lào Cai + Yên Bái cũ."),
    ("Nghệ An", 104.75, 9208, (103.85, 18.55, 105.85, 20.0), ""),
    ("Ninh Bình", 105.00, 5897, (105.5, 19.95, 106.55, 20.7), "Gồm Ninh Bình + Hà Nam + Nam Định cũ."),
    ("Phú Thọ", 104.75, 9208, (104.8, 20.3, 105.9, 21.75), "Gồm Phú Thọ + Vĩnh Phúc + Hòa Bình cũ."),
    ("Quảng Ngãi", 108.00, 5898, (107.3, 13.9, 109.15, 15.45), "Gồm Quảng Ngãi + Kon Tum cũ (9216 → 5898)."),
    ("Quảng Ninh", 107.75, 5899, (106.4, 20.7, 108.1, 21.68), ""),
    ("Quảng Trị", 106.00, 9211, (105.6, 16.3, 107.45, 18.08), "Đổi KT trục từ 106°15' (9212) → 106°00' (9211) sau sáp nhập với Quảng Bình."),
    ("Sơn La", 104.00, 9206, (103.15, 20.6, 105.05, 22.05), ""),
    ("Tây Ninh", 105.75, 9210, (105.5, 10.35, 106.8, 11.8), "Đổi KT trục từ 105°30' (9209) → 105°45' (9210) sau sáp nhập với Long An."),
    ("Thái Nguyên", 106.50, 9213, (105.4, 21.3, 106.3, 22.75), "Gồm Thái Nguyên + Bắc Kạn cũ."),
    ("Thanh Hóa", 105.00, 5897, (104.35, 19.28, 106.1, 20.68), ""),
    ("TP. Cần Thơ", 105.00, 5897, (105.2, 9.2, 106.35, 10.35), "Gồm TP. Cần Thơ + Hậu Giang + Sóc Trăng cũ."),
    ("TP. Đà Nẵng", 107.75, 5899, (107.2, 14.95, 108.75, 16.25), "Gồm TP. Đà Nẵng + Quảng Nam cũ."),
    ("TP. Hà Nội", 105.00, 5897, (105.28, 20.55, 106.05, 21.4), ""),
    ("TP. Hải Phòng", 105.75, 9210, (106.1, 20.55, 107.15, 21.25), "Gồm TP. Hải Phòng + Hải Dương cũ."),
    ("TP. Hồ Chí Minh", 105.75, 9210, (106.35, 10.3, 107.6, 11.55), "Gồm TP. HCM + Bình Dương + Bà Rịa - Vũng Tàu cũ."),
    ("TP. Huế", 107.00, 9214, (107.0, 15.95, 108.25, 16.78), "Trước đây là Thừa Thiên - Huế."),
    ("Tuyên Quang", 106.00, 9211, (104.3, 21.5, 105.7, 23.4), "Gồm Tuyên Quang + Hà Giang cũ."),
    ("Vĩnh Long", 105.50, 9209, (105.7, 9.5, 106.85, 10.35), "Gồm Vĩnh Long + Bến Tre + Trà Vinh cũ."),
]

# 63 Provinces/Cities BEFORE 2025 merger (Thong tu 25/2014/TT-BTNMT)
_PRE_2025_RAW = [
    ("An Giang", 104.75, 9208, (104.75, 10.15, 105.6, 10.95), ""),
    ("Bà Rịa – Vũng Tàu", 107.75, 5899, (106.95, 10.3, 107.6, 10.85), "Sau 2025 thuộc TP. Hồ Chí Minh (EPSG:9210)."),
    ("Bắc Giang", 107.00, 9214, (105.88, 21.1, 107.05, 21.65), "Sau 2025 thuộc Bắc Ninh (EPSG:9214)."),
    ("Bắc Kạn", 106.50, 9213, (105.4, 21.8, 106.25, 22.75), "Sau 2025 thuộc Thái Nguyên (EPSG:9213)."),
    ("Bạc Liêu", 105.00, 5897, (105.2, 9.0, 105.9, 9.65), "Sau 2025 thuộc Cà Mau (EPSG:9207)."),
    ("Bắc Ninh", 105.50, 9209, (105.9, 20.95, 106.35, 21.28), "Sau 2025 đổi sang 107°00' (EPSG:9214)."),
    ("Bến Tre", 105.75, 9210, (106.0, 9.8, 106.85, 10.35), "Sau 2025 thuộc Vĩnh Long (EPSG:9209)."),
    ("Bình Định", 108.25, 9217, (108.55, 13.5, 109.35, 14.7), "Sau 2025 thuộc Gia Lai (EPSG:9217)."),
    ("Bình Dương", 105.75, 9210, (106.35, 10.85, 107.0, 11.55), "Sau 2025 thuộc TP. Hồ Chí Minh (EPSG:9210)."),
    ("Bình Phước", 106.25, 9212, (106.45, 11.3, 107.45, 12.3), RETIRED_EPSG_NOTES[9212]),
    ("Bình Thuận", 108.50, 9218, (107.35, 10.55, 108.95, 11.55), "Sau 2025 thuộc Lâm Đồng (EPSG:5899)."),
    ("Cà Mau", 104.50, 9207, (104.65, 8.55, 105.45, 9.58), ""),
    ("Cao Bằng", 105.75, 9210, (105.3, 22.35, 106.85, 23.15), ""),
    ("Đắk Lắk", 108.50, 9218, (107.45, 12.15, 109.0, 13.42), ""),
    ("Đắk Nông", 108.50, 9218, (107.2, 11.75, 108.15, 12.85), "Sau 2025 thuộc Lâm Đồng (EPSG:5899)."),
    ("Điện Biên", 103.00, 9205, (102.14, 20.89, 103.6, 22.55), ""),
    ("Đồng Nai", 107.75, 5899, (106.75, 10.55, 107.6, 11.6), ""),
    ("Đồng Tháp", 105.00, 5897, (105.15, 10.1, 105.98, 10.98), ""),
    ("Gia Lai", 108.50, 9218, (107.3, 13.0, 108.85, 14.62), "Sau 2025 đổi sang 108°15' (EPSG:9217)."),
    ("Hà Giang", 105.50, 9209, (104.3, 22.1, 105.6, 23.4), "Sau 2025 thuộc Tuyên Quang (EPSG:9211)."),
    ("Hà Nam", 105.00, 5897, (105.75, 20.38, 106.15, 20.7), "Sau 2025 thuộc Ninh Bình (EPSG:5897)."),
    ("Hà Tĩnh", 105.50, 9209, (105.1, 17.9, 106.5, 18.75), ""),
    ("Hải Dương", 105.50, 9209, (106.1, 20.68, 106.65, 21.25), "Sau 2025 thuộc TP. Hải Phòng (EPSG:9210)."),
    ("Hậu Giang", 105.00, 5897, (105.3, 9.55, 105.92, 10.05), "Sau 2025 thuộc TP. Cần Thơ (EPSG:5897)."),
    ("Hòa Bình", 106.00, 9211, (104.8, 20.3, 105.85, 21.15), "Sau 2025 thuộc Phú Thọ (EPSG:9208)."),
    ("Hưng Yên", 105.50, 9209, (105.88, 20.6, 106.3, 21.02), ""),
    ("Khánh Hòa", 108.25, 9217, (108.65, 11.75, 109.48, 12.9), ""),
    ("Kiên Giang", 104.50, 9207, (103.4, 9.2, 105.55, 10.55), "Sau 2025 thuộc An Giang (EPSG:9208)."),
    ("Kon Tum", 107.50, 9216, (107.3, 13.9, 108.55, 15.45), RETIRED_EPSG_NOTES[9216]),
    ("Lai Châu", 103.00, 9205, (102.3, 21.65, 103.99, 22.82), "Sau 2025 đổi sang 104°45' (EPSG:9208)."),
    ("Lâm Đồng", 107.75, 5899, (107.25, 11.15, 108.75, 12.35), ""),
    ("Lạng Sơn", 107.25, 9215, (106.1, 21.3, 107.4, 22.45), ""),
    ("Lào Cai", 104.75, 9208, (103.5, 21.85, 104.7, 22.85), ""),
    ("Long An", 105.75, 9210, (105.5, 10.35, 106.8, 11.05), "Sau 2025 thuộc Tây Ninh (EPSG:9210)."),
    ("Nam Định", 105.50, 9209, (105.92, 19.95, 106.55, 20.52), "Sau 2025 thuộc Ninh Bình (EPSG:5897)."),
    ("Nghệ An", 104.75, 9208, (103.85, 18.55, 105.85, 20.0), ""),
    ("Ninh Bình", 105.00, 5897, (105.5, 19.95, 106.2, 20.48), ""),
    ("Ninh Thuận", 108.25, 9217, (108.6, 11.3, 109.25, 12.18), "Sau 2025 thuộc Khánh Hòa (EPSG:9217)."),
    ("Phú Thọ", 104.75, 9208, (104.8, 20.9, 105.5, 21.75), ""),
    ("Phú Yên", 108.50, 9218, (108.65, 12.7, 109.48, 13.7), "Sau 2025 thuộc Đắk Lắk (EPSG:9218)."),
    ("Quảng Bình", 106.00, 9211, (105.6, 17.08, 107.0, 18.08), "Sau 2025 thuộc Quảng Trị (EPSG:9211)."),
    ("Quảng Nam", 107.75, 5899, (107.2, 14.95, 108.75, 16.1), "Sau 2025 thuộc TP. Đà Nẵng (EPSG:5899)."),
    ("Quảng Ngãi", 108.00, 5898, (108.15, 14.5, 109.15, 15.42), ""),
    ("Quảng Ninh", 107.75, 5899, (106.4, 20.7, 108.1, 21.68), ""),
    ("Quảng Trị", 106.25, 9212, (106.5, 16.3, 107.45, 17.18), RETIRED_EPSG_NOTES[9212]),
    ("Sóc Trăng", 105.50, 9209, (105.5, 9.2, 106.35, 9.95), "Sau 2025 thuộc TP. Cần Thơ (EPSG:5897)."),
    ("Sơn La", 104.00, 9206, (103.15, 20.6, 105.05, 22.05), ""),
    ("Tây Ninh", 105.50, 9209, (105.8, 10.95, 106.4, 11.8), "Sau 2025 đổi sang 105°45' (EPSG:9210)."),
    ("Thái Bình", 105.50, 9209, (106.1, 20.28, 106.68, 20.75), "Sau 2025 thuộc Hưng Yên (EPSG:9209)."),
    ("Thái Nguyên", 106.50, 9213, (105.45, 21.3, 106.3, 22.05), ""),
    ("Thanh Hóa", 105.00, 5897, (104.35, 19.28, 106.1, 20.68), ""),
    ("Thừa Thiên – Huế", 107.00, 9214, (107.0, 15.95, 108.25, 16.78), "Sau 2025 là TP. Huế (EPSG:9214)."),
    ("Tiền Giang", 105.75, 9210, (105.8, 10.2, 106.8, 10.6), "Sau 2025 thuộc Đồng Tháp (EPSG:5897)."),
    ("TP. Cần Thơ", 105.00, 5897, (105.2, 9.9, 105.88, 10.35), ""),
    ("TP. Đà Nẵng", 107.75, 5899, (107.8, 15.9, 108.35, 16.25), ""),
    ("TP. Hà Nội", 105.00, 5897, (105.28, 20.55, 106.05, 21.4), ""),
    ("TP. Hải Phòng", 105.75, 9210, (106.38, 20.55, 107.15, 21.05), ""),
    ("TP. Hồ Chí Minh", 105.75, 9210, (106.35, 10.35, 107.05, 11.2), ""),
    ("Trà Vinh", 105.50, 9209, (105.9, 9.5, 106.6, 10.1), "Sau 2025 thuộc Vĩnh Long (EPSG:9209)."),
    ("Tuyên Quang", 106.00, 9211, (104.8, 21.5, 105.7, 22.7), ""),
    ("Vĩnh Long", 105.50, 9209, (105.7, 9.85, 106.3, 10.35), ""),
    ("Vĩnh Phúc", 105.00, 5897, (105.3, 21.12, 105.85, 21.6), "Sau 2025 thuộc Phú Thọ (EPSG:9208)."),
    ("Yên Bái", 104.75, 9208, (103.88, 21.3, 105.15, 22.3), "Sau 2025 thuộc Lào Cai (EPSG:9208)."),
]


def _build_entries(raw_list, group, group_label):
    entries = []
    for name, lon, epsg, bbox, note in raw_list:
        entries.append({
            "name": name,
            "group": group,
            "group_label": group_label,
            "lon": lon,
            "scale": 0.9999,
            "epsg": epsg,
            "bbox": bbox,
            "note": note,
            "search_key": normalize_text(f"{name} {epsg} {format_lon(lon)} {lon} {note}"),
        })
    return entries


POST_2025_ENTRIES = _build_entries(_POST_2025_RAW, "post2025", "Sau sáp nhập (34 tỉnh)")
PRE_2025_ENTRIES = _build_entries(_PRE_2025_RAW, "pre2025", "Trước sáp nhập (63 tỉnh)")

for item in GENERAL_CRS:
    item["search_key"] = normalize_text(
        f"{item['name']} {item['epsg']} {format_lon(item['lon'])} {item['note']}"
    )

ALL_ENTRIES = POST_2025_ENTRIES + PRE_2025_ENTRIES + GENERAL_CRS


def get_provinces_for_epsg(epsg: int, group: str = None):
    """Return list of province names sharing a given EPSG code."""
    source = (
        POST_2025_ENTRIES if group == "post2025"
        else PRE_2025_ENTRIES if group == "pre2025"
        else POST_2025_ENTRIES + PRE_2025_ENTRIES
    )
    return [e["name"] for e in source if e["epsg"] == epsg]
