"""Five-pages hot open-source status sole authority (2026-12-30).

Hughes 11:43 ordered the five workbench pages' hot projects truly
installed and wired: connect-apps / skills / tools / chat-channels /
memory-knowledge.  This module is the single exit that reports, per
house, licence (verified from upstream originals or in-repo audit
docs), whether it is truly installed in this environment (find_spec /
which probe, never executing house code), and default-on state.
wechat-bot carries personal-account ban risk: risk-labelled and
default off, never silently enabled.  Catalogue presence is not
installation; ``installed`` is probed live.
"""
from __future__ import annotations

import importlib.util
import shutil
from typing import Any, Dict, List, Optional, Tuple

# (page, name, licence, probe) probe = ("module", import_name) |
# ("binary", exe) | ("declared", None) already a declared dependency
# wired in-repo (mem0/graphiti) | ("pending", None) not yet installed.
_HOUSES: List[Tuple[str, str, str, Tuple[str, Optional[str]]]] = [
    ("connect-apps", "corsair", "Apache-2.0", ("pending", None)),
    ("connect-apps", "google-workspace-cli", "Apache-2.0",
     ("binary", "gws")),
    ("connect-apps", "github-mcp-server", "MIT",
     ("binary", "github-mcp-server")),
    ("skills", "hot-skills-fourteen", "MIT/Apache-2.0", ("pending", None)),
    ("tools", "graphify", "MIT", ("pending", None)),
    ("tools", "spec-kit", "MIT", ("module", "specify_cli")),
    ("chat-channels", "langbot", "Apache-2.0", ("module", "langbot")),
    ("chat-channels", "dsh-im", "MIT", ("pending", None)),
    ("chat-channels", "wechat-bot", "MIT", ("pending", None)),
    ("memory-knowledge", "claude-mem", "Apache-2.0", ("pending", None)),
    ("memory-knowledge", "hindsight", "MIT",
     ("module", "hindsight_client")),
    ("memory-knowledge", "mem0", "Apache-2.0", ("module", "mem0")),
    ("memory-knowledge", "cognee", "Apache-2.0", ("module", "cognee")),
    ("memory-knowledge", "graphiti", "Apache-2.0",
     ("module", "graphiti_core")),
]

_RISK = {
    "wechat-bot": "个人微信非官方桥封号风险，默认不启用，启用须 Hughes 批",
    "langbot": "遥测默认开须关、非官方桥默认关、对外回复走审批门",
    "corsair": "1000+ 应用令牌面大，逐应用授权不全开",
}


def _installed(probe: Tuple[str, Optional[str]]) -> bool:
    kind, target = probe
    if kind == "module" and target:
        try:
            return importlib.util.find_spec(target) is not None
        except (ImportError, ValueError):
            return False
    if kind == "binary" and target:
        return shutil.which(target) is not None
    return False


def five_pages_status() -> Dict[str, Any]:
    pages: Dict[str, List[Dict[str, Any]]] = {}
    installed = 0
    for page, name, licence, probe in _HOUSES:
        is_in = _installed(probe)
        installed += int(is_in)
        pages.setdefault(page, []).append({
            "name": name,
            "licence": licence,
            "installed": is_in,
            "default_enabled": name != "wechat-bot",
            "risk": _RISK.get(name, ""),
        })
    return {
        "pages": [{"page": page, "houses": houses}
                  for page, houses in pages.items()],
        "house_count": len(_HOUSES),
        "installed_count": installed,
    }
