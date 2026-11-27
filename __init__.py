# -*- coding: utf-8 -*-
"""Entry point for Lighthouse Origin QGIS Plugin."""


def classFactory(iface):
    from .plugin import LighthouseOriginPlugin
    return LighthouseOriginPlugin(iface)
