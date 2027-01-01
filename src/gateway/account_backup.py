"""账号凭据包：导出编排与导入认领（gateway 层）。

职责边界
--------
* 身份内核的 :meth:`IdentityManager.build_backup_payload` 负责"身份 + 账号树"；
* 本模块把**凭据记录、模型配置（不含 Key）、工作区产物**追加进同一份明文清单，再用
  :mod:`src.kernels.identity._backup` 的口令加密封装成可离线保存的 JSON；
* 工作台分组/Bot（workbench.db）与企业知识文档（kb_* / lt_* 两库）自打磨
  第四轮起同样进包：按 owner 过滤收集、按主键去重恢复，已存在的永不覆盖；
* 导入负责口令校验、防重放（bundle_id 回执）、限次与审计，然后调用内核
  :meth:`IdentityManager.apply_backup_payload` 写回。

硬约束（``docs/account-hierarchy.md`` §6）
------------------------------------------
* 口令只来自请求体：**不落盘、不进日志、不进审计 details**；
* ``scope=all`` 仅根账号可用，成员越权一律 403 + 中性文案（真实原因只进审计）；
* 成员 ``scope=self`` 只导出本人：身份、本人凭据、本人产物（模型 Key 一律不随包）；
* **模型 Key 一律不随包**：模型配置只导出提供方/模型名等元数据，``api_key_enc``、
  模型主密钥与口令保险箱永不进入备份；换机后 Key 到「设置 → 模型与 Key」重新填；
* 导出审计必须写 actor 与成员清单（文件数/字节数同理），不写口令；
* 导入先校验再落盘；失败次数按 ``bundle_id`` 计数，超过上限即锁定，避免把
  导入接口变成口令 oracle。
"""
from __future__ import annotations

import base64
import errno
import hashlib
import json
import logging
import os
import sqlite3
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..kernels.identity import _accounts, _backup, get_identity_manager
from .account_context import (
    AccountContext,
)
from .account_context import (
    deny as _deny,
)
from .account_context import (
    from_account_error as _from_account_error,
)
from .account_context import (
    require_account_principal as _require_account_principal,
)
from src.common.atomic_write import load_json_file, read_bounded_bytes
from src.common.sqlite_connection import (
    connect_sqlite, connect_sqlite_backup_target, connect_sqlite_readonly)
from src.common.base64_codec import b64_encode as _b64, b64_decode
from src._time import utc_now_iso as _now_iso

#: 备份与登录令牌的边界：导出只读，不轮换本机签名密钥。
_TOKEN_POLICY: Dict[str, Any] = {
    "scope": "instance",
    "export_revokes_tokens": False,
    "source_tokens_stay_valid_on_source": True,
    "source_tokens_valid_on_target": False,
    "reason": "登录令牌绑定本实例的签名密钥；导出不轮换密钥，也不把令牌带到别的实例。",
}


#: --- JARVIS 核心数据迁移包（Core Data Migration Package）清单真实性 ---
#: Hughes 2026-12-11 裁定：统一称「JARVIS 核心数据迁移包」，manifest 必须
#: 真实列出包含/排除类别、排除原因、数据归属、授权范围、版本兼容性；
#: 13 类 store 整类未入包与表级漏项为 V1.0 有记录例外，须向用户披露；
#: 逐类归属过滤审计 V2.0 前补齐（本处只登记，不实施整类入包）。
CORE_PACKAGE_NAME_ZH = "JARVIS 核心数据迁移包"
CORE_PACKAGE_NAME_EN = "Core Data Migration Package"

_INCLUDED_CATEGORIES = (
    ("identity_accounts", "账号与成员（账号树、身份信息）", "Accounts and members (account tree, identity)"),
    ("credential_hashes", "登录凭据记录（PBKDF2 哈希，不是明文密码）", "Login credential records (PBKDF2 hashes, not plaintext passwords)"),
    ("model_config_metadata", "模型配置元数据（服务商/模型名，不含任何密钥）", "Model configuration metadata (provider/model names, no keys)"),
    ("workspace_files", "工作区文件与产物（超限文件跳过并列入 skipped）", "Workspace files and artifacts (oversize files skipped and listed in skipped)"),
    ("employees", "员工", "Employees"),
    ("goals", "目标", "Goals"),
    ("knowledge_vectors", "知识库文档检索索引（向量与内容哈希）", "Knowledge-base retrieval index (vectors and content hashes)"),
    ("workbench", "工作台分组与 Bot（含群聊、日常安排与头像；bots 全 30 列）", "Workbench groups and Bots (group chats, routines, avatars; all 30 bot columns)"),
    ("knowledge_enterprise", "企业知识文档（含分类、历史版本与分块）", "Enterprise knowledge documents (categories, versions, chunks)"),
    ("long_term_memory", "长期记忆与记忆修订", "Long-term memory and memory revisions"),
    ("account_memory", "个人记忆条目与托管设置", "Personal memory entries and custody settings"),
    ("conversation_turns", "对话记录（仅 conversation_turns）", "Conversation records (conversation_turns only)"),
    ("kernel_memory", "内核记忆", "Kernel memory"),
    ("personal_context", "个人资料（偏好、事实、名单、关系、元数据）", "Personal profile (preferences, facts, lists, relationships, metadata)"),
)

# 13 类整类未入包 store（V1.0 有记录例外）。原因统一：逐类归属过滤审计
# 未完成前整表带走有越权导出风险（审计链/组织/审批等含他人数据）。
_WHOLE_STORE_EXCLUDED = (
    ("task_ledger", "任务台账", "Task ledger"),
    ("workflows", "工作流定义与运行", "Workflow definitions and runs"),
    ("audit_chain", "审计链", "Audit chain"),
    ("usage_ledger", "用量账本", "Usage ledger"),
    ("skills_and_bindings", "技能库与绑定", "Skill library and bindings"),
    ("correction_rules", "纠正规矩", "Correction rules"),
    ("organizations", "组织", "Organizations"),
    ("projects", "项目", "Projects"),
    ("calendar", "日历", "Calendar"),
    ("channels", "渠道", "Channels"),
    ("approvals", "审批", "Approvals"),
    ("budgets", "预算", "Budgets"),
    ("key_limits", "Key 限额", "Key limits"),
)
_TABLE_LEVEL_EXCLUDED = (
    ("account_memory_quarantine", "账号记忆隔离归档表 account_memory_quarantine", "Account-memory quarantine table (account_memory_quarantine)"),
    ("account_memory_decisions", "账号记忆已学规则表 account_memory_decisions", "Account-memory learned-rules table (account_memory_decisions)"),
    ("conversation_meta", "会话元数据表（conversation meta）", "Conversation metadata table"),
    ("conversation_summaries", "会话摘要表（summaries）", "Conversation summaries table"),
    ("session_titles", "会话标题表（session_titles）", "Session titles table"),
    ("shared_threads", "共享话题表（shared_threads）", "Shared threads table"),
    ("shared_thread_messages", "共享话题消息表（shared_thread_messages）", "Shared thread messages table"),
    ("profile_pending_facts", "待确认推断事实表 profile_pending_facts", "Pending inferred-facts table (profile_pending_facts)"),
)
_OTHER_EXCLUDED = (
    ("model_keys", "模型 Key、模型主密钥与口令保险箱", "Model keys, model master key and passphrase vault",
     "密钥不随包离机；换机后到「设置 → 模型与 Key」重新填写。",
     "Keys never leave the machine in this package; re-enter them under Settings after migration."),
    ("login_tokens", "登录令牌", "Login tokens",
     "令牌绑定本实例签名密钥，只在本机有效。",
     "Tokens are bound to this instance's signing key and are valid only here."),
    ("audit_chain_key", "审计链校验密钥", "Audit-chain verification key",
     "密钥不随包；新机审计从头记录，旧审计链只能做结构检查。",
     "The key is not in the package; auditing restarts on the new machine and an old chain can only be structurally checked."),
    ("logs_and_diagnostics", "日志与诊断包", "Logs and diagnostic bundles",
     "新机重新生成，不迁移。",
     "Regenerated on the new machine; not migrated."),
    ("oversize_files", "超过单文件 64MB 上限的工作区文件", "Workspace files over the 64MB per-file limit",
     "超限跳过并逐个列入 manifest.skipped，不静默截断。",
     "Skipped and listed individually in manifest.skipped; never silently truncated."),
)

_WHOLE_STORE_REASON_ZH = ("V1.0 有记录例外：该类 store 整类未入包。逐类归属过滤审计"
                          "（只导自己/共享授权/无归属处置）尚未完成，整表带走有越权导出风险；"
                          "审计 V2.0 前补齐。迁移后请保留源机数据，确认无误再处置源机。")
_WHOLE_STORE_REASON_EN = ("Recorded V1.0 exception: this store category is not in the package at all. "
                          "The per-category ownership-filter audit (own data only / shared authorization / unowned handling) "
                          "is not yet done, and carrying whole tables would risk unauthorized export; the audit is scheduled "
                          "before V2.0. Keep the source machine's data until you have verified the migration.")
_TABLE_LEVEL_REASON_ZH = ("V1.0 有记录例外：该表未入包清单，与整类 store 同批做归属过滤后补齐（V2.0 前）。")
_TABLE_LEVEL_REASON_EN = ("Recorded V1.0 exception: this table is not in the package manifest; "
                          "it will be added with the same ownership-filter audit batch (before V2.0).")


def _excluded_category_rows():
    rows = []
    for cid, zh, en in _WHOLE_STORE_EXCLUDED:
        rows.append({"id": cid, "category_zh": zh, "category_en": en,
                     "kind": "whole_store_v1_exception",
                     "reason_zh": _WHOLE_STORE_REASON_ZH,
                     "reason_en": _WHOLE_STORE_REASON_EN})
    for cid, zh, en in _TABLE_LEVEL_EXCLUDED:
        rows.append({"id": cid, "category_zh": zh, "category_en": en,
                     "kind": "table_level_v1_exception",
                     "reason_zh": _TABLE_LEVEL_REASON_ZH,
                     "reason_en": _TABLE_LEVEL_REASON_EN})
    for cid, zh, en, rz, re_ in _OTHER_EXCLUDED:
        rows.append({"id": cid, "category_zh": zh, "category_en": en,
                     "kind": "excluded_by_design",
                     "reason_zh": rz, "reason_en": re_})
    return rows


def core_package_disclosure_zh():
    whole = "、".join(zh for _, zh, _ in _WHOLE_STORE_EXCLUDED)
    tables = "、".join(zh for _, zh, _ in _TABLE_LEVEL_EXCLUDED)
    return (
        f"这是{CORE_PACKAGE_NAME_ZH}（{CORE_PACKAGE_NAME_EN}），只迁移清单列明的核心数据，"
        "不是整机数据的全部。V1.0 有记录例外——以下 13 类整类不随包迁移："
        f"{whole}；以下表级漏项同样不随包：{tables}。"
        "逐类归属过滤审计将在 V2.0 前补齐；迁移后请保留源机数据，确认无误再处置源机。"
    )


def core_package_disclosure_en():
    whole = ", ".join(en for _, _, en in _WHOLE_STORE_EXCLUDED)
    tables = ", ".join(en for _, _, en in _TABLE_LEVEL_EXCLUDED)
    return (
        f"This is the {CORE_PACKAGE_NAME_EN} ({CORE_PACKAGE_NAME_ZH}); it migrates only the "
        "core data listed in the manifest, not everything on the machine. Recorded V1.0 "
        f"exceptions — these 13 store categories do not migrate at all: {whole}; "
        f"these table-level omissions also do not migrate: {tables}. "
        "The per-category ownership-filter audit is scheduled before V2.0; keep the source "
        "machine's data until you have verified the migration."
    )


def _core_manifest_fields(*, scope, actor, members, skipped_count=0):
    """manifest 六要素：包含/排除类别、排除原因、归属、授权范围、版本兼容。"""
    excluded = _excluded_category_rows()
    whole = scope == "all"
    return {
        "package_name_zh": CORE_PACKAGE_NAME_ZH,
        "package_name_en": CORE_PACKAGE_NAME_EN,
        "included_categories": [
            {"id": cid, "category_zh": zh, "category_en": en}
            for cid, zh, en in _INCLUDED_CATEGORIES
        ],
        "excluded_categories": excluded,
        "exclusion_reasons": [
            {"id": r["id"], "kind": r["kind"],
             "reason_zh": r["reason_zh"], "reason_en": r["reason_en"]}
            for r in excluded
        ],
        "data_ownership": {
            "exported_by": actor,
            "scope": scope,
            "owners": list(members),
            "ownership_zh": (
                "整棵子树：包内数据归属 members 列明的全部账号（含公共/无归属历史行按既有口径）。"
                if whole else
                "仅导出人本人：包内数据只归属导出人账号。"
            ),
            "ownership_en": (
                "Whole subtree: data in the package belongs to every account listed in members "
                "(public/unowned legacy rows follow the existing rules)."
                if whole else
                "Exporter only: data in the package belongs solely to the exporting account."
            ),
        },
        "authorization_scope": {
            "scope": scope,
            "export_authorization_zh": (
                "scope=all 仅根账号可导出整棵子树；成员只能 scope=self 导出本人。"
            ),
            "export_authorization_en": (
                "scope=all (whole subtree) is root-account only; members may export only "
                "themselves with scope=self."
            ),
            "import_authorization_zh": (
                "全新实例认领导入恢复包内账号树；已初始化实例合并导入只合导入人自己的数据、"
                "不覆盖现有数据、不改账号树与登录密码。清单字段不授予任何额外权限。"
            ),
            "import_authorization_en": (
                "Claim import on a fresh instance restores the packaged account tree; merge "
                "import on an initialized instance merges only the importer's own data, never "
                "overwrites existing data, and does not change the account tree or passwords. "
                "Manifest fields grant no additional permissions."
            ),
            "skipped_files": int(skipped_count or 0),
        },
        "version_compatibility": {
            "envelope_format": "jarvis.account.bundle.v1",
            "payload_format": "jarvis.account.backup.v1",
            "manifest_disclosure_version": 1,
            "compatibility_zh": (
                "信封与载荷格式不变：旧版本可导入新包（多出的清单字段被宽容读忽略，"
                "但旧代码恢复仍缺其未知的列/类别）；新版本可导入旧包，旧包缺清单六要素时"
                "按旧包口径如实标注、绝不据此升权。跨机迁移请两端同版本。"
            ),
            "compatibility_en": (
                "Envelope and payload formats are unchanged: older versions can import new "
                "packages (extra manifest fields are ignored on tolerant read, but old code "
                "still cannot restore columns/categories it does not know); new versions can "
                "import old packages, and a legacy package missing these six manifest elements "
                "is labeled as legacy and never grants extra rights. Use the same version on "
                "both machines for migration."
            ),
        },
        "known_exceptions": {
            "v1_recorded_exceptions": True,
            "whole_store_categories_excluded": [c for c, _, _ in _WHOLE_STORE_EXCLUDED],
            "table_level_omissions": [c for c, _, _ in _TABLE_LEVEL_EXCLUDED],
            "ownership_filter_audit": "scheduled_before_v2",
            "disclosure_zh": core_package_disclosure_zh(),
            "disclosure_en": core_package_disclosure_en(),
        },
    }


def _manifest_with_disclosure(manifest, *, scope="", actor=""):
    """导入侧清单归一：新包原样保留六要素；旧包缺字段不崩、不升权。

    旧包补的是「旧包未声明」的如实标注，授权范围只写既有导入口径，
    绝不把缺字段解读为更大范围。manifest 非 dict 时退为空 dict 再标注。
    """
    base = dict(manifest) if isinstance(manifest, dict) else {}
    if all(k in base for k in ("included_categories", "excluded_categories",
                               "exclusion_reasons", "data_ownership",
                               "authorization_scope", "version_compatibility")):
        return base
    members = base.get("members") if isinstance(base.get("members"), list) else []
    fields = _core_manifest_fields(
        scope=scope or "legacy_unknown", actor=actor or "legacy_unknown",
        members=[str(m) for m in members],
        skipped_count=len(base.get("skipped") or []) if isinstance(base.get("skipped"), list) else 0,
    )
    for key, value in fields.items():
        if not base.get(key):
            base[key] = value
    base["legacy_manifest"] = True
    base["legacy_manifest_note_zh"] = (
        "旧包未声明清单六要素；上列包含/排除类别为当前版本口径的对照标注，"
        "不代表旧包实际包含全部所列类别，也不授予任何额外权限。"
    )
    base["legacy_manifest_note_en"] = (
        "This legacy package did not declare the six manifest elements; the categories "
        "above are a current-version reference label, do not prove the legacy package "
        "contains all of them, and grant no additional permissions."
    )
    return base


logger = logging.getLogger(__name__)

#: 明文清单总量上限（加密前）；超过即 413，避免一次导出/导入打爆内存。
MAX_PAYLOAD_BYTES = 128 * 1024 * 1024
#: 单文件上限：超过的文件跳过并如实记入清单的 ``skipped``，不静默截断。
MAX_FILE_BYTES = 64 * 1024 * 1024
#: 同一个 ``bundle_id`` 允许的口令失败次数。
MAX_IMPORT_ATTEMPTS = 5
#: 导出流式分块行数：快照逐块读、逐块写 JSON，单块常驻内存约数 MB。
_STREAM_CHUNK_ROWS = 1000
#: 备份导出全局串行锁（R4 RSS 修复）：单次导出瞬时峰值约 289MB（全表
#: 快照 dict + 多次 JSON 拷贝 + 加密 + base64），两个导出并发时峰值叠加、
#: arena 滞留致 RSS 持续爬升直至 OOM。串行化后峰值恒为单次导出量。
_EXPORT_LOCK = threading.Lock()

_ATTEMPTS_DB_ENV = "JARVIS_ACCOUNT_BACKUP_DB"
#: 备份导出默认只允许本机来源；远程导出必须显式打开并写启动日志。
REMOTE_EXPORT_ENV = "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT"
_attempt_lock = threading.Lock()


def remote_export_enabled() -> bool:
    """远程备份导出开关（默认关闭）；只认显式的 1/true/yes。"""
    # flag-check: switch judgement sole authority env_flag.
    from src.common.env_parse import env_flag
    return env_flag(REMOTE_EXPORT_ENV, default=False)


# --------------------------------------------------------------------------- #
# 口令尝试计数（按 bundle_id，持久化；不依赖进程内存）
# --------------------------------------------------------------------------- #

def _attempts_db_path() -> str:
    explicit = (os.environ.get(_ATTEMPTS_DB_ENV) or "").strip()
    if explicit:
        return explicit
    root = (os.environ.get("JARVIS_WORKSPACE_ROOT") or "").strip()
    if root:
        return os.path.join(root, "account_backup.sqlite3")
    return os.path.join("data", "account_backup.sqlite3")


def _attempt_connection() -> sqlite3.Connection:
    path = _attempts_db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(path, timeout=10)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS backup_attempts ("
        " bundle_id TEXT PRIMARY KEY,"
        " failures INTEGER NOT NULL DEFAULT 0,"
        " updated_at TEXT NOT NULL DEFAULT ''"
        ")"
    )
    connection.commit()
    return connection


def _attempts_remaining(bundle_id: str) -> int:
    with _attempt_lock, _attempt_connection() as connection:
        row = connection.execute(
            "SELECT failures FROM backup_attempts WHERE bundle_id = ?",
            (bundle_id,),
        ).fetchone()
    failures = int(row[0]) if row else 0
    return MAX_IMPORT_ATTEMPTS - failures


def _bump_attempt(bundle_id: str) -> int:
    """记一次失败并返回剩余次数（0 表示已锁定）。"""
    from src._time import utc_now

    with _attempt_lock, _attempt_connection() as connection:
        connection.execute(
            "INSERT INTO backup_attempts (bundle_id, failures, updated_at) "
            "VALUES (?, 1, ?) "
            "ON CONFLICT(bundle_id) DO UPDATE SET "
            " failures = failures + 1, updated_at = excluded.updated_at",
            (bundle_id, utc_now().isoformat()),
        )
        row = connection.execute(
            "SELECT failures FROM backup_attempts WHERE bundle_id = ?",
            (bundle_id,),
        ).fetchone()
    failures = int(row[0]) if row else MAX_IMPORT_ATTEMPTS
    return max(0, MAX_IMPORT_ATTEMPTS - failures)


def _clear_attempts(bundle_id: str) -> None:
    with _attempt_lock, _attempt_connection() as connection:
        connection.execute(
            "DELETE FROM backup_attempts WHERE bundle_id = ?", (bundle_id,)
        )


# --------------------------------------------------------------------------- #
# 辅助
# --------------------------------------------------------------------------- #

def _account_error(status: int, code: str, message: str) -> _accounts.AccountError:
    return _accounts.AccountError(status, code, message)


def _bundle_error(exc: Exception) -> _accounts.AccountError:
    """把 :class:`BundleError` 转成账号面统一错误；文案保持中性。"""
    if isinstance(exc, _backup.BundleError):
        return _account_error(exc.status_code, exc.code, exc.message)
    return _account_error(400, "BUNDLE_INVALID", "凭据包无效或口令错误")


def _secret_store():
    from .auth import resolve_secret_store

    return resolve_secret_store()


def _model_store():
    from ..ai.model_config import ModelConfigStore

    return ModelConfigStore()


def _artifact_owner_index() -> Dict[str, Any]:
    from .ai_management import AIStateManager

    return AIStateManager().artifact_owner_index()


def _artifact_goal_index() -> Dict[str, Any]:
    from .ai_management import AIStateManager

    return AIStateManager().artifact_goal_index()


def _files_space_ok(principals, include_public, owners, goals) -> bool:
    """files 产物 Space 成员门（backend-five24，space_guard 单权威）。

    产物无 Space 绑定列，归属经引用 goal 推导；整树导出不限域，
    self 导出任一归属 actor 对引用 goal 可见即放行，被移出成员
    owner 本人不绕门。"""
    if include_public:
        return True
    from .space_guard import artifact_goals_space_member_ok, principal_is_root

    allowed = {str(x) for x in principals if x}
    actors = [str(o) for o in (owners or ()) if str(o) in allowed]
    if not actors and len(allowed) == 1:
        actors = list(allowed)
    return any(
        artifact_goals_space_member_ok(
            actor, goals, is_root=principal_is_root(actor))
        for actor in actors)


def _export_space_ok(principals, include_public, *, space_id="",
                     agent_ids=(), goal=None, owner="",
                     group_id="") -> bool:
    """导出 Space 成员门（backend-five23，space_guard 单权威）。

    scope=self 只认 owner 此前把被移出成员名下甲 Space 绑定数据
    全文打进迁移包；整树 include_public（root scope=all）与
    root/standalone 本人不限域，成员在位/legacy 无绑定不变。
    actor 取行 owner（在 principals 内）或唯一 principal。"""
    if include_public:
        return True
    principals = [str(x) for x in principals if x]
    actor = str(owner or "")
    if actor not in principals:
        actor = principals[0] if len(principals) == 1 else ""
    if not actor:
        return False
    from .space_guard import (agent_space_member_ok,
                              bot_group_space_member_ok,
                              entity_space_member_ok,
                              goal_space_member_ok, principal_is_root)
    is_root = principal_is_root(actor)
    if group_id and not bot_group_space_member_ok(
            actor, group_id, is_root=is_root):
        return False
    if goal is not None and not goal_space_member_ok(
            actor, goal, is_root=is_root):
        return False
    if not entity_space_member_ok(actor, space_id, is_root=is_root):
        return False
    return all(agent_space_member_ok(actor, agent_id, is_root=is_root)
               for agent_id in agent_ids if agent_id)


