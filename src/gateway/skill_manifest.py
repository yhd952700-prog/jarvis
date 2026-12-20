"""技能权限清单：声明格式与装前门的唯一权威。

成熟核心（均为已声明依赖，不新增下载、不造第二权限系统）：
- ``jsonschema``（MIT）：清单结构校验（Draft 2020-12）。
- ``permission_center`` 八大类词表：权限名唯一真相，技能声明只能引用
  ``类别.动作``（如 ``filesystem.read``），未知类别/动作一律拒绝。
- 签名仍归 ``skill_share`` 的 Ed25519（cryptography），本模块只产出
  被签名的规范化清单，不另造签名。

声明形态（SKILL.md frontmatter 与 skill.json 同口径）::

    permissions:
      - filesystem.read
      - browser_network.scoped_network
    # 或结构化（文件/账号/网络逐项声明）：
    permissions:
      files: [{access: read, paths: ["workspace/**"]}]
      accounts: [{provider: github, access: use_authorized_account}]
      network: [{host: api.github.com, access: scoped_network}]
      actions: [computer_terminal.run_script]

规范化结果 ``permission_manifest`` 含 canonical 权限列表、文件/账号/
网络明细与 ``requires_approval``（高风险子集）。声明不等于授权：
高风险声明装前须显式确认（``confirm_permissions``），运行期仍走
permission_center 与首跑审批，本模块不授予任何实际权限。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

from jsonschema import Draft202012Validator

from src.permission_center.service import CATEGORIES, CATEGORY_LABELS

#: 高风险动作：声明即须装前显式确认（与 permission_center 的
#: RISKY/SENSITIVE 口径对齐，另含账号使用与全工作区文件面）。
_HIGH_RISK = {
    ("filesystem", "delete"),
    ("filesystem", "workspace_wide"),
    ("computer_terminal", "exec_command"),
    ("computer_terminal", "run_script"),
    ("computer_terminal", "install_software"),
    ("computer_terminal", "computer_control"),
    ("browser_network", "upload"),
    ("browser_network", "login_authorized"),
    ("development", "publish"),
    ("development", "deploy"),
    ("external_mcp", "use_authorized_account"),
    ("external_mcp", "manage_tool_config"),
    ("communication", "send_email"),
    ("communication", "send_message"),
    ("data_management", "delete"),
    ("data_management", "export"),
}

_FILE_ACCESS = {
    "read": "filesystem.read",
    "create": "filesystem.create",
    "edit": "filesystem.edit",
    "write": "filesystem.edit",
    "move": "filesystem.move",
    "delete": "filesystem.delete",
}
_ACCOUNT_ACCESS = {
    "connect_tool": "external_mcp.connect_tool",
    "call_tool": "external_mcp.call_tool",
    "manage_tool_config": "external_mcp.manage_tool_config",
    "use_authorized_account": "external_mcp.use_authorized_account",
    "use_account": "external_mcp.use_authorized_account",
}
_NETWORK_ACCESS = {
    "browse": "browser_network.browse",
    "search": "browser_network.search",
    "download": "browser_network.download",
    "upload": "browser_network.upload",
    "login_authorized": "browser_network.login_authorized",
    "interact": "browser_network.interact",
    "scoped_network": "browser_network.scoped_network",
    "network": "browser_network.scoped_network",
}

_SCHEMA: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "actions": {
            "type": "array", "maxItems": 64, "uniqueItems": True,
            "items": {"type": "string", "pattern": "^[a-z_]+\\.[a-z_]+$"},
        },
        "files": {
            "type": "array", "maxItems": 32,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["access"],
                "properties": {
                    "access": {"enum": sorted(_FILE_ACCESS)},
                    "paths": {
                        "type": "array", "maxItems": 32, "uniqueItems": True,
                        "items": {"type": "string", "minLength": 1, "maxLength": 240},
                    },
                },
            },
        },
        "accounts": {
            "type": "array", "maxItems": 32,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["provider"],
                "properties": {
                    "provider": {"type": "string", "minLength": 1, "maxLength": 80},
                    "access": {"enum": sorted(_ACCOUNT_ACCESS)},
                },
            },
        },
        "network": {
            "type": "array", "maxItems": 32,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["host"],
                "properties": {
                    "host": {"type": "string", "minLength": 1, "maxLength": 253},
                    "access": {"enum": sorted(_NETWORK_ACCESS)},
                },
            },
        },
    },
}
_VALIDATOR = Draft202012Validator(_SCHEMA)


class SkillManifestError(ValueError):
    """权限清单声明不合法。消息面向用户，必须能直接展示。"""


def _canonical(action: str) -> str:
    text = str(action or "").strip().lower()
    category, _, act = text.partition(".")
    if category not in CATEGORIES or act not in CATEGORIES.get(category, []):
        raise SkillManifestError(
            f"权限声明「{action}」不在权限中心词表内，拒绝安装。"
            "写法如 filesystem.read / browser_network.scoped_network。"
        )
    return f"{category}.{act}"


def normalize_permission_manifest(raw: Any) -> Dict[str, Any]:
    """把包声明收敛成规范化权限清单；非法声明直接报错，不静默丢弃。"""
    if raw is None or raw == [] or raw == {}:
        declaration: Dict[str, Any] = {}
    elif isinstance(raw, (list, tuple)):
        declaration = {"actions": [str(item) for item in raw]}
    elif isinstance(raw, dict):
        declaration = dict(raw)
    else:
        raise SkillManifestError("permissions 必须是列表或对象。")
    errors = sorted(_VALIDATOR.iter_errors(declaration), key=lambda e: list(e.path))
    if errors:
        first = errors[0]
        where = ".".join(str(p) for p in first.path) or "permissions"
        raise SkillManifestError(f"权限清单 {where} 不合法：{first.message}。")

    permissions = {_canonical(a) for a in declaration.get("actions") or []}
    files: List[Dict[str, Any]] = []
    for row in declaration.get("files") or []:
        access = str(row["access"])
        permissions.add(_FILE_ACCESS[access])
        paths = [str(p).strip() for p in row.get("paths") or []]
        if any(p.startswith("/") or ".." in p.split("/") for p in paths):
            raise SkillManifestError(
                "permissions.files.paths 只能是工作区相对路径，拒绝绝对路径与 ..。"
            )
        files.append({"access": access, "paths": paths})
    accounts: List[Dict[str, Any]] = []
    for row in declaration.get("accounts") or []:
        access = str(row.get("access") or "use_authorized_account")
        permissions.add(_ACCOUNT_ACCESS[access])
        accounts.append({"provider": str(row["provider"]).strip(), "access": access})
    network: List[Dict[str, Any]] = []
    for row in declaration.get("network") or []:
        access = str(row.get("access") or "scoped_network")
        host = str(row["host"]).strip().lower()
        if "://" in host or "/" in host or "@" in host or " " in host:
            raise SkillManifestError(
                f"permissions.network.host「{row['host']}」只能是主机名，不带协议/路径/账号。"
            )
        permissions.add(_NETWORK_ACCESS[access])
        network.append({"host": host, "access": access})

    ordered = sorted(permissions)
    requires = [
        p for p in ordered
        if tuple(p.split(".", 1)) in _HIGH_RISK  # type: ignore[arg-type]
    ]
    return {
        "format": "jarvis-skill-permissions",
        "format_version": 1,
        "permissions": ordered,
        "files": files,
        "accounts": accounts,
        "network": network,
        "requires_approval": requires,
        "labels": [
            f"{CATEGORY_LABELS.get(p.split('.', 1)[0], p.split('.', 1)[0])}·{p.split('.', 1)[1]}"
            for p in ordered
        ],
    }


def manifest_from_declared(declared: Iterable[str]) -> Dict[str, Any]:
    """存量记录 declared_permissions 读面收敛；旧自由串无法核对时如实标未知。"""
    rows = [str(item) for item in declared or []]
    try:
        return normalize_permission_manifest(rows)
    except SkillManifestError:
        return {
            "format": "jarvis-skill-permissions",
            "format_version": 1,
            "permissions": sorted(set(rows)),
            "files": [], "accounts": [], "network": [],
            "requires_approval": sorted(set(rows)),
            "labels": sorted(set(rows)),
            "unverified_legacy": True,
        }


def approval_problems(manifest: Dict[str, Any], *, confirmed: bool) -> List[str]:
    """装前门：高风险声明未显式确认 → 问题列表（调用方拒绝安装）。"""
    requires = list((manifest or {}).get("requires_approval") or [])
    if requires and not confirmed:
        return [
            "该技能声明了高风险权限（"
            + "、".join(requires)
            + "），安装前须显式确认权限清单（confirm_permissions=true）。"
        ]
    return []
