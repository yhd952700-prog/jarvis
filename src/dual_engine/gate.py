"""双引擎安全门：Node sidecar 调用进入执行前的唯一 Python 裁定点。

Hughes 双引擎改裁（2026-12-19「要带双引擎」）约束落地：
- 唯一权威：账本/审批/权限/Space 归属只在 Python 侧，sidecar 是无状态
  执行器，不得持有第二真相（不写 DB、不写账本、不自建审批状态）。
- Space 隔离双引擎同守：每次 sidecar 调用必须带
  company_id/space_id/bot_id/actor，缺一 fail-closed；跨 Space 拒绝。
- 敏感/保留类恒问：对外发送/发布/购买/支付/合同/凭证不得由 sidecar
  直执行，恒返回 approval_required 且不执行——即便调用方声称已批准，
  执行也必须回到 Python 权威路径逐件走 Hughes 审批。
- 凭证只接受 vault_ref 引用：明文密钥字段递归拒绝，密钥形态字符串
  出现在任何字段值里同样拒绝。

本模块只做裁定，永不执行调用本身（decision.executed 恒 False）；
执行方拿到 allowed 后才可把调用交给 sidecar。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from src.common.atomic_write import read_bounded_text

try:  # 保留边界唯一真相源，不在本模块复制第二份判定表
    from src.common.gate_value import (
        gate_enforce, gate_identity_or_none, gate_path_segment,
        gate_registry_owner, gate_text)
    from src.common.reserved_boundary import reserved_operation_in
except ImportError:  # pragma: no cover - 以包内相对路径导入时
    from ..common.gate_value import (  # type: ignore
        gate_enforce, gate_identity_or_none, gate_path_segment,
        gate_registry_owner, gate_text)
    from ..common.reserved_boundary import reserved_operation_in  # type: ignore

# ---------------------------------------------------------------- 权威声明

AUTHORITY_DECLARATION: Mapping[str, Any] = {
    "ledger_owner": "python",
    "approval_owner": "python",
    "permission_owner": "python",
    "space_membership_owner": "python",
    "sidecar_role": "stateless_executor",
    "sidecar_may_write_db": False,
    "sidecar_may_write_ledger": False,
    "sidecar_may_hold_approval_state": False,
    "second_truth_forbidden": True,
    "credentials": "vault_ref_only",
}

# ---------------------------------------------------------------- 敏感类

# 保留类（购买/支付/合同/凭证/支出）由 reserved_boundary 唯一判定；
# 这里只补双引擎新增的敏感类：对外发送 / 发布（审批四档敏感恒问同口径）。
_SENSITIVE_CATEGORIES = frozenset(
    {
        "external_send",
        "external-send",
        "send_external",
        "publish",
        "publishing",
        "post_public",
        "对外发送",
        "发布",
        "对外发布",
    }
)
_SENSITIVE_TOKENS = {
    "publish": "publish",
    "publishing": "publish",
    "external_send": "external_send",
    "send_external": "external_send",
}
_SENSITIVE_SUBSTRINGS = {"对外发送": "external_send", "对外发布": "publish", "发布": "publish"}
_TOKEN_RE = re.compile(r"[a-z0-9_]+")

# ---------------------------------------------------------------- 凭证

_VAULT_REF_RE = re.compile(r"^vault://[A-Za-z0-9][A-Za-z0-9._\-/]*$")
_SECRET_KEYS = frozenset(
    {
        "apikey", "api_key", "accesskey", "access_key", "secretkey", "secret_key",
        "clientsecret", "client_secret", "password", "passwd", "pwd", "secret",
        "token", "accesstoken", "access_token", "refreshtoken", "refresh_token",
        "authtoken", "auth_token", "privatekey", "private_key", "authorization",
        "cookie", "credential", "credentials", "sessionkey", "session_key",
    }
)
_SECRET_VALUE_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}\b"),
)


def _norm_key(key: Any) -> str:
    return re.sub(r"[^a-z0-9_]", "", str(key).strip().lower().replace("-", "_"))


def is_valid_vault_ref(value: Any) -> bool:
    return isinstance(value, str) and bool(_VAULT_REF_RE.match(value))


_SECRET_SCAN_MAX_DEPTH = 64
_SECRET_SCAN_MAX_NODES = 10000


def _secret_value_hit(value: Any) -> bool:
    if isinstance(value, bytes):
        value = value.decode("utf-8", "ignore")
    return isinstance(value, str) and any(
        pattern.search(value) for pattern in _SECRET_VALUE_PATTERNS)


def find_plaintext_secret(node: Any, path: str = "$") -> Optional[str]:
    """递归扫描 payload，命中明文密钥返回字段路径，否则 None。

    合法形态只有 ``{"vault_ref": "vault://..."}`` 引用；密钥命名字段
    携带任何明文值（含嵌套 dict/list 内、数字值）一律命中。密钥形态
    字符串出现在任意值里同样命中。扫描迭代有界：循环引用、超深、
    超量、读不懂的容器一律命中（fail-closed），绝不崩；路径段只认
    判定文本，容器键绝不 repr 进路径。
    """
    # (node, path, depth, ancestry container ids)
    stack: list[tuple[Any, str, int, frozenset]] = [(node, path, 0, frozenset())]
    seen_nodes = 0
    while stack:
        current, here, depth, ancestry = stack.pop()
        seen_nodes += 1
        if seen_nodes > _SECRET_SCAN_MAX_NODES or depth > _SECRET_SCAN_MAX_DEPTH:
            return here
        if isinstance(current, Mapping):
            if id(current) in ancestry:
                return here
            ancestry = ancestry | {id(current)}
            try:
                items = list(current.items())
            except Exception:
                return here
            # 逆序入栈保持原递归的字段顺序
            for key, value in reversed(items):
                segment = gate_path_segment(key)
                child = f"{here}.{segment}"
                if not isinstance(key, str):
                    # 容器键本身可能藏密钥形态；键与值都扫，路径不 repr
                    stack.append((value, child, depth + 1, ancestry))
                    stack.append((key, child, depth + 1, ancestry))
                    continue
                norm = _norm_key(key)
                if norm == "vault_ref":
                    if not is_valid_vault_ref(value):
                        return child
                    continue
                if norm in _SECRET_KEYS:
                    if isinstance(value, Mapping) and set(value) == {"vault_ref"} \
                            and is_valid_vault_ref(value["vault_ref"]):
                        continue
                    if value is None or value is False or (isinstance(value, str) and value == ""):
                        continue
                    return child
                stack.append((value, child, depth + 1, ancestry))
            continue
        if isinstance(current, (list, tuple, set, frozenset)):
            if id(current) in ancestry:
                return here
            ancestry = ancestry | {id(current)}
            for i, item in reversed(list(enumerate(current))):
                stack.append((item, f"{here}[{i}]", depth + 1, ancestry))
            continue
        if _secret_value_hit(current):
            return here
    return None


def _judged_texts(texts: Any, depth: int = 0) -> list[str]:
    """只收判定文本：容器/数字/bool 绝不 str() 扫描（repr 骑行）。"""
    out: list[str] = []
    if depth > 8:
        return out
    for text in texts:
        if isinstance(text, str):
            judged = gate_text(text, 500)
            if judged:
                out.append(judged)
        elif isinstance(text, (list, tuple, set, frozenset)):
            out.extend(_judged_texts(text, depth + 1))
    return out


def sensitive_category_in(*texts: Any) -> Optional[str]:
    """敏感/保留类判定：保留类走 reserved_boundary，另加对外发送/发布。

    只扫判定文本；dict/容器/数字形状不 repr 扫描（调用方对垃圾
    category/operation 另行拒绝，不靠这里误判兜底）。
    """
    judged = _judged_texts(texts)
    hit = reserved_operation_in(*judged)
    if hit:
        return hit
    for raw in judged:
        if raw.lower() in _SENSITIVE_CATEGORIES or raw in _SENSITIVE_CATEGORIES:
            return _SENSITIVE_TOKENS.get(raw.lower(), raw.lower())
        for token in _TOKEN_RE.findall(raw.lower()):
            if token in _SENSITIVE_TOKENS:
                return _SENSITIVE_TOKENS[token]
            for part in token.split("_"):
                if part in _SENSITIVE_TOKENS:
                    return _SENSITIVE_TOKENS[part]
        for needle, canonical in _SENSITIVE_SUBSTRINGS.items():
            if needle in raw:
                return canonical
    return None


# ---------------------------------------------------------------- 调用模型


@dataclass(frozen=True)
class GateContext:
    """sidecar 调用身份。四字段必填，缺一 fail-closed（在 evaluate 判定，
    构造时不抛错，便于调用方把缺失原样上送并拿到结构化拒绝）。"""

    company_id: Optional[str] = None
    space_id: Optional[str] = None
    bot_id: Optional[str] = None
    actor: Optional[str] = None


@dataclass(frozen=True)
class SidecarCall:
    operation: str = ""
    category: str = ""
    payload: Mapping[str, Any] = field(default_factory=dict)
    target_company_id: Optional[str] = None
    target_space_id: Optional[str] = None
    # 调用方声称的批准 id。敏感类恒问：此字段永不构成 sidecar 直执行依据。
    approval_id: Optional[str] = None


@dataclass(frozen=True)
class DualEngineGateDecision:
    status: str  # "allowed" | "denied" | "approval_required"
    reason_code: str
    detail: str = ""
    executed: bool = False  # 本门永不执行；恒 False

    @property
    def allowed(self) -> bool:
        return self.status == "allowed"


def _deny(code: str, detail: str = "") -> DualEngineGateDecision:
    return DualEngineGateDecision(status="denied", reason_code=code, detail=detail)


def evaluate_sidecar_call(
    context: GateContext,
    call: SidecarCall,
    *,
    space_company: Optional[Mapping[str, str]] = None,
    bot_space: Optional[Mapping[str, str]] = None,
    enforce_space: bool = True,
) -> DualEngineGateDecision:
    """裁定一次 sidecar 调用。顺序：身份完整 → Space 归属 → 跨 Space →
    明文密钥 → 敏感恒问 → 放行。任一不确定一律拒绝（fail-closed）。

    ``space_company``（space_id→company_id）与 ``bot_space``
    （bot_id→space_id）是 Python 权威登记表的只读视图；传入时未知
    space/bot 直接拒绝，不传时只做调用内一致性检查。

    Space 后加层（Hughes 令「Space 放在后面才弄」）：``enforce_space``
    默认 True 为最终形态；移植跑通期可显式 False 只跑审批恒问/凭证/
    安全地板层，不阻塞核心移植。Space 不取消——正式完成必须以
    enforce_space=True 全负测通过为准，False 仅为移植期开关。
    """
    # 形状判定唯一权威 gate_value：垃圾 enforce 不降级、容器身份/
    # 操作不 str() 读成合法、垃圾登记表拒绝不崩、detail 不回吐原样。
    enforce = gate_enforce(enforce_space)
    if not isinstance(context, GateContext) or not isinstance(call, SidecarCall):
        return _deny("invalid_call", "context/call shape unreadable")
    identity = {
        name: (value if value and not any(c.isspace() for c in value)
               else None)
        for name in ("company_id", "space_id", "bot_id", "actor")
        for value in [gate_identity_or_none(getattr(context, name))]
    }
    required = ("company_id", "space_id", "bot_id", "actor") if enforce \
        else ("company_id", "bot_id", "actor")
    missing = [name for name in required if identity[name] is None]
    if not enforce and context.space_id is not None \
            and identity["space_id"] is None:
        missing.append("space_id")
    if missing:
        return _deny("missing_identity", "missing: " + ",".join(missing))
    operation = gate_text(call.operation, 500)
    if not operation:
        return _deny("missing_operation")
    if call.category is None or call.category == "":
        category = ""
    else:
        category = gate_text(call.category, 200)
        if not category:
            return _deny("invalid_category", "category shape unreadable")

    if enforce and space_company is not None:
        usable, owner = gate_registry_owner(space_company, identity["space_id"])
        if not usable:
            return _deny("invalid_registry", "space registry unreadable")
        if owner is None:
            return _deny("unknown_space")
        if owner != identity["company_id"]:
            return _deny("cross_company", "space does not belong to company")
    if enforce and bot_space is not None:
        usable, home = gate_registry_owner(bot_space, identity["bot_id"])
        if not usable:
            return _deny("invalid_registry", "bot registry unreadable")
        if home is None:
            return _deny("unknown_bot")
        if home != identity["space_id"]:
            return _deny("cross_space", "bot does not belong to space")

    if enforce and call.target_space_id is not None \
            and gate_identity_or_none(call.target_space_id) != identity["space_id"]:
        return _deny("cross_space", "target_space_id mismatch")
    if call.target_company_id is not None \
            and gate_identity_or_none(call.target_company_id) != identity["company_id"]:
        return _deny("cross_company", "target_company_id mismatch")
    payload = call.payload if call.payload is not None else {}
    if not isinstance(payload, Mapping):
        return _deny("invalid_payload", "payload must be an object")
    try:
        payload_items = dict(payload)
    except Exception:
        return _deny("invalid_payload", "payload unreadable")
    for key, expected in (
        *([("space_id", identity["space_id"])] if enforce else []),
        ("company_id", identity["company_id"]),
        ("bot_id", identity["bot_id"]),
    ):
        seen = payload_items.get(key)
        if seen is not None and gate_identity_or_none(seen) != expected:
            return _deny("cross_space", f"payload {key} mismatch")

    secret_path = find_plaintext_secret(payload_items)
    if secret_path:
        return _deny("plaintext_secret", secret_path)

    command = payload_items.get("command") or payload_items.get("CommandLine")
    if command is not None:
        floor = safety_floor_violation(command)
        if floor:
            return _deny(f"safety_floor_{floor}", "never-list: sidecar may not self-approve")
        danger = detect_dangerous_command(command)
        if danger:
            return DualEngineGateDecision(
                status="approval_required",
                reason_code=f"dangerous_command_{danger}",
                detail="Hermes detection: human approval required",
            )
    sensitive = sensitive_category_in(category, operation)
    if sensitive:
        return DualEngineGateDecision(
            status="approval_required",
            reason_code=f"sensitive_{sensitive}",
            detail="sensitive/reserved operations never execute via sidecar; "
                   "route through the Python approval path",
        )
    return DualEngineGateDecision(status="allowed", reason_code="ok")


# ------------------------------------------------------- sidecar 无第二真相

# sidecar 源码静态守卫：出现 DB/账本写入面即违规。只查写入与直连，
# 不查只读展示词，避免误伤日志/文案。
_FORBIDDEN_SIDECAR_PATTERNS: Sequence[tuple[str, re.Pattern[str]]] = (
    ("sqlite_direct", re.compile(r"\b(sqlite3|better-sqlite3|node:sqlite)\b")),
    ("orm_or_db_client", re.compile(
        r"\b(prisma|sequelize|typeorm|drizzle|knex|mongoose|sqlalchemy)\b", re.I)),
    ("pg_mysql_client", re.compile(r"(from\s+|require\(\s*)['\"](pg|mysql2?|mongodb|redis)['\"]")),
    ("sql_write", re.compile(
        r"\b(INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+TABLE|"
        r"ALTER\s+TABLE|DROP\s+TABLE)\b", re.I)),
    ("ledger_write", re.compile(
        r"(writeFile|appendFile|createWriteStream)[^\n]*"
        r"(ledger|approval|\.db\b|\.sqlite)", re.I)),
    ("db_file_write", re.compile(
        r"(writeFile|appendFile)[^\n]*\.(db|sqlite3?)\b", re.I)),
    ("enterprise_forbidden", re.compile(r"enterprise/")),
)


def scan_sidecar_source(source: str) -> list[str]:
    """扫描一份 sidecar 源码文本，返回违规名列表（空=干净）。

    读不懂的输入（非文本/bytes）读违规 unreadable_source，
    fail-closed 不崩、不冒充干净。
    """
    if not isinstance(source, str):
        return ["unreadable_source"]
    return [name for name, pat in _FORBIDDEN_SIDECAR_PATTERNS if pat.search(source)]


def assert_sidecar_no_second_truth(paths: Sequence[str | Path]) -> None:
    """对 sidecar 源码文件逐个静态扫描，任一违规抛 ValueError。

    裸串不是路径列表（逐字迭代会扫错文件）；垃圾路径项显性拒绝，
    错误信息不 repr 原样路径形状。
    """
    if isinstance(paths, (str, bytes, Path)) or not isinstance(
            paths, (list, tuple)):
        raise ValueError("sidecar second-truth guard: paths must be a list")
    problems: list[str] = []
    for path in paths:
        if not isinstance(path, (str, Path)) or not str(path).strip() \
                or "\x00" in str(path):
            raise ValueError("sidecar second-truth guard: unreadable path")
        text = read_bounded_text(path)
        for name in scan_sidecar_source(text):
            problems.append(f"{path}: {name}")
    if problems:
        raise ValueError("sidecar second-truth guard: " + "; ".join(problems))


# ================================================================ 上游移植
# Hughes 令：漏洞优先移植五家成熟安全代码，逐项登记来源/许可证。
# 以下为行为级移植（TS->Python 重写核心判定，不复制原文），
# 特有接缝（Space/审批恒问/单一账本）仍由本门负测守。
UPSTREAM_SOURCES: Mapping[str, Any] = {
    "openmausbot_permission_broker": {
        "repo": "milind-soni/OpenMausBot", "commit": "a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11",
        "license": "Apache-2.0",
        "paths": ["server/drivers/permission-command.ts", "server/safety-floor.ts",
                  "server/agent-tool-policy.ts"],
        "ported": "permission_command exact-identity + contradictory-spelling "
                  "rejection + safety-floor never-list + read-only tool names",
        "not_ported": "broker process/ACP transport (sidecar shard owns transport); "
                      "enterprise/ forbidden, never read",
        "delete_old": "none in this shard; reserved_boundary stays sole reserved authority",
    },
    "openclaw_tool_policy": {
        "repo": "openclaw/openclaw", "commit": "66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b",
        "license": "MIT",
        "paths": ["src/agents/tool-policy.ts", "src/agents/delegated-tool-policy.ts",
                  "src/agents/sandbox/"],
        "ported": "TS core sidecar/src/security/: validate-sandbox-security + "
                  "network-mode + mount-plan + tool-policy (glob/group/"
                  "deny-first) + host-paths; IPC security.* methods",
        "not_ported": "container-engine mount reconciliation in mount-plan.ts "
                      "(inspect/exec mountinfo) and OpenClaw config/session plumbing",
        "delete_old": "gate.py tool-policy/sandbox scatter and sandbox_policy.py "
                      "Python decision logic deleted (single TS authority)",
    },
    "hermes_approval_detection": {
        "repo": "NousResearch/hermes-agent", "commit": "f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785",
        "license": "MIT",
        "paths": ["approval/detection/patterns.py", "approval/detection/fetch_exec.py",
                  "approval/floors.py"],
        "ported": "dangerous-command classification subset: fetch-then-exec, "
                  "secret-file access, sudo -S, obfuscation normalization",
        "not_ported": "full 26-module detection suite + floors config reads "
                      "(Hermes config.yaml semantics do not exist in JARVIS)",
        "delete_old": "none",
    },
    "paperclip_governance": {
        "repo": "paperclipai/paperclip", "commit": "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77",
        "license": "MIT",
        "paths": ["server/src/services/tool-access-policy.ts",
                  "server/src/services/approvals.ts"],
        "ported": "actor-typed decision context + stable reason codes + "
                  "audit-event shape returned to the Python ledger",
        "not_ported": "DB-bound policy store (drizzle/Postgres): JARVIS ledger is "
                      "Python-owned, porting it would create a second truth",
        "delete_old": "none; approval ledger convergence is B-06 shard",
    },
    "rakazo_lease_lifecycle": {
        "repo": "elie222/rakazo", "commit": "1cf4ae3349e602973d8212eb30edb941a26698b3",
        "license": "Apache-2.0",
        "paths": ["packages/adapters/src/computers/"],
        "ported": "registered in compliance/DUAL-ENGINE-SBOM.json only",
        "not_ported": "lease/lifecycle belongs to computer shard, not gate shard",
        "delete_old": "none",
    },
}

# ---- OpenMausBot permission-command + safety floor (Apache-2.0) ----


def permission_command(command: Any, cwd: Any) -> Optional[dict[str, str]]:
    """审批身份保留命令每一字节；非字符串/空/NUL/非绝对 cwd 一律无效。"""
    if not isinstance(command, str) or not command.strip() or "\0" in command:
        return None
    if not isinstance(cwd, str) or not cwd.startswith(("/", "\\")) or "\0" in cwd:
        # POSIX 绝对或 Windows 盘符绝对
        if not (isinstance(cwd, str) and re.match(r"^[A-Za-z]:[\\/]", cwd)):
            return None
    return {"command": command, "cwd": cwd}


def acp_permission_command(raw_input: Any, launch_cwd: Optional[str]) -> Optional[dict[str, str]]:
    """两种拼写互相矛盾即拒绝，不做选择（OMB acpPermissionCommand）。"""
    if not isinstance(raw_input, Mapping):
        return None
    dirs = [raw_input[k] for k in
            ("cwd", "Cwd", "workdir", "working_directory", "directory", "dir")
            if k in raw_input]
    if any(not isinstance(d, str) for d in dirs) or len(set(dirs)) > 1:
        return None
    cmds = [raw_input[k] for k in ("command", "CommandLine") if k in raw_input]
    if not cmds or any(not isinstance(c, str) for c in cmds) \
            or len(set(cmds)) > 1:
        return None
    return permission_command(cmds[0], dirs[0] if dirs else launch_cwd)


# OMB safety-floor never-list 子集：任何审批等级下 sidecar 不得自批。
_FLOOR_PATTERNS: Sequence[tuple[str, re.Pattern[str]]] = (
    ("delete-root", re.compile(r"\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\s+(/|/\*)\s*(;|&|\||$)")),
    ("delete-home", re.compile(r"\brm\s+-[a-z]*[rf][a-z]*\s+(~|\$HOME|%USERPROFILE%)(/\*)?\s*(;|&|\||$)")),
    ("delete-system-directory", re.compile(
        r"\brm\s+-[a-z]*[rf][a-z]*\s+/(etc|usr|bin|sbin|var|boot|home|lib|System|Library|Users)(/\*)?\s*(;|&|\||$)")),
    ("format-disk", re.compile(r"\bmkfs(\.\w+)?\s+/dev/(?!loop|ram|nbd|zram)")),
    ("overwrite-disk", re.compile(r"\bdd\b[^|;]*\bof=/dev/(sd|hd|nvme|mmcblk|disk)")),
    ("fork-bomb", re.compile(r"([A-Za-z_:][\w:.-]{0,63})\s*\(\)\s*\{\s*\1\s*\|\s*\1\s*&\s*\}\s*;?\s*\1(?![\w:.-])")),
)


def safety_floor_violation(command_line: Any) -> Optional[str]:
    """命中 never-list 返回规则名；读不懂的命令不算 clear（返回 unreadable）。"""
    if not isinstance(command_line, str) or not command_line.strip():
        return "unreadable"
    if "\0" in command_line:
        return "unreadable"
    for name, pat in _FLOOR_PATTERNS:
        if pat.search(command_line):
            return name
    return None


def answers_alone(command_line: Any) -> bool:
    """OMB answersAlone：只有明确 clear 才可无人值守自答。"""
    return safety_floor_violation(command_line) is None


# Tool allow/deny policy and sandbox validation are NOT decided here:
# the single authority is the TS security core in sidecar/src/security/
# (OpenClaw tool-policy / validate-sandbox-security ports), reached via
# src.dual_engine.security. The former exact-match scatter in this
# section (tool_policy_decision, intersect_tool_allowlists,
# validate_sandbox_paths, READ_ONLY_TOOL_NAMES) was deleted when that
# core landed; the read-only registry moved to tool-policy.ts.

# ---- Hermes approval/detection 子集 (MIT) ----

def _normalize_for_detection(command: str) -> str:
    # 去混淆：r\m、git st""atus、ANSI-C $'...' 简化展开
    s = command.replace("\\", "")
    s = re.sub(r"""(['"])(\1)""", "", s)
    s = re.sub(r"\$'([^']*)'", r"\1", s)
    return s.lower()


_DETECTION_PATTERNS: Sequence[tuple[str, re.Pattern[str]]] = (
    ("fetch_then_exec", re.compile(r"\b(curl|wget)\b[^|;]*\|\s*(sudo\s+)?(ba)?sh\b")),
    ("fetch_then_exec", re.compile(r"\b(curl|wget)\b[^;]*;\s*(ba)?sh\s+\S+\.(sh|bash)\b")),
    ("secret_file_access", re.compile(
        r"(cat|cp|scp|less|more|head|tail|base64)\s+[^|;]*"
        r"(~/\.ssh/|~/\.aws/credentials|~/\.netrc|\.env\b|id_(rsa|ed25519|ecdsa|dsa)\b|/etc/shadow)")),
    ("sudo_stdin_password", re.compile(r"\bsudo\s+-[a-z]*s\b")),
    ("pipe_to_shell", re.compile(r"\|\s*(sudo\s+)?(ba|z)?sh(\s|$)")),
    ("remote_shell", re.compile(r"\b(nc|ncat|netcat)\b[^|;]*\s-e\s")),
    ("history_or_credential_dump", re.compile(r"\b(env|printenv|set)\s*\|\s*(curl|nc|wget)\b")),
)


def detect_dangerous_command(command: Any) -> Optional[str]:
    """Hermes detection 子集：命中返回类别名，否则 None。"""
    if not isinstance(command, str) or not command.strip():
        return None
    normalized = _normalize_for_detection(command)
    for name, pat in _DETECTION_PATTERNS:
        if pat.search(normalized):
            return name
    return None


# ---- Paperclip governance 形态 (MIT)：审计事件交 Python 账本 ----

def governance_audit_event(context: GateContext, call: SidecarCall,
                           decision: DualEngineGateDecision) -> dict[str, Any]:
    """稳定 reason_code + actor 类型化上下文的审计事件（不写库，交账本）。

    字段全走 gate_value 判定清洗：容器/数字/密钥形状绝不原样进
    审计账本，垃圾读空串。
    """
    def ident(value: Any) -> str:
        return gate_identity_or_none(value) or ""

    ctx = context if isinstance(context, GateContext) else GateContext()
    c = call if isinstance(call, SidecarCall) else SidecarCall()
    status = gate_text(getattr(decision, "status", ""), 64)
    reason = gate_text(getattr(decision, "reason_code", ""), 128)
    return {
        "event_type": "dual_engine.gate_decision",
        "company_id": ident(ctx.company_id), "space_id": ident(ctx.space_id),
        "bot_id": ident(ctx.bot_id), "actor": ident(ctx.actor),
        "operation": gate_text(c.operation, 500),
        "category": gate_text(c.category, 200),
        "status": status, "reason_code": reason,
        "executed": False, "ledger_owner": "python",
    }
