"""技能权限清单：声明格式与装前门的唯一权威。

成熟核心（均为已声明依赖，不新增下载、不造第二权限系统）：
- ``jsonschema``（MIT）：清单结构校验（Draft 2020-12），结构面
  留在本适配层（成熟库权威，schema 错误文案不变）。
- ``permission_center`` 八大类词表：权限名唯一真相，技能声明只能引用
  ``类别.动作``（如 ``filesystem.read``），未知类别/动作一律拒绝；
  词表镜像进 TS 核心并以测试钉等（contract mirror）。
- 签名仍归 ``skill_share`` 的 Ed25519（cryptography），本模块只产出
  被签名的规范化清单，不另造签名。

判定唯一权威是 TS 核心 ``skill.manifest``
（sidecar/src/skill-manifest.ts，双引擎 103 批 A）：canonical
词表核对、files/accounts/network access 别名映射、路径/host
拒绝序、去重排序、高风险 requires_approval 子集、存量
declared legacy 回落排序、装前 approval 门全归 TS；本模块只做
声明形状转换与 jsonschema 结构校验、编码 typed facts
（声明权限词表串、access 类别、路径绝对/.. 事实、host
协议/斜杠/@/空格事实、declared 行身份索引与排序 rank、
requires 计数与 confirmed），paths/host/provider 原文不进
IPC、本地回填明细/标签/错误文案。核心不可用抛 RuntimeError
fail-closed，绝不编造清单、绝不回落 unverified-legacy。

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

from src.permission_center.service import CATEGORY_LABELS

#: access 词表（schema enum 面；别名映射判定在 TS 核心，
#: 两面以差分与单测钉等）。
_FILE_ACCESS_KEYS = ("create", "delete", "edit", "move", "read", "write")
_ACCOUNT_ACCESS_KEYS = (
    "call_tool", "connect_tool", "manage_tool_config",
    "use_account", "use_authorized_account",
)
_NETWORK_ACCESS_KEYS = (
    "browse", "download", "interact", "login_authorized",
    "network", "scoped_network", "search", "upload",
)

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
                    "access": {"enum": sorted(_FILE_ACCESS_KEYS)},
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
                    "access": {"enum": sorted(_ACCOUNT_ACCESS_KEYS)},
                },
            },
        },
        "env": {
            "type": "array", "maxItems": 32, "uniqueItems": True,
            "items": {"type": "string", "pattern": "^[A-Z_][A-Z0-9_]*$"},
        },
        "filesystem": {"enum": ["none", "read", "write"]},
        "network": {
            "anyOf": [
                {"const": False},
                {"const": "false"},
                {
                    "type": "array", "maxItems": 32,
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["host"],
                        "properties": {
                            "host": {
                                "type": "string",
                                "minLength": 1, "maxLength": 253,
                            },
                            "access": {
                                "enum": sorted(_NETWORK_ACCESS_KEYS),
                            },
                        },
                    },
                },
            ],
        },
    },
}
_VALIDATOR = Draft202012Validator(_SCHEMA)


class SkillManifestError(ValueError):
    """权限清单声明不合法。消息面向用户，必须能直接展示。"""


def _call(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    from src.dual_engine import skill_manifest as _core

    try:
        verdict = _core.default_client().call(
            method, _core.GLOBAL_SPACE, params)
    except Exception as exc:  # noqa: BLE001 - fail closed, never fabricate
        raise RuntimeError(
            f"skill manifest core unavailable: {exc}") from exc
    if not isinstance(verdict, dict):
        raise RuntimeError("skill manifest core unavailable: bad verdict")
    return verdict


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

    actions = list(declaration.get("actions") or [])
    file_rows = list(declaration.get("files") or [])
    account_rows = list(declaration.get("accounts") or [])
    _net = declaration.get("network")
    network_rows = list(_net) if isinstance(_net, list) else []
    verdict = _call("normalize", {
        "actions": actions,
        "files": [{
            "access": str(row["access"]),
            "paths": [{
                "absolute": path.startswith("/"),
                "dotdot": ".." in path.split("/"),
            } for path in
                (str(p).strip() for p in row.get("paths") or [])],
        } for row in file_rows],
        "accounts": [{
            "access": str(row.get("access") or ""),
        } for row in account_rows],
        "network": [{
            "access": str(row.get("access") or ""),
            "host_scheme": "://" in str(row["host"]).strip().lower(),
            "host_slash": "/" in str(row["host"]).strip().lower(),
            "host_at": "@" in str(row["host"]).strip().lower(),
            "host_space": " " in str(row["host"]).strip().lower(),
        } for row in network_rows],
    })
    error = verdict.get("error")
    if error:
        code = error.get("code")
        index = int(error.get("index") or 0)
        if code == "unknown_permission":
            raise SkillManifestError(
                f"权限声明「{actions[index]}」不在权限中心词表内，拒绝安装。"
                "写法如 filesystem.read / browser_network.scoped_network。"
            )
        if code == "file_path":
            raise SkillManifestError(
                "permissions.files.paths 只能是工作区相对路径，拒绝绝对路径与 ..。"
            )
        if code == "network_host":
            raise SkillManifestError(
                f"permissions.network.host「{network_rows[index]['host']}」"
                "只能是主机名，不带协议/路径/账号。"
            )
        raise RuntimeError(
            f"skill manifest core unavailable: bad error {code!r}")
    ordered = [str(p) for p in verdict.get("permissions") or []]
    return {
        "format": "jarvis-skill-permissions",
        "format_version": 1,
        "permissions": ordered,
        "files": [{
            "access": str(row["access"]),
            "paths": [str(p).strip() for p in row.get("paths") or []],
        } for row in file_rows],
        "accounts": [{
            "provider": str(row["provider"]).strip(),
            "access": str(row.get("access") or "use_authorized_account"),
        } for row in account_rows],
        "network": [{
            "host": str(row["host"]).strip().lower(),
            "access": str(row.get("access") or "scoped_network"),
        } for row in network_rows],
        "env": [str(p) for p in declaration.get("env") or []],
        "filesystem": str(declaration.get("filesystem") or "none"),
        "requires_approval": [
            str(p) for p in verdict.get("requires_approval") or []],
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
        identity: Dict[str, int] = {}
        ranks = {
            row: rank for rank, row in enumerate(sorted(set(rows)))}
        facts = []
        for row in rows:
            if row not in identity:
                identity[row] = len(identity)
            facts.append({"identity": identity[row], "rank": ranks[row]})
        verdict = _call("declared", {"rows": facts})
        by_identity = {index: row for row, index in identity.items()}
        ordered = [
            by_identity[int(index)]
            for index in verdict.get("ordered") or []]
        return {
            "format": "jarvis-skill-permissions",
            "format_version": 1,
            "permissions": ordered,
            "files": [], "accounts": [], "network": [],
            "requires_approval": list(ordered),
            "labels": list(ordered),
            "unverified_legacy": True,
        }


def approval_problems(manifest: Dict[str, Any], *, confirmed: bool) -> List[str]:
    """装前门：高风险声明未显式确认 → 问题列表（调用方拒绝安装）。"""
    requires = list((manifest or {}).get("requires_approval") or [])
    verdict = _call("approval", {
        "requires_count": len(requires),
        "confirmed": bool(confirmed),
    })
    if verdict.get("problem"):
        return [
            "该技能声明了高风险权限（"
            + "、".join(requires)
            + "），安装前须显式确认权限清单（confirm_permissions=true）。"
        ]
    return []
