"""utm status single exit (SBOM batch 43).

utm 0.9.0 (MIT verbatim wheel licenses/LICENSE
"MIT License" + "Copyright (c) 2012-2017 Tobias
Bieniek" + "Permission is hereby granted, free of
charge", wheel sha256 pinned in the batch 43 POC) is
the shipped UTM/WGS84 conversion library behind
utm_convert, the sole shipped UTM authority and only
src importer of utm; geo_distance (GeographicLib)
stays sole geodesic distance/bearing authority.
Proven whole in the batch 43 Actions POC (from_latlon
51R/56H, to_latlon round-trip, zone helpers,
out-of-range rejected). This exit only reports status;
it never imports or runs utm. Queue class 2, already
declared/shipped, no second geo authority.
"""
from __future__ import annotations

import importlib.util
import sys
from typing import Any, Dict

__all__ = ["utm_status"]


def utm_status() -> Dict[str, Any]:
    if "utm" in sys.modules:
        installed = sys.modules["utm"] is not None
    else:
        try:
            installed = (
                importlib.util.find_spec("utm") is not None)
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("utm")
        except Exception:
            ver = None
    return {
        "provider": "utm",
        "licence": "MIT",
        "pinned_version": "0.9.0",
        "installed": installed,
        "sdk_version": ver,
        "bundled": True,
        "runs_code": False,
        "authority": "utm_convert sole shipped UTM/WGS84 "
                     "conversion authority, geo_distance "
                     "sole geodesic authority",
        "note": "status only; conversion via utm-convert, "
                "not run here",
    }