def _collect_employees(
    principals: Sequence[str],
    include_public: bool,
    *,
    legacy_owner: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """导出员工整实体（agent 池/任务/计数器）；成员导出只带本人员工。"""
    from ..ai.employee_store import EmployeeStore

    owners = None if include_public else list(principals)
    try:
        exported = EmployeeStore().export_employees(owners)
    except Exception:  # noqa: BLE001 - 员工库缺失不应阻断身份与记忆导出
        logger.warning("could not export employees", exc_info=True)
        return []
    if include_public:
        return exported
    allowed = set(principals)
    legacy = legacy_owner if legacy_owner in allowed else None
    filtered: List[Dict[str, Any]] = []
    for record in exported:
        owner = str(record.get("owner_account_id") or "")
        # 空归属 = 0.1.0 历史员工，只有根账号本人导出时才视为自己的；
        # 否则成员 self 导出会把根账号的员工一起带走。
        if (owner in allowed or (not owner and legacy is not None)) and \
                _export_space_ok(
                    principals, include_public, owner=owner or legacy or "",
                    agent_ids=(record.get("employee_id"),
                               record.get("id"))):
            filtered.append(record)
    return filtered


def _normalise_rel(path: str) -> str:
    return str(path or "").replace("\\", "/").strip().strip("/")


def _is_disk_full(exc: BaseException) -> bool:
    """ENOSPC / Windows ERROR_DISK_FULL：必须中止导入，不能当作"跳过"。"""
    return (
        getattr(exc, "errno", None) == errno.ENOSPC
        or getattr(exc, "winerror", None) in (39, 112)
    )


def _is_storage_full(exc: BaseException) -> bool:
    if _is_disk_full(exc):
        return True
    return "disk is full" in str(exc).strip().lower()


# --------------------------------------------------------------------------- #
# 模型 Key 不随包
# --------------------------------------------------------------------------- #
#
# 2026-11-15 起的规矩：备份里不带任何模型 Key。模型配置只导出提供方/模型名
# 等元数据（``api_key_enc`` 在导出时去掉），换机后 Key 到「设置 → 模型与 Key」
# 重新填一次。以前这里有一套「口令保险箱」（随机 DEK + 口令派生 KEK 双层封
# 装 Key 清单），已随这条规矩删除：旧包里的保险箱导入时直接忽略，只按「Key
# 待重填」处理。


# --------------------------------------------------------------------------- #
# 记忆库 / 会话库快照
# --------------------------------------------------------------------------- #

#: 两个库都在工作区之外，必须单独纳入备份；列清单是"能带走什么"的唯一定义。
_MEMORY_TABLES: Dict[str, Tuple[str, ...]] = {
    # space_id 是 Space 唯一权威列：备份必须带走，导入原样落回；
    # 旧库/旧包无此列/字段时补 ''（global_legacy），不猜归属、
    # 不进任何 Space（fail-closed，见 _restore_memory）。
    "account_memory_entries": (
        "id", "owner", "text", "source", "tags", "created_at", "space_id",
        # B-11：认领登记时刻随备份带走，恢复后 30 天窗口不重置/不丢失。
        "legacy_registered_at",
    ),
    "account_memory_custody": ("owner", "enabled", "updated_at", "updated_by"),
}
_CONVERSATION_TABLES: Dict[str, Tuple[str, ...]] = {
    "conversation_turns": ("seq", "principal_id", "turn", "role", "content", "created_at"),
}
#: 0.1.0 的内核记忆 / 画像库（跨机导入后老记忆必须仍然可读）。
_KERNEL_MEMORY_TABLES: Dict[str, Tuple[str, ...]] = {
    "memory_entries": (
        "key_hash", "entry_id", "key", "value", "tier", "scope", "created_at",
        "expires_at", "tags", "correlation_id", "access_count",
        "last_accessed", "provenance",
        # B-11：Space 归属 + 认领登记时刻随备份带走。
        "space_id", "legacy_registered_at",
    ),
}
_PERSONAL_CONTEXT_TABLES: Dict[str, Tuple[str, ...]] = {
    "profile_preferences": (
        "principal_id", "key", "value_json", "confidence", "source", "updated_at",
    ),
    "profile_facts": ("principal_id", "key", "value_json", "source", "updated_at"),
    "profile_lists": ("principal_id", "kind", "item"),
    "profile_relationships": ("principal_id", "who", "relation"),
    "profile_meta": ("principal_id", "key", "value_json"),
}
#: 知识库向量与内容哈希同样在工作区之外；不带上就等于"换机后知识库全空"。
_KNOWLEDGE_TABLES: Dict[str, Tuple[str, ...]] = {
    "knowledge_vectors": ("doc_id", "embedding", "metadata", "updated_at"),
    "knowledge_document_hashes": ("content_hash", "document_id", "created_at"),
}
#: 工作台库（分组 / Bot / 群聊 / 例程）在数据目录里，不在工作区产物范围内，
#: 必须单独纳入（打磨第四轮补的缺口：此前跨机迁移会丢分组与 Bot）。
_WORKBENCH_TABLES: Dict[str, Tuple[str, ...]] = {
    "bot_groups": (
        "id", "owner", "name", "folded", "order_index", "created_at", "updated_at",
    ),
    # bots 全 30 列（与 workbench/store.py 表定义同序）。shape/system_prompt/
    # tools/probation 四列曾漏列：probation 空被解读为 promoted（最高信任）、
    # tools NULL = 不限制，跨机迁移静默提权（V1.0 封版必修，架构建议 §1）。
    # UI/UX 2.0 Registry 四列 + 补充决议两列（memory_scope/provider_id）
    # 同样全列带走，跨机迁移不丢头像/上级/部门/模型/记忆范围/provider。
    "bots": (
        "id", "owner", "name", "job", "personality", "idea", "direction", "mood",
        "gender", "color", "accessory", "shape", "model_id", "system_prompt",
        "tools", "pinned", "hidden", "group_id", "routines", "order_index",
        "avatar_url", "probation", "avatar_id", "parent_agent_id",
        "department", "fallback_model_id", "memory_scope", "provider_id",
        "created_at", "updated_at",
    ),
    "group_chats": (
        "id", "owner", "name", "archived", "left_group", "created_at", "updated_at",
    ),
    "group_chat_members": ("chat_id", "bot_id", "joined_at"),
    "jarvis_routines": ("owner", "routines", "updated_at"),
}
#: 企业知识库（分类 / 文档 / 版本 / 分块）在工作区根的知识库里，与向量库是
#: 两个库；长期记忆库（lt_memories）与它同属知识中心，此前同样不在包内。
_KB_ENTERPRISE_TABLES: Dict[str, Tuple[str, ...]] = {
    "kb_categories": (
        "id", "name", "parent_id", "path", "description", "visibility",
        "created_by", "space_id", "system", "sort_order", "created_at",
        "updated_at",
    ),
    "kb_documents": (
        "id", "owner", "space_id", "project_id", "category_id", "doc_key",
        "title",
        "current_version", "source_type", "source_ref", "origin_filename", "mime",
        "visibility", "tags", "description", "expires_at", "expiry_notice_days",
        "status", "created_at", "updated_at", "deleted_at",
    ),
    "kb_document_versions": (
        "id", "document_id", "version", "content_hash", "extracted_text",
        "chunk_count", "file_path", "origin_filename", "mime", "size_bytes",
        "text_source", "note", "created_by", "created_at",
    ),
    "kb_chunks": (
        "id", "document_id", "version", "chunk_index", "text", "heading_path",
        "page",
    ),
}
_KB_MEMORY_TABLES: Dict[str, Tuple[str, ...]] = {
    "lt_memories": (
        "id", "owner", "space_id", "project_id", "employee_id", "scope",
        "title", "content",
        "source", "source_ref", "tags", "confidence", "expires_at", "created_at",
        "updated_at", "deleted_at",
    ),
    "lt_memory_revisions": (
        "id", "memory_id", "revision", "title", "content", "source", "tags",
        "edited_by", "created_at",
    ),
}
#: 工作区根下的内部状态文件：由结构化恢复负责（或刻意不迁移），
#: 不能让它们作为"普通产物"被原样拷贝，否则 SQLite 会带着撕裂的 -wal 快照。
_WORKSPACE_STATE_FILES = frozenset({
    "jarvis_employees.json",
    "jarvis_goals.json",
    "account_memory.sqlite3",
    "account_backup.sqlite3",
})


def _knowledge_db_path() -> str:
    from ..knowledge.vector_store import default_db_path

    return os.environ.get("JARVIS_KNOWLEDGE_DB") or str(default_db_path())


def _goals_store_path() -> str:
    from .ai_management import AIStateManager

    return AIStateManager._default_goals_path()


def _kernel_memory_db_path() -> str:
    from ..kernels.memory.store import DEFAULT_DB_PATH

    return os.environ.get("MEMORY_DB_PATH") or DEFAULT_DB_PATH


def _personal_context_db_path() -> str:
    from ..ai.personal_context import DEFAULT_DB_PATH

    return os.environ.get("PERSONAL_CONTEXT_DB_PATH") or DEFAULT_DB_PATH


def _workbench_db_path() -> str:
    from ..workbench.store import _default_db_path

    return _default_db_path()


def _kb_enterprise_db_path() -> str:
    from ..ai.knowledge.store import knowledge_db_path

    return knowledge_db_path()


def _kb_memory_db_path() -> str:
    from ..ai.knowledge.store import memory_db_path

    return memory_db_path()


def _existing_columns(db_path: str, table: str) -> set:
    """目标库里某张表实际存在的列（只读探查；库/表不存在返回空集）。"""
    if not db_path or not os.path.exists(db_path):
        return set()
    try:
        connection = connect_sqlite_readonly(db_path)
    except sqlite3.Error:
        return set()
    try:
        return {str(row[1]) for row in connection.execute(f"PRAGMA table_info({table})")}
    except sqlite3.Error:
        return set()
    finally:
        connection.close()


def _normalize_account_memory_registration() -> None:
    """导出快照前把 global_legacy 登记时刻落定。

    存量行/直写行可能 legacy_registered_at 为空，_raw_connect 的
    _ensure_space_columns 会幂等登记。若等下一次普通连接才登记，
    full 基线与 diff 会把同一行误判为变化，流式/旧版两路也会不一致。
    """
    from . import account_memory
    from .account_memory import db_path as memory_db_path

    if os.path.exists(memory_db_path()):
        account_memory._raw_connect().close()  # noqa: SLF001


def _snapshot_existing_columns(
    db_path: str, table: str, columns: Tuple[str, ...]
) -> List[Dict[str, Any]]:
    """按库里实际存在的列做一致快照；老库缺的新列以空串补齐。

    ``_snapshot_tables`` 遇到缺列会整表返回空——老版本建的工作台库没有
    ``avatar_url`` 列，若按全列快照会把全部 Bot 静默丢掉。这里先探列再
    快照，缺列只补空值，不整表丢弃。
    """
    existing = _existing_columns(db_path, table)
    if not existing:
        return []
    wanted = tuple(column for column in columns if column in existing)
    if not wanted:
        return []
    rows = _snapshot_tables(db_path, {table: wanted}).get(table, [])
    for row in rows:
        for column in columns:
            row.setdefault(column, "")
    return rows


def _iter_snapshot_rows_existing(db_path: str, table: str,
                                 columns: Tuple[str, ...]):
    """流式版 :func:`_snapshot_existing_columns`：老库缺的新列补空串，
    不因缺列整表丢弃（space_id 缺失 → '' global_legacy）。"""
    existing = _existing_columns(db_path, table)
    if not existing:
        return
    wanted = tuple(column for column in columns if column in existing)
    if not wanted:
        return
    for chunk in _iter_snapshot_rows(db_path, table, wanted):
        for row in chunk:
            for column in columns:
                row.setdefault(column, "")
        yield chunk


def _kernel_row_owner(row: Dict[str, Any], allowed: Sequence[str]) -> Optional[str]:
    """内核记忆行没有账号列：键里带账号就归该账号，否则归根（仅整树导出）。"""
    key = str(row.get("key") or "")
    for owner in allowed:
        if owner and (f"jarvis-{owner}" in key or f"{owner}:" in key or f"user-{owner}" in key):
            return owner
    return None


def _profile_row_owner(row: Dict[str, Any], allowed: Sequence[str]) -> Optional[str]:
    raw = str(row.get("principal_id") or "")
    stripped = raw[len("user-"):] if raw.startswith("user-") else raw
    if stripped in allowed:
        return stripped
    return None


def _snapshot_tables(
    db_path: str, tables: Dict[str, Tuple[str, ...]]
) -> Dict[str, List[Dict[str, Any]]]:
    """用 SQLite backup API 取一致快照，再逐表读成行。

    绝不直接拷 ``-wal`` 文件：正在写入的库直接复制会得到撕裂快照；``backup``
    在源库上加共享锁并复制到临时库，读的是同一事务视图。
    """
    empty = {name: [] for name in tables}
    if not db_path or not os.path.exists(db_path):
        return empty
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = os.path.join(tmp, "snapshot.sqlite3")
        source = connect_sqlite_readonly(db_path, timeout=10)
        try:
            target = connect_sqlite_backup_target(snapshot)
            try:
                source.backup(target)
            finally:
                target.close()
        finally:
            source.close()
        connection = connect_sqlite_readonly(snapshot, row_factory=True)
        try:
            result: Dict[str, List[Dict[str, Any]]] = {}
            for name, columns in tables.items():
                try:
                    rows = connection.execute(
                        f"SELECT {','.join(columns)} FROM {name}"
                    ).fetchall()
                except sqlite3.Error:
                    rows = []
                result[name] = [dict(row) for row in rows]
            return result
        finally:
            connection.close()


def _iter_snapshot_rows(
    db_path: str, table: str, columns: tuple[str, ...], chunk: int = _STREAM_CHUNK_ROWS
):
    """分块读一张表的快照行（有界内存版 ``_snapshot_tables``）。

    一致性规则与 ``_snapshot_tables`` 完全相同：SQLite backup API 到临时
    快照，绝不直接拷 ``-wal``；缺表/缺列时不产行（与整表返回空一致）。
    每次至多产 ``chunk`` 行 dict；调用方须耗尽迭代器（或 close 它），
    否则临时快照目录随生成器回收才释放。
    """
    if not db_path or not os.path.exists(db_path):
        return
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = os.path.join(tmp, "snapshot.sqlite3")
        source = connect_sqlite_readonly(db_path, timeout=10)
        try:
            target = connect_sqlite_backup_target(snapshot)
            try:
                source.backup(target)
            finally:
                target.close()
        finally:
            source.close()
        connection = connect_sqlite_readonly(snapshot, row_factory=True)
        try:
            try:
                cursor = connection.execute(
                    f"SELECT {','.join(columns)} FROM {table}"
                )
            except sqlite3.Error:
                return
            while True:
                rows = cursor.fetchmany(chunk)
                if not rows:
                    return
                yield [dict(row) for row in rows]
        finally:
            connection.close()


def _conversation_owner(principal_id: str, allowed: Sequence[str]) -> Optional[str]:
    """把会话行主体映射回账号。

    网关的会话主体是 ``jarvis-{账号}-{会话名}``（见 ``chat.read_history``），
    不是裸账号名；直接按账号名过滤会把真实对话全部漏掉。
    """
    if principal_id in allowed:
        return principal_id
    prefix = "jarvis-"
    if not principal_id.startswith(prefix):
        return None
    rest = principal_id[len(prefix):]
    for owner in allowed:
        if rest.startswith(owner + "-"):
            return owner
    return None


def _read_json_store(path: str, *, label: str) -> Dict[str, Any]:
    if not path or not os.path.exists(path):
        return {}
    try:
        data = load_json_file(path)
    except (OSError, ValueError) as exc:
        raise _account_error(
            500, "ACCOUNT_BACKUP_STORE_UNREADABLE",
            f"{label}读取失败，备份已中止（不会漏带数据）",
        ) from exc
    if not isinstance(data, dict):
        raise _account_error(
            500, "ACCOUNT_BACKUP_STORE_UNREADABLE",
            f"{label}结构不合法，备份已中止（不会漏带数据）",
        )
    return data


def _conversation_space_gate(principals, include_public):
    """会话行 Space 门（backend-five23）：注册表 space_id/归属员工
    绑定甲 Space 且 owner 已被移出时，会话全文不进迁移包；
    无注册行（legacy）沿既有 owner 口径。注册表按 owner 一次
    预载、逐会话判定缓存——逐行查库会把流式导出峰值打回去。"""
    if include_public:
        return lambda row: True
    registry = {}
    try:
        from ..ai.conversation_store import get_conversation_store
        store = get_conversation_store()
        for owner in principals:
            for item in store.list_chat_sessions(owner_principal=str(owner)):
                registry[str(item.get("session_id") or "")] = item
    except Exception:  # noqa: BLE001 - 注册表读不到按无绑定旧口径
        registry = {}
    verdicts = {}

    def _ok(row) -> bool:
        principal_id = str(row.get("principal_id") or "")
        if principal_id in verdicts:
            return verdicts[principal_id]
        owner = _conversation_owner(principal_id, principals)
        item = registry.get(principal_id)
        verdict = bool(owner) and (item is None or _export_space_ok(
            principals, include_public, owner=owner,
            space_id=item.get("space_id"),
            agent_ids=(item.get("agent_id"),)))
        verdicts[principal_id] = verdict
        return verdict

    return _ok


def _collect_goals(
    principals: Sequence[str],
    include_public: bool,
    *,
    legacy_owner: Optional[str] = None,
) -> Dict[str, Any]:
    """目标（``jarvis_goals.json``）：按 ``owner_account_id`` 过滤；空归属视同根账号。"""
    allowed = set(principals)
    legacy = legacy_owner if legacy_owner in allowed else None
    goals_doc = _read_json_store(_goals_store_path(), label="目标库")
    selected_goals = {}
    for goal_id, record in goals_doc.items():
        if not isinstance(record, dict):
            continue
        owner = str(record.get("owner_account_id") or "")
        if (include_public or owner in allowed
                or (not owner and legacy is not None)) and _export_space_ok(
                    principals, include_public, goal=record,
                    owner=owner or legacy or ""):
            selected_goals[goal_id] = record
    return {
        "payload": selected_goals,
        "manifest": {"count": len(selected_goals)},
    }


def _collect_knowledge(
    principals: Sequence[str], include_public: bool
) -> Dict[str, Any]:
    """知识库向量/哈希：整树带走全部；成员只带 ``owner_account_id`` 命中的文档。"""
    allowed = set(principals)
    rows = _snapshot_tables(_knowledge_db_path(), _KNOWLEDGE_TABLES)
    vectors: List[Dict[str, Any]] = []
    document_ids = set()
    for row in rows.get("knowledge_vectors", []):
        metadata: Dict[str, Any] = {}
        raw_metadata = row.get("metadata")
        if isinstance(raw_metadata, str) and raw_metadata:
            try:
                parsed = json.loads(raw_metadata)
                if isinstance(parsed, dict):
                    metadata = parsed
            except ValueError:
                metadata = {}
        owner = str(metadata.get("owner_account_id") or "")
        if not include_public and owner not in allowed:
            continue
        if not _export_space_ok(principals, include_public, owner=owner,
                                space_id=metadata.get("space_id")):
            continue
        vectors.append(row)
        document_id = str(metadata.get("document_id") or "")
        if not document_id:
            from ..knowledge.vector_store import _document_id_of

            document_id = _document_id_of(str(row.get("doc_id") or ""), metadata)
        if document_id:
            document_ids.add(document_id)
    hashes = [
        row for row in rows.get("knowledge_document_hashes", [])
        if str(row.get("document_id") or "") in document_ids
    ]
    digest = hashlib.sha256(
        json.dumps(vectors, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return {
        "payload": {"vectors": vectors, "hashes": hashes},
        "manifest": {
            "documents": len(document_ids),
            "chunks": len(vectors),
            "digest": digest,
        },
    }


def _collect_workbench(
    principals: Sequence[str], include_public: bool
) -> Dict[str, Any]:
    """工作台分组 / Bot / 群聊 / 例程：按 ``owner`` 列过滤；头像字节随 Bot 带走。

    头像文件在工作台库旁边的 ``avatars/`` 目录里（不在工作区产物范围），
    ``avatar_url`` 本身是与机器无关的稳定接口路径，只带文件字节即可。
    """
    allowed = set(principals)
    path = _workbench_db_path()

    def _owned(table: str) -> List[Dict[str, Any]]:
        rows = _snapshot_existing_columns(path, table, _WORKBENCH_TABLES[table])
        if include_public:
            return rows
        return [row for row in rows if str(row.get("owner") or "") in allowed]

    # 分组/群聊无 space 列（backend-five25）：组内/群内 space-bound
    # 员工即其 Space，被移出成员 self 导出不带甲分组/群聊名。
    groups = [row for row in _owned("bot_groups") if _export_space_ok(
        principals, include_public, owner=str(row.get("owner") or ""),
        group_id=str(row.get("id") or ""))]
    bots = [row for row in _owned("bots") if _export_space_ok(
        principals, include_public, owner=str(row.get("owner") or ""),
        agent_ids=(row.get("id"),))]
    all_members = _snapshot_existing_columns(
        path, "group_chat_members", _WORKBENCH_TABLES["group_chat_members"])
    chat_bot_ids = {}
    for row in all_members:
        chat_bot_ids.setdefault(str(row.get("chat_id") or ""), []).append(
            row.get("bot_id"))
    chats = [row for row in _owned("group_chats") if _export_space_ok(
        principals, include_public, owner=str(row.get("owner") or ""),
        agent_ids=tuple(chat_bot_ids.get(str(row.get("id") or ""), ())))]
    chat_ids = {str(row.get("id") or "") for row in chats}
    members = [
        row for row in all_members
        if str(row.get("chat_id") or "") in chat_ids
    ]
    routines = _owned("jarvis_routines")

    avatars: List[Dict[str, Any]] = []
    avatars_skipped = 0
    bots_with_avatar = [
        row for row in bots if str(row.get("avatar_url") or "")
    ]
    if bots_with_avatar:
        # 只读定位头像文件：不构造 WorkbenchStore（它建库时会跑 schema
        # 迁移，导出不该改源机数据），按 store 的命名规则自己找。
        from ..workbench.store import (
            AVATAR_FORMATS,
            MAX_AVATAR_BYTES,
            _safe_avatar_stem,
        )

        avatar_dir = Path(path).parent / "avatars"
        for row in bots_with_avatar:
            bot_id = str(row.get("id") or "")
            avatar_file = None
            if bot_id and avatar_dir.is_dir():
                stem = _safe_avatar_stem(bot_id)
                for extension in AVATAR_FORMATS:
                    candidate = avatar_dir / f"{stem}.{extension}"
                    if candidate.is_file():
                        avatar_file = candidate
                        break
            if avatar_file is None:
                avatars_skipped += 1
                continue
            try:
                raw = read_bounded_bytes(avatar_file, MAX_AVATAR_BYTES)
            except OSError:
                avatars_skipped += 1
                continue
            if len(raw) > MAX_AVATAR_BYTES:
                avatars_skipped += 1
                continue
            avatars.append(
                {
                    "bot_id": bot_id,
                    "extension": avatar_file.suffix.lstrip(".").lower(),
                    "content": _b64(raw),
                }
            )
    return {
        "payload": {
            "groups": groups,
            "bots": bots,
            "group_chats": chats,
            "group_chat_members": members,
            "jarvis_routines": routines,
            "avatars": avatars,
        },
        "manifest": {
            "groups": len(groups),
            "bots": len(bots),
            "group_chats": len(chats),
            "avatars": len(avatars),
            "avatars_skipped": avatars_skipped,
        },
    }


def _collect_knowledge_enterprise(
    principals: Sequence[str], include_public: bool
) -> Dict[str, Any]:
    """企业知识文档（分类/文档/版本/分块）+ 知识中心长期记忆。

    文档按 ``owner`` 过滤，版本/分块只跟留下的文档走；分类带系统预置、
    本人创建的与被留下文档引用的三类（缺了分类，文档的 category_id 会悬空）。
    文档原件在 ``knowledge_files/`` 下：按相对路径随包带字节（超单文件上限
    的只记相对路径，导入端仍会把 file_path 改到本机，原件本体不带）。
    """
    allowed = set(principals)
    kb_path = _kb_enterprise_db_path()
    documents = _snapshot_existing_columns(
        kb_path, "kb_documents", _KB_ENTERPRISE_TABLES["kb_documents"]
    )
    if not include_public:
        documents = [
            row for row in documents
            if str(row.get("owner") or "") in allowed
            and _export_space_ok(
                principals, include_public,
                owner=str(row.get("owner") or ""),
                space_id=row.get("space_id"))
        ]
    document_ids = {str(row.get("id") or "") for row in documents}
    versions = [
        row
        for row in _snapshot_existing_columns(
            kb_path, "kb_document_versions",
            _KB_ENTERPRISE_TABLES["kb_document_versions"],
        )
        if str(row.get("document_id") or "") in document_ids
    ]
    chunks = [
        row
        for row in _snapshot_existing_columns(
            kb_path, "kb_chunks", _KB_ENTERPRISE_TABLES["kb_chunks"]
        )
        if str(row.get("document_id") or "") in document_ids
    ]
    referenced_category_ids = {
        str(row.get("category_id") or "") for row in documents
    } - {""}
    categories = []
    for row in _snapshot_existing_columns(
        kb_path, "kb_categories", _KB_ENTERPRISE_TABLES["kb_categories"]
    ):
        if (
            include_public
            or row.get("system")
            or str(row.get("created_by") or "") in allowed
            or str(row.get("id") or "") in referenced_category_ids
        ) and (row.get("system") or _export_space_ok(
                principals, include_public,
                owner=str(row.get("created_by") or ""),
                space_id=row.get("space_id"))):
            categories.append(row)

    memory_path = _kb_memory_db_path()
    memories = _snapshot_existing_columns(
        memory_path, "lt_memories", _KB_MEMORY_TABLES["lt_memories"]
    )
    if not include_public:
        memories = [
            row for row in memories
            if str(row.get("owner") or "") in allowed
            and _export_space_ok(
                principals, include_public,
                owner=str(row.get("owner") or ""),
                space_id=row.get("space_id"),
                agent_ids=(row.get("employee_id"),))
        ]
    memory_ids = {str(row.get("id") or "") for row in memories}
    revisions = [
        row
        for row in _snapshot_existing_columns(
            memory_path, "lt_memory_revisions",
            _KB_MEMORY_TABLES["lt_memory_revisions"],
        )
        if str(row.get("memory_id") or "") in memory_ids
    ]

    from ..ai.knowledge.store import knowledge_files_dir

    files_root = knowledge_files_dir()
    files: List[Dict[str, Any]] = []
    file_rels: Dict[str, str] = {}
    files_skipped = 0
    for row in versions:
        raw_path = str(row.get("file_path") or "")
        if not raw_path:
            continue
        try:
            rel = Path(raw_path).expanduser().resolve().relative_to(files_root)
        except (OSError, ValueError):
            # 原件不在标准目录下（历史/外部路径）：无法可靠映射到新机，不带。
            files_skipped += 1
            continue
        rel_text = rel.as_posix()
        file_rels[str(row.get("id") or "")] = rel_text
        source_file = files_root / rel
        try:
            size = source_file.stat().st_size
        except OSError:
            files_skipped += 1
            continue
        if size > MAX_FILE_BYTES:
            files_skipped += 1
            continue
        try:
            raw = read_bounded_bytes(source_file, MAX_FILE_BYTES)
        except OSError:
            files_skipped += 1
            continue
        files.append(
            {"version_id": str(row.get("id") or ""), "rel": rel_text,
             "content": _b64(raw)}
        )
    return {
        "payload": {
            "categories": categories,
            "documents": documents,
            "versions": versions,
            "chunks": chunks,
            "memories": memories,
            "memory_revisions": revisions,
            "files": files,
            "file_rels": file_rels,
        },
        "manifest": {
            "categories": len(categories),
            "documents": len(documents),
            "versions": len(versions),
            "chunks": len(chunks),
            "memories": len(memories),
            "files": len(files),
            "files_skipped": files_skipped,
        },
    }


def _collect_stores(
    principals: Sequence[str], include_public: bool = False
) -> Dict[str, Any]:
    """收集记忆库与会话库中**归属这些账号**的行（含来源清单）。

    先把 0.1.0 的 ``memory_store.db`` / ``personal_context.db`` 幂等映射进
    账号记忆表，再按账号过滤快照；内核库本身也原样带进备份，保证"迁移后
    统一"与"导入后仍可重读"两条路径都成立。
    """
    from ..ai.conversation_store import get_conversation_store
    from . import account_memory
    from .account_memory import db_path as memory_db_path

    allowed = set(principals)
    # 迁移失败会让导出显式失败（而不是静默少带一段记忆）；源库保持原样，可重试。
    migration = account_memory.ensure_legacy_memory_migrated()
    _normalize_account_memory_registration()
    # 老库可能还没补 space_id 列：按实际列快照、缺列补 ''，不整表丢弃。
    entries = [
        row for row in _snapshot_existing_columns(
            memory_db_path(), "account_memory_entries",
            _MEMORY_TABLES["account_memory_entries"])
        if str(row.get("owner") or "") in allowed
        and _export_space_ok(principals, include_public,
                             owner=str(row.get("owner") or ""),
                             space_id=row.get("space_id"))
    ]
    custody = [
        row for row in _snapshot_existing_columns(
            memory_db_path(), "account_memory_custody",
            _MEMORY_TABLES["account_memory_custody"])
        if str(row.get("owner") or "") in allowed
    ]

    conversation_rows = _snapshot_tables(
        get_conversation_store().db_path, _CONVERSATION_TABLES
    )
    _conv_gate = _conversation_space_gate(principals, include_public)
    turns = [
        row for row in conversation_rows.get("conversation_turns", [])
        if _conversation_owner(str(row.get("principal_id") or ""), principals)
        and _conv_gate(row)
    ]
    conversation_owners = sorted(
        {
            owner
            for row in turns
            if (owner := _conversation_owner(
                str(row.get("principal_id") or ""), principals
            ))
        }
    )

    kernel_rows = _snapshot_existing_columns(
        _kernel_memory_db_path(), "memory_entries",
        _KERNEL_MEMORY_TABLES["memory_entries"])
    if not include_public:
        kernel_rows = [
            row for row in kernel_rows
            if _kernel_row_owner(row, principals)
            and _export_space_ok(
                principals, include_public,
                owner=_kernel_row_owner(row, principals) or "",
                space_id=row.get("space_id"))
        ]
    profile_rows = _snapshot_tables(
        _personal_context_db_path(), _PERSONAL_CONTEXT_TABLES
    )
    profile_counts: Dict[str, int] = {}
    for table, rows in profile_rows.items():
        if not include_public:
            rows = [row for row in rows if _profile_row_owner(row, principals)]
            profile_rows[table] = rows
        profile_counts[table] = len(rows)

    return {
        "payload": {
            "memory": {"entries": entries, "custody": custody},
            "conversations": {"turns": turns},
            "kernel_memory": {"entries": kernel_rows},
            "personal_context": profile_rows,
        },
        "manifest": {
            "account_memory": {
                "db": "account_memory.sqlite3",
                "entries": len(entries),
                "custody": len(custody),
                "owners": sorted({str(row.get("owner") or "") for row in entries}),
            },
            "conversation": {
                "db": "conversation_store.db",
                "turns": len(turns),
                "principals": conversation_owners,
            },
            "kernel_memory": {
                "db": "memory_store.db",
                "entries": len(kernel_rows),
                "migrated": migration.get("entries", 0),
            },
            "personal_context": {
                "db": "personal_context.db",
                "tables": profile_counts,
            },
        },
    }


def _write_filtered_array(fh, chunk_iter, keep) -> int:
    """把分块行流中 ``keep`` 为真的行逐行写成一个 JSON 数组。

    行间分隔符与 ``json.dumps`` 默认值一致（``", "``），写出的数组字节
    与 ``json.dumps([行...])`` 完全相同；常驻内存只有当前块。
    返回写入的行数。
    """
    fh.write(b"[")
    first = True
    count = 0
    for chunk in chunk_iter:
        for row in chunk:
            if not keep(row):
                continue
            if first:
                first = False
            else:
                fh.write(b", ")
            fh.write(json.dumps(row, ensure_ascii=False).encode("utf-8"))
            count += 1
    fh.write(b"]")
    return count


def _write_payload_item(fh, key: str, value: Any) -> None:
    """写一个 payload 顶层项（含前导 ``", "`` 分隔符）。

    序列化与旧版 ``encrypt_bundle`` 的整包 ``json.dumps`` 一致
    （``ensure_ascii=False``、默认分隔符、``default=str``）。
    """
    fh.write(b", ")
    fh.write(json.dumps(key, ensure_ascii=False).encode("utf-8"))
    fh.write(b": ")
    fh.write(json.dumps(value, ensure_ascii=False, default=str).encode("utf-8"))


def _write_b64_stream(fh, data_iter) -> int:
    """把若干 bytes 块的 base64 写进二进制文件句柄（3 字节对齐）。

    余 0–2 字节留到下一块，末尾与最后一块一起收尾，padding 只出现在
    最后。base64 字母表无需 JSON 转义，可直接嵌进 JSON 字符串值里。
    返回写出的 base64 字节数。
    """
    leftover = bytearray()
    written = 0
    for chunk in data_iter:
        if not chunk:
            continue
        leftover += chunk
        aligned = len(leftover) // 3 * 3
        if aligned:
            encoded = base64.b64encode(bytes(leftover[:aligned]))
            fh.write(encoded)
            written += len(encoded)
            del leftover[:aligned]
    if leftover:
        encoded = base64.b64encode(bytes(leftover))
        fh.write(encoded)
        written += len(encoded)
    return written


def _iter_file_chunks(path, chunk_size: int = 256 * 1024):
    """分块读一个文件（bytes 迭代器）。"""
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                return
            yield chunk


def _copy_file_chunked(src_path: str, fh, chunk_size: int = 256 * 1024) -> int:
    """把一个文件的内容分块拷进已打开的二进制句柄；返回拷贝字节数。"""
    total = 0
    with open(src_path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            fh.write(chunk)
            total += len(chunk)
    return total


def _write_streamed_response(
    out_path: str,
    sealed_path: str,
    *,
    scope: str,
    kind: str,
    base_bundle_id: str | None,
    exported_at: str,
    members: int,
    manifest: dict[str, Any],
    token_policy: dict[str, Any],
    member_keys_included: bool,
    notice: str,
) -> None:
    """把整包响应 JSON 流式写进 ``out_path``（供端点流式回传）。

    与 ``_export_bundle_locked`` 的 dict 返回完全一致的形状
    （``{bundle, scope, kind, base_bundle_id, exported_at, members,
    manifest, token_policy, member_keys_included, key_material_included,
    notice}``）；``bundle`` 一段分块拷自已封包的 ``sealed_path``
    （``seal_bundle_to_file`` 的产物），其余小字段正常 ``json.dumps``。
    序列化与旧版整包 ``json.dumps`` 一致（``ensure_ascii=False``、默认
    分隔符、``default=str``）。写出后 ``out_path`` 即为合法的响应 JSON 文档。
    """
    with open(out_path, "wb") as fh:
        fh.write(b"{")
        fh.write(b'"bundle": ')
        _copy_file_chunked(sealed_path, fh)
        _write_payload_item(fh, "scope", scope)
        _write_payload_item(fh, "kind", kind)
        _write_payload_item(fh, "base_bundle_id", base_bundle_id)
        _write_payload_item(fh, "exported_at", exported_at)
        _write_payload_item(fh, "members", members)
        _write_payload_item(fh, "manifest", manifest)
        _write_payload_item(fh, "token_policy", token_policy)
        _write_payload_item(fh, "member_keys_included", member_keys_included)
        _write_payload_item(fh, "key_material_included", False)
        _write_payload_item(fh, "notice", notice)
        fh.write(b"}")


def _stream_stores_sections(fh, principals, include_public, *, diff=None):
    """把 stores 四段直接写进已打开的 payload 文件（有界内存）。

    在调用方已写入 ``{`` 之后调用；写出四段 ``"key": value``（段间以
    ``", "`` 分隔，与 ``json.dumps`` 默认分隔符一致），不写首尾分隔符。
    返回与 ``_collect_stores`` 逐项一致的 manifest。

    行集合与 ``_collect_stores`` 完全一致：同一批 Python 归属谓词逐行
    过滤，差别只在物化方式（分块读 + 逐行写 JSON，不再把整表读成 dict
    清单）。旧版单次导出峰值约 289MB（全表 dict 约 150MB + 多次 JSON
    拷贝 + 加密 + base64），是 R4 网关 RSS 膨胀的主因；流式写后单次
    导出常驻内存只剩当前块（约数 MB）+ 加密所需的明文/密文各一份。

    ``diff`` 给定时（差异导出）：归属通过的行再过内容哈希判定，未变
    的行不写出、不计数；清单里的 owners 只含本包实际带走的行归属。
    """
    from ..ai.conversation_store import get_conversation_store
    from . import account_memory
    from .account_memory import db_path as memory_db_path

    allowed = set(principals)
    migration = account_memory.ensure_legacy_memory_migrated()
    _normalize_account_memory_registration()

    # --- memory：account_memory_entries + account_memory_custody ---
    owners = set()

    def _memory_keep(row):
        owner = str(row.get("owner") or "")
        if owner not in allowed:
            return False
        if not _export_space_ok(principals, include_public, owner=owner,
                                space_id=row.get("space_id")):
            return False
        if diff is not None and not diff.keep(
            "stores", "account_memory_entries", row
        ):
            return False
        owners.add(owner)
        return True

    fh.write(b'"memory": {"entries": ')
    entries_count = _write_filtered_array(
        fh,
        _iter_snapshot_rows_existing(
            memory_db_path(),
            "account_memory_entries",
            _MEMORY_TABLES["account_memory_entries"],
        ),
        _memory_keep,
    )

    def _custody_keep(row):
        if str(row.get("owner") or "") not in allowed:
            return False
        return diff is None or diff.keep(
            "stores", "account_memory_custody", row
        )

    fh.write(b', "custody": ')
    custody_count = _write_filtered_array(
        fh,
        _iter_snapshot_rows(
            memory_db_path(),
            "account_memory_custody",
            _MEMORY_TABLES["account_memory_custody"],
        ),
        _custody_keep,
    )
    fh.write(b"}")

    # --- conversations：conversation_turns ---
    conv_owners = set()
    _conv_gate = _conversation_space_gate(principals, include_public)

    def _turn_keep(row):
        owner = _conversation_owner(
            str(row.get("principal_id") or ""), principals
        )
        if not owner:
            return False
        if not _conv_gate(row):
            return False
        if diff is not None and not diff.keep(
            "stores", "conversation_turns", row
        ):
            return False
        conv_owners.add(owner)
        return True

    fh.write(b', "conversations": {"turns": ')
    turns_count = _write_filtered_array(
        fh,
        _iter_snapshot_rows(
            get_conversation_store().db_path,
            "conversation_turns",
            _CONVERSATION_TABLES["conversation_turns"],
        ),
        _turn_keep,
    )
    fh.write(b"}")

    # --- kernel_memory：memory_entries ---
    def _kernel_keep(row):
        if include_public:
            return diff is None or diff.keep(
                "stores", "kernel_memory_entries", row
            )
        kernel_owner = _kernel_row_owner(row, principals)
        if not kernel_owner:
            return False
        if not _export_space_ok(principals, include_public,
                                owner=kernel_owner,
                                space_id=row.get("space_id")):
            return False
        return diff is None or diff.keep(
            "stores", "kernel_memory_entries", row
        )

    fh.write(b', "kernel_memory": {"entries": ')
    kernel_count = _write_filtered_array(
        fh,
        _iter_snapshot_rows_existing(
            _kernel_memory_db_path(),
            "memory_entries",
            _KERNEL_MEMORY_TABLES["memory_entries"],
        ),
        _kernel_keep,
    )
    fh.write(b"}")

    # --- personal_context：五表 ---
    def _profile_keep(table):
        def _keep(row):
            if not include_public and not _profile_row_owner(row, principals):
                return False
            return diff is None or diff.keep("stores", table, row)

        return _keep

    profile_counts = {}
    fh.write(b', "personal_context": {')
    first_table = True
    for table, columns in _PERSONAL_CONTEXT_TABLES.items():
        if first_table:
            first_table = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(table, ensure_ascii=False).encode("utf-8"))
        fh.write(b": ")
        profile_counts[table] = _write_filtered_array(
            fh,
            _iter_snapshot_rows(_personal_context_db_path(), table, columns),
            _profile_keep(table),
        )
    fh.write(b"}")

    return {
        "account_memory": {
            "db": "account_memory.sqlite3",
            "entries": entries_count,
            "custody": custody_count,
            "owners": sorted(owners),
        },
        "conversation": {
            "db": "conversation_store.db",
            "turns": turns_count,
            "principals": sorted(conv_owners),
        },
        "kernel_memory": {
            "db": "memory_store.db",
            "entries": kernel_count,
            "migrated": migration.get("entries", 0),
        },
        "personal_context": {
            "db": "personal_context.db",
            "tables": profile_counts,
        },
    }


# --------------------------------------------------------------------------- #
# 增量 / 差异导出（FULLMARKS 泄漏修复 Phase 1）
# --------------------------------------------------------------------------- #
#
# R1 每行一次全量导出：载荷随 turns/entries 增长而增长，全量导出是堆棘轮
# 的燃料。差异导出只带自上次全量快照以来新增/变化的行：
# * 判定用内容哈希（sha256 over canonical JSON），不用时间戳——时间戳会
#   受时钟回拨/NULL 值影响而漏行；哈希是精确判定；
# * 状态存在磁盘 SQLite（与 attempts DB 同目录），判定逐行走索引点查，
#   常驻内存不随行数增长；导出中见到的哈希先记临时库，封包成功后才
#   合并进状态（封包失败不污染状态）；
# * 恢复语义与全量完全一致：各恢复函数本来就是 INSERT OR IGNORE / 按内
#   容去重、永不覆盖——差异包恢复 = 全量包恢复的子集操作；原地改过的行
#   （同主键新内容）与全量重导行为相同（现场值保留），不因差异而变差；
# * 文件用 (mtime_ns, size) 判定（写出时边读边写，判定时文件尚未读完，
#   先读后判做不到；纳秒 mtime + 大小已足够精确）；
# * identity / credentials / models 三段量小，恒全量；
# * 周期全量：mode=auto 时，上次全量超过 24h 或已连出 10 个差异包，
#   强制回全量（差异链永不无限延长）。

#: 上次全量超过此时长，auto 模式强制回全量。
_DIFF_FULL_MAX_AGE_SECONDS = 24 * 3600
#: 连出这么多个差异包后，auto 模式强制回全量。
_DIFF_MAX_DIFFS_BEFORE_FULL = 10
_EXPORT_STATE_DB_ENV = "JARVIS_ACCOUNT_BACKUP_STATE_DB"


def _export_state_db_path() -> str:
    """差异导出状态库路径（与 attempts DB 同目录，不进备份包）。

    例外：attempts 路径是相对路径时（默认 ``data/account_backup.sqlite3``，
    相对进程 cwd），它不分实例——同仓多网关会共用一个 attempts 库，状态
    库若也跟它走就会串实例（某台的 diff 以另一台的全量为基线）。此时
    状态库改落数据目录（``JARVIS_DATA_DIR`` 优先），与实例同生共死。
    显式 ``JARVIS_ACCOUNT_BACKUP_STATE_DB`` 永远优先。
    """
    explicit = (os.environ.get(_EXPORT_STATE_DB_ENV) or "").strip()
    if explicit:
        return explicit
    attempts = _attempts_db_path()
    if os.path.isabs(attempts):
        parent = os.path.dirname(os.path.abspath(attempts))
    else:
        from src.common.engines import data_dir

        parent = str(data_dir())
    return os.path.join(parent, "account_backup_export_state.sqlite3")


def _export_state_connection() -> sqlite3.Connection:
    path = _export_state_db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(path, timeout=10)
    connection.executescript(
        "CREATE TABLE IF NOT EXISTS export_state ("
        " actor TEXT NOT NULL, scope TEXT NOT NULL,"
        " base_bundle_id TEXT NOT NULL, base_issued_at TEXT NOT NULL,"
        " base_manifest_digest TEXT NOT NULL DEFAULT '',"
        " diff_count INTEGER NOT NULL DEFAULT 0,"
        " updated_at TEXT NOT NULL DEFAULT '',"
        " PRIMARY KEY (actor, scope));"
        "CREATE TABLE IF NOT EXISTS export_row_hashes ("
        " actor TEXT NOT NULL, scope TEXT NOT NULL,"
        " section TEXT NOT NULL, tbl TEXT NOT NULL,"
        " row_hash TEXT NOT NULL,"
        " PRIMARY KEY (actor, scope, section, tbl, row_hash));"
        "CREATE TABLE IF NOT EXISTS export_file_state ("
        " actor TEXT NOT NULL, scope TEXT NOT NULL,"
        " rel TEXT NOT NULL, mtime_ns INTEGER NOT NULL, size INTEGER NOT NULL,"
        " PRIMARY KEY (actor, scope, rel));"
    )
    connection.commit()
    return connection


def _load_export_state(actor: str, scope: str) -> Optional[Dict[str, Any]]:
    """读 (actor, scope) 的上次全量基准；没有返回 None（须先出全量）。"""
    with _export_state_connection() as connection:
        row = connection.execute(
            "SELECT base_bundle_id, base_issued_at, base_manifest_digest,"
            " diff_count, updated_at FROM export_state"
            " WHERE actor = ? AND scope = ?",
            (actor, scope),
        ).fetchone()
    if not row:
        return None
    return {
        "base_bundle_id": str(row[0] or ""),
        "base_issued_at": str(row[1] or ""),
        "base_manifest_digest": str(row[2] or ""),
        "diff_count": int(row[3] or 0),
        "updated_at": str(row[4] or ""),
    }


def _state_age_seconds(state: Dict[str, Any]) -> float:
    """基准距今秒数；时间戳解析失败按过期处理（宁可多出全量，不漏行）。"""
    from datetime import datetime, timezone

    try:
        stamp = datetime.fromisoformat(str(state.get("updated_at") or ""))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - stamp).total_seconds()
    except (ValueError, TypeError):
        return float(_DIFF_FULL_MAX_AGE_SECONDS + 1)


def _row_hash(row: Dict[str, Any]) -> str:
    """一行内容的规范哈希（sort_keys + default=str，与写出序列化一致）。"""
    canonical = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _manifest_digest(manifest: Dict[str, Any]) -> str:
    """清单的规范哈希（差异包与基准全量的链接凭证之一）。"""
    canonical = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, default=str
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class _DiffFilter:
    """差异判定 + 见到行记录（磁盘临时库，常驻内存与行数无关）。

    ``keep`` 对全量恒真（只记录）；对差异包查基准状态库——哈希已在
    基准里即未变（跳过），否则记录进临时库并放行。``keep_file`` 同理，
    用 (mtime_ns, size) 判定。``finish`` 在封包成功后才把临时库合并
    进状态库（全量替换、差异追加）；导出中途失败时调用方调 ``discard``，
    状态不受污染。
    """

    def __init__(self, *, actor: str, scope: str, is_full: bool) -> None:
        self.actor = actor
        self.scope = scope
        self.is_full = is_full
        self._state = _export_state_connection()
        self._tmpdir = tempfile.TemporaryDirectory(prefix="jarvis_backup_diff_")
        self._seen = connect_sqlite(
            os.path.join(self._tmpdir.name, "seen.sqlite3"))
        self._seen.execute(
            "CREATE TABLE seen_hashes (section TEXT, tbl TEXT, row_hash TEXT)"
        )
        self._seen.execute(
            "CREATE TABLE seen_files (rel TEXT, mtime_ns INTEGER, size INTEGER)"
        )
        self._seen.commit()
        self.included: Dict[str, int] = {}
        self.unchanged: Dict[str, int] = {}

    def keep(self, section: str, tbl: str, row: Dict[str, Any]) -> bool:
        digest = _row_hash(row)
        if self.is_full:
            self._seen.execute(
                "INSERT INTO seen_hashes VALUES (?, ?, ?)",
                (section, tbl, digest),
            )
            self.included[section] = self.included.get(section, 0) + 1
            return True
        hit = self._state.execute(
            "SELECT 1 FROM export_row_hashes WHERE actor = ? AND scope = ?"
            " AND section = ? AND tbl = ? AND row_hash = ? LIMIT 1",
            (self.actor, self.scope, section, tbl, digest),
        ).fetchone()
        if hit is not None:
            self.unchanged[section] = self.unchanged.get(section, 0) + 1
            return False
        self._seen.execute(
            "INSERT INTO seen_hashes VALUES (?, ?, ?)",
            (section, tbl, digest),
        )
        self.included[section] = self.included.get(section, 0) + 1
        return True

    def keep_file(self, rel: str, mtime_ns: int, size: int) -> bool:
        if self.is_full:
            self._seen.execute(
                "INSERT INTO seen_files VALUES (?, ?, ?)",
                (rel, mtime_ns, size),
            )
            self.included["files"] = self.included.get("files", 0) + 1
            return True
        hit = self._state.execute(
            "SELECT 1 FROM export_file_state WHERE actor = ? AND scope = ?"
            " AND rel = ? AND mtime_ns = ? AND size = ? LIMIT 1",
            (self.actor, self.scope, rel, mtime_ns, size),
        ).fetchone()
        if hit is not None:
            self.unchanged["files"] = self.unchanged.get("files", 0) + 1
            return False
        self._seen.execute(
            "INSERT INTO seen_files VALUES (?, ?, ?)",
            (rel, mtime_ns, size),
        )
        self.included["files"] = self.included.get("files", 0) + 1
        return True

    def finish(
        self, *, kind: str, bundle_id: str, manifest_digest: str,
        issued_at: str,
    ) -> None:
        """封包成功后把临时库合并进状态库（分批读，内存有界）。"""
        try:
            if kind == "full":
                self._state.execute(
                    "DELETE FROM export_row_hashes"
                    " WHERE actor = ? AND scope = ?",
                    (self.actor, self.scope),
                )
                self._state.execute(
                    "DELETE FROM export_file_state"
                    " WHERE actor = ? AND scope = ?",
                    (self.actor, self.scope),
                )
            cursor = self._seen.execute(
                "SELECT section, tbl, row_hash FROM seen_hashes"
            )
            while True:
                batch = cursor.fetchmany(1000)
                if not batch:
                    break
                self._state.executemany(
                    "INSERT OR IGNORE INTO export_row_hashes"
                    " (actor, scope, section, tbl, row_hash)"
                    " VALUES (?, ?, ?, ?, ?)",
                    [
                        (self.actor, self.scope, s, t, h)
                        for (s, t, h) in batch
                    ],
                )
            cursor = self._seen.execute(
                "SELECT rel, mtime_ns, size FROM seen_files"
            )
            while True:
                batch = cursor.fetchmany(1000)
                if not batch:
                    break
                self._state.executemany(
                    "INSERT OR REPLACE INTO export_file_state"
                    " (actor, scope, rel, mtime_ns, size)"
                    " VALUES (?, ?, ?, ?, ?)",
                    [
                        (self.actor, self.scope, rel, mtime_ns, size)
                        for (rel, mtime_ns, size) in batch
                    ],
                )
            if kind == "full":
                self._state.execute(
                    "INSERT INTO export_state"
                    " (actor, scope, base_bundle_id, base_issued_at,"
                    " base_manifest_digest, diff_count, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, 0, ?)"
                    " ON CONFLICT(actor, scope) DO UPDATE SET"
                    " base_bundle_id = excluded.base_bundle_id,"
                    " base_issued_at = excluded.base_issued_at,"
                    " base_manifest_digest = excluded.base_manifest_digest,"
                    " diff_count = 0, updated_at = excluded.updated_at",
                    (
                        self.actor, self.scope, bundle_id, issued_at,
                        manifest_digest, issued_at,
                    ),
                )
            else:
                self._state.execute(
                    "UPDATE export_state SET diff_count = diff_count + 1,"
                    " updated_at = ? WHERE actor = ? AND scope = ?",
                    (issued_at, self.actor, self.scope),
                )
            self._state.commit()
        finally:
            self.discard()

    def discard(self) -> None:
        """丢弃临时库与状态连接（导出失败时调用，状态不受污染）。"""
        try:
            self._seen.close()
        except Exception:  # noqa: BLE001 - 清理失败不阻断主流程
            pass
        try:
            self._state.close()
        except Exception:  # noqa: BLE001 - 清理失败不阻断主流程
            pass
        try:
            self._tmpdir.cleanup()
        except Exception:  # noqa: BLE001 - 清理失败不阻断主流程
            pass


# --------------------------------------------------------------------------- #
# 导出
# --------------------------------------------------------------------------- #

def _collect_files(
    *,
    principals: Sequence[str],
    include_public: bool,
) -> Tuple[List[Dict[str, Any]], int, List[str]]:
    """收集工作区产物；返回 ``(entries, total_bytes, skipped)``。

    成员导出时 ``include_public=False``：公共文件与别人的产物都不带走。
    """
    from src.ai.workspace import workspace_root
    from src.backup.backup_manager import (
        _is_sqlite_file,
        _is_sqlite_sidecar,
        _read_sqlite_snapshot,
    )
    from src.upgrade.backups import is_protected_state_file

    root = workspace_root()
    index = _artifact_owner_index()
    goal_index = {} if include_public else _artifact_goal_index()
    allowed = set(principals)
    entries: List[Dict[str, Any]] = []
    skipped: List[str] = []
    total = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name for name in dirnames
            if name not in (".git", "__pycache__", "node_modules")
        ]
        for name in filenames:
            absolute = os.path.join(dirpath, name)
            rel = _normalise_rel(os.path.relpath(absolute, root))
            if rel in _WORKSPACE_STATE_FILES:
                # 员工/目标有结构化分区；记忆/备份尝试计数由各自恢复逻辑负责。
                continue
            if ".bak-identity-backfill-" in name:
                # 身份回填的运行时快照，不是用户产物；随包会把源机
                # 绝对路径带到新机（routes-diff 路径扫描实证）。
                continue
            if is_protected_state_file(rel):
                # 用户可能把工作区指到数据目录；密钥/凭据/DPAPI 包裹副本
                # （含迁移临时文件和换机改名副本）一律不进备份包。
                continue
            if _is_sqlite_sidecar(Path(absolute)):
                # -wal/-shm 是**本机**的连接状态，随包走会把旧页面带到新机，
                # 覆盖掉对主库的修正；主库本身用 VACUUM INTO 取一致快照。
                continue
            owners = set(index.get(rel, set()))
            if not include_public:
                if not owners or not (owners & allowed):
                    continue
                if not _files_space_ok(principals, include_public, owners,
                                       goal_index.get(rel)):
                    continue
            try:
                stat = os.stat(absolute)
            except OSError:
                skipped.append(rel)
                continue
            if stat.st_size > MAX_FILE_BYTES:
                skipped.append(rel)
                continue
            if total + stat.st_size > MAX_PAYLOAD_BYTES:
                raise _account_error(
                    413, "ACCOUNT_BACKUP_TOO_LARGE", "备份内容过大，无法一次导出"
                )
            try:
                if _is_sqlite_file(Path(absolute)):
                    # 运行中的 SQLite 不能按字节直拷：主库可能还没 checkpoint，
                    # 把它拷走等于一份撕裂/偏旧的快照。VACUUM INTO 拿一致副本。
                    raw = _read_sqlite_snapshot(Path(absolute))
                else:
                    raw = read_bounded_bytes(
                        absolute, MAX_PAYLOAD_BYTES - total)
            except (OSError, sqlite3.Error):
                skipped.append(rel)
                continue
            entries.append(
                {
                    "path": rel,
                    "size": len(raw),
                    "content": _b64(raw),
                    # 归属（工件索引里的 owner）：合并导入时按它过滤——只写导入人
                    # 自己的文件。旧包没有这个字段，合并导入时按“导出端已过滤”
                    # 处理（见 _restore_files）。
                    "owners": sorted(owners),
                }
            )
            total += len(raw)
    return entries, total, skipped


def _stream_files_value(fh, *, principals, include_public, diff=None):
    """流式写 files 小节的 JSON 值（JSON 数组）到已打开的二进制句柄。

    与 ``_collect_files`` 同款过滤/上限/跳过口径，差别只在物化方式：
    每文件边读边 base64 写出（sqlite 先 VACUUM 到临时快照再分块读），
    不再把整文件读成 bytes、也不再攒 entries 清单。写出字节与
    ``json.dumps(_collect_files(...) 的 entries)`` 完全一致（同一元素
    顺序、同一分隔符、同一 default=str）。返回 ``(count, total_bytes, skipped)``。

    ``diff`` 给定时：未变的文件（mtime_ns + 大小与基准一致）不写出，
    不计入 total。
    """
    from src.ai.workspace import workspace_root
    from src.backup.backup_manager import (
        _is_sqlite_file,
        _is_sqlite_sidecar,
        vacuum_into,
    )
    from src.upgrade.backups import is_protected_state_file

    root = workspace_root()
    index = _artifact_owner_index()
    goal_index = {} if include_public else _artifact_goal_index()
    allowed = set(principals)
    skipped: List[str] = []
    total = 0
    count = 0
    fh.write(b"[")
    first = True
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name for name in dirnames
            if name not in (".git", "__pycache__", "node_modules")
        ]
        for name in filenames:
            absolute = os.path.join(dirpath, name)
            rel = _normalise_rel(os.path.relpath(absolute, root))
            if rel in _WORKSPACE_STATE_FILES:
                continue
            if ".bak-identity-backfill-" in name:
                # 身份回填的运行时快照，不是用户产物；随包会把源机
                # 绝对路径带到新机（routes-diff 路径扫描实证）。
                continue
            if is_protected_state_file(rel):
                continue
            if _is_sqlite_sidecar(Path(absolute)):
                continue
            owners = set(index.get(rel, set()))
            if not include_public:
                if not owners or not (owners & allowed):
                    continue
                if not _files_space_ok(principals, include_public, owners,
                                       goal_index.get(rel)):
                    continue
            try:
                stat = os.stat(absolute)
            except OSError:
                skipped.append(rel)
                continue
            if stat.st_size > MAX_FILE_BYTES:
                skipped.append(rel)
                continue
            if diff is not None and not diff.keep_file(
                rel, stat.st_mtime_ns, stat.st_size
            ):
                continue
            if total + stat.st_size > MAX_PAYLOAD_BYTES:
                raise _account_error(
                    413, "ACCOUNT_BACKUP_TOO_LARGE", "备份内容过大，无法一次导出"
                )
            # 先确定数据源与内容字节数（sqlite 先 VACUUM 到临时快照）。
            snap_tmp = None
            try:
                if _is_sqlite_file(Path(absolute)):
                    snap_tmp = tempfile.TemporaryDirectory(
                        prefix="jarvis_backup_snapshot_"
                    )
                    snap_path = os.path.join(snap_tmp.name, "snapshot.db")
                    vacuum_into(str(absolute), snap_path, allow_writer_fallback=True)
                    data_size = os.path.getsize(snap_path)
                    data_iter = _iter_file_chunks(snap_path)
                else:
                    data_size = stat.st_size
                    data_iter = _iter_file_chunks(absolute)
            except (OSError, sqlite3.Error):
                if snap_tmp is not None:
                    snap_tmp.cleanup()
                skipped.append(rel)
                continue
            if first:
                first = False
            else:
                fh.write(b", ")
            fh.write(b"{")
            fh.write(json.dumps("path", ensure_ascii=False).encode("utf-8"))
            fh.write(b": ")
            fh.write(json.dumps(rel, ensure_ascii=False).encode("utf-8"))
            fh.write(b", ")
            fh.write(json.dumps("size", ensure_ascii=False).encode("utf-8"))
            fh.write(b": ")
            fh.write(str(data_size).encode("ascii"))
            fh.write(b", ")
            fh.write(json.dumps("content", ensure_ascii=False).encode("utf-8"))
            fh.write(b": ")
            fh.write(b'"')
            try:
                _write_b64_stream(fh, data_iter)
            finally:
                if snap_tmp is not None:
                    snap_tmp.cleanup()
            fh.write(b'"')
            fh.write(b", ")
            fh.write(json.dumps("owners", ensure_ascii=False).encode("utf-8"))
            fh.write(b": ")
            fh.write(
                json.dumps(sorted(owners), ensure_ascii=False).encode("utf-8")
            )
            fh.write(b"}")
            total += data_size
            count += 1
    fh.write(b"]")
    return count, total, skipped


