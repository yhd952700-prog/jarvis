"""webcolors status single exit (SBOM batch 43).

webcolors 26.12.1 (BSD-3-Clause verbatim wheel
licenses/LICENSE "Copyright (c) James Bennett, and
contributors." + "Redistribution and use in source
and binary forms", wheel sha256 pinned in the batch
43 POC) is the shipped CSS color conversion library
behind css_color, the sole shipped CSS color
authority and only src importer of webcolors;
css_parse (tinycss2) stays sole stylesheet parsing
authority and render_value stays sole render
judgement authority. Proven whole in the batch 43
Actions POC (name/hex/RGB/percent, CSS4 names 148,
unknown name rejected). This exit only reports
status; it never imports or runs webcolors. Queue
class 2, already declared/shipped, no second
color/render authority.
"""
from __future__ import annotations

import importlib.util
import sys
from typing import Any, Dict

__all__ = ["webcolors_status"]


def webcolors_status() -> Dict[str, Any]:
    if "webcolors" in sys.modules:
        installed = sys.modules["webcolors"] is not None
    else:
        try:
            installed = (
                importlib.util.find_spec("webcolors")
                is not None)
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("webcolors")
        except Exception:
            ver = None
    return {
        "provider": "webcolors",
        "licence": "BSD-3-Clause",
        "pinned_version": "26.12.1",
        "installed": installed,
        "sdk_version": ver,
        "bundled": True,
        "runs_code": False,
        "authority": "css_color sole shipped CSS color "
                     "authority, css_parse sole stylesheet "
                     "parsing authority, render_value sole "
                     "render judgement authority",
        "note": "status only; conversion via css-color, "
                "not run here",
    }
