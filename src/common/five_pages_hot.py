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
# wiring: declared=real dependency in pyproject/lock,
# mcp-preset=in-repo MCP preset entry, binary=host binary,
# skills=skill docs in catalog (runtime not installed),
# pending=not yet installed honestly.
_HOUSES: List[Tuple[str, str, str, Tuple[str, Optional[str]], str]] = [
    ("connect-apps", "corsair", "Apache-2.0", ("pending", None), "pending"),
    ("connect-apps", "google-workspace-cli", "Apache-2.0",
     ("binary", "gws"), "binary"),
    ("connect-apps", "github-mcp-server", "MIT",
     ("binary", "docker"), "mcp-preset"),
    ("skills", "hot-skills-fourteen", "MIT/Apache-2.0", ("pending", None), "skills"),
    ("tools", "graphify", "Apache-2.0 AND MIT", ("module", "graphify"), "declared"),
    ("tools", "spec-kit", "MIT", ("module", "specify_cli"), "declared"),
    ("chat-channels", "langbot", "Apache-2.0", ("module", "langbot"), "pending"),
    ("chat-channels", "dsh-im", "MIT", ("pending", None), "pending"),
    ("chat-channels", "wechat-bot", "MIT", ("pending", None), "pending"),
    ("memory-knowledge", "claude-mem", "Apache-2.0", ("pending", None), "skills"),
    ("memory-knowledge", "hindsight", "MIT",
     ("module", "hindsight_client"), "declared"),
    ("memory-knowledge", "mem0", "Apache-2.0", ("module", "mem0"), "declared"),
    ("memory-knowledge", "cognee", "Apache-2.0", ("module", "cognee"), "pending"),
    ("memory-knowledge", "graphiti", "Apache-2.0",
     ("module", "graphiti_core"), "declared"),
]

_RISK = {
    "wechat-bot": "个人微信非官方桥封号风险，默认不启用，启用须 Hughes 批",
    "langbot": "遥测默认开须关、非官方桥默认关、对外回复走审批门",
    "corsair": "npm postinstall 下载 frpc 二进制+2000+ 应用令牌面大，未装，逐应用授权不全开",
    "dsh-im": "仅 DeepSeek Harness 插件非独立运行，贾维斯无 DSH 宿主",
    "claude-mem": "mem-* 技能已入目录，hooks 自动捕获+托管登录/worker 未装默认不学",
    "cognee": "52 直依赖/structlog 冲突实测排除见 oss-registry",
    "github-mcp-server": "令牌走保险库，未装 Docker 不可用",
}

# Pending houses: truly-wired in-repo alternative per house (verified
# 2026-12-30 install4).  The house itself stays pending honestly;
# the alternative is what Hughes can actually use today.
_ALTERNATIVE = {
    "corsair": "google-workspace-cli (gws binary) + github-mcp-server "
               "(mcp-preset) + src/integrations/connect_apps.py",
    "langbot": "src/gateway/channels.py (/v1/channels, telegram/"
               "whatsapp webhook, whitelist, pause)",
    "dsh-im": "src/integrations/discord_adapter.py + "
              "src/integrations/slack_adapter.py",
    "cognee": "mem0 + graphiti + hindsight (declared dependencies)",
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
    for page, name, licence, probe, wiring in _HOUSES:
        is_in = _installed(probe)
        installed += int(is_in)
        pages.setdefault(page, []).append({
            "name": name,
            "licence": licence,
            "installed": is_in,
            "wiring": wiring,
            "default_enabled": name != "wechat-bot",
            "risk": _RISK.get(name, ""),
            "alternative": _ALTERNATIVE.get(name, ""),
        })
    return {
        "pages": [{"page": page, "houses": houses}
                  for page, houses in pages.items()],
        "house_count": len(_HOUSES),
        "installed_count": installed,
    }
