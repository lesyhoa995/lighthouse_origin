# -*- coding: utf-8 -*-
"""
Main dialog UI for Lighthouse Origin QGIS Plugin (Offline VN-2000 EPSG).
Compatible with both PyQt5 (QGIS 3.x) and PyQt6 (QGIS 3.40+/4.x) via qgis.PyQt.
Minimalist design: crisp Lighthouse Origin icon on the window title bar only.
"""

import os

from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtGui import QColor, QFont, QIcon
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
)

from .crs_detector import inspect_qgis_layer
from .help_dialog import HelpDialog
from .vn2000_data import (
    ALL_ENTRIES,
    GENERAL_CRS,
    POST_2025_ENTRIES,
    PRE_2025_ENTRIES,
    format_lon,
    normalize_text,
)

# Qt5 / Qt6 enum compatibility helpers
try:
    SELECT_ROWS = QAbstractItemView.SelectionBehavior.SelectRows
    SINGLE_SELECTION = QAbstractItemView.SelectionMode.SingleSelection
    NO_EDIT = QAbstractItemView.EditTrigger.NoEditTriggers
    HEADER_STRETCH = QHeaderView.ResizeMode.Stretch
    HEADER_RESIZE_CONTENTS = QHeaderView.ResizeMode.ResizeToContents
    USER_ROLE = Qt.ItemDataRole.UserRole
    ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter
except AttributeError:
    SELECT_ROWS = QAbstractItemView.SelectRows
    SINGLE_SELECTION = QAbstractItemView.SingleSelection
    NO_EDIT = QAbstractItemView.NoEditTriggers
    HEADER_STRETCH = QHeaderView.Stretch
    HEADER_RESIZE_CONTENTS = QHeaderView.ResizeToContents
    USER_ROLE = Qt.UserRole
    ALIGN_CENTER = Qt.AlignCenter


class LighthouseOriginDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent or iface.mainWindow())
        self.iface = iface
        self.layers = []
        self.current_diag = None
        self.filtered_entries = []

        self.setWindowTitle(
            "Lighthouse Origin — VN-2000 EPSG (34 tỉnh sau 2025 & 63 tỉnh trước sáp nhập)"
        )

        # Load pixel-exact pre-rendered icons for crisp window title bar icon (top-left)
        plugin_dir = os.path.dirname(__file__)
        icons_dir = os.path.join(plugin_dir, "icons")
        win_icon = QIcon()
        for sz in (16, 24, 32, 48, 64, 128):
            p = os.path.join(icons_dir, f"icon_{sz}.png")
            if os.path.exists(p):
                win_icon.addFile(p, QSize(sz, sz))
        if not win_icon.isNull():
            self.setWindowIcon(win_icon)

        self.resize(840, 640)
        self._build_ui()
        self._populate_layers()
        self._refresh_table()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # --- 1. Layer Selection Group ---
        grp_layer = QGroupBox("1. Chọn lớp bản đồ cần nhận diện / áp dụng EPSG")
        lay_layer = QVBoxLayout(grp_layer)

        row_top = QHBoxLayout()
        row_top.addWidget(QLabel("Lớp hiện tại:"))
        self.cmb_layer = QComboBox()
        self.cmb_layer.setMinimumWidth(360)
        self.cmb_layer.currentIndexChanged.connect(self._on_layer_changed)
        row_top.addWidget(self.cmb_layer, 1)

        self.btn_refresh_layers = QPushButton("Tải lại && Nhận diện")
        self.btn_refresh_layers.clicked.connect(self._on_refresh_clicked)
        row_top.addWidget(self.btn_refresh_layers)
        lay_layer.addLayout(row_top)

        self.chk_apply_selected = QCheckBox(
            "Áp dụng hàng loạt cho tất cả các lớp đang chọn trong bảng Layers"
        )
        lay_layer.addWidget(self.chk_apply_selected)
        root.addWidget(grp_layer)

        # --- 2. Auto-Detection Diagnosis Panel ---
        grp_diag = QGroupBox("2. Kết quả nhận diện tự động (Offline)")
        lay_diag = QVBoxLayout(grp_diag)

        self.lbl_diag_summary = QLabel("Chọn một lớp bản đồ để kiểm tra hệ tọa độ.")
        bold_font = QFont()
        bold_font.setBold(True)
        self.lbl_diag_summary.setFont(bold_font)
        self.lbl_diag_summary.setWordWrap(True)
        lay_diag.addWidget(self.lbl_diag_summary)

        self.lbl_diag_detail = QLabel("")
        self.lbl_diag_detail.setWordWrap(True)
        lay_diag.addWidget(self.lbl_diag_detail)

        self.lbl_diag_warning = QLabel("")
        self.lbl_diag_warning.setWordWrap(True)
        self.lbl_diag_warning.setStyleSheet(
            "color: #9A3412; background-color: #FEF3C7; padding: 6px; border-radius: 4px;"
        )
        self.lbl_diag_warning.setVisible(False)
        lay_diag.addWidget(self.lbl_diag_warning)

        row_quick = QHBoxLayout()
        self.btn_apply_recommended = QPushButton("Gán ngay EPSG đề xuất")
        self.btn_apply_recommended.setEnabled(False)
        self.btn_apply_recommended.clicked.connect(self._on_apply_recommended)
        row_quick.addWidget(self.btn_apply_recommended)
        row_quick.addStretch(1)
        lay_diag.addLayout(row_quick)

        root.addWidget(grp_diag)

        # --- 3. Search & Reference Table ---
        grp_ref = QGroupBox("3. Tra cứu && Chọn mã EPSG VN-2000 theo Tỉnh/Thành")
        lay_ref = QVBoxLayout(grp_ref)

        row_filter = QHBoxLayout()
        row_filter.addWidget(QLabel("Bộ lọc:"))
        self.cmb_group = QComboBox()
        self.cmb_group.addItem("Sau sáp nhập 2025 (34 tỉnh/thành — TT 24/2025)", "post2025")
        self.cmb_group.addItem("Trước sáp nhập (63 tỉnh/thành — TT 25/2014)", "pre2025")
        self.cmb_group.addItem("Múi chung 6° (EPSG:3405, EPSG:3406)", "general")
        self.cmb_group.addItem("Tất cả (Sau + Trước sáp nhập + Múi 6°)", "all")
        self.cmb_group.currentIndexChanged.connect(self._refresh_table)
        row_filter.addWidget(self.cmb_group)

        row_filter.addWidget(QLabel("Tìm nhanh:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText(
            "Gõ tên tỉnh (có/không dấu), mã EPSG (vd: 9208), hoặc KT trục (vd: 105)..."
        )
        self.txt_search.textChanged.connect(self._refresh_table)
        row_filter.addWidget(self.txt_search, 1)
        lay_ref.addLayout(row_filter)

        self.tbl = QTableWidget(0, 4)
        self.tbl.setHorizontalHeaderLabels(
            ["Tỉnh / Thành phố / Hệ tọa độ", "Danh mục", "KT trục", "Mã EPSG"]
        )
        self.tbl.setSelectionBehavior(SELECT_ROWS)
        self.tbl.setSelectionMode(SINGLE_SELECTION)
        self.tbl.setEditTriggers(NO_EDIT)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.horizontalHeader().setSectionResizeMode(0, HEADER_STRETCH)
        self.tbl.horizontalHeader().setSectionResizeMode(1, HEADER_RESIZE_CONTENTS)
        self.tbl.horizontalHeader().setSectionResizeMode(2, HEADER_RESIZE_CONTENTS)
        self.tbl.horizontalHeader().setSectionResizeMode(3, HEADER_RESIZE_CONTENTS)
        self.tbl.itemSelectionChanged.connect(self._on_table_selection_changed)
        lay_ref.addWidget(self.tbl, 1)

        self.lbl_entry_note = QLabel("Chọn một dòng trong bảng để xem ghi chú và áp dụng.")
        self.lbl_entry_note.setWordWrap(True)
        self.lbl_entry_note.setStyleSheet("color: #0170C1; padding: 4px;")
        lay_ref.addWidget(self.lbl_entry_note)

        root.addWidget(grp_ref, 1)

        # --- 4. Clean Action Bar (no bottom-left footer logo) ---
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine if hasattr(QFrame, "Shape") else QFrame.HLine)
        root.addWidget(line)

        row_actions = QHBoxLayout()
        self.btn_assign = QPushButton("Gán CRS (Assign — không đổi tọa độ)")
        self.btn_assign.setToolTip(
            "Chỉ cập nhật nhãn EPSG cho lớp (dùng khi lớp bị thiếu .prj, Custom CRS từ MapInfo/DGN, hoặc gắn nhầm CRS)."
        )
        self.btn_assign.clicked.connect(self._on_assign_crs)

        self.btn_reproject = QPushButton("Chuyển hệ (Reproject sang lớp mới)")
        self.btn_reproject.setToolTip(
            "Tính chuyển tọa độ thực sự từ CRS hiện tại sang EPSG đích (dùng khi chuyển tỉnh cũ sang tỉnh mới hoặc từ WGS84 sang VN-2000)."
        )
        self.btn_reproject.clicked.connect(self._on_reproject_layer)

        self.btn_set_project = QPushButton("Đặt cho Project CRS")
        self.btn_set_project.clicked.connect(self._on_set_project_crs)

        self.btn_help = QPushButton("Hướng dẫn")
        self.btn_help.setToolTip("Mở hướng dẫn sử dụng nhanh cho người mới bắt đầu (offline).")
        self.btn_help.clicked.connect(self._on_open_help)

        self.btn_close = QPushButton("Đóng")
        self.btn_close.clicked.connect(self.close)

        row_actions.addWidget(self.btn_assign)
        row_actions.addWidget(self.btn_reproject)
        row_actions.addWidget(self.btn_set_project)
        row_actions.addStretch(1)
        row_actions.addWidget(self.btn_help)
        row_actions.addWidget(self.btn_close)
        root.addLayout(row_actions)

    def _populate_layers(self):
        self.cmb_layer.blockSignals(True)
        self.cmb_layer.clear()
        self.layers = [
            lyr for lyr in QgsProject.instance().mapLayers().values()
            if isinstance(lyr, (QgsVectorLayer, QgsRasterLayer))
        ]
        active = self.iface.activeLayer()
        active_idx = 0
        for idx, lyr in enumerate(self.layers):
            kind = "Vector" if isinstance(lyr, QgsVectorLayer) else "Raster"
            auth = lyr.crs().authid() if lyr.crs().isValid() else "Chưa có CRS"
            self.cmb_layer.addItem(f"[{kind}] {lyr.name()}  ({auth})", lyr.id())
            if active is not None and lyr.id() == active.id():
                active_idx = idx

        if self.layers:
            self.cmb_layer.setCurrentIndex(active_idx)
        self.cmb_layer.blockSignals(False)
        self._on_layer_changed()

    def _on_refresh_clicked(self):
        self._populate_layers()

    def _get_current_layer(self):
        idx = self.cmb_layer.currentIndex()
        if 0 <= idx < len(self.layers):
            return self.layers[idx]
        return None

    def _get_target_layers(self):
        if self.chk_apply_selected.isChecked():
            selected = [
                lyr for lyr in self.iface.layerTreeView().selectedLayers()
                if isinstance(lyr, (QgsVectorLayer, QgsRasterLayer))
            ]
            if selected:
                return selected
        lyr = self._get_current_layer()
        return [lyr] if lyr is not None else []

    def _on_layer_changed(self):
        lyr = self._get_current_layer()
        if lyr is None:
            self.current_diag = None
            self.lbl_diag_summary.setText("Chưa có lớp vector/raster nào đang mở trong QGIS.")
            self.lbl_diag_detail.setText("")
            self.lbl_diag_warning.setVisible(False)
            self.btn_apply_recommended.setEnabled(False)
            return

        diag = inspect_qgis_layer(lyr)
        self.current_diag = diag
        self.lbl_diag_summary.setText(diag["summary"])
        self.lbl_diag_detail.setText(diag["detail"])

        if diag["status"] == "ok_vn2000":
            self.lbl_diag_summary.setStyleSheet("color: #166534;")
        elif diag["status"] in ("custom_matched", "missing_crs"):
            self.lbl_diag_summary.setStyleSheet("color: #B45309;")
        else:
            self.lbl_diag_summary.setStyleSheet("color: #0170C1;")

        if diag["warning"]:
            self.lbl_diag_warning.setText(f"Lưu ý sáp nhập 2025: {diag['warning']}")
            self.lbl_diag_warning.setVisible(True)
        else:
            self.lbl_diag_warning.setVisible(False)

        rec = diag.get("recommended_epsg")
        if rec is not None and diag["status"] in ("custom_matched", "missing_crs"):
            self.btn_apply_recommended.setText(f"Gán ngay EPSG:{rec}")
            self.btn_apply_recommended.setEnabled(True)
        else:
            self.btn_apply_recommended.setText("Gán ngay EPSG đề xuất")
            self.btn_apply_recommended.setEnabled(False)

    def _refresh_table(self):
        group_key = self.cmb_group.currentData()
        if group_key == "post2025":
            source = POST_2025_ENTRIES
        elif group_key == "pre2025":
            source = PRE_2025_ENTRIES
        elif group_key == "general":
            source = GENERAL_CRS
        else:
            source = ALL_ENTRIES

        q = normalize_text(self.txt_search.text())
        if q:
            tokens = q.split()
            self.filtered_entries = [
                e for e in source if all(tok in e["search_key"] for tok in tokens)
            ]
        else:
            self.filtered_entries = list(source)

        self.tbl.setRowCount(len(self.filtered_entries))
        for row, entry in enumerate(self.filtered_entries):
            item_name = QTableWidgetItem(entry["name"])
            item_name.setData(USER_ROLE, entry)
            item_group = QTableWidgetItem(entry["group_label"])
            item_lon = QTableWidgetItem(format_lon(entry["lon"]))
            item_lon.setTextAlignment(ALIGN_CENTER)
            item_epsg = QTableWidgetItem(f"EPSG:{entry['epsg']}")
            item_epsg.setTextAlignment(ALIGN_CENTER)

            if entry["epsg"] in (9212, 9216):
                for it in (item_name, item_group, item_lon, item_epsg):
                    it.setBackground(QColor("#FEF3C7"))

            self.tbl.setItem(row, 0, item_name)
            self.tbl.setItem(row, 1, item_group)
            self.tbl.setItem(row, 2, item_lon)
            self.tbl.setItem(row, 3, item_epsg)

        if self.filtered_entries:
            self.tbl.selectRow(0)
        else:
            self.lbl_entry_note.setText("Không tìm thấy kết quả phù hợp.")

    def _get_selected_entry(self):
        row = self.tbl.currentRow()
        if 0 <= row < len(self.filtered_entries):
            return self.filtered_entries[row]
        return None

    def _on_table_selection_changed(self):
        entry = self._get_selected_entry()
        if not entry:
            return
        note = entry["note"] if entry["note"] else "Phép chiếu VN-2000 TM-3 (k = 0.9999, x0 = 500000 m, y0 = 0)."
        self.lbl_entry_note.setText(
            f"Đã chọn: {entry['name']} — EPSG:{entry['epsg']} ({format_lon(entry['lon'])}). {note}"
        )

    def _apply_assign_epsg(self, epsg: int, label: str = ""):
        targets = self._get_target_layers()
        if not targets:
            QMessageBox.warning(self, "Chưa có lớp", "Vui lòng mở hoặc chọn ít nhất một lớp trong QGIS.")
            return

        crs = QgsCoordinateReferenceSystem(f"EPSG:{epsg}")
        if not crs.isValid():
            QMessageBox.critical(
                self,
                "Mã EPSG không hợp lệ",
                f"Phiên bản PROJ trong QGIS hiện tại không tìm thấy mã EPSG:{epsg}.",
            )
            return

        for lyr in targets:
            lyr.setCrs(crs)
            lyr.triggerRepaint()

        self.iface.mapCanvas().refresh()
        self._populate_layers()
        QMessageBox.information(
            self,
            "Đã gán CRS thành công",
            f"Đã gán EPSG:{epsg}{' (' + label + ')' if label else ''} cho {len(targets)} lớp.\n"
            "(Tọa độ gốc X, Y của lớp được giữ nguyên, không bị thay đổi.)",
        )

    def _on_apply_recommended(self):
        if self.current_diag and self.current_diag.get("recommended_epsg"):
            self._apply_assign_epsg(self.current_diag["recommended_epsg"], "Đề xuất tự động")

    def _on_assign_crs(self):
        entry = self._get_selected_entry()
        if not entry:
            QMessageBox.warning(self, "Chưa chọn EPSG", "Vui lòng chọn một tỉnh/mã EPSG trong bảng.")
            return
        self._apply_assign_epsg(entry["epsg"], entry["name"])

    def _on_reproject_layer(self):
        entry = self._get_selected_entry()
        if not entry:
            QMessageBox.warning(self, "Chưa chọn EPSG", "Vui lòng chọn một tỉnh/mã EPSG đích trong bảng.")
            return

        targets = self._get_target_layers()
        if not targets:
            QMessageBox.warning(self, "Chưa có lớp", "Vui lòng chọn ít nhất một lớp để chuyển hệ tọa độ.")
            return

        target_epsg = entry["epsg"]
        target_crs = QgsCoordinateReferenceSystem(f"EPSG:{target_epsg}")
        if not target_crs.isValid():
            QMessageBox.critical(self, "Lỗi CRS", f"Không khởi tạo được EPSG:{target_epsg}.")
            return

        import processing

        created = 0
        errors = []
        for lyr in targets:
            if not lyr.crs().isValid():
                errors.append(f"• {lyr.name()}: Chưa có CRS nguồn — hãy dùng 'Gán CRS' trước khi Reproject.")
                continue
            try:
                if isinstance(lyr, QgsVectorLayer):
                    res = processing.run(
                        "native:reprojectlayer",
                        {
                            "INPUT": lyr,
                            "TARGET_CRS": target_crs,
                            "OUTPUT": "memory:",
                        },
                    )
                    out_lyr = res["OUTPUT"]
                    out_lyr.setName(f"{lyr.name()}_EPSG{target_epsg}")
                    QgsProject.instance().addMapLayer(out_lyr)
                    created += 1
                elif isinstance(lyr, QgsRasterLayer):
                    res = processing.run(
                        "gdal:warpreproject",
                        {
                            "INPUT": lyr,
                            "SOURCE_CRS": lyr.crs(),
                            "TARGET_CRS": target_crs,
                            "OUTPUT": "TEMPORARY_OUTPUT",
                        },
                    )
                    out_path = res["OUTPUT"]
                    out_lyr = QgsRasterLayer(out_path, f"{lyr.name()}_EPSG{target_epsg}")
                    if out_lyr.isValid():
                        QgsProject.instance().addMapLayer(out_lyr)
                        created += 1
                    else:
                        errors.append(f"• {lyr.name()}: Không đọc được raster sau khi warp.")
            except Exception as exc:
                errors.append(f"• {lyr.name()}: {exc}")

        self._populate_layers()
        msg = f"Đã chuyển hệ (Reproject) thành công {created} lớp sang EPSG:{target_epsg} ({entry['name']})."
        if errors:
            msg += "\n\nMột số lớp chưa xử lý được:\n" + "\n".join(errors)
            QMessageBox.warning(self, "Kết quả Reproject", msg)
        else:
            QMessageBox.information(self, "Reproject thành công", msg)

    def _on_set_project_crs(self):
        entry = self._get_selected_entry()
        if not entry:
            QMessageBox.warning(self, "Chưa chọn EPSG", "Vui lòng chọn một tỉnh/mã EPSG trong bảng.")
            return
        crs = QgsCoordinateReferenceSystem(f"EPSG:{entry['epsg']}")
        if not crs.isValid():
            QMessageBox.critical(self, "Lỗi CRS", f"Không khởi tạo được EPSG:{entry['epsg']}.")
            return
        QgsProject.instance().setCrs(crs)
        self.iface.mapCanvas().refresh()
        QMessageBox.information(
            self,
            "Đã cập nhật Project CRS",
            f"Hệ tọa độ dự án (Project CRS) đã chuyển sang EPSG:{entry['epsg']} ({entry['name']}).",
        )

    def _on_open_help(self):
        dlg = HelpDialog(self)
        dlg.exec() if hasattr(dlg, "exec") else dlg.exec_()
