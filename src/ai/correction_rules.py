"""机主纠错回路：纠正规矩库（第三季 S3-2，规格第六节「机主纠错回路」）。

定版口径（八-ter 第 2 项）：机主纠正沉淀为 Bot 常驻规矩（进角色卡/
规矩库），永不二犯，可查可撤销；与记忆系统共用底子。

本模块是这套机制的唯一实现处：

- **规矩库**：一条规矩 = {id, bot（适用 Bot 名 / ``"*"`` 全局）, content
  （规矩内容）, source（来源纠正原文摘要）, created_at（生效时间）,
  created_by, status（``active`` 生效 / ``revoked`` 已撤销）,
  revoked_at / revoked_by / revoke_reason, history（新增/撤销留痕）}。
- **落盘口径（为什么不塞进 Bot 记录、也不另起数据库）**：试用期
  （S3-1）把状态落 Bot 本体，是因为试用期只属于单个 Bot；纠正规矩有
  **全局作用域**——全局规矩没有归属 Bot 记录可挂，且机主需要按 id
  跨 Bot 查询/撤销。因此规矩独立成一份记录，但**共用同一套存储底子**：
  路径经 ``src/common/data_paths.resolve_store_path`` 解析（与员工库、
  预算表、记忆/会话库落在同一个数据根 / 工作区根下），写入走
  ``src/common/atomic_write`` 的原子写 + 文件锁，新增/撤销经 audit
  kernel 留痕（与 ``src/ai/probation.py`` 同一口径）。不引入新数据库
  引擎、不建第二套审计。
- **生效机制**：:func:`correction_rules_block` 把某 Bot 的全部生效规矩
  （全局 + 该 Bot 专属）渲染成上下文段，由执行上下文组装点注入：
  ``src/ai/employee.py`` 的 ``Agent.execute``（Bot 领活/生成时，动态
  读取——新增/撤销立即生效，不需重建 Agent）与
  ``src/ai/jarvis.py`` 的 ``JarvisAssistant._build_messages``（主助手
  注入全局规矩）。撤销后该规矩不再出现在任何上下文里。
- **沉淀入口**：服务层函数 :func:`add_correction_rule` /
  :func:`list_correction_rules` / :func:`revoke_correction_rule`；
  网关面在 ``src/gateway/employees_ext.py``（按 Bot 列出/新增/撤销 +
  全局端点）；聊天面是 ``src/ai/tools/kernel_tools.py`` 的
  ``list_correction_rules`` / ``manage_correction_rules`` 工具。
  **纠正的自动识别不在本线范围**：只有机主显式说「记成规矩」时经上述
  入口沉淀，本模块不从自由对话里猜测哪句是纠正。

撤销是状态变更不是删除：被撤销的规矩保留在库里（可查、带撤销人与
时间），只是不再生效、不再注入。
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from src.common.atomic_write import (
    StorageWriteError,
    atomic_write_bytes,
    exclusive_file_lock,
)
from src.common.data_paths import (
    effective_store_read_path,
    legacy_store_filename,
    resolve_store_path,
)

logger = logging.getLogger("jarvis.ai.correction_rules")

_FILENAME = "jarvis_correction_rules.json"
_VERSION = 1

#: 全局作用域标记：bot 字段为此值 = 对所有 Bot 生效。
GLOBAL_SCOPE = "*"

#: 机主在入口处可能用的全局别名，统一归一为 GLOBAL_SCOPE。
_GLOBAL_ALIASES = frozenset({"", "*", "global", "all", "全局", "所有", "全部"})

STATUS_ACTIVE = "active"
STATUS_REVOKED = "revoked"

_BOT_LIMIT = 128
_CONTENT_LIMIT = 2000
_SOURCE_LIMIT = 500
_HISTORY_LIMIT = 50

_PROCESS_WRITE_LOCK = threading.Lock()

#: 注入上下文时的段首（测试与排查都认这一行）。
BLOCK_HEADER = "## 机主纠错规矩（常驻规矩，必须遵守）"


class CorrectionRuleError(ValueError):
    """规矩参数本身不合法：调用方应按 400 处理。"""


class CorrectionRuleStoreError(RuntimeError):
    """规矩库读写失败：调用方必须当成"本次操作没有完成"。"""


def default_path() -> str:
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    return resolve_store_path(
        _FILENAME,
        os.path.join(repo_root, f".{_FILENAME}"),
        workspace=True,
        env_var="JARVIS_CORRECTION_RULES_DB",
    )


def legacy_default_path() -> str:
    """改名前旧名路径（与 default_path 同一解析口径，只换文件名）。

    显式环境变量 ``JARVIS_CORRECTION_RULES_DB`` 已设时，旧名解析返回同一
    显式路径（legacy == new），回退自然失效——显式路径由调用方负责。
    """
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    legacy_name = legacy_store_filename(_FILENAME)
    return resolve_store_path(
        legacy_name,
        os.path.join(repo_root, f".{legacy_name}"),
        workspace=True,
        env_var="JARVIS_CORRECTION_RULES_DB",
    )


def normalise_scope(bot: Any) -> str:
    """Bot 作用域归一：全局别名 → ``"*"``；其余按 Bot 名（去空白）。"""
    raw = str(bot or "").strip()
    if raw.lower() in _GLOBAL_ALIASES or raw in _GLOBAL_ALIASES:
        return GLOBAL_SCOPE
    if len(raw) > _BOT_LIMIT:
        raise CorrectionRuleError(f"Bot 名过长（上限 {_BOT_LIMIT} 字符）。")
    return raw


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    """审计留痕（与 probation 同口径：best effort，失败只记日志不伪造）。"""
    try:
        from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

        get_audit_store().log_event(
            event_type=AuditEventType.STATE_CHANGE,
            principal_id=principal or "owner",
            scope=AuditScope.L1,
            outcome=outcome,
            details={"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计不可用不阻断机制本身，但不假装成功
        logger.warning("correction rule audit failed: %s", action, exc_info=True)


def _normalise_rule(raw: Any) -> Optional[Dict[str, Any]]:
    """把磁盘上的一条原始记录归一成恒定形状；损坏条目返回 None（跳过）。"""
    if not isinstance(raw, dict):
        return None
    rule_id = str(raw.get("id") or "").strip()
    content = str(raw.get("content") or "").strip()
    if not rule_id or not content:
        return None
    status = str(raw.get("status") or STATUS_ACTIVE)
    if status not in (STATUS_ACTIVE, STATUS_REVOKED):
        status = STATUS_ACTIVE
    try:
        scope = normalise_scope(raw.get("bot"))
    except CorrectionRuleError:
        return None
    return {
        "id": rule_id,
        "bot": scope,
        "scope": "global" if scope == GLOBAL_SCOPE else "bot",
        "content": content,
        "source": str(raw.get("source") or "")[:_SOURCE_LIMIT],
        "status": status,
        "created_at": raw.get("created_at"),
        "created_by": str(raw.get("created_by") or "owner"),
        "revoked_at": raw.get("revoked_at"),
        "revoked_by": str(raw.get("revoked_by") or ""),
        "revoke_reason": str(raw.get("revoke_reason") or ""),
        "history": list(raw.get("history") or [])
        if isinstance(raw.get("history"), list)
        else [],
    }


class CorrectionRuleStore:
    """纠正规矩库：单 JSON 文件持久化（底子见模块 docstring）。"""

    def __init__(self, path: Optional[str] = None):
        self.path = path or default_path()
        # 改名前旧名回退：自动解析路径时，若新文件不存在、旧文件存在，
        # 读旧文件、写新文件（见 _read_all）；显式传 path 时不回退。
        self._legacy_path = None if path is not None else legacy_default_path()
        self._lock = threading.RLock()

    # ─── 读写底座 ────────────────────────────────────────────────

    def _read_all(self) -> List[Dict[str, Any]]:
        read_path = effective_store_read_path(self.path, self._legacy_path)
        try:
            with open(read_path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
        except FileNotFoundError:
            return []
        except (OSError, json.JSONDecodeError) as exc:
            raise CorrectionRuleStoreError(
                f"规矩库读取失败（{read_path}）：{exc}"
            ) from exc
        rules = doc.get("rules") if isinstance(doc, dict) else None
        if not isinstance(rules, list):
            return []
        out: List[Dict[str, Any]] = []
        for raw in rules:
            rule = _normalise_rule(raw)
            if rule is not None:
                out.append(rule)
        return out

    def _write_all(self, rules: List[Dict[str, Any]]) -> None:
        doc = {"version": _VERSION, "rules": rules}
        payload = json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8")
        try:
            with exclusive_file_lock(self.path + ".lock", description="规矩库"):
                atomic_write_bytes(self.path, payload)
        except StorageWriteError as exc:
            raise CorrectionRuleStoreError(str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - 锁/写失败统一成存储错误
            raise CorrectionRuleStoreError(
                f"规矩库写入失败（{self.path}）：{exc}"
            ) from exc

    # ─── 新增 / 查询 / 撤销 ─────────────────────────────────────

    def add_rule(
        self,
        bot: Any,
        content: str,
        source: str = "",
        by: str = "owner",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """把一条机主纠正沉淀为常驻规矩并落盘；返回落盘后的规矩。"""
        text = str(content or "").strip()
        if not text:
            raise CorrectionRuleError("规矩内容不能为空。")
        if len(text) > _CONTENT_LIMIT:
            raise CorrectionRuleError(f"规矩内容过长（上限 {_CONTENT_LIMIT} 字符）。")
        scope = normalise_scope(bot)
        ts = float(now if now is not None else time.time())
        rule: Dict[str, Any] = {
            "id": f"rule-{uuid.uuid4().hex[:12]}",
            "bot": scope,
            "scope": "global" if scope == GLOBAL_SCOPE else "bot",
            "content": text,
            "source": str(source or "").strip()[:_SOURCE_LIMIT],
            "status": STATUS_ACTIVE,
            "created_at": ts,
            "created_by": str(by or "owner"),
            "revoked_at": None,
            "revoked_by": "",
            "revoke_reason": "",
            "history": [
                {"event": "created", "at": ts, "by": str(by or "owner")}
            ],
        }
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                rules = self._read_all()
                rules.append(rule)
                self._write_all(rules)
        _audit(
            "correction_rule.add",
            str(by or "owner"),
            "success",
            {"rule_id": rule["id"], "bot": scope, "content": text[:200]},
        )
        return dict(rule)

    def list_rules(
        self,
        bot: Any = None,
        *,
        include_revoked: bool = False,
        effective_for: Any = None,
    ) -> List[Dict[str, Any]]:
        """列出规矩。

        ``bot`` 给定：只列该作用域的规矩（``bot="*"`` 只列全局）。
        ``effective_for`` 给定：列对该 Bot **生效**的全部规矩（全局 +
        该 Bot 专属）——这是「按 Bot 查全部生效规矩」的口径。
        两者都不给：列全库。默认只列生效中的，``include_revoked``
        为 True 时连已撤销的一并列出（撤销留痕可查）。
        """
        rules = self._read_all()
        if effective_for is not None:
            target = normalise_scope(effective_for)
            rules = [
                r for r in rules if r["bot"] in (GLOBAL_SCOPE, target)
            ]
            # 全局在前、专属在后（稳定排序，组内保持落盘先后）。
            rules.sort(key=lambda r: 0 if r["bot"] == GLOBAL_SCOPE else 1)
        elif bot is not None:
            scope = normalise_scope(bot)
            rules = [r for r in rules if r["bot"] == scope]
        if not include_revoked:
            rules = [r for r in rules if r["status"] == STATUS_ACTIVE]
        return [dict(r) for r in rules]

    def get_rule(self, rule_id: str) -> Optional[Dict[str, Any]]:
        rid = str(rule_id or "").strip()
        for rule in self._read_all():
            if rule["id"] == rid:
                return dict(rule)
        return None

    def revoke_rule(
        self,
        rule_id: str,
        by: str = "owner",
        reason: str = "",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """撤销一条规矩：状态改 revoked 并留痕，记录不删除。

        幂等：已撤销的规矩再撤销直接返回现状（不重复记审计）。
        """
        rid = str(rule_id or "").strip()
        if not rid:
            raise CorrectionRuleError("缺少规矩 id。")
        ts = float(now if now is not None else time.time())
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                rules = self._read_all()
                target: Optional[Dict[str, Any]] = None
                for rule in rules:
                    if rule["id"] == rid:
                        target = rule
                        break
                if target is None:
                    raise CorrectionRuleError(f"没有这条规矩：{rid}")
                if target["status"] == STATUS_REVOKED:
                    return dict(target)
                target["status"] = STATUS_REVOKED
                target["revoked_at"] = ts
                target["revoked_by"] = str(by or "owner")
                target["revoke_reason"] = str(reason or "")[:_SOURCE_LIMIT]
                history = target.setdefault("history", [])
                history.append(
                    {
                        "event": "revoked",
                        "at": ts,
                        "by": str(by or "owner"),
                        "reason": str(reason or ""),
                    }
                )
                if len(history) > _HISTORY_LIMIT:
                    del history[: len(history) - _HISTORY_LIMIT]
                self._write_all(rules)
        _audit(
            "correction_rule.revoke",
            str(by or "owner"),
            "success",
            {"rule_id": rid, "bot": target["bot"], "reason": str(reason or "")},
        )
        return dict(target)

    # ─── 生效面 ──────────────────────────────────────────────────

    def active_rules_for(self, bot: Any) -> List[Dict[str, Any]]:
        """对某 Bot 生效的规矩：全局在前、专属在后，各按生效时间升序。"""
        return self.list_rules(effective_for=bot)

    def rules_block_for(self, bot: Any) -> str:
        """渲染注入执行上下文的规矩段；无生效规矩时返回空串（不塞噪声）。"""
        rules = self.active_rules_for(bot)
        if not rules:
            return ""
        lines = [
            BLOCK_HEADER,
            "以下规矩来自机主纠正，是常驻要求：执行任何任务都必须遵守，"
            "与一般习惯冲突时以规矩为准，绝不重犯已被纠正的做法。",
        ]
        for rule in rules:
            tag = "全局" if rule["bot"] == GLOBAL_SCOPE else f"Bot {rule['bot']}"
            lines.append(f"- （{tag}）{rule['content']}")
        return "\n".join(lines)


# ─── 默认库（进程内单例）+ 服务层函数 ────────────────────────────

_default_store: Optional[CorrectionRuleStore] = None
_default_lock = threading.Lock()


def get_default_store() -> CorrectionRuleStore:
    global _default_store
    with _default_lock:
        if _default_store is None:
            _default_store = CorrectionRuleStore()
        return _default_store


def reset_default_store() -> None:
    """测试/换路径时清掉默认库单例（下次取用按当前环境重新解析路径）。"""
    global _default_store
    with _default_lock:
        _default_store = None


def add_correction_rule(
    bot: Any,
    content: str,
    source: str = "",
    by: str = "owner",
    store: Optional[CorrectionRuleStore] = None,
) -> Dict[str, Any]:
    """沉淀一条纠正规矩（服务层入口：网关/聊天工具都走这里）。"""
    return (store or get_default_store()).add_rule(
        bot, content, source=source, by=by
    )


def list_correction_rules(
    bot: Any = None,
    *,
    include_revoked: bool = False,
    effective_for: Any = None,
    store: Optional[CorrectionRuleStore] = None,
) -> List[Dict[str, Any]]:
    """查询规矩（服务层入口）。语义见 CorrectionRuleStore.list_rules。"""
    return (store or get_default_store()).list_rules(
        bot, include_revoked=include_revoked, effective_for=effective_for
    )


def revoke_correction_rule(
    rule_id: str,
    by: str = "owner",
    reason: str = "",
    store: Optional[CorrectionRuleStore] = None,
) -> Dict[str, Any]:
    """撤销一条规矩（服务层入口）：留痕不删史，撤销后立即不再注入。"""
    return (store or get_default_store()).revoke_rule(
        rule_id, by=by, reason=reason
    )


def correction_rules_block(
    bot: Any, store: Optional[CorrectionRuleStore] = None
) -> str:
    """某 Bot 的生效规矩上下文段（执行上下文组装点调用）。

    读库失败时返回空串并记 warning：规矩注入失败不能打断 Bot 干活，
    但绝不静默——日志里要能查到这次没注入上。
    """
    try:
        return (store or get_default_store()).rules_block_for(bot)
    except Exception:  # noqa: BLE001 - 见 docstring
        logger.warning("correction rules block failed for bot=%s", bot, exc_info=True)
        return ""


__all__ = [
    "BLOCK_HEADER",
    "GLOBAL_SCOPE",
    "STATUS_ACTIVE",
    "STATUS_REVOKED",
    "CorrectionRuleError",
    "CorrectionRuleStore",
    "CorrectionRuleStoreError",
    "add_correction_rule",
    "correction_rules_block",
    "default_path",
    "get_default_store",
    "list_correction_rules",
    "normalise_scope",
    "reset_default_store",
    "revoke_correction_rule",
]