def _stream_employees_value(fh, principals, include_public, *, legacy_owner=None, diff=None):
    """流式写 employees 小节的 JSON 值（JSON 数组）到已打开的二进制句柄。

    与 ``_collect_employees`` 同款过滤口径；源记录仍来自 EmployeeStore
    （员工数小），但写出是逐条流式，不再对整段做 ``json.dumps``。
    返回条数。``diff`` 给定时只写出变化的记录。
    """
    records = _collect_employees(
        principals, include_public, legacy_owner=legacy_owner
    )
    fh.write(b"[")
    first = True
    written = 0
    for record in records:
        if diff is not None and not diff.keep("employees", "employees", record):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(record, ensure_ascii=False, default=str).encode("utf-8"))
        written += 1
    fh.write(b"]")
    return written


def _stream_goals_value(fh, principals, include_public, *, legacy_owner=None, diff=None):
    """流式写 goals 小节的 JSON 值（JSON 对象）到已打开的二进制句柄。

    与 ``_collect_goals`` 同款过滤口径；源记录仍来自目标库 JSON 文件
    （目标数小），但写出是逐条流式，不再攒 selected_goals dict 再整段
    ``json.dumps``。返回 ``(count, manifest)``。``diff`` 给定时只写出
    变化的目标（哈希含 goal_id）。
    """
    allowed = set(principals)
    legacy = legacy_owner if legacy_owner in allowed else None
    goals_doc = _read_json_store(_goals_store_path(), label="目标库")
    fh.write(b"{")
    first = True
    count = 0
    for goal_id, record in goals_doc.items():
        if not isinstance(record, dict):
            continue
        owner = str(record.get("owner_account_id") or "")
        if (include_public or owner in allowed
                or (not owner and legacy is not None)) and _export_space_ok(
                    principals, include_public, goal=record,
                    owner=owner or legacy or ""):
            if diff is not None and not diff.keep(
                "goals", "goals", {"goal_id": goal_id, "record": record}
            ):
                continue
            if first:
                first = False
            else:
                fh.write(b", ")
            fh.write(json.dumps(goal_id, ensure_ascii=False).encode("utf-8"))
            fh.write(b": ")
            fh.write(
                json.dumps(record, ensure_ascii=False, default=str).encode("utf-8")
            )
            count += 1
    fh.write(b"}")
    return count, {"count": count}


