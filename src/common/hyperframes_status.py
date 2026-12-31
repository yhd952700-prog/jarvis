"""HyperFrames composition validator single exit (Hughes 2026-12-30).

heygen-com/hyperframes (116,980 stars, Apache-2.0) full CLI is
29,261,956-byte npm unpacked with puppeteer-core; its light core
@hyperframes/parsers 0.10.83 (Apache-2.0, LICENSE read from the
tarball, 1,167,224-byte unpacked, ~17MB with deps isolated) is
the sole authority for composition HTML validation here. This
exit runs the upstream validateCompositionHtml in a node
subprocess when the package is installed (env
JARVIS_HYPERFRAMES_PARSERS_DIR or ./node_modules); otherwise it
reports unavailable honestly and never fakes a verdict. It never
renders video, never launches a browser, never touches the
network, and composition HTML goes via stdin only.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "hyperframes_status",
           "validate_composition"]

PINNED_VERSION = "0.10.83"
_PACKAGE = "@hyperframes/parsers"

_SCRIPT = (
    "import {DOMParser} from '@hyperframes/parsers/linkedom';"
    "globalThis.DOMParser=DOMParser;"
    "const m=await import('@hyperframes/parsers');"
    "let html='';process.stdin.setEncoding('utf8');"
    "for await (const c of process.stdin) html+=c;"
    "console.log(JSON.stringify(m.validateCompositionHtml(html)));"
)


def _package_dir() -> Optional[Path]:
    env = os.environ.get("JARVIS_HYPERFRAMES_PARSERS_DIR")
    candidates = []
    if env:
        candidates += [Path(env) / "node_modules"
                       / "@hyperframes" / "parsers", Path(env)]
    candidates += [Path.cwd() / "node_modules" / "@hyperframes"
                   / "parsers",
                   Path.cwd() / "sidecar" / "node_modules"
                   / "@hyperframes" / "parsers"]
    for cand in candidates:
        manifest = cand / "package.json"
        if manifest.is_file():
            try:
                name = json.loads(manifest.read_text(
                    encoding="utf-8")).get("name")
            except (OSError, ValueError, RecursionError):
                continue
            if name == _PACKAGE:
                return cand
    return None


def _installed_version(pkg: Path) -> Optional[str]:
    try:
        data = json.loads((pkg / "package.json").read_text(
            encoding="utf-8"))
        return data.get("version")
    except (OSError, ValueError, RecursionError):
        return None


def hyperframes_status() -> Dict[str, Any]:
    pkg = _package_dir()
    return {
        "provider": _PACKAGE,
        "pinned_version": PINNED_VERSION,
        "installed": pkg is not None,
        "installed_version": (_installed_version(pkg)
                              if pkg else None),
        "node_available": shutil.which("node") is not None,
        "licence": "Apache-2.0",
        "renders_video": False,
        "launches_browser": False,
        "note": "composition HTML validation via upstream "
                "validateCompositionHtml only; full CLI/render "
                "(puppeteer) not bundled, not enabled here",
    }


def validate_composition(html: str) -> Dict[str, Any]:
    pkg = _package_dir()
    node = shutil.which("node")
    if pkg is None or node is None:
        return {"available": False, "valid": None,
                "errors": [], "warnings": [],
                "note": "@hyperframes/parsers not installed or "
                        "node missing; no verdict faked"}
    # node resolves the package from the parent of node_modules
    workdir = pkg.parent.parent.parent
    try:
        proc = subprocess.run(
            [node, "--input-type=module", "-e", _SCRIPT],
            input=html, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            timeout=15, cwd=str(workdir))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "valid": None,
                "errors": [], "warnings": [],
                "note": f"validator run failed: {exc}"}
    if proc.returncode != 0:
        return {"available": False, "valid": None,
                "errors": [], "warnings": [],
                "note": "validator exited non-zero; "
                        "no verdict faked"}
    try:
        result = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError, RecursionError):
        return {"available": False, "valid": None,
                "errors": [], "warnings": [],
                "note": "validator output unparsable; "
                        "no verdict faked"}
    return {"available": True,
            "valid": bool(result.get("valid")),
            "errors": list(result.get("errors") or []),
            "warnings": list(result.get("warnings") or []),
            "pinned_version": PINNED_VERSION}
