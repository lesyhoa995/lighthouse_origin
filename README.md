# Lighthouse Origin — Offline VN-2000 EPSG Plugin for QGIS

**Lighthouse Origin** is a 100% offline QGIS 3.22+ / 4.x plugin designed to detect, search, and apply official Vietnam **VN-2000 EPSG** coordinate reference systems.

## Key Features
- **Offline Auto-Detection**: Matches Custom/MapInfo/DGN/WKT CRS parameters (`lon_0`, `k`) to the exact official VN-2000 EPSG code, or estimates candidate provinces/EPSG codes from layer extent when `.prj` is missing.
- **Complete Vietnam Reference**:
  - **34 post-2025 provinces/cities** (Circular 24/2025/TT-BNNMT, effective 01/07/2025).
  - **63 pre-2025 provinces/cities** (Circular 25/2014/TT-BTNMT), with clear alerts for retired codes (`EPSG:9212`, `EPSG:9216`) and provinces with updated central meridians.
  - **2 national 6-degree UTM zones**: `EPSG:3405` (Zone 48N) and `EPSG:3406` (Zone 49N).
- **Safe Apply Modes**: Assign CRS (preserves X/Y coordinates), Reproject Layer (creates reprojected vector/raster output), or Set Project CRS.

## Installation
In QGIS: **Plugins → Manage and Install Plugins → Install from ZIP** → select `lighthouse_origin.zip`.

## License
GNU General Public License v2.0 or later (GPL-2.0-or-later).