def _stream_knowledge_value(fh, principals, include_public, *, diff=None):
    """流式写 knowledge 小节的 JSON 值到已打开的二进制句柄。

    与 ``_collect_knowledge`` 同款过滤/摘要口径；向量与哈希均分块读、
    逐条写出，摘要随写随算，不再攒 vectors/hashes 清单。写出用插入顺序
    （与 ``_write_payload_item`` 的 ``json.dumps`` 一致），摘要按
    ``sort_keys=True`` 另行序列化（与旧版 digest 口径一致）。返回 manifest。

    ``diff`` 给定时：摘要只覆盖本包实际带走的向量；``document_ids`` 按
    归属范围内的全部向量收集（哈希段按文档跟走，不因向量未变而丢新哈希）。
    """
    allowed = set(principals)
    digest = hashlib.sha256()
    document_ids = set()
    included_document_ids = set()
    vectors_count = 0
    fh.write(b'{"vectors": [')
    first = True
    for chunk in _iter_snapshot_rows(
        _knowledge_db_path(), "knowledge_vectors",
        _KNOWLEDGE_TABLES["knowledge_vectors"],
    ):
        for row in chunk:
            metadata: dict[str, Any] = {}
            raw_metadata = row.get("metadata")
            if isinstance(raw_metadata, str) and raw_metadata:
                try:
                    parsed = json.loads(raw_metadata)
                    if isinstance(parsed, dict):
                        metadata = parsed
                except ValueError:
                    metadata = {}
            owner = str(metadata.get("owner_account_id") or "")
            if not include_public and owner not in allowed:
                continue
            if not _export_space_ok(principals, include_public, owner=owner,
                                    space_id=metadata.get("space_id")):
                continue
            document_id = str(metadata.get("document_id") or "")
            if not document_id:
                from ..knowledge.vector_store import _document_id_of

                document_id = _document_id_of(
                    str(row.get("doc_id") or ""), metadata
                )
            if document_id:
                document_ids.add(document_id)
            if diff is not None and not diff.keep(
                "knowledge", "knowledge_vectors", row
            ):
                continue
            if document_id:
                included_document_ids.add(document_id)
            if first:
                first = False
                digest.update(b"[")
            else:
                fh.write(b", ")
                digest.update(b", ")
            row_json = json.dumps(
                row, ensure_ascii=False, default=str
            ).encode("utf-8")
            fh.write(row_json)
            digest.update(
                json.dumps(row, ensure_ascii=False, sort_keys=True).encode("utf-8")
            )
            vectors_count += 1
    if vectors_count:
        digest.update(b"]")
    else:
        digest.update(b"[]")
    fh.write(b'], "hashes": [')
    hashes_count = 0
    first = True
    for chunk in _iter_snapshot_rows(
        _knowledge_db_path(), "knowledge_document_hashes",
        _KNOWLEDGE_TABLES["knowledge_document_hashes"],
    ):
        for row in chunk:
            if str(row.get("document_id") or "") not in document_ids:
                continue
            if diff is not None and not diff.keep(
                "knowledge", "knowledge_document_hashes", row
            ):
                continue
            if first:
                first = False
            else:
                fh.write(b", ")
            fh.write(
                json.dumps(row, ensure_ascii=False, default=str).encode("utf-8")
            )
            hashes_count += 1
            included_document_ids.add(str(row.get("document_id") or ""))
    fh.write(b"]}")
    return {
        "documents": len(included_document_ids),
        "chunks": vectors_count,
        "digest": digest.hexdigest(),
    }


def _iter_existing_rows(db_path, table, columns):
    """按库里实际存在的列逐行产出快照行（流式版 ``_snapshot_existing_columns``）。

    缺列以空串补齐（与整表版一致）；缺表/缺列时不产行。每次产一行 dict。
    """
    existing = _existing_columns(db_path, table)
    if not existing:
        return
    wanted = tuple(column for column in columns if column in existing)
    if not wanted:
        return
    for chunk in _iter_snapshot_rows(db_path, table, wanted):
        for row in chunk:
            for column in columns:
                row.setdefault(column, "")
            yield row


