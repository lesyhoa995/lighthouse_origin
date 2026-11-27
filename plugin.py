# -*- coding: utf-8 -*-
"""Main plugin controller for Lighthouse Origin (Offline VN-2000 EPSG)."""

import os
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QIcon
try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction

from .dialog import LighthouseOriginDialog


def build_crisp_icon(plugin_dir: str) -> QIcon:
    """Load pre-rendered 8x-supersampled exact-size PNGs so 16px/24px icons are razor-sharp."""
    icon = QIcon()
    icons_dir = os.path.join(plugin_dir, "icons")
    loaded = False
    for sz in (16, 24, 32, 48, 64, 128):
        p = os.path.join(icons_dir, f"icon_{sz}.png")
        if os.path.exists(p):
            icon.addFile(p, QSize(sz, sz))
            loaded = True
    if not loaded:
        fallback = os.path.join(plugin_dir, "icon.png")
        if os.path.exists(fallback):
            icon.addFile(fallback)
    return icon


class LighthouseOriginPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None
        self.dialog = None
        self.menu_name = "&Lighthouse Origin"

    def initGui(self):
        crisp_icon = build_crisp_icon(self.plugin_dir)
        self.action = QAction(
            crisp_icon,
            "Lighthouse Origin (VN-2000 EPSG)",
            self.iface.mainWindow(),
        )
        self.action.setStatusTip(
            "Lighthouse Origin — Nhận diện và áp dụng mã EPSG VN-2000 (offline)"
        )
        self.action.triggered.connect(self.run)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu(self.menu_name, self.action)

    def unload(self):
        if self.action is not None:
            self.iface.removePluginMenu(self.menu_name, self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action = None
        if self.dialog is not None:
            self.dialog.close()
            self.dialog = None

    def run(self):
        if self.dialog is None:
            self.dialog = LighthouseOriginDialog(self.iface)
        else:
            self.dialog._populate_layers()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
