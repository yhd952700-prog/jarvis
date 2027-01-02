"""leaflet status single exit (SBOM batch 35).

leaflet 1.9.4 (Leaflet/Leaflet, BSD-2-Clause verbatim
tarball LICENSE "BSD 2-Clause License, Copyright (c)
2010-2023 Volodymyr Agafonkin, Copyright (c)
2010-2011 CloudMade", npm sha512 integrity pinned in
the POC; OpenStreetMap tile service never taken) is
proven whole in the batch 35 Actions POC (jsdom map
setView/center/zoom, marker+popup, GeoJSON
layers+bounds, latLngBounds, EPSG3857 project,
distanceTo, tile URL template without fetching).
Division: locked workbench stays sole shipped UI
authority, shipped geojson_summary stays sole
GeoJSON summary authority and geo_distance
(GeographicLib) stays sole geodesic authority --
leaflet is a queue class-2 pinned preset only, not
bundled, no frontend dependency, no live tile
fetching, src zero leaflet import. This exit only
reports status; it never fetches or runs leaflet.
Installing any of it and any wiring needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["leaflet_status"]


def leaflet_status() -> Dict[str, Any]:
    return cli_tool_status(
        'leaflet', 'BSD-2-Clause', '1.9.4',
        'leaflet',
        'status only; map preset, locked workbench stays '
        'sole UI authority, geojson_summary sole GeoJSON '
        'authority, wiring needs QG/Hughes ruling')