def _stream_workbench_value(fh, principals, include_public, *, diff=None):
    """流式写 workbench 小节的 JSON 值到已打开的二进制句柄。

    与 ``_collect_workbench`` 同款过滤/头像口径；各表分块读、逐条写出，
    头像文件边读边 base64，不再攒整表清单。返回 manifest。
    ``diff`` 给定时只写出变化的行；``chat_ids`` 按归属范围内的全部群聊
    收集（成员段按群聊跟走，不因群聊未变而丢新成员）。
    """
    allowed = set(principals)
    path = _workbench_db_path()
    # 群聊成员预读（小表）：群聊 Space 门按群内员工绑定判定，
    # 与 _collect_workbench 同口径（backend-five25）。
    chat_bot_ids = {}
    for row in _iter_existing_rows(
            path, "group_chat_members",
            _WORKBENCH_TABLES["group_chat_members"]):
        chat_bot_ids.setdefault(str(row.get("chat_id") or ""), []).append(
            row.get("bot_id"))

    def _owned_rows(table):
        for row in _iter_existing_rows(path, table, _WORKBENCH_TABLES[table]):
            if not (include_public
                    or str(row.get("owner") or "") in allowed):
                continue
            if table == "bots" and not _export_space_ok(
                    principals, include_public,
                    owner=str(row.get("owner") or ""),
                    agent_ids=(row.get("id"),)):
                continue
            if table == "bot_groups" and not _export_space_ok(
                    principals, include_public,
                    owner=str(row.get("owner") or ""),
                    group_id=str(row.get("id") or "")):
                continue
            if table == "group_chats" and not _export_space_ok(
                    principals, include_public,
                    owner=str(row.get("owner") or ""),
                    agent_ids=tuple(chat_bot_ids.get(
                        str(row.get("id") or ""), ()))):
                continue
            yield row

    fh.write(b'{"groups": [')
    groups_count = 0
    first = True
    for row in _owned_rows("bot_groups"):
        if diff is not None and not diff.keep("workbench", "bot_groups", row):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        groups_count += 1
    fh.write(b'], "bots": [')
    bots_count = 0
    bots_with_avatar = []
    first = True
    for row in _owned_rows("bots"):
        if diff is not None and not diff.keep("workbench", "bots", row):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        bots_count += 1
        if str(row.get("avatar_url") or ""):
            bots_with_avatar.append(row)
    fh.write(b'], "group_chats": [')
    chats_count = 0
    chat_ids = set()
    first = True
    for row in _owned_rows("group_chats"):
        chat_ids.add(str(row.get("id") or ""))
        if diff is not None and not diff.keep("workbench", "group_chats", row):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        chats_count += 1
    fh.write(b'], "group_chat_members": [')
    members_count = 0
    first = True
    for row in _iter_existing_rows(
        path, "group_chat_members", _WORKBENCH_TABLES["group_chat_members"]
    ):
        if str(row.get("chat_id") or "") not in chat_ids:
            continue
        if diff is not None and not diff.keep(
            "workbench", "group_chat_members", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        members_count += 1
    fh.write(b'], "jarvis_routines": [')
    routines_count = 0
    first = True
    for row in _owned_rows("jarvis_routines"):
        if diff is not None and not diff.keep(
            "workbench", "jarvis_routines", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        routines_count += 1
    fh.write(b'], "avatars": [')
    avatars_count = 0
    avatars_skipped = 0
    if bots_with_avatar:
        from ..workbench.store import (
            AVATAR_FORMATS,
            MAX_AVATAR_BYTES,
            _safe_avatar_stem,
        )

        avatar_dir = Path(path).parent / "avatars"
        first = True
        for row in bots_with_avatar:
            bot_id = str(row.get("id") or "")
            avatar_file = None
            if bot_id and avatar_dir.is_dir():
                stem = _safe_avatar_stem(bot_id)
                for extension in AVATAR_FORMATS:
                    candidate = avatar_dir / f"{stem}.{extension}"
                    if candidate.is_file():
                        avatar_file = candidate
                        break
            if avatar_file is None:
                avatars_skipped += 1
                continue
            try:
                raw = read_bounded_bytes(avatar_file, MAX_AVATAR_BYTES)
            except OSError:
                avatars_skipped += 1
                continue
            if len(raw) > MAX_AVATAR_BYTES:
                avatars_skipped += 1
                continue
            # 单张头像 ≤2MB（MAX_AVATAR_BYTES），读满后写出、不攒清单：
            # 攒清单才是内存问题，单张读满与旧版行为一致、不会写残。
            if first:
                first = False
            else:
                fh.write(b", ")
            fh.write(
                json.dumps(
                    {
                        "bot_id": bot_id,
                        "extension": avatar_file.suffix.lstrip(".").lower(),
                        "content": _b64(raw),
                    },
                    ensure_ascii=False,
                ).encode("utf-8")
            )
            avatars_count += 1
    fh.write(b"]}")
    return {
        "groups": groups_count,
        "bots": bots_count,
        "group_chats": chats_count,
        "avatars": avatars_count,
        "avatars_skipped": avatars_skipped,
    }


def _stream_knowledge_enterprise_value(fh, principals, include_public, *, diff=None):
    """流式写 knowledge_enterprise 小节的 JSON 值到已打开的二进制句柄。

    与 ``_collect_knowledge_enterprise`` 同款过滤/口径。两遍读：第一遍
    只收文档 ID 与记忆 ID 集（小集合）；第二遍按 JSON 顺序流式写出各子段，
    文件字节随版本写出时收集。子段间 ID 关联与旧版一致，不再攒整表清单。
    返回 manifest。``diff`` 给定时：第一遍 ID 集仍按归属范围全收（关联
    不丢），第二遍逐行过哈希判定；文件只跟本包实际带走的版本走。
    """
    allowed = set(principals)
    kb_path = _kb_enterprise_db_path()
    memory_path = _kb_memory_db_path()
    # 第一遍：只收 ID 集（文档 ID、被引分类 ID、记忆 ID）。
    document_ids = set()
    referenced_category_ids = set()
    for row in _iter_existing_rows(
        kb_path, "kb_documents", _KB_ENTERPRISE_TABLES["kb_documents"]
    ):
        if not include_public and str(row.get("owner") or "") not in allowed:
            continue
        if not _export_space_ok(principals, include_public,
                                owner=str(row.get("owner") or ""),
                                space_id=row.get("space_id")):
            continue
        document_ids.add(str(row.get("id") or ""))
        category_id = str(row.get("category_id") or "")
        if category_id:
            referenced_category_ids.add(category_id)
    memory_ids = set()
    for row in _iter_existing_rows(
        memory_path, "lt_memories", _KB_MEMORY_TABLES["lt_memories"]
    ):
        if not include_public and str(row.get("owner") or "") not in allowed:
            continue
        if not _export_space_ok(principals, include_public,
                                owner=str(row.get("owner") or ""),
                                space_id=row.get("space_id"),
                                agent_ids=(row.get("employee_id"),)):
            continue
        memory_ids.add(str(row.get("id") or ""))
    # 第二遍：按 JSON 键顺序流式写出。
    fh.write(b'{"categories": [')
    categories_count = 0
    first = True
    for row in _iter_existing_rows(
        kb_path, "kb_categories", _KB_ENTERPRISE_TABLES["kb_categories"]
    ):
        if not (
            include_public
            or row.get("system")
            or str(row.get("created_by") or "") in allowed
            or str(row.get("id") or "") in referenced_category_ids
        ):
            continue
        if not row.get("system") and not _export_space_ok(
                principals, include_public,
                owner=str(row.get("created_by") or ""),
                space_id=row.get("space_id")):
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "kb_categories", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        categories_count += 1
    fh.write(b'], "documents": [')
    documents_count = 0
    first = True
    for row in _iter_existing_rows(
        kb_path, "kb_documents", _KB_ENTERPRISE_TABLES["kb_documents"]
    ):
        if not include_public and str(row.get("owner") or "") not in allowed:
            continue
        if not _export_space_ok(principals, include_public,
                                owner=str(row.get("owner") or ""),
                                space_id=row.get("space_id")):
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "kb_documents", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        documents_count += 1
    fh.write(b'], "versions": [')
    versions_count = 0
    # 只记 (version_id, file_path)：整行 dict 含 extracted_text，全攒下来
    # 是无界清单（泄漏修复：文件段只用这两列重读文件字节）。
    version_files: list[tuple[str, str]] = []
    first = True
    for row in _iter_existing_rows(
        kb_path, "kb_document_versions",
        _KB_ENTERPRISE_TABLES["kb_document_versions"],
    ):
        if str(row.get("document_id") or "") not in document_ids:
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "kb_document_versions", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        versions_count += 1
        version_files.append(
            (str(row.get("id") or ""), str(row.get("file_path") or ""))
        )
    fh.write(b'], "chunks": [')
    chunks_count = 0
    first = True
    for row in _iter_existing_rows(
        kb_path, "kb_chunks", _KB_ENTERPRISE_TABLES["kb_chunks"]
    ):
        if str(row.get("document_id") or "") not in document_ids:
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "kb_chunks", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        chunks_count += 1
    fh.write(b'], "memories": [')
    memories_count = 0
    first = True
    for row in _iter_existing_rows(
        memory_path, "lt_memories", _KB_MEMORY_TABLES["lt_memories"]
    ):
        if not include_public and str(row.get("owner") or "") not in allowed:
            continue
        if not _export_space_ok(principals, include_public,
                                owner=str(row.get("owner") or ""),
                                space_id=row.get("space_id"),
                                agent_ids=(row.get("employee_id"),)):
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "lt_memories", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
        memories_count += 1
    fh.write(b'], "memory_revisions": [')
    first = True
    for row in _iter_existing_rows(
        memory_path, "lt_memory_revisions",
        _KB_MEMORY_TABLES["lt_memory_revisions"],
    ):
        if str(row.get("memory_id") or "") not in memory_ids:
            continue
        if diff is not None and not diff.keep(
            "knowledge_enterprise", "lt_memory_revisions", row
        ):
            continue
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(json.dumps(row, ensure_ascii=False, default=str).encode("utf-8"))
    # 文件：随版本收集的 file_path 逐个解析、读字节、base64 写出。
    from ..ai.knowledge.store import knowledge_files_dir

    files_root = knowledge_files_dir()
    file_rels: dict[str, str] = {}
    files_skipped = 0
    fh.write(b'], "files": [')
    files_count = 0
    first = True
    for version_id, raw_path in version_files:
        if not raw_path:
            continue
        try:
            rel = Path(raw_path).expanduser().resolve().relative_to(files_root)
        except (OSError, ValueError):
            files_skipped += 1
            continue
        rel_text = rel.as_posix()
        file_rels[version_id] = rel_text
        source_file = files_root / rel
        try:
            size = source_file.stat().st_size
        except OSError:
            files_skipped += 1
            continue
        if size > MAX_FILE_BYTES:
            files_skipped += 1
            continue
        entry_start = fh.tell()
        was_first = first
        if first:
            first = False
        else:
            fh.write(b", ")
        fh.write(b"{")
        fh.write(json.dumps("version_id", ensure_ascii=False).encode("utf-8"))
        fh.write(b": ")
        fh.write(
            json.dumps(version_id, ensure_ascii=False).encode("utf-8")
        )
        fh.write(b", ")
        fh.write(json.dumps("rel", ensure_ascii=False).encode("utf-8"))
        fh.write(b": ")
        fh.write(json.dumps(rel_text, ensure_ascii=False).encode("utf-8"))
        fh.write(b", ")
        fh.write(json.dumps("content", ensure_ascii=False).encode("utf-8"))
        fh.write(b": ")
        fh.write(b'"')
        try:
            _write_b64_stream(fh, _iter_file_chunks(source_file))
        except OSError:
            # 读一半失败：截断回滚本条（分隔符与残 base64 一并抹掉），
            # 计入 skipped；file_rels 仍按旧版口径保留（rel 已解析）。
            fh.truncate(entry_start)
            fh.seek(entry_start)
            files_skipped += 1
            first = was_first
            continue
        fh.write(b'"')
        fh.write(b"}")
        files_count += 1
    fh.write(b'], "file_rels": ')
    fh.write(json.dumps(file_rels, ensure_ascii=False, default=str).encode("utf-8"))
    fh.write(b"}")
    return {
        "categories": categories_count,
        "documents": documents_count,
        "versions": versions_count,
        "chunks": chunks_count,
        "memories": memories_count,
        "files": files_count,
        "files_skipped": files_skipped,
    }


def export_bundle(
    *,
    actor: str,
    scope: str,
    passphrase: str,
    subtree: Sequence[str],
    is_root: bool,
    remote_source: bool = False,
    stream_response_to: str | None = None,
    mode: str = "auto",
    sealed_bundle_to: str | None = None,
) -> dict[str, Any] | str:
    """导出加密凭据包。返回前端契约 ``{bundle, scope, exported_at, members...}``。

    **备份里不带任何模型 Key**（2026-11-15 起的规矩）：模型配置只带提供方/
    模型名等元数据，``api_key_enc`` 在导出时去掉，模型主密钥与口令保险箱永
    不入包。换机后 Key 到「设置 → 模型与 Key」重新填一次。

    导出全局串行（``_EXPORT_LOCK``，R4 RSS 修复）：单次导出瞬时峰值约
    289MB，两个导出并发时峰值叠加、arena 滞留致 RSS 持续爬升直至 OOM。

    ``stream_response_to`` 给定时：整包响应 JSON 流式写进该路径并返回
    路径（不再返回 dict、不再物化 base64 回串），供端点流式回传；
    不给时行为与现版完全一致（返回 dict，供 ``create_snapshot`` 等
    进程内调用方用）。

    ``mode``：``auto``（默认：有未过期基准时出差异包，否则全量）、
    ``full``（强制全量）、``diff``（差异包，无基准时回落全量）。
    ``sealed_bundle_to`` 给定时：密封包直接流式写进该路径文件，返回
    不含 base64 回串的轻量 dict（供 ``create_snapshot`` 用，峰值与
    流式响应路径相当）；与 ``stream_response_to`` 互斥。

    每次导出后（成功或失败）都调 ``release_export_memory`` 回收堆顶：
    导出是堆棘轮的燃料，收尾必须跟每一次导出走，不只跟成功走。
    """
    from .export_pool import release_export_memory

    try:
        with _EXPORT_LOCK:
            result = _export_bundle_locked(
                actor=actor,
                scope=scope,
                passphrase=passphrase,
                subtree=subtree,
                is_root=is_root,
                remote_source=remote_source,
                stream_response_to=stream_response_to,
                mode=mode,
                sealed_bundle_to=sealed_bundle_to,
            )
        # FULLMARKS Phase 4：导出完成是关键事件，必须有结构化事件。
        try:
            from ..logging_config import log_event

            log_event(
                logger, "export.completed",
                f"导出完成：scope={scope} mode={mode} actor={actor}",
                scope=str(scope), mode=str(mode), actor=str(actor),
            )
        except Exception:  # noqa: BLE001 - 事件失败不掩盖导出成功
            pass
        return result
    except Exception as exc:
        # FULLMARKS Phase 4：导出失败是关键事件，必须有结构化事件。
        try:
            from ..logging_config import log_event

            log_event(
                logger, "export.failed",
                f"导出失败：scope={scope} mode={mode}：{exc}",
                level=logging.ERROR,
                scope=str(scope), mode=str(mode), actor=str(actor),
                error=str(exc),
            )
        except Exception:  # noqa: BLE001 - 事件失败不掩盖原错
            pass
        raise
    finally:
        release_export_memory()


def _export_bundle_locked(
    *,
    actor: str,
    scope: str,
    passphrase: str,
    subtree: Sequence[str],
    is_root: bool,
    remote_source: bool = False,
    stream_response_to: str | None = None,
    mode: str = "auto",
    sealed_bundle_to: str | None = None,
) -> dict[str, Any] | str:
    """导出加密凭据包（锁内实现；见 ``export_bundle``）。"""
    manager = get_identity_manager()
    wanted = str(scope or "").strip().lower()
    if wanted not in ("all", "self"):
        raise _account_error(400, "ACCOUNT_SCOPE_INVALID", "导出范围无效")
    if wanted == "all" and not is_root:
        # 可见但无权：403 + 中性文案；真实原因（越权导出整棵树）只进审计。
        manager.record_event(
            action="account.backup.export",
            actor=actor,
            target=actor,
            outcome="denied",
            details={"scope": "all", "error_code": "ACCOUNT_SCOPE_DENIED"},
        )
        raise _account_error(403, "ACCOUNT_SCOPE_DENIED", "无权执行该操作")

    identity_part = manager.build_backup_payload(actor, wanted)
    # 新包一定能核对：打上导出者是谁（2026-11-15 子账号导入备份的身份核对
    # 就靠它；旧包没有这个字段时，核对退到 identity.accounts）。
    identity_part["exported_by"] = actor
    principals = [str(item.get("principal") or "") for item in identity_part["accounts"]]
    principals = [p for p in principals if p]
    include_public = wanted == "all"
    legacy_owner = next(
        (
            str(item.get("principal") or "")
            for item in identity_part["accounts"]
            if not item.get("parent_principal")
        ),
        None,
    )

    # 凭据记录（PBKDF2 哈希，不是明文口令）只进入口令加密的包，并按 scope
    # 限定主体。没有它，导入成功后的新机没人能用原密码登录（N17）。
    # 仍不落地 auth_secrets.json，也不进日志/审计。
    credentials = _secret_store().export_credentials(principals)

    model_store = _model_store()
    # 整树导出带全部成员的模型配置行；空归属是 0.1.0 的历史模型，视同根账号
    # 所有（``export_encrypted_rows`` 会保留空归属行）。成员导出仍只带本人。
    # **Key 不随包**：行里的 ``api_key_enc`` 在这里去掉，只留提供方/模型名
    # 等元数据；换机后 Key 到「设置 → 模型与 Key」重新填一次。
    rows = model_store.export_encrypted_rows(owners=principals)
    if not include_public:
        rows = [row for row in rows if str(row.get("owner_principal") or "")]
    rows = [
        {key: value for key, value in row.items() if key != "api_key_enc"}
        for row in rows
    ]
    # 模型 Key 不随包：成员 Key、主密钥、口令保险箱一律不带，回执据此如实标注。
    member_keys_included = False

    # 非 stores 六段不再物化成 dict：下面在 TemporaryDirectory 内逐段流式
    # 写进各自临时文件（见 `_stream_*_value`），再组装进 payload；常驻内存
    # 只剩当前块。identity/credentials/models 仍物化（小量、他模块 API）。

    members = sorted(
        str(item.get("principal") or "") for item in identity_part["accounts"]
    )
    # 包内的执行日志/迁移标记把路径写进了 JSON 文本；记下源机根目录，导入端
    # 才能像 CLI 一样把 "D:\\JarvisData" 类的绝对路径改到新机。这些信息在
    # 口令加密信封内，包外看不到。
    from src.ai.workspace import workspace_root

    source_workspace = workspace_root()
    source_paths = {
        "workspace": source_workspace,
        "data_dir": os.environ.get("JARVIS_DATA_DIR")
        or os.path.dirname(source_workspace),
    }
    issued_at = _now_iso()
    # 差异导出模式判定（FULLMARKS）：auto 默认——有未过期基准且差异链
    # 未满 10 个时出差异包，否则回全量；显式 diff 无基准时回落全量。
    requested_mode = str(mode or "auto").strip().lower()
    if requested_mode not in ("auto", "full", "diff"):
        raise _account_error(
            400, "ACCOUNT_EXPORT_MODE_INVALID", "导出模式无效"
        )
    prev_state = _load_export_state(actor, wanted)
    if requested_mode == "auto":
        stale = (
            prev_state is None
            or prev_state["diff_count"] >= _DIFF_MAX_DIFFS_BEFORE_FULL
            or _state_age_seconds(prev_state) > _DIFF_FULL_MAX_AGE_SECONDS
        )
        kind = "full" if stale else "diff"
    elif requested_mode == "diff":
        kind = "diff" if prev_state is not None else "full"
    else:
        kind = "full"
    base_bundle_id = (
        prev_state["base_bundle_id"]
        if kind == "diff" and prev_state
        else None
    )
    base_manifest_digest = (
        prev_state["base_manifest_digest"]
        if kind == "diff" and prev_state
        else None
    )
    diff_filter = _DiffFilter(
        actor=actor, scope=wanted, is_full=(kind == "full")
    )

    def _finish_diff_state(bundle_id: str, manifest_digest: str) -> None:
        """封包成功后提交差异状态；失败只记日志，不毁掉已成的导出
        （下次导出回落全量重建状态）。"""
        try:
            diff_filter.finish(
                kind=kind,
                bundle_id=bundle_id,
                manifest_digest=manifest_digest,
                issued_at=issued_at,
            )
        except Exception:  # noqa: BLE001 - 状态提交失败不阻断已成的导出
            logger.warning("backup diff state commit failed", exc_info=True)

    # 流式导出（R4 RSS 修复）：stores 四段直接写进 payload 文件，不再整表
    # 物化成 dict；单次导出常驻内存只剩当前块（约数 MB）+ 加密所需的
    # 明文/密文各一份。临时目录随 with 块释放，413/加密失败等任何提前
    # 退出都不会漏盘。
    try:
        with tempfile.TemporaryDirectory() as tmp:
            # 非 stores 六段：逐段流式写进各自临时文件（JSON 值本身，与旧版
            # json.dumps(该段 payload) 字节一致），取字节数 + manifest 供记账。
            # files/employees 两段的 JSON 长度按旧口径不计入 store_bytes
            # （files 以内容字节计、employees 本就不计），测试在锁此口径。
            section_paths = {}
            files_path = os.path.join(tmp, "files.json")
            with open(files_path, "wb") as section_fh:
                files_count, total_bytes, skipped = _stream_files_value(
                    section_fh, principals=principals, include_public=include_public,
                    diff=diff_filter,
                )
            section_paths["files"] = files_path
            employees_path = os.path.join(tmp, "employees.json")
            with open(employees_path, "wb") as section_fh:
                employees_count = _stream_employees_value(
                    section_fh, principals, include_public, legacy_owner=legacy_owner,
                    diff=diff_filter,
                )
            section_paths["employees"] = employees_path
            goals_path = os.path.join(tmp, "goals.json")
            with open(goals_path, "wb") as section_fh:
                goals_count, goals_manifest = _stream_goals_value(
                    section_fh, principals, include_public, legacy_owner=legacy_owner,
                    diff=diff_filter,
                )
            section_paths["goals"] = goals_path
            knowledge_path = os.path.join(tmp, "knowledge.json")
            with open(knowledge_path, "wb") as section_fh:
                knowledge_manifest = _stream_knowledge_value(
                    section_fh, principals, include_public, diff=diff_filter
                )
            section_paths["knowledge"] = knowledge_path
            workbench_path = os.path.join(tmp, "workbench.json")
            with open(workbench_path, "wb") as section_fh:
                workbench_manifest = _stream_workbench_value(
                    section_fh, principals, include_public, diff=diff_filter
                )
            section_paths["workbench"] = workbench_path
            knowledge_enterprise_path = os.path.join(tmp, "knowledge_enterprise.json")
            with open(knowledge_enterprise_path, "wb") as section_fh:
                knowledge_enterprise_manifest = _stream_knowledge_enterprise_value(
                    section_fh, principals, include_public, diff=diff_filter
                )
            section_paths["knowledge_enterprise"] = knowledge_enterprise_path
            section_bytes = {
                key: os.path.getsize(path) for key, path in section_paths.items()
            }
            payload_path = os.path.join(tmp, "payload.json")
            with open(payload_path, "wb") as fh:
                fh.write(b"{")
                pos0 = fh.tell()
                stores_manifest = _stream_stores_sections(
                    fh, principals, include_public, diff=diff_filter
                )
                # 旧版 store_bytes 里 stores 一段的字节数：嵌套对象
                # '{"memory": ..., ...}' 的长度 = 四段正文 + 两端花括号。
                stores_json_len = (fh.tell() - pos0) + 2
                store_bytes = (
                    stores_json_len
                    + section_bytes["goals"]
                    + section_bytes["knowledge"]
                    + section_bytes["workbench"]
                    + section_bytes["knowledge_enterprise"]
                )
                if total_bytes + store_bytes > MAX_PAYLOAD_BYTES:
                    raise _account_error(
                        413, "ACCOUNT_BACKUP_TOO_LARGE", "备份内容过大，无法一次导出"
                    )
                total_bytes += store_bytes
                memory_manifest = stores_manifest["account_memory"]
                conversation_manifest = stores_manifest["conversation"]
                kernel_manifest = stores_manifest["kernel_memory"]
                profile_manifest = stores_manifest["personal_context"]
                manifest = {
                    "kind": kind,
                    "base_bundle_id": base_bundle_id,
                    "base_manifest_digest": base_manifest_digest,
                    "members": members,
                    "member_count": len(members),
                    "files": files_count,
                    "bytes": total_bytes,
                    "employees": employees_count,
                    "goals": goals_count,
                    "knowledge": knowledge_manifest,
                    "workbench": workbench_manifest,
                    "knowledge_enterprise": knowledge_enterprise_manifest,
                    "models": len(rows),
                    "credentials": len(credentials),
                    "skipped": skipped,
                    # 回执如实说明「带了哪些 Key」：备份里不带任何模型 Key；模型配置
                    # 只带提供方/模型名等元数据，换机后 Key 要到「设置 → 模型与 Key」
                    # 重新填一次。
                    "key_scope": "subtree" if include_public else "owner-only",
                    "member_keys_included": False,
                    "key_material_included": False,
                    "model_keys_exported": 0,
                    "keys_included": False,
                    # 带上哪些库、各多少条：导入方据此核对，用户侧也能一眼看懂。
                    "stores": {
                        "account_memory": memory_manifest,
                        "conversation": conversation_manifest,
                        "kernel_memory": kernel_manifest,
                        "personal_context": profile_manifest,
                    },
                    **_core_manifest_fields(
                        scope=wanted, actor=actor, members=members,
                        skipped_count=len(skipped),
                    ),
                }
                if kind == "diff":
                    manifest["diff_summary"] = {
                        "changed": dict(diff_filter.included),
                        "unchanged": dict(diff_filter.unchanged),
                    }
                _write_payload_item(fh, "format", "jarvis.account.backup.v1")
                _write_payload_item(fh, "issued_at", issued_at)
                _write_payload_item(fh, "scope", wanted)
                _write_payload_item(fh, "exported_by", actor)
                _write_payload_item(fh, "kind", kind)
                _write_payload_item(fh, "base_bundle_id", base_bundle_id)
                _write_payload_item(fh, "base_manifest_digest", base_manifest_digest)
                _write_payload_item(fh, "manifest", manifest)
                _write_payload_item(fh, "source", source_paths)
                _write_payload_item(fh, "identity", identity_part)
                _write_payload_item(fh, "credentials", credentials)
                _write_payload_item(fh, "models", {"rows": rows, "key_material": None, "key_vault": {}})
                # 非 stores 六段：值已流式写在临时文件里，分块拷进 payload
                # （与 _write_payload_item 同款 ", \"key\": value" 布局）。
                for _section_key in (
                    "files",
                    "employees",
                    "goals",
                    "knowledge",
                    "workbench",
                    "knowledge_enterprise",
                ):
                    fh.write(b", ")
                    fh.write(json.dumps(_section_key, ensure_ascii=False).encode("utf-8"))
                    fh.write(b": ")
                    _copy_file_chunked(section_paths[_section_key], fh)
                fh.write(b"}")
            # 审计写 actor 与成员清单；口令绝不出现在 details 里。
            manager.record_event(
                action="account.backup.export",
                actor=actor,
                target=actor,
                outcome="allowed",
                details={
                    "scope": wanted,
                    "kind": kind,
                    "base_bundle_id": base_bundle_id,
                    "members": members,
                    "files": files_count,
                    "bytes": total_bytes,
                    "employees": employees_count,
                    "goals": goals_count,
                    "knowledge_documents": knowledge_manifest["documents"],
                    "workbench_groups": workbench_manifest["groups"],
                    "workbench_bots": workbench_manifest["bots"],
                    "knowledge_enterprise_documents":
                        knowledge_enterprise_manifest["documents"],
                    "models": len(rows),
                    "credentials": len(credentials),
                    "key_material_included": False,
                    "member_keys_included": member_keys_included,
                    "issued_at": issued_at,
                    "remote_source": bool(remote_source),
                    "memory": memory_manifest["entries"],
                    "conversations": conversation_manifest["turns"],
                    "kernel_memory": kernel_manifest["entries"],
                    "personal_context": profile_manifest["tables"],
                },
            )
            notice = (
                core_package_disclosure_zh()
                + (

                    "本包携带整棵子树的账号、员工、记忆、会话、工作台分组与 Bot、"
                    "企业知识文档；包里没有模型 Key，"
                    "模型配置只带提供方与模型名，换机后请到「设置 → 模型与 Key」重新填一次。"
                    if include_public
                    else "本包只携带你本人的账号、员工、记忆、会话、工作台分组与 Bot、"
                    "企业知识文档；包里没有模型 Key，"
                    "模型配置只带提供方与模型名，换机后请到「设置 → 模型与 Key」重新填一次。"
                )
                + (
                    f"工作区里的用户上传/生成文件随包带走（本次 {files_count} 个"
                    + (
                        f"；另有 {len(skipped)} 个文件因超过单文件 64MB 上限未随包，"
                        "已在清单 skipped 中列明"
                        if skipped
                        else ""
                    )
                    + "）；日志与诊断包不随包（新机会重新生成）。"
                )
                + "模型主密钥不随包离机；登录凭据只以 PBKDF2 哈希随口令加密包迁移。"
                "口令丢失将无法打开迁移包。"
                "审计记录与审计链校验密钥都不随包：新机的审计从头记录；"
                "若你把原机审计库单独带到新机，新机没有对应密钥，审计链只能做结构检查、"
                "无法用密钥证明内容未被改写。想保留可验证性，请在原机导出审计记录归档，"
                "并保留原机数据目录里的审计链密钥文件（audit_chain.key）。"
            )
            if stream_response_to is not None:
                # 流式响应：封包写临时文件、再把整包响应 JSON 流式写进
                # stream_response_to（bundle 段分块拷，余下小字段正常序列化）；
                # 响应文件在 TemporaryDirectory 之外，with 块退出后仍在。
                sealed_path = os.path.join(tmp, "sealed.json")
                try:
                    sealed_info = _backup.seal_bundle_to_file(
                        payload_path, passphrase, sealed_path
                    )
                except _backup.BundleError as exc:
                    raise _bundle_error(exc) from exc
                _finish_diff_state(
                    sealed_info["bundle_id"], _manifest_digest(manifest)
                )
                _write_streamed_response(
                    stream_response_to,
                    sealed_path,
                    scope=wanted,
                    kind=kind,
                    base_bundle_id=base_bundle_id,
                    exported_at=issued_at,
                    members=len(members),
                    manifest=manifest,
                    token_policy=dict(_TOKEN_POLICY),
                    member_keys_included=member_keys_included,
                    notice=notice,
                )
                return stream_response_to
            if sealed_bundle_to is not None:
                # 密封包直接落文件（create_snapshot 用）：全程流式，不物化
                # base64 回串、不做第二次 json.dumps；返回轻量 dict。
                sealed_path = os.path.join(tmp, "sealed.json")
                try:
                    sealed_info = _backup.seal_bundle_to_file(
                        payload_path, passphrase, sealed_path
                    )
                except _backup.BundleError as exc:
                    raise _bundle_error(exc) from exc
                with open(sealed_bundle_to, "wb") as dest_fh:
                    _copy_file_chunked(sealed_path, dest_fh)
                _finish_diff_state(
                    sealed_info["bundle_id"], _manifest_digest(manifest)
                )
                return {
                    "bundle_id": sealed_info["bundle_id"],
                    "bundle_path": sealed_bundle_to,
                    "bundle_bytes": os.path.getsize(sealed_bundle_to),
                    "scope": wanted,
                    "kind": kind,
                    "base_bundle_id": base_bundle_id,
                    "exported_at": issued_at,
                    "members": len(members),
                    "manifest": manifest,
                    "token_policy": dict(_TOKEN_POLICY),
                    "member_keys_included": member_keys_included,
                    "key_material_included": False,
                    "notice": notice,
                }
            try:
                sealed = _backup.encrypt_bundle_file(payload_path, passphrase)
            except _backup.BundleError as exc:
                raise _bundle_error(exc) from exc
            _finish_diff_state(sealed["bundle_id"], _manifest_digest(manifest))

    except Exception:
        diff_filter.discard()
        raise

    return {
        "bundle": sealed,
        "scope": wanted,
        "kind": kind,
        "base_bundle_id": base_bundle_id,
        "exported_at": issued_at,
        "members": len(members),
        "manifest": manifest,
        "token_policy": dict(_TOKEN_POLICY),
        "member_keys_included": member_keys_included,
        "key_material_included": False,
        "notice": notice,
    }


# --------------------------------------------------------------------------- #
# 导入
# --------------------------------------------------------------------------- #

def _restore_employees(payload: Any) -> Dict[str, int]:
    """把员工整实体写回本机员工库；同名员工已存在则跳过。"""
    if not isinstance(payload, list) or not payload:
        return {"restored": 0, "skipped": 0}
    try:
        from ..ai.employee_store import EmployeeStore

        return EmployeeStore().import_employees(payload)
    except (OSError, sqlite3.Error) as exc:
        # 磁盘满必须中止整次导入（身份树尚未认领，清盘后可重试）。
        if _is_storage_full(exc):
            raise
        logger.warning("could not restore employees", exc_info=True)
        return {"restored": 0, "skipped": len(payload)}
    except Exception:  # noqa: BLE001 - 员工库损坏不应阻断身份/记忆恢复
        logger.warning("could not restore employees", exc_info=True)
        return {"restored": 0, "skipped": len(payload)}


def _restore_goals(payload: Any) -> Dict[str, int]:
    """把目标写回 ``jarvis_goals.json``：按 goal_id 合并，已存在的不覆盖。"""
    report = {"restored": 0, "skipped": 0}
    if not isinstance(payload, dict) or not payload:
        return report
    path = _goals_store_path()
    existing = _read_json_store(path, label="目标库")
    changed = False
    for goal_id, record in payload.items():
        if not isinstance(record, dict) or not str(goal_id or ""):
            report["skipped"] += 1
            continue
        if str(goal_id) in existing:
            report["skipped"] += 1
            continue
        existing[str(goal_id)] = record
        report["restored"] += 1
        changed = True
    if changed:
        from src.common.atomic_write import atomic_write_bytes

        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        atomic_write_bytes(
            path, json.dumps(existing, ensure_ascii=False).encode("utf-8")
        )
    return report


def _restore_knowledge(
    payload: Any, *, allowed: Sequence[str] | None = None
) -> Dict[str, int]:
    """把知识库向量与内容哈希写回本机库；主键已存在则跳过。

    ``allowed`` 给定时只写归属在里面的文档（按向量 metadata 里的
    ``owner_account_id``）；哈希只跟已留下的文档走。``allowed=None`` 时
    不过滤（全新安装导入的旧路）。

    恢复后丢弃当前进程缓存的 KnowledgeDocumentService，下一次检索会重新
    从 SQLite 载入（含 FTS 重建），不需要重启网关。
    """
    report = {"chunks": 0, "chunks_skipped": 0, "hashes": 0, "hashes_skipped": 0}
    if not isinstance(payload, dict):
        return report
    vectors = payload.get("vectors") or []
    hashes = payload.get("hashes") or []
    if not isinstance(vectors, list) or not isinstance(hashes, list):
        return report
    allowed_set = None if allowed is None else set(allowed)
    path = _knowledge_db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(path, timeout=10)
    kept_document_ids: set = set()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS knowledge_vectors (
                doc_id TEXT PRIMARY KEY,
                embedding TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS knowledge_document_hashes (
                content_hash TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            """
        )
        for row in vectors:
            if not isinstance(row, dict):
                report["chunks_skipped"] += 1
                continue
            doc_id = str(row.get("doc_id") or "")
            embedding = row.get("embedding")
            if not doc_id or embedding in (None, ""):
                report["chunks_skipped"] += 1
                continue
            if not isinstance(embedding, str):
                embedding = json.dumps(embedding)
            raw_metadata = row.get("metadata")
            if isinstance(raw_metadata, str):
                metadata_text = raw_metadata
                try:
                    metadata = json.loads(raw_metadata) if raw_metadata else {}
                except ValueError:
                    metadata = {}
            else:
                metadata = raw_metadata if isinstance(raw_metadata, dict) else {}
                metadata_text = json.dumps(metadata)
            if allowed_set is not None:
                owner = str(metadata.get("owner_account_id") or "")
                if owner not in allowed_set:
                    report["chunks_skipped"] += 1
                    continue
                document_id = str(metadata.get("document_id") or "")
                if not document_id:
                    from ..knowledge.vector_store import _document_id_of

                    document_id = _document_id_of(doc_id, metadata)
                if document_id:
                    kept_document_ids.add(document_id)
            cursor = connection.execute(
                "INSERT OR IGNORE INTO knowledge_vectors "
                "(doc_id, embedding, metadata, updated_at) VALUES (?, ?, ?, ?)",
                (
                    doc_id,
                    embedding,
                    metadata_text,
                    str(row.get("updated_at") or ""),
                ),
            )
            if cursor.rowcount:
                report["chunks"] += 1
            else:
                report["chunks_skipped"] += 1
        for row in hashes:
            if not isinstance(row, dict):
                report["hashes_skipped"] += 1
                continue
            content_hash = str(row.get("content_hash") or "")
            document_id = str(row.get("document_id") or "")
            if not content_hash or not document_id:
                report["hashes_skipped"] += 1
                continue
            if allowed_set is not None and document_id not in kept_document_ids:
                report["hashes_skipped"] += 1
                continue
            cursor = connection.execute(
                "INSERT OR IGNORE INTO knowledge_document_hashes "
                "(content_hash, document_id, created_at) VALUES (?, ?, ?)",
                (
                    content_hash,
                    document_id,
                    str(row.get("created_at") or ""),
                ),
            )
            if cursor.rowcount:
                report["hashes"] += 1
            else:
                report["hashes_skipped"] += 1
        connection.commit()
    finally:
        connection.close()
    if report["chunks"] or report["hashes"]:
        from ..knowledge.documents import reset_knowledge_service

        reset_knowledge_service()
    return report


def _insert_or_ignore(
    connection: sqlite3.Connection,
    table: str,
    columns: Tuple[str, ...],
    row: Dict[str, Any],
) -> bool:
    """按主键 INSERT OR IGNORE 一行（已存在即跳过，永不覆盖现场数据）。"""
    cursor = connection.execute(
        f"INSERT OR IGNORE INTO {table} ({','.join(columns)}) "
        f"VALUES ({','.join('?' * len(columns))})",
        [row.get(column) for column in columns],
    )
    return bool(cursor.rowcount)


#: 旧 bundle（四列补齐前导出）的 bots 行缺 shape/system_prompt/tools/
#: probation 四键。恢复时取最保守值，绝不默认最高信任/工具不限制：
#: probation 写试用期记录（件件必审）、tools='[]'（显式无工具，区别于
#: NULL 不限制）。键在值 NULL 的 tools 是源机真值（不限制），保持不变。
_BOT_LEGACY_DEFAULT_KEYS = ("shape", "system_prompt", "tools", "probation")


def _bot_row_with_legacy_defaults(row: Dict[str, Any]) -> bool:
    """旧包 bots 行缺四键时原地补保守默认值；返回是否补过。

    UI/UX 2.0 六键（Registry 四 + memory_scope/provider_id）缺失
    同样补默认（空串 / memory_scope=private 最保守），但不计入
    bots_legacy_defaults——那是四列封版口径的计数，不混。
    """
    # avatar-check: 恢复行 avatar_url 只认本 Bot 稳定接口路径,
    # avatar_id 只认家族/custom/00; 外链/垃圾不落库进前端。
    from ..common.profile_value import (
        avatar_url_or_empty, registry_or_empty)
    from ..workbench.store import _sanitized_avatar_id

    row["avatar_url"] = avatar_url_or_empty(
        row.get("avatar_url"), row.get("id"))
    row["avatar_id"] = _sanitized_avatar_id(row.get("avatar_id"))
    for key in (
        "avatar_id",
        "parent_agent_id",
        "department",
        "fallback_model_id",
        "provider_id",
    ):
        if row.get(key) is None:
            row[key] = ""
    # department-check-b: restore landed garbage/secret/
    # container departments raw with memory_scope=department
    # kept; judgement delegates to the registry department
    # face, a judged-empty department reads private scope.
    row["department"] = registry_or_empty(
        "department", row.get("department"))
    if str(row.get("memory_scope") or "").strip().lower() not in (
        "private",
        "department",
        "global",
    ) or (not row["department"]
          and str(row.get("memory_scope") or "").strip().lower()
          == "department"):
        row["memory_scope"] = "private"
    missing = [key for key in _BOT_LEGACY_DEFAULT_KEYS if key not in row]
    if not missing:
        return False
    if "shape" in missing:
        row["shape"] = ""
    if "system_prompt" in missing:
        row["system_prompt"] = ""
    if "tools" in missing:
        row["tools"] = "[]"
    if "probation" in missing:
        from ..ai.probation import new_probation_record

        row["probation"] = json.dumps(
            new_probation_record(origin="bundle_legacy_restore"),
            ensure_ascii=False,
        )
    return True


def _restore_workbench(payload: Any) -> Dict[str, int]:
    """把工作台分组 / Bot / 群聊 / 例程写回本机工作台库；主键已存在则跳过。

    合并策略与其它分区一致：按主键去重、已存在的永不覆盖。群聊成员只在
    群聊与 Bot 都已在本机落地时才写（不留悬空成员行）；头像文件已存在
    也不覆盖。旧包没有 ``workbench`` 段时全零返回，向后兼容。
    """
    report = {
        "groups": 0, "groups_skipped": 0,
        "bots": 0, "bots_skipped": 0, "bots_legacy_defaults": 0,
        "group_chats": 0, "group_chats_skipped": 0,
        "members": 0, "members_skipped": 0,
        "routines": 0, "routines_skipped": 0,
        "avatars": 0, "avatars_skipped": 0,
    }
    if not isinstance(payload, dict):
        return report
    from ..workbench.store import JARVIS_ID, WorkbenchStore

    # 构造一次 store 是为了让目标库先完成建表/补列迁移，再用裸连接批量写。
    store = WorkbenchStore(_workbench_db_path())
    connection = connect_sqlite(store._db_path, timeout=10)  # noqa: SLF001
    try:
        for key, table, count_key in (
            ("groups", "bot_groups", "groups"),
            ("bots", "bots", "bots"),
            ("group_chats", "group_chats", "group_chats"),
            ("jarvis_routines", "jarvis_routines", "routines"),
        ):
            rows = payload.get(key) or []
            for row in rows if isinstance(rows, list) else []:
                if not isinstance(row, dict) or not str(
                    row.get("id") or row.get("owner") or ""
                ):
                    report[f"{count_key}_skipped"] += 1
                    continue
                if table == "bots" and str(row.get("id") or "") == JARVIS_ID:
                    # jarvis 是贾维斯本人的固定 id，不是 Bot 行，永不落库。
                    report["bots_skipped"] += 1
                    continue
                if table == "bots" and _bot_row_with_legacy_defaults(row):
                    # 旧包缺四列：已补保守默认值，计数提示用户复核
                    # 试用期与工具限制（信息已在旧包丢失，不假装修复存量）。
                    report["bots_legacy_defaults"] += 1
                if _insert_or_ignore(
                    connection, table, _WORKBENCH_TABLES[table], row
                ):
                    report[count_key] += 1
                else:
                    report[f"{count_key}_skipped"] += 1
        local_chats = {
            str(row[0])
            for row in connection.execute("SELECT id FROM group_chats")
        }
        local_bots = {
            str(row[0]) for row in connection.execute("SELECT id FROM bots")
        }
        members = payload.get("group_chat_members") or []
        for row in members if isinstance(members, list) else []:
            if not isinstance(row, dict):
                report["members_skipped"] += 1
                continue
            if (
                str(row.get("chat_id") or "") not in local_chats
                or str(row.get("bot_id") or "") not in local_bots
            ):
                report["members_skipped"] += 1
                continue
            if _insert_or_ignore(
                connection, "group_chat_members",
                _WORKBENCH_TABLES["group_chat_members"], row,
            ):
                report["members"] += 1
            else:
                report["members_skipped"] += 1
        connection.commit()
    finally:
        connection.close()

    avatars = payload.get("avatars") or []
    for entry in avatars if isinstance(avatars, list) else []:
        if not isinstance(entry, dict):
            report["avatars_skipped"] += 1
            continue
        bot_id = str(entry.get("bot_id") or "")
        if not bot_id or bot_id not in local_bots:
            report["avatars_skipped"] += 1
            continue
        if store.find_bot_avatar_file(bot_id) is not None:
            report["avatars_skipped"] += 1
            continue
        try:
            raw = b64_decode(str(entry.get("content") or ""))
        except Exception:  # noqa: BLE001
            report["avatars_skipped"] += 1
            continue
        from ..workbench.store import _safe_avatar_stem, validate_avatar_bytes

        try:
            extension = validate_avatar_bytes(raw)
        except ValueError:
            report["avatars_skipped"] += 1
            continue
        try:
            directory = store.avatar_dir()
            directory.mkdir(parents=True, exist_ok=True)
            from src.common.atomic_write import atomic_write_bytes

            atomic_write_bytes(
                str(directory / f"{_safe_avatar_stem(bot_id)}.{extension}"), raw
            )
            report["avatars"] += 1
        except OSError as exc:
            if _is_disk_full(exc):
                raise
            report["avatars_skipped"] += 1
    return report


def _resurrect_soft_deleted_document(
    connection: sqlite3.Connection, row: Dict[str, Any]
) -> bool:
    """同 id 文档在本机只剩软删除残行时，用包里的活文档行原地复活它。

    企业知识的删除是软删除（``kb_documents`` 行保留、``status='deleted'``，
    分块则硬删）：只按主键 INSERT OR IGNORE 时，残行会把包里的文档本体
    整篇挡下，分块却能插回——恢复报告报 chunk 已恢复，文档在列表/详情/
    搜索里却永远缺席（R3 B3-F2 实测）。复活只发生在「本机同 id 行已软删
    且包里是活文档」时：现场活文档永不覆盖（返回 False 走跳过），包里
    本身是已删除态的文档也如实保留删除态。原地 UPDATE 不换 id，包里的
    版本/分块仍按原 document_id 落位，重复恢复依旧幂等。
    """
    doc_id = str(row.get("id") or "")
    if not doc_id:
        return False
    if str(row.get("status") or "active") == "deleted" or row.get("deleted_at"):
        return False
    existing = connection.execute(
        "SELECT status, deleted_at FROM kb_documents WHERE id = ?", (doc_id,)
    ).fetchone()
    if existing is None:
        return False
    if str(existing[0] or "") != "deleted" and not existing[1]:
        return False
    columns = _KB_ENTERPRISE_TABLES["kb_documents"]
    values: List[Any] = []
    for column in columns:
        if column == "status":
            values.append("active")
        elif column == "deleted_at":
            values.append(None)
        elif column == "space_id":
            values.append(str(row.get(column) or ""))
        else:
            values.append(row.get(column))
    assignments = ", ".join(f"{column} = ?" for column in columns)
    try:
        cursor = connection.execute(
            f"UPDATE kb_documents SET {assignments} WHERE id = ?",
            (*values, doc_id),
        )
    except sqlite3.Error:
        # (owner, doc_key) 与另一篇现场活文档冲突等：不强行复活，走跳过。
        return False
    return bool(cursor.rowcount)


def _restore_knowledge_enterprise(payload: Any) -> Dict[str, int]:
    """把企业知识文档与知识中心长期记忆写回本机库；主键已存在则跳过。

    文档按 id 去重（同 ``(owner, doc_key)`` 的现场活文档优先，包里的同名
    文档整篇跳过，其版本/分块不落孤儿行）；例外：同 id 在本机只剩软删除
    残行时用包里的活文档原地复活（见 ``_resurrect_soft_deleted_document``，
    R3 B3-F2）；分类/文档的悬空引用在写完后统一
    置空，不让坏引用进库。分块恢复后同步补 FTS 索引行，检索立即可用。
    文档原件按相对路径写回 ``knowledge_files/``（已存在不覆盖），版本行
    的 ``file_path`` 随之改到本机路径。旧包没有此段时全零返回。
    """
    report = {
        "categories": 0, "categories_skipped": 0,
        "documents": 0, "documents_skipped": 0,
        "versions": 0, "versions_skipped": 0,
        "chunks": 0, "chunks_skipped": 0,
        "files": 0, "files_skipped": 0, "file_paths_rewritten": 0,
        "memories": 0, "memories_skipped": 0,
        "memory_revisions": 0, "memory_revisions_skipped": 0,
    }
    if not isinstance(payload, dict):
        return report
    from ..ai.knowledge import store as kb_store

    connection = kb_store.open_knowledge()
    try:
        # 恢复期关外键：分类父子、文档分类的引用顺序不保证，写完统一修悬空。
        connection.execute("PRAGMA foreign_keys=OFF")
        categories = payload.get("categories") or []
        for _row in categories if isinstance(categories, list) else []:
            if isinstance(_row, dict) and _row.get("space_id") is None:
                _row["space_id"] = ""  # 旧包无此列 = global_legacy
        for row in categories if isinstance(categories, list) else []:
            if not isinstance(row, dict) or not str(row.get("id") or ""):
                report["categories_skipped"] += 1
                continue
            if _insert_or_ignore(
                connection, "kb_categories",
                _KB_ENTERPRISE_TABLES["kb_categories"], row,
            ):
                report["categories"] += 1
            else:
                report["categories_skipped"] += 1
        documents = payload.get("documents") or []
        for _row in documents if isinstance(documents, list) else []:
            if isinstance(_row, dict) and _row.get("space_id") is None:
                _row["space_id"] = ""  # 旧包无此列 = global_legacy
        payload_document_ids: List[str] = []
        for row in documents if isinstance(documents, list) else []:
            if not isinstance(row, dict) or not str(row.get("id") or ""):
                report["documents_skipped"] += 1
                continue
            payload_document_ids.append(str(row.get("id") or ""))
            if _insert_or_ignore(
                connection, "kb_documents",
                _KB_ENTERPRISE_TABLES["kb_documents"], row,
            ):
                report["documents"] += 1
            elif _resurrect_soft_deleted_document(connection, row):
                report["documents"] += 1
            else:
                report["documents_skipped"] += 1
        local_document_ids = set()
        if payload_document_ids:
            placeholders = ",".join("?" * len(payload_document_ids))
            local_document_ids = {
                str(row[0])
                for row in connection.execute(
                    f"SELECT id FROM kb_documents WHERE id IN ({placeholders})",
                    payload_document_ids,
                )
            }
        titles = {
            str(row[0]): str(row[1] or "")
            for row in connection.execute(
                "SELECT id, title FROM kb_documents"
            )
        }
        versions = payload.get("versions") or []
        for row in versions if isinstance(versions, list) else []:
            if (
                not isinstance(row, dict)
                or not str(row.get("id") or "")
                or str(row.get("document_id") or "") not in local_document_ids
            ):
                report["versions_skipped"] += 1
                continue
            if _insert_or_ignore(
                connection, "kb_document_versions",
                _KB_ENTERPRISE_TABLES["kb_document_versions"], row,
            ):
                report["versions"] += 1
            else:
                report["versions_skipped"] += 1
        chunks = payload.get("chunks") or []
        inserted_chunks: List[Dict[str, Any]] = []
        for row in chunks if isinstance(chunks, list) else []:
            if (
                not isinstance(row, dict)
                or not str(row.get("id") or "")
                or str(row.get("document_id") or "") not in local_document_ids
            ):
                report["chunks_skipped"] += 1
                continue
            if _insert_or_ignore(
                connection, "kb_chunks", _KB_ENTERPRISE_TABLES["kb_chunks"], row
            ):
                report["chunks"] += 1
                inserted_chunks.append(row)
            else:
                report["chunks_skipped"] += 1
        if inserted_chunks:
            # FTS 是 kb_chunks 的派生索引：只给新落地的分块补行，检索立即可用。
            try:
                from ..ai.knowledge.text import segment_text

                for row in inserted_chunks:
                    connection.execute(
                        "INSERT INTO kb_chunk_fts"
                        " (seg, title_seg, chunk_id, document_id)"
                        " VALUES (?, ?, ?, ?)",
                        (
                            segment_text(str(row.get("text") or "")),
                            segment_text(
                                titles.get(str(row.get("document_id") or ""), "")
                            ),
                            str(row.get("id") or ""),
                            str(row.get("document_id") or ""),
                        ),
                    )
            except sqlite3.Error:
                logger.warning(
                    "could not rebuild FTS rows for restored chunks",
                    exc_info=True,
                )
        # 悬空引用置空：分类父级/文档分类指向不存在的行时不断链。
        connection.execute(
            "UPDATE kb_categories SET parent_id = NULL WHERE parent_id IS NOT NULL"
            " AND parent_id NOT IN (SELECT id FROM kb_categories)"
        )
        connection.execute(
            "UPDATE kb_documents SET category_id = NULL"
            " WHERE category_id IS NOT NULL"
            " AND category_id NOT IN (SELECT id FROM kb_categories)"
        )
        connection.commit()
    finally:
        connection.close()

    # 文档原件：先落文件，再把版本行的 file_path 改到本机。
    files_root = kb_store.knowledge_files_dir()
    files = payload.get("files") or []
    for entry in files if isinstance(files, list) else []:
        if not isinstance(entry, dict):
            report["files_skipped"] += 1
            continue
        rel = _normalise_rel(str(entry.get("rel") or ""))
        if not rel:
            report["files_skipped"] += 1
            continue
        target = (files_root / rel).resolve()
        if not str(target).startswith(str(files_root.resolve())):
            report["files_skipped"] += 1
            continue
        if target.exists():
            report["files_skipped"] += 1
            continue
        try:
            raw = b64_decode(str(entry.get("content") or ""))
        except Exception:  # noqa: BLE001
            report["files_skipped"] += 1
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            from src.common.atomic_write import atomic_write_bytes

            atomic_write_bytes(str(target), raw)
            report["files"] += 1
        except OSError as exc:
            if _is_disk_full(exc):
                raise
            report["files_skipped"] += 1
    file_rels = payload.get("file_rels") or {}
    if isinstance(file_rels, dict) and file_rels:
        connection = kb_store.open_knowledge()
        try:
            for version_id, rel in file_rels.items():
                rel_text = _normalise_rel(str(rel or ""))
                if not rel_text or not str(version_id or ""):
                    continue
                target = str(files_root / rel_text)
                cursor = connection.execute(
                    "UPDATE kb_document_versions SET file_path = ?"
                    " WHERE id = ? AND file_path != ?",
                    (target, str(version_id), target),
                )
                report["file_paths_rewritten"] += int(cursor.rowcount or 0)
            connection.commit()
        finally:
            connection.close()

    memory_connection = kb_store.open_memory()
    try:
        memories = payload.get("memories") or []
        for _row in memories if isinstance(memories, list) else []:
            if isinstance(_row, dict) and _row.get("space_id") is None:
                _row["space_id"] = ""  # 旧包无此列 = global_legacy
        payload_memory_ids: List[str] = []
        for row in memories if isinstance(memories, list) else []:
            if not isinstance(row, dict) or not str(row.get("id") or ""):
                report["memories_skipped"] += 1
                continue
            payload_memory_ids.append(str(row.get("id") or ""))
            if _insert_or_ignore(
                memory_connection, "lt_memories",
                _KB_MEMORY_TABLES["lt_memories"], row,
            ):
                report["memories"] += 1
            else:
                report["memories_skipped"] += 1
        local_memory_ids = set()
        if payload_memory_ids:
            placeholders = ",".join("?" * len(payload_memory_ids))
            local_memory_ids = {
                str(row[0])
                for row in memory_connection.execute(
                    f"SELECT id FROM lt_memories WHERE id IN ({placeholders})",
                    payload_memory_ids,
                )
            }
        revisions = payload.get("memory_revisions") or []
        for row in revisions if isinstance(revisions, list) else []:
            if (
                not isinstance(row, dict)
                or not str(row.get("id") or "")
                or str(row.get("memory_id") or "") not in local_memory_ids
            ):
                report["memory_revisions_skipped"] += 1
                continue
            if _insert_or_ignore(
                memory_connection, "lt_memory_revisions",
                _KB_MEMORY_TABLES["lt_memory_revisions"], row,
            ):
                report["memory_revisions"] += 1
            else:
                report["memory_revisions_skipped"] += 1
        memory_connection.commit()
    finally:
        memory_connection.close()
    return report


def _restore_files(
    entries: List[Dict[str, Any]], *, allowed: Sequence[str] | None = None
) -> Dict[str, int]:
    """把备份产物写回工作区；已存在的文件跳过（不覆盖现场数据）。

    ``allowed`` 给定时只写归属在里面的文件：带 ``owners`` 字段的新包按
    它过滤；没有该字段的旧包按“导出端已按归属过滤”处理，直接放行（旧的
    self 导出本来就只带导出人自己的文件）。
    """
    from src.ai.workspace import WorkspaceViolation, resolve_in_workspace

    restored = 0
    skipped = 0
    allowed_set = None if allowed is None else set(allowed)
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        if allowed_set is not None:
            owners = entry.get("owners")
            if isinstance(owners, list) and not (set(map(str, owners)) & allowed_set):
                skipped += 1
                continue
        rel = _normalise_rel(str(entry.get("path") or ""))
        if not rel:
            continue
        try:
            absolute = resolve_in_workspace(rel)
        except WorkspaceViolation:
            skipped += 1
            continue
        if os.path.exists(absolute):
            skipped += 1
            continue
        try:
            raw = b64_decode(str(entry.get("content") or ""))
        except Exception:  # noqa: BLE001
            skipped += 1
            continue
        try:
            parent = os.path.dirname(absolute)
            if parent:
                os.makedirs(parent, exist_ok=True)
            from src.common.atomic_write import atomic_write_bytes

            # 原子落盘：磁盘满时不会留下半截文件，重试也不会误判"已存在"。
            atomic_write_bytes(absolute, raw)
            restored += 1
        except OSError as exc:
            if _is_disk_full(exc):
                raise
            skipped += 1
    return {"restored": restored, "skipped": skipped}


def _rewrite_restored_source_paths(source: Any) -> int:
    """把执行日志/迁移标记里的源机绝对路径改到本机。

    工件索引已经按列结构化改写；这两个库把路径放在 JSON 文本里，只能解析后
    逐字符串替换。``source`` 是导出时记下的源机根目录（在口令信封内）。
    """
    if not isinstance(source, dict):
        return 0
    from src.ai.workspace import workspace_root
    from src.backup.path_rewrite import rewrite_sqlite_json_column

    old_workspace = str(source.get("workspace") or "")
    old_data = str(source.get("data_dir") or "")
    new_workspace = workspace_root()
    new_data = os.environ.get("JARVIS_DATA_DIR") or os.path.dirname(new_workspace)
    changed = 0
    try:
        if old_workspace:
            changed += rewrite_sqlite_json_column(
                os.path.join(new_workspace, "liuhao_execution.journal"),
                "journal_events",
                "payload",
                old_workspace,
                new_workspace,
            )
        if old_data:
            changed += rewrite_sqlite_json_column(
                os.path.join(new_workspace, "account_memory.sqlite3"),
                "account_memory_migrations",
                "details",
                old_data,
                new_data,
            )
        # jarvis_tasks.db 的 migration_runs.source_path 是纯路径列
        # （非 JSON），按前缀改到新机工作区/数据根。
        tasks_db = os.path.join(new_workspace, "jarvis_tasks.db")
        if os.path.isfile(tasks_db):
            connection = connect_sqlite(tasks_db, timeout=10)
            try:
                for old_root, new_root in (
                    (old_workspace, new_workspace),
                    (old_data, new_data),
                ):
                    if not old_root:
                        continue
                    cursor = connection.execute(
                        "UPDATE migration_runs SET source_path = "
                        "? || substr(source_path, ?) "
                        "WHERE substr(source_path, 1, ?) = ?",
                        (new_root, len(old_root) + 1,
                         len(old_root), old_root),
                    )
                    changed += cursor.rowcount if cursor.rowcount > 0 else 0
                connection.commit()
            except sqlite3.Error:
                logger.warning(
                    "could not rewrite migration_runs paths", exc_info=True)
            finally:
                connection.close()
    except (OSError, sqlite3.Error):
        logger.warning("could not rewrite JSON path fields after import", exc_info=True)
    return changed


def _restore_memory(memory: Any) -> Dict[str, int]:
    """把记忆行写回本机记忆库：按主键合并，**已存在的行永不覆盖**。

    * ``account_memory_entries`` 以 ``id`` 为主键 → ``INSERT OR IGNORE``；
    * ``account_memory_custody`` 以 ``owner`` 为主键 → 已存在即保留现场值；
    * 坏行（缺 id/owner/text）计数为 ``skipped``，不猜、不补默认值。
    * ``space_id``（Space 唯一权威列）新包原样落回；旧包无此字段
      落 ``''``（global_legacy）——不猜归属、不进任何 Space，
      fail-closed 不跨 Space 泄漏。
    """
    from . import account_memory

    report = {"imported": 0, "skipped": 0, "custody_imported": 0, "custody_skipped": 0}
    if not isinstance(memory, dict):
        return report
    entries = memory.get("entries") or []
    custody = memory.get("custody") or []
    with account_memory._connect() as connection:  # noqa: SLF001 - 同包共享库连接
        for row in entries if isinstance(entries, list) else []:
            if not isinstance(row, dict):
                report["skipped"] += 1
                continue
            values = (
                str(row.get("id") or ""),
                str(row.get("owner") or ""),
                str(row.get("text") or ""),
                str(row.get("source") or ""),
                str(row.get("tags") or "[]"),
                str(row.get("created_at") or ""),
                # 旧备份无 space_id → ''（global_legacy），绝不猜 Space。
                str(row.get("space_id") or "").strip(),
                # 登记时刻原样落回；旧包无此字段留空，下次连接登记。
                row.get("legacy_registered_at") or None,
            )
            if not values[0] or not values[1] or not values[2]:
                report["skipped"] += 1
                continue
            cursor = connection.execute(
                "INSERT OR IGNORE INTO account_memory_entries "
                "(id, owner, text, source, tags, created_at, space_id,"
                " legacy_registered_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                values,
            )
            if cursor.rowcount:
                report["imported"] += 1
            else:
                report["skipped"] += 1
        for row in custody if isinstance(custody, list) else []:
            if not isinstance(row, dict) or not str(row.get("owner") or ""):
                report["custody_skipped"] += 1
                continue
            cursor = connection.execute(
                "INSERT OR IGNORE INTO account_memory_custody "
                "(owner, enabled, updated_at, updated_by) VALUES (?, ?, ?, ?)",
                (
                    str(row.get("owner") or ""),
                    1 if row.get("enabled") else 0,
                    str(row.get("updated_at") or ""),
                    str(row.get("updated_by") or ""),
                ),
            )
            if cursor.rowcount:
                report["custody_imported"] += 1
            else:
                report["custody_skipped"] += 1
        connection.commit()
    return report


def _restore_conversations(conversations: Any) -> Dict[str, int]:
    """把对话追加回本机会话库：同内容同轮次视为已存在，不重复写入。

    ``seq`` 由本机自增，不携带源实例行号（避免与现场数据主键冲突）。
    """
    from ..ai.conversation_store import get_conversation_store

    report = {"imported": 0, "skipped": 0}
    if not isinstance(conversations, dict):
        return report
    turns = conversations.get("turns") or []
    store = get_conversation_store()
    connection = connect_sqlite(store.db_path, timeout=10)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS conversation_turns ("
            " seq INTEGER PRIMARY KEY AUTOINCREMENT,"
            " principal_id TEXT NOT NULL,"
            " turn INTEGER NOT NULL,"
            " role TEXT NOT NULL,"
            " content TEXT NOT NULL,"
            " created_at REAL NOT NULL DEFAULT (strftime('%s', 'now'))"
            ")"
        )
        for row in turns if isinstance(turns, list) else []:
            if not isinstance(row, dict):
                report["skipped"] += 1
                continue
            principal_id = str(row.get("principal_id") or "")
            role = str(row.get("role") or "")
            content = str(row.get("content") or "")
            if not principal_id or not role:
                report["skipped"] += 1
                continue
            existing = connection.execute(
                "SELECT 1 FROM conversation_turns WHERE principal_id = ? "
                "AND turn = ? AND role = ? AND content = ? LIMIT 1",
                (principal_id, int(row.get("turn") or 0), role, content),
            ).fetchone()
            if existing is not None:
                report["skipped"] += 1
                continue
            connection.execute(
                "INSERT INTO conversation_turns "
                "(principal_id, turn, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    principal_id,
                    int(row.get("turn") or 0),
                    role,
                    content,
                    float(row.get("created_at") or 0) or 0,
                ),
            )
            report["imported"] += 1
        connection.commit()
    finally:
        connection.close()
    return report


def _restore_kernel_memory(kernel_memory: Any) -> Dict[str, int]:
    """把 0.1.0 内核记忆行写回本机 ``memory_store.db``（按 ``key_hash`` 去重）。

    导入完成后调用方会再跑一次 ``ensure_legacy_memory_migrated(force=True)``，
    把这些行映射进账号记忆表 —— 这样"跨机导入后老记忆可见"不依赖导出端
    是否已完成迁移。
    """
    report = {"imported": 0, "skipped": 0}
    if not isinstance(kernel_memory, dict):
        return report
    rows = kernel_memory.get("entries") or []
    if not isinstance(rows, list):
        return report
    path = _kernel_memory_db_path()
    connection = connect_sqlite(path, timeout=10)
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS memory_entries (
                key_hash TEXT PRIMARY KEY, entry_id TEXT NOT NULL,
                key TEXT NOT NULL, value TEXT NOT NULL,
                tier TEXT NOT NULL, scope TEXT NOT NULL,
                created_at TEXT NOT NULL, expires_at TEXT,
                tags TEXT, correlation_id TEXT NOT NULL,
                access_count INTEGER NOT NULL DEFAULT 0,
                last_accessed TEXT, provenance TEXT,
                space_id TEXT NOT NULL DEFAULT '',
                legacy_registered_at TEXT
            );
            """
        )
        # 存量本机库补列（幂等，只加列不改数据）。
        _cols = {
            r[1] for r in connection.execute("PRAGMA table_info(memory_entries)")
        }
        if "space_id" not in _cols:
            connection.execute(
                "ALTER TABLE memory_entries ADD COLUMN space_id"
                " TEXT NOT NULL DEFAULT ''"
            )
        if "legacy_registered_at" not in _cols:
            connection.execute(
                "ALTER TABLE memory_entries ADD COLUMN legacy_registered_at TEXT"
            )
        for row in rows:
            if not isinstance(row, dict):
                report["skipped"] += 1
                continue
            key_hash = str(row.get("key_hash") or "")
            entry_id = str(row.get("entry_id") or "")
            key = str(row.get("key") or "")
            value = str(row.get("value") or "")
            if not key_hash or not entry_id or not key or not value:
                report["skipped"] += 1
                continue
            cursor = connection.execute(
                "INSERT OR IGNORE INTO memory_entries "
                "(key_hash, entry_id, key, value, tier, scope, created_at, "
                " expires_at, tags, correlation_id, access_count, last_accessed,"
                " provenance, space_id, legacy_registered_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    key_hash, entry_id, key, value,
                    str(row.get("tier") or "PERSISTENT"),
                    str(row.get("scope") or "L1"),
                    str(row.get("created_at") or ""),
                    row.get("expires_at"),
                    row.get("tags"),
                    str(row.get("correlation_id") or ""),
                    int(row.get("access_count") or 0),
                    row.get("last_accessed"),
                    row.get("provenance"),
                    str(row.get("space_id") or "").strip(),
                    row.get("legacy_registered_at") or None,
                ),
            )
            if cursor.rowcount:
                report["imported"] += 1
            else:
                report["skipped"] += 1
        connection.commit()
    finally:
        connection.close()
    return report


def _restore_personal_context(personal_context: Any) -> Dict[str, int]:
    """把画像库行写回本机 ``personal_context.db``（按各表主键去重，不覆盖现场）。"""
    report = {"imported": 0, "skipped": 0}
    if not isinstance(personal_context, dict):
        return report
    path = _personal_context_db_path()
    connection = connect_sqlite(path, timeout=10)
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile_preferences (
                principal_id TEXT NOT NULL, key TEXT NOT NULL,
                value_json TEXT NOT NULL, confidence REAL NOT NULL DEFAULT 0.5,
                source TEXT NOT NULL DEFAULT 'explicit', updated_at REAL NOT NULL,
                PRIMARY KEY (principal_id, key)
            );
            CREATE TABLE IF NOT EXISTS profile_facts (
                principal_id TEXT NOT NULL, key TEXT NOT NULL,
                value_json TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'explicit',
                updated_at REAL NOT NULL, PRIMARY KEY (principal_id, key)
            );
            CREATE TABLE IF NOT EXISTS profile_lists (
                principal_id TEXT NOT NULL, kind TEXT NOT NULL, item TEXT NOT NULL,
                PRIMARY KEY (principal_id, kind, item)
            );
            CREATE TABLE IF NOT EXISTS profile_relationships (
                principal_id TEXT NOT NULL, who TEXT NOT NULL, relation TEXT NOT NULL,
                PRIMARY KEY (principal_id, who)
            );
            CREATE TABLE IF NOT EXISTS profile_meta (
                principal_id TEXT NOT NULL, key TEXT NOT NULL,
                value_json TEXT NOT NULL, PRIMARY KEY (principal_id, key)
            );
            """
        )
        for table, columns in _PERSONAL_CONTEXT_TABLES.items():
            rows = personal_context.get(table) or []
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    report["skipped"] += 1
                    continue
                values = [row.get(column) for column in columns]
                if not str(values[0] or ""):
                    report["skipped"] += 1
                    continue
                placeholders = ",".join("?" for _ in columns)
                cursor = connection.execute(
                    f"INSERT OR IGNORE INTO {table} ({','.join(columns)}) "
                    f"VALUES ({placeholders})",
                    values,
                )
                if cursor.rowcount:
                    report["imported"] += 1
                else:
                    report["skipped"] += 1
        connection.commit()
    finally:
        connection.close()
    return report


def import_bundle(*, bundle: Dict[str, Any], passphrase: str) -> Dict[str, Any]:
    """口令校验 → 防重放 → 限次 → 恢复 → 写回执与审计。"""
    manager = get_identity_manager()
    # 命令行导出的 .lhbak 包是另一种格式（jarvis.cli-backup.encrypted/1），
    # 不是这里认的账号备份包：登录页的文件选择器以前也接受 .lhbak，选了只会
    # 得到一句“凭据包无效或口令错误”。格式不对就是格式不对，别让人去猜口令。
    if isinstance(bundle, dict) and bundle.get("format") == "jarvis.cli-backup.encrypted/1":
        raise _account_error(
            400,
            "BUNDLE_CLI_FORMAT",
            "这是命令行导出的 .lhbak 包，不能在这里导入；请在装好贾维斯的电脑上"
            "用命令行恢复，或回到原来那台电脑，在备份页重新导出一份 JARVIS 核心数据迁移包（JSON）再导入。",
        )
    try:
        bundle_id = _backup.bundle_id_of(bundle)
    except _backup.BundleError as exc:
        raise _bundle_error(exc) from exc

    if manager.has_import_receipt(bundle_id):
        raise _account_error(
            409, "ACCOUNT_BACKUP_REPLAYED", "该核心数据迁移包已被导入，出于安全原因不能重复使用"
        )
    if _attempts_remaining(bundle_id) <= 0:
        raise _account_error(
            429, "ACCOUNT_BACKUP_LOCKED", "尝试次数过多，请更换迁移包或稍后再试"
        )
    # 认领只能在"还没有账号树"的全新实例上做。一旦本机已有根账号，任何
    # 成员（甚至匿名）都不能用备份包改写本机账号树 —— 否则子账号可借
    # ``/backup/import`` 绕过 root-only 边界。重放检查在前面，故已导入过的
    # 包仍返回 409 REPLAYED（这是更精确的答案）。
    if manager.account_root() is not None:
        raise _account_error(
            409, "ACCOUNT_ALREADY_INITIALIZED",
            "本机已完成初始化，核心数据迁移包只能在全新实例上导入认领，不能覆盖现有数据",
        )

    try:
        payload = _backup.decrypt_bundle(bundle, passphrase)
    except _backup.BundleError as exc:
        remaining = _bump_attempt(bundle_id)
        manager.record_event(
            action="account.backup.import",
            actor="anonymous",
            target=bundle_id,
            outcome="denied",
            details={"error_code": exc.code, "attempts_remaining": remaining},
        )
        raise _bundle_error(exc) from exc

    # 差异包需先有基准全量：基准无导入回执时仍可恢复（合并是加法、安全），
    # 但如实报告 base_missing——数据可能不完整，需再用合并导入补基准包。
    kind = str(payload.get("kind") or "full")
    base_bundle_id = str(payload.get("base_bundle_id") or "") or None
    base_missing = bool(
        kind == "diff"
        and base_bundle_id
        and not manager.has_import_receipt(base_bundle_id)
    )

    identity_part = payload.get("identity")
    if not isinstance(identity_part, dict):
        _bump_attempt(bundle_id)
        raise _account_error(400, "BUNDLE_INVALID", "凭据包无效或口令错误")

    # 先恢复"可幂等合并"的数据，最后才认领账号树。磁盘满/存储不可用时，
    # 本机仍保持"未初始化"，清出空间后可以用同一个包重试；不会出现
    # "根账号已建好、数据只导了一半、重试又被 409 挡住"的死局。
    credential_count = 0
    model_count = 0
    secret_count = 0
    file_report = {"restored": 0, "skipped": 0}
    employee_report = {"restored": 0, "skipped": 0}
    goal_report = {"restored": 0, "skipped": 0}
    knowledge_report = {
        "chunks": 0, "chunks_skipped": 0, "hashes": 0, "hashes_skipped": 0,
    }
    workbench_report = {
        "groups": 0, "bots": 0, "group_chats": 0, "avatars": 0,
    }
    enterprise_report = {"documents": 0, "chunks": 0, "memories": 0}
    memory_report = {"imported": 0, "skipped": 0}
    conversation_report = {"imported": 0, "skipped": 0}
    kernel_report = {"imported": 0, "skipped": 0}
    profile_report = {"imported": 0, "skipped": 0}
    try:
        credentials = payload.get("credentials") or {}
        credential_count = _secret_store().import_credentials(credentials) if isinstance(
            credentials, dict
        ) else 0

        models = payload.get("models") or {}
        model_rows = models.get("rows") if isinstance(models, dict) else []
        model_count = _model_store().import_encrypted_rows(model_rows) if isinstance(
            model_rows, list
        ) else 0
        # **Key 不随包**：旧包里即使带着 ``key_material``、口令保险箱
        # （``key_vault``）或明文 ``secrets``，导入时一律忽略，不写回任何
        # Key。模型配置行（提供方/模型名）仍按行恢复，Key 显示为「需要重新
        # 填写」，由用户到「设置 → 模型与 Key」重填。
        secret_count = 0

        files = payload.get("files") or []
        file_report = _restore_files(files if isinstance(files, list) else [])
        # JSON 文本里的源机路径（执行日志、迁移标记）先改到本机；旧包没有
        # ``source`` 段时跳过，不影响导入。
        file_report["source_path_rewrites"] = _rewrite_restored_source_paths(
            payload.get("source")
        )
        # 包里的工件索引仍带源机绝对路径；重算到本机工作区，否则导入后
        # "文件都在"却会被 verify() 判成 missing（换盘/换用户名必踩）。
        try:
            from ..artifacts.index import rewrite_workspace_paths

            file_report["path_rewrites"] = rewrite_workspace_paths()
        except Exception:  # noqa: BLE001 - 索引缺失/损坏不阻断文件恢复
            logger.warning("could not rewrite artifact paths after import", exc_info=True)
        employee_report = _restore_employees(payload.get("employees"))
        goal_report = _restore_goals(payload.get("goals"))
        knowledge_report = _restore_knowledge(payload.get("knowledge"))
        # 工作台与企业知识文档（打磨第四轮补齐）：旧包没有这两段时
        # restore 函数对 None 全零返回，不影响旧包导入。
        workbench_report = _restore_workbench(payload.get("workbench"))
        enterprise_report = _restore_knowledge_enterprise(
            payload.get("knowledge_enterprise")
        )

        # 记忆库 / 会话库在**工作区之外**，必须落回本机对应路径；合并策略：
        # 记忆按主键去重、对话按（主体/轮次/角色/正文）去重，绝不覆盖现场数据。
        memory_report = _restore_memory(payload.get("memory"))
        conversation_report = _restore_conversations(payload.get("conversations"))
        kernel_report = _restore_kernel_memory(payload.get("kernel_memory"))
        profile_report = _restore_personal_context(payload.get("personal_context"))

        restored = manager.apply_backup_payload(identity_part)
    except (OSError, sqlite3.Error) as exc:
        if _is_storage_full(exc):
            manager.record_event(
                action="account.backup.import",
                actor="anonymous",
                target=bundle_id,
                outcome="denied",
                details={"error_code": "ACCOUNT_BACKUP_DISK_FULL"},
            )
            raise _account_error(
                507, "ACCOUNT_BACKUP_DISK_FULL",
                "目标机存储空间不足，导入已中止；清理磁盘后可重试同一迁移包",
            ) from exc
        raise

    # 把刚恢复的内核记忆立即映射进账号记忆表：记忆页/检索/导出不再 200+空。
    migration_report: Dict[str, Any] = {}
    try:
        from . import account_memory

        migration_report = account_memory.ensure_legacy_memory_migrated(force=True)
    except Exception:  # noqa: BLE001 - 已在场账号数据不受影响，下次访问可重试
        logger.warning("legacy memory migration after import failed", exc_info=True)

    manager.record_import_receipt(bundle_id)
    _clear_attempts(bundle_id)

    members = sorted(
        str(item.get("principal") or "")
        for item in (identity_part.get("accounts") or [])
        if isinstance(item, dict)
    )
    manager.record_event(
        action="account.backup.imported",
        actor="anonymous",
        target=str(restored.get("root_principal") or ""),
        outcome="allowed",
        details={
            "bundle_id": bundle_id,
            "kind": kind,
            "base_bundle_id": base_bundle_id,
            "base_missing": base_missing,
            "members": members,
            "accounts": restored.get("accounts", 0),
            "credentials": credential_count,
            "models": model_count,
            "model_keys_restored": secret_count,
            "files": file_report["restored"],
            "files_skipped": file_report["skipped"],
            "files_path_rewrites": file_report.get("path_rewrites", 0),
            "employees": employee_report["restored"],
            "employees_skipped": employee_report["skipped"],
            "goals": goal_report["restored"],
            "goals_skipped": goal_report["skipped"],
            "knowledge_chunks": knowledge_report["chunks"],
            "knowledge_chunks_skipped": knowledge_report["chunks_skipped"],
            "knowledge_hashes": knowledge_report["hashes"],
            "workbench_groups": workbench_report["groups"],
            "workbench_bots": workbench_report["bots"],
            "workbench_group_chats": workbench_report["group_chats"],
            "knowledge_enterprise_documents": enterprise_report["documents"],
            "knowledge_enterprise_chunks": enterprise_report["chunks"],
            "knowledge_enterprise_memories": enterprise_report["memories"],
            "memory": memory_report["imported"],
            "memory_skipped": memory_report["skipped"],
            "conversations": conversation_report["imported"],
            "conversations_skipped": conversation_report["skipped"],
            "kernel_memory": kernel_report["imported"],
            "kernel_memory_skipped": kernel_report["skipped"],
            "personal_context": profile_report["imported"],
            "memory_migrated": migration_report.get("entries", 0),
        },
    )

    return {
        "ok": True,
        "kind": kind,
        "base_bundle_id": base_bundle_id,
        "base_missing": base_missing,
        "root_principal": restored.get("root_principal"),
        "accounts": restored.get("accounts", 0),
        "credentials": credential_count,
        "models": model_count,
        "model_keys_restored": secret_count,
        "files": file_report,
        "employees": employee_report,
        "goals": goal_report,
        "knowledge": knowledge_report,
        "workbench": workbench_report,
        "knowledge_enterprise": enterprise_report,
        "memory": memory_report,
        "conversations": conversation_report,
        "kernel_memory": kernel_report,
        "personal_context": profile_report,
        "memory_migrated": migration_report.get("entries", 0),
        "manifest": _manifest_with_disclosure(payload.get("manifest")),
        "token_policy": dict(_TOKEN_POLICY),
        "notice": (
            core_package_disclosure_zh()
            + "导入完成；本机使用自己的登录签名密钥，其他实例已签发的令牌不能在本机使用。"
            "账号树与成员数据已恢复；员工、目标、知识库、记忆按主键去重，不会产生副本。"
            "工作台分组、Bot 与企业知识文档也已随包恢复（旧包没有这两类时不受影响）。"
            "本机已有账号时不会再接受另一个迁移包（避免覆盖现有数据）。"
            + (
                "包里没有模型 Key：模型配置已恢复，但 Key 需要重新填，请到「设置 → 模型与 Key」"
                "把每个模型的 Key 填一次，填好就能正常聊天。"
                if model_count
                else ""
            )
        ),
    }


# --------------------------------------------------------------------------- #
# 已有账号合并导入外部备份（2026-11-15 子账号只能导自己的）
# --------------------------------------------------------------------------- #
#
# 与 ``import_bundle``（全新实例认领）不同：这里调用方已经登录、账号树早
# 已存在。规矩（Hughes 2026-11-15 拍板 + 总原则）：
# * 身份核对：包里 identity.accounts 的每个账号都必须是导入人本人（或导出
#   者就是导入人），否则拒绝；主账号什么都能导；没有身份信息的旧包，子账
#   号拒绝（大白话提示），主账号仍可导；
# * 全程跳过 ``apply_backup_payload``，绝不碰账号树、不碰系统设置、不碰 Key；
# * 只写导入人自己的数据：记忆/对话/内核记忆/画像/目标/员工/知识/文件/模型
#   全部按归属过滤，别人的行一律跳过；工作台分组/Bot 与企业知识文档同此
#   口径（各自的 _merge_filter_* 先按 owner 过滤再恢复）；凭据（登录密码
#   哈希）不写回——账号已在本机存在，覆盖哈希等于不打招呼改了登录密码；
# * 导入是合并不是覆盖：各恢复函数本来就是按主键去重、已存在的不覆盖；模型
#   行例外——``import_encrypted_rows`` 是 INSERT OR REPLACE，会把本机已配好
#   的 ``api_key_enc`` 清掉（Key 永不随包），所以已在本机的模型行直接跳过；
# * 防重放、限次、审计保留；审计 actor 是导入人本人（不再是 anonymous）。
#
# 旧包的身份核对退到 identity.accounts：新包一定有 exported_by（导出时打
# 上），旧包没有它时只看 accounts——self 包的 accounts 只有导出人自己，
# 全树包的 accounts 是整棵树，两种都能核对。


def _merge_filter_employees(payload: Any, allowed: Sequence[str] | None) -> Any:
    """员工：只留归属在 allowed 里的整实体；归属为空的无法证明是谁的，丢掉。"""
    if allowed is None or not isinstance(payload, list):
        return payload
    allowed_set = set(allowed)
    return [
        record
        for record in payload
        if isinstance(record, dict)
        and str(record.get("owner_account_id") or "") in allowed_set
    ]


def _merge_filter_goals(payload: Any, allowed: Sequence[str] | None) -> Any:
    """目标：只留归属在 allowed 里的记录；归属为空的无法证明是谁的，丢掉。"""
    if allowed is None or not isinstance(payload, dict):
        return payload
    allowed_set = set(allowed)
    return {
        goal_id: record
        for goal_id, record in payload.items()
        if isinstance(record, dict)
        and str(record.get("owner_account_id") or "") in allowed_set
    }


def _merge_filter_memory(memory: Any, allowed: Sequence[str] | None) -> Any:
    """记忆库：只留 owner 在 allowed 里的行（含 custody）。"""
    if allowed is None or not isinstance(memory, dict):
        return memory
    allowed_set = set(allowed)
    return {
        "entries": [
            row
            for row in (memory.get("entries") or [])
            if isinstance(row, dict) and str(row.get("owner") or "") in allowed_set
        ],
        "custody": [
            row
            for row in (memory.get("custody") or [])
            if isinstance(row, dict) and str(row.get("owner") or "") in allowed_set
        ],
    }


def _merge_filter_conversations(
    conversations: Any, allowed: Sequence[str] | None
) -> Any:
    """会话库：只留能映射回 allowed 的主体（``jarvis-{账号}-{会话名}``）。"""
    if allowed is None or not isinstance(conversations, dict):
        return conversations
    return {
        "turns": [
            row
            for row in (conversations.get("turns") or [])
            if isinstance(row, dict)
            and _conversation_owner(str(row.get("principal_id") or ""), allowed)
            is not None
        ]
    }


def _merge_filter_kernel_memory(
    kernel_memory: Any, allowed: Sequence[str] | None
) -> Any:
    """内核记忆：只留键里能认出归属（allowed）的行；无归属标记的行丢掉。"""
    if allowed is None or not isinstance(kernel_memory, dict):
        return kernel_memory
    return {
        "entries": [
            row
            for row in (kernel_memory.get("entries") or [])
            if isinstance(row, dict) and _kernel_row_owner(row, allowed) is not None
        ]
    }


def _merge_filter_personal_context(
    personal_context: Any, allowed: Sequence[str] | None
) -> Any:
    """画像库：每张表只留 principal_id 能映射回 allowed 的行。"""
    if allowed is None or not isinstance(personal_context, dict):
        return personal_context
    filtered: dict[str, Any] = {}
    for table, rows in personal_context.items():
        if not isinstance(rows, list):
            filtered[table] = rows
            continue
        filtered[table] = [
            row
            for row in rows
            if isinstance(row, dict)
            and _profile_row_owner(row, allowed) is not None
        ]
    return filtered


def _merge_filter_workbench(payload: Any, allowed: Sequence[str] | None) -> Any:
    """工作台：只留归属在 allowed 里的分组/Bot/群聊/例程；成员与头像跟随。"""
    if allowed is None or not isinstance(payload, dict):
        return payload
    allowed_set = set(allowed)

    def _owned(rows: Any) -> list:
        return [
            row
            for row in (rows or [])
            if isinstance(row, dict)
            and str(row.get("owner") or "") in allowed_set
        ]

    groups = _owned(payload.get("groups"))
    bots = _owned(payload.get("bots"))
    chats = _owned(payload.get("group_chats"))
    chat_ids = {str(row.get("id") or "") for row in chats}
    bot_ids = {str(row.get("id") or "") for row in bots}
    return {
        "groups": groups,
        "bots": bots,
        "group_chats": chats,
        "group_chat_members": [
            row
            for row in (payload.get("group_chat_members") or [])
            if isinstance(row, dict)
            and str(row.get("chat_id") or "") in chat_ids
            and str(row.get("bot_id") or "") in bot_ids
        ],
        "jarvis_routines": _owned(payload.get("jarvis_routines")),
        "avatars": [
            row
            for row in (payload.get("avatars") or [])
            if isinstance(row, dict)
            and str(row.get("bot_id") or "") in bot_ids
        ],
    }


def _merge_filter_knowledge_enterprise(
    payload: Any, allowed: Sequence[str] | None
) -> Any:
    """企业知识：只留归属在 allowed 里的文档/记忆；版本/分块/原件跟随文档。

    分类留系统预置、本人创建的与被留下文档引用的（与导出侧同一口径）。
    """
    if allowed is None or not isinstance(payload, dict):
        return payload
    allowed_set = set(allowed)
    documents = [
        row
        for row in (payload.get("documents") or [])
        if isinstance(row, dict) and str(row.get("owner") or "") in allowed_set
    ]
    document_ids = {str(row.get("id") or "") for row in documents}
    versions = [
        row
        for row in (payload.get("versions") or [])
        if isinstance(row, dict)
        and str(row.get("document_id") or "") in document_ids
    ]
    version_ids = {str(row.get("id") or "") for row in versions}
    referenced_category_ids = {
        str(row.get("category_id") or "") for row in documents
    } - {""}
    memories = [
        row
        for row in (payload.get("memories") or [])
        if isinstance(row, dict) and str(row.get("owner") or "") in allowed_set
    ]
    memory_ids = {str(row.get("id") or "") for row in memories}
    return {
        "categories": [
            row
            for row in (payload.get("categories") or [])
            if isinstance(row, dict)
            and (
                row.get("system")
                or str(row.get("created_by") or "") in allowed_set
                or str(row.get("id") or "") in referenced_category_ids
            )
        ],
        "documents": documents,
        "versions": versions,
        "chunks": [
            row
            for row in (payload.get("chunks") or [])
            if isinstance(row, dict)
            and str(row.get("document_id") or "") in document_ids
        ],
        "memories": memories,
        "memory_revisions": [
            row
            for row in (payload.get("memory_revisions") or [])
            if isinstance(row, dict)
            and str(row.get("memory_id") or "") in memory_ids
        ],
        "files": [
            row
            for row in (payload.get("files") or [])
            if isinstance(row, dict)
            and str(row.get("version_id") or "") in version_ids
        ],
        "file_rels": {
            version_id: rel
            for version_id, rel in (payload.get("file_rels") or {}).items()
            if str(version_id) in version_ids
        },
    }


def _merge_filter_model_rows(
    rows: Any, allowed: Sequence[str] | None
) -> list[dict[str, Any]]:
    """模型配置行：先按归属过滤，再跳过已在本机的行。

    已在本机的行必须跳过——``import_encrypted_rows`` 是 INSERT OR REPLACE，
    包里的行没有 ``api_key_enc``（Key 永不随包），整行写回去会把本机已配
    好的 Key 清掉。读不到本机模型清单时宁可一行模型都不导，也绝不冒这个险。
    """
    if not isinstance(rows, list):
        return []
    allowed_set = None if allowed is None else set(allowed)
    try:
        existing_ids = {
            str(row.get("id") or "") for row in _model_store().list_models()
        }
    except Exception:  # noqa: BLE001 - 清单读不到 = 无法证明哪行是新的
        logger.warning("could not list local models before merge import", exc_info=True)
        return []
    filtered: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if allowed_set is not None:
            owner = str(row.get("owner_principal") or "")
            if owner not in allowed_set:
                continue
        row_id = str(row.get("id") or "")
        if row_id and row_id in existing_ids:
            continue
        filtered.append(row)
    return filtered


def import_bundle_for_account(
    *, bundle: dict[str, Any], passphrase: str, actor: str
) -> dict[str, Any]:
    """已有账号合并导入外部备份：只合进导入人自己的数据，绝不碰账号树。

    ``actor`` 必须是本机已存在的账号；``is_root`` 不从调用方拿，从账号树
    里现查——主账号什么都能导，子账号只能导自己的包。
    """
    manager = get_identity_manager()
    actor = (actor or "").strip()
    node = manager.get_account(actor) if actor else None
    if node is None:
        raise _account_error(
            403, "ACCOUNT_BACKUP_NOT_OWN", "没有这个账号，无法导入备份"
        )
    is_root = bool(node.is_root)

    if isinstance(bundle, dict) and bundle.get("format") == "jarvis.cli-backup.encrypted/1":
        raise _account_error(
            400,
            "BUNDLE_CLI_FORMAT",
            "这是命令行导出的 .lhbak 包，不能在这里导入；请在装好贾维斯的电脑上"
            "用命令行恢复，或回到原来那台电脑，在备份页重新导出一份 JARVIS 核心数据迁移包（JSON）再导入。",
        )
    try:
        bundle_id = _backup.bundle_id_of(bundle)
    except _backup.BundleError as exc:
        raise _bundle_error(exc) from exc

    if manager.has_import_receipt(bundle_id):
        raise _account_error(
            409, "ACCOUNT_BACKUP_REPLAYED", "该核心数据迁移包已被导入，出于安全原因不能重复使用"
        )
    if _attempts_remaining(bundle_id) <= 0:
        raise _account_error(
            429, "ACCOUNT_BACKUP_LOCKED", "尝试次数过多，请更换迁移包或稍后再试"
        )

    try:
        payload = _backup.decrypt_bundle(bundle, passphrase)
    except _backup.BundleError as exc:
        remaining = _bump_attempt(bundle_id)
        manager.record_event(
            action="account.backup.import",
            actor=actor,
            target=bundle_id,
            outcome="denied",
            details={"error_code": exc.code, "attempts_remaining": remaining},
        )
        raise _bundle_error(exc) from exc

    # 差异包需先有基准全量：基准无导入回执时仍可合并（加法、安全），但
    # 如实报告 base_missing——数据可能不完整，需先补导基准全量包。
    kind = str(payload.get("kind") or "full")
    base_bundle_id = str(payload.get("base_bundle_id") or "") or None
    base_missing = bool(
        kind == "diff"
        and base_bundle_id
        and not manager.has_import_receipt(base_bundle_id)
    )

    identity_part = payload.get("identity")
    if not isinstance(identity_part, dict):
        _bump_attempt(bundle_id)
        raise _account_error(400, "BUNDLE_INVALID", "凭据包无效或口令错误")

    # ── 身份核对：包是谁的，只能进谁的账号 ──
    accounts = identity_part.get("accounts") or []
    principals = [
        str(item.get("principal") or "")
        for item in (accounts if isinstance(accounts, list) else [])
        if isinstance(item, dict) and str(item.get("principal") or "")
    ]
    exported_by = str(
        identity_part.get("exported_by") or payload.get("exported_by") or ""
    )
    if not is_root:
        if not principals:
            # 没有可用身份信息的旧包：无法证明是导入人自己的，子账号不能导。
            manager.record_event(
                action="account.backup.import",
                actor=actor,
                target=bundle_id,
                outcome="denied",
                details={"error_code": "ACCOUNT_BACKUP_NO_IDENTITY"},
            )
            raise _account_error(
                400,
                "ACCOUNT_BACKUP_NO_IDENTITY",
                "这份备份没有账号信息，没法确认是不是你的，不能导入。"
                "请回到原来那台电脑，重新导出一份新的备份再试。",
            )
        if any(principal != actor for principal in principals) or (
            exported_by and exported_by != actor
        ):
            manager.record_event(
                action="account.backup.import",
                actor=actor,
                target=bundle_id,
                outcome="denied",
                details={
                    "error_code": "ACCOUNT_BACKUP_NOT_OWN",
                    "members": sorted(set(principals)),
                    "exported_by": exported_by,
                },
            )
            raise _account_error(
                403,
                "ACCOUNT_BACKUP_NOT_OWN",
                "这份备份不是你的，不能导入到你的账号里。"
                "请用你自己导出的备份文件。",
            )

    # 主账号什么都能导（不过滤行）；子账号只写自己的 subtree——自己一人。
    allowed: Sequence[str] | None = None if is_root else (actor,)

    # ── 只合并数据部分：全程跳过 apply_backup_payload，绝不碰账号树 ──
    # 凭据不写回（credential_count 恒为 0）：账号已在本机存在，覆盖密码哈希
    # 等于不打招呼改了登录密码；Key 一律不随包恢复（沿用全新导入的规矩）。
    credential_count = 0
    model_count = 0
    secret_count = 0
    file_report = {"restored": 0, "skipped": 0}
    employee_report = {"restored": 0, "skipped": 0}
    goal_report = {"restored": 0, "skipped": 0}
    knowledge_report = {
        "chunks": 0, "chunks_skipped": 0, "hashes": 0, "hashes_skipped": 0,
    }
    workbench_report = {
        "groups": 0, "bots": 0, "group_chats": 0, "avatars": 0,
    }
    enterprise_report = {"documents": 0, "chunks": 0, "memories": 0}
    memory_report = {"imported": 0, "skipped": 0}
    conversation_report = {"imported": 0, "skipped": 0}
    kernel_report = {"imported": 0, "skipped": 0}
    profile_report = {"imported": 0, "skipped": 0}
    try:
        models = payload.get("models") or {}
        model_rows = models.get("rows") if isinstance(models, dict) else []
        model_count = _model_store().import_encrypted_rows(
            _merge_filter_model_rows(model_rows, allowed)
        )

        files = payload.get("files") or []
        file_report = _restore_files(
            files if isinstance(files, list) else [], allowed=allowed
        )
        file_report["source_path_rewrites"] = _rewrite_restored_source_paths(
            payload.get("source")
        )
        try:
            from ..artifacts.index import rewrite_workspace_paths

            file_report["path_rewrites"] = rewrite_workspace_paths()
        except Exception:  # noqa: BLE001 - 索引缺失/损坏不阻断文件恢复
            logger.warning("could not rewrite artifact paths after import", exc_info=True)
        employee_report = _restore_employees(
            _merge_filter_employees(payload.get("employees"), allowed)
        )
        goal_report = _restore_goals(
            _merge_filter_goals(payload.get("goals"), allowed)
        )
        knowledge_report = _restore_knowledge(
            payload.get("knowledge"), allowed=allowed
        )
        workbench_report = _restore_workbench(
            _merge_filter_workbench(payload.get("workbench"), allowed)
        )
        enterprise_report = _restore_knowledge_enterprise(
            _merge_filter_knowledge_enterprise(
                payload.get("knowledge_enterprise"), allowed
            )
        )
        memory_report = _restore_memory(
            _merge_filter_memory(payload.get("memory"), allowed)
        )
        conversation_report = _restore_conversations(
            _merge_filter_conversations(payload.get("conversations"), allowed)
        )
        kernel_report = _restore_kernel_memory(
            _merge_filter_kernel_memory(payload.get("kernel_memory"), allowed)
        )
        profile_report = _restore_personal_context(
            _merge_filter_personal_context(payload.get("personal_context"), allowed)
        )
    except (OSError, sqlite3.Error) as exc:
        if _is_storage_full(exc):
            manager.record_event(
                action="account.backup.import",
                actor=actor,
                target=bundle_id,
                outcome="denied",
                details={"error_code": "ACCOUNT_BACKUP_DISK_FULL"},
            )
            raise _account_error(
                507, "ACCOUNT_BACKUP_DISK_FULL",
                "目标机存储空间不足，导入已中止；清理磁盘后可重试同一迁移包",
            ) from exc
        raise

    # 把刚恢复的内核记忆立即映射进账号记忆表（与全新导入同一段逻辑）。
    migration_report: dict[str, Any] = {}
    try:
        from . import account_memory

        migration_report = account_memory.ensure_legacy_memory_migrated(force=True)
    except Exception:  # noqa: BLE001 - 已在场账号数据不受影响，下次访问可重试
        logger.warning("legacy memory migration after import failed", exc_info=True)

    manager.record_import_receipt(bundle_id)
    _clear_attempts(bundle_id)

    manager.record_event(
        action="account.backup.imported",
        actor=actor,
        target=actor,
        outcome="allowed",
        details={
            "bundle_id": bundle_id,
            "kind": kind,
            "base_bundle_id": base_bundle_id,
            "base_missing": base_missing,
            "mode": "existing_account_merge",
            "imported_by": actor,
            "members": sorted(set(principals)),
            "accounts": 0,
            "credentials": credential_count,
            "models": model_count,
            "model_keys_restored": secret_count,
            "files": file_report["restored"],
            "files_skipped": file_report["skipped"],
            "files_path_rewrites": file_report.get("path_rewrites", 0),
            "employees": employee_report["restored"],
            "employees_skipped": employee_report["skipped"],
            "goals": goal_report["restored"],
            "goals_skipped": goal_report["skipped"],
            "knowledge_chunks": knowledge_report["chunks"],
            "knowledge_chunks_skipped": knowledge_report["chunks_skipped"],
            "knowledge_hashes": knowledge_report["hashes"],
            "workbench_groups": workbench_report["groups"],
            "workbench_bots": workbench_report["bots"],
            "workbench_group_chats": workbench_report["group_chats"],
            "knowledge_enterprise_documents": enterprise_report["documents"],
            "knowledge_enterprise_chunks": enterprise_report["chunks"],
            "knowledge_enterprise_memories": enterprise_report["memories"],
            "memory": memory_report["imported"],
            "memory_skipped": memory_report["skipped"],
            "conversations": conversation_report["imported"],
            "conversations_skipped": conversation_report["skipped"],
            "kernel_memory": kernel_report["imported"],
            "kernel_memory_skipped": kernel_report["skipped"],
            "personal_context": profile_report["imported"],
            "memory_migrated": migration_report.get("entries", 0),
        },
    )

    merged_total = (
        file_report["restored"]
        + employee_report["restored"]
        + goal_report["restored"]
        + knowledge_report["chunks"]
        + workbench_report["groups"]
        + workbench_report["bots"]
        + enterprise_report["documents"]
        + enterprise_report["memories"]
        + memory_report["imported"]
        + conversation_report["imported"]
        + kernel_report["imported"]
        + profile_report["imported"]
    )
    return {
        "ok": True,
        "kind": kind,
        "base_bundle_id": base_bundle_id,
        "base_missing": base_missing,
        "mode": "existing_account_merge",
        "imported_by": actor,
        "accounts": 0,
        "credentials": credential_count,
        "models": model_count,
        "model_keys_restored": secret_count,
        "files": file_report,
        "employees": employee_report,
        "goals": goal_report,
        "knowledge": knowledge_report,
        "workbench": workbench_report,
        "knowledge_enterprise": enterprise_report,
        "memory": memory_report,
        "conversations": conversation_report,
        "kernel_memory": kernel_report,
        "personal_context": profile_report,
        "memory_migrated": migration_report.get("entries", 0),
        "merged": merged_total,
        "manifest": _manifest_with_disclosure(payload.get("manifest")),
        "token_policy": dict(_TOKEN_POLICY),
        "notice": (
            core_package_disclosure_zh()
            + f"已把你自己的核心数据合进来：共 {merged_total} 条（记忆 "
            f"{memory_report['imported']} 条、对话 {conversation_report['imported']} 条、"
            f"文件 {file_report['restored']} 个、员工 {employee_report['restored']} 名、"
            f"目标 {goal_report['restored']} 个、知识 {knowledge_report['chunks']} 段、"
            f"工作台分组 {workbench_report['groups']} 个、Bot {workbench_report['bots']} 个、"
            f"企业文档 {enterprise_report['documents']} 篇）。"
            "现场已有的数据一条没动，登录密码也没动；账号树没有变。"
            + (
                "包里没有模型 Key：新增的模型配置已恢复，但 Key 需要重新填，"
                "请到「设置 → 模型与 Key」把每个模型的 Key 填一次，填好就能正常聊天。"
                if model_count
                else ""
            )
        ),
    }


# --------------------------------------------------------------------------- #
# 已登录接口：已有账号合并导入（全新实例认领仍在禁区 owner_data.py 的
# /backup/import；这里绝不碰它）
# --------------------------------------------------------------------------- #

owner_router = APIRouter(prefix="/v1/owner", tags=["owner"])


class _ExistingImportRequest(BaseModel):
    bundle: dict[str, Any]
    passphrase: str = Field(..., min_length=8, max_length=256)


@owner_router.post("/backup/import-existing")
def import_existing_backup(
    payload: _ExistingImportRequest,
    context: AccountContext = Depends(_require_account_principal),
) -> dict[str, Any]:
    """已有账号合并导入外部备份：只合进本人的数据，绝不碰账号树。

    已登录接口（``AccountContext`` 鉴权）：子账号只能导自己的包，别人的包
    在 :func:`import_bundle_for_account` 里按身份核对拒绝；主账号什么都能导。
    ViewAs 只读视角的写操作由 ``ViewAsReadOnlyMiddleware`` 在路由前拦掉。
    """
    try:
        return import_bundle_for_account(
            bundle=payload.bundle,
            passphrase=payload.passphrase,
            actor=context.principal,
        )
    except _accounts.AccountError as exc:
        raise _from_account_error(exc) from exc
    except Exception:  # noqa: BLE001 - 账号面不得 500 裸奔
        logger.exception("existing-account backup import failed")
        raise _deny(500, "ACCOUNT_INTERNAL_ERROR", "服务暂时不可用") from None
