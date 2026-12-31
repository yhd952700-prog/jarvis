"""机主纠错回路：纠正规矩库（第三季 S3-2，规格第六节「机主纠错回路」）。

定版口径（八-ter 第 2 项）：机主纠正沉淀为 Bot 常驻规矩（进角色卡/
规矩库），永不二犯，可查可撤销；与记忆系统共用底子。

本模块是这套机制的唯一实现处：

- **规矩库**：一条规矩 = {id, bot（适用 Bot 名 / ``"*"`` 全局）, content
  （规矩内容）, source（来源纠正原文摘要）, created_at（生效时间）,
  created_by, status（``active`` 生效 / ``revoked`` 已撤销）,
  revoked_at / revoked_by / revoke_reason, history（新增/撤销留痕）}。
- **落盘口径**：规矩独立成一份记录，但共用同一套存储底子：路径经
  ``src/common/data_paths.resolve_store_path`` 解析，写入走
  ``src/common/atomic_write`` 的原子写 + 文件锁，新增/撤销经 audit
  kernel 留痕。不引入新数据库引擎、不建第二套审计。
- **生效机制**：:func:`correction_rules_block` 把某 Bot 的全部生效规矩
  （全局 + 该 Bot 专属）渲染成上下文段，由执行上下文组装点注入：
  ``src/ai/employee.py`` 的 ``Agent.execute`` 与 ``src/ai/jarvis.py``
  的 ``JarvisAssistant._build_messages``。撤销后该规矩不再注入。
- **沉淀入口**：服务层函数 :func:`add_correction_rule` /
  :func:`list_correction_rules` / :func:`revoke_correction_rule`；
  网关面在 ``src/gateway/employees_ext.py``；聊天面是
  ``src/ai/tools/kernel_tools.py`` 的工具。纠正的自动识别不在本线
  范围：只有机主显式说「记成规矩」时经上述入口沉淀。

撤销是状态变更不是删除：被撤销的规矩保留在库里（可查、带撤销人与
时间），只是不再生效、不再注入。

判定唯一权威是 TS 核心
``sidecar/src/correction-rules-judgement.ts``
（双引擎 296A 真移植，判定形态 Paperclip MIT
validators，IPC ``correction.rules``）：scope 别名
归一与 Bot 名上限、content 非空与上限门、
source/reason 截断上限、磁盘行归一、list 选取
（effective 全局在前稳定序/按 scope 过滤/
include_revoked）、get 首命中、revoke 存在门/
已撤销幂等/history 修剪、rules_block 标签选取。
此前 Python 判定已删，本模块只做分阶段探针适配
保旧序（content 先于 scope、effective 忽略 bot
参数、撤销幂等不写不审计），typed facts 进 IPC
（等值/真值布尔、文本长度），bot/content/source/
reason/by/id 原文不进 IPC，值与错误文案本地回填，
JSON 存储/锁/时钟/uuid/审计留 Python 数据面。
本面无 Space 绑定，信封走 global_legacy 由 TS
裁定，payload Space 主张不符拒绝。核心不可用
上抛 fail-closed，绝不本地编造判定。

收窄登记：网关/工具有界 plain str 输入与
add_rule/revoke_rule 写的 JSON 形 store 行。
怪癖保：全局别名 ASCII 大小写不敏感、中文别名
精确匹配；revoke_reason 截断 500 而 history
reason 不截断；磁盘行未知 status 回落 active、
非 list history 回落空。
"""

from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from src.common.rule_value import (
    finite_epoch_or_none,
    rule_label_or_none,
    rule_text_or_none,
    single_line_for_block,
    stored_text_or_empty,
)
from src.common.state_audit import state_change_audit
from src.common.atomic_write import (
    StorageWriteError,
    atomic_write_bytes,
    exclusive_file_lock,
)
from src.common.data_paths import (
    effective_store_read_path,
    legacy_store_filename,
    workspace_store_path,
)

logger = logging.getLogger("jarvis.ai.correction_rules")

_FILENAME = "jarvis_correction_rules.json"
_VERSION = 1

#: 全局作用域标记：bot 字段为此值 = 对所有 Bot 生效。
GLOBAL_SCOPE = "*"

#: 机主在入口处可能用的全局别名，统一归一为 GLOBAL_SCOPE。
#: 只作等值探针的对照表；归一判定在 TS 核心。
_GLOBAL_ALIASES = ("", "*", "global", "all", "全局", "所有", "全部")

STATUS_ACTIVE = "active"
STATUS_REVOKED = "revoked"

_PROCESS_WRITE_LOCK = threading.Lock()

#: 注入上下文时的段首（测试与排查都认这一行）。
BLOCK_HEADER = "## 机主纠错规矩（常驻规矩，必须遵守）"


class CorrectionRuleError(ValueError):
    """规矩参数本身不合法：调用方应按 400 处理。"""


class CorrectionRuleStoreError(RuntimeError):
    """规矩库读写失败：调用方必须当成"本次操作没有完成"。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.correction_rules_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("correction_rules", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"correction rules probe {source} failed "
            "without a captured error")
    return verdict


def _scope_fact(raw: str) -> dict[str, Any]:
    """Equality/length facts for one stripped scope
    text; the text itself never crosses IPC."""
    lowered = raw.lower()
    return {
        "eq_lower": [bool(lowered == alias)
                     for alias in _GLOBAL_ALIASES],
        "eq_raw": [bool(raw == alias)
                   for alias in _GLOBAL_ALIASES],
        "length": len(raw),
    }


def _scope_gate(bot: Any) -> tuple[str, str]:
    """Probe the legacy normalise_scope coercion in
    order; the TS core decides alias/limit. Returns
    (scope text, scope kind)."""
    errors: dict[str, BaseException] = {}
    raw = ""
    fact: dict[str, Any] = {
        "eq_lower": [False] * len(_GLOBAL_ALIASES),
        "eq_raw": [False] * len(_GLOBAL_ALIASES),
        "length": 0,
    }
    if bot is not None and (type(bot) is not str
                            or rule_label_or_none(bot, max_len=10000) is None):
        raise CorrectionRuleError("Bot 名须为单行文本。")
    try:
        raw = (bot or "").strip()
        fact = _scope_fact(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["scope_probe"] = exc
    verdict = _judge(
        {"phase": "scope", **fact,
         "error_source": "scope_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_bot_long":
        raise CorrectionRuleError("Bot 名过长（上限 128 字符）。")
    kind = str(verdict["scope_kind"])
    return (GLOBAL_SCOPE if kind == "global" else raw), kind


def default_path() -> str:
    return workspace_store_path(_FILENAME, env_var="JARVIS_CORRECTION_RULES_DB")


def legacy_default_path() -> str:
    """改名前旧名路径（与 default_path 同一解析口径，只换文件名）。

    显式环境变量 ``JARVIS_CORRECTION_RULES_DB`` 已设时，旧名解析返回同一
    显式路径（legacy == new），回退自然失效——显式路径由调用方负责。
    """
    return workspace_store_path(
        legacy_store_filename(_FILENAME),
        env_var="JARVIS_CORRECTION_RULES_DB",
    )


def normalise_scope(bot: Any) -> str:
    """Bot 作用域归一：全局别名 → ``"*"``；其余按 Bot 名（去空白）。"""
    scope, _kind = _scope_gate(bot)
    return scope


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    """审计留痕（与 probation 同口径：best effort，失败只记日志不伪造）。"""
    state_change_audit(action, principal, outcome, details,
                       fallback_principal="owner",
                       log_label="correction rule audit failed", logger=logger)


def _normalise_rows(raw_rows: list[Any]) -> list[dict[str, Any]]:
    """Probe disk rows in legacy order; the TS core
    decides keep/drop, status, scope kind and the
    source truncation. Text refills locally."""
    probed: list[dict[str, Any]] = []
    facts: List[dict[str, Any]] = []
    for raw in raw_rows:
        if not isinstance(raw, dict):
            facts.append({"is_dict": False, "id_empty": True,
                          "content_empty": True,
                          **_scope_fact(""),
                          "status_eq": [False, False],
                          "source_length": 0,
                          "history_list": False})
            probed.append({})
            continue
        rule_id = stored_text_or_empty(raw.get("id"), max_len=200).strip()
        content = stored_text_or_empty(
            raw.get("content"), max_len=2000, multiline=True).strip()
        status_text = stored_text_or_empty(raw.get("status"), max_len=32) or STATUS_ACTIVE
        bot_ok = raw.get("bot") is None or rule_label_or_none(raw.get("bot"), max_len=128) is not None
        bot_raw = stored_text_or_empty(raw.get("bot"), max_len=128).strip() if bot_ok else ""
        if not bot_ok:
            content = ""
        source_text = stored_text_or_empty(raw.get("source"), max_len=10000, multiline=True)
        facts.append({
            "is_dict": True,
            "id_empty": not rule_id,
            "content_empty": not content,
            **_scope_fact(bot_raw),
            "status_eq": [bool(status_text == STATUS_ACTIVE),
                          bool(status_text == STATUS_REVOKED)],
            "source_length": len(source_text),
            "history_list": isinstance(raw.get("history"), list),
        })
        probed.append({
            "id": rule_id, "content": content, "bot_raw": bot_raw,
            "source": source_text, "raw": raw,
        })
    verdict = _judge(
        {"phase": "normalise_rows", "rows": facts}, {})
    out: list[dict[str, Any]] = []
    for item, row_verdict in zip(probed, verdict["rows"], strict=True):
        if not row_verdict.get("keep"):
            continue
        raw = item["raw"]
        kind = str(row_verdict["scope_kind"])
        scope = GLOBAL_SCOPE if kind == "global" else item["bot_raw"]
        out.append({
            "id": item["id"],
            "bot": scope,
            "scope": kind,
            "content": item["content"],
            "source": item["source"][:int(row_verdict["source_keep"])],
            "status": str(row_verdict["status"]),
            "created_at": finite_epoch_or_none(raw.get("created_at")),
            "created_by": stored_text_or_empty(raw.get("created_by"), max_len=200).strip() or "owner",
            "revoked_at": finite_epoch_or_none(raw.get("revoked_at")),
            "revoked_by": stored_text_or_empty(raw.get("revoked_by"), max_len=200).strip(),
            "revoke_reason": stored_text_or_empty(raw.get("revoke_reason"), max_len=2000, multiline=True),
            "history": [h for h in list(raw.get("history") or []) if isinstance(h, dict)][:100]
            if row_verdict.get("history_list")
            else [],
        })
    return out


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
        return _normalise_rows(rules)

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
        if rule_text_or_none(content, max_len=100000, multiline=True) is None:
            raise CorrectionRuleError("规矩内容须为文本。")
        by_label = rule_label_or_none(by, max_len=200) if by else "owner"
        if by_label is None:
            raise CorrectionRuleError("记录人须为单行文本。")
        if source and rule_text_or_none(source, max_len=100000, multiline=True) is None:
            raise CorrectionRuleError("来源须为文本。")
        errors: dict[str, BaseException] = {}
        text = ""
        try:
            text = content.strip()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["content_probe"] = exc
        verdict = _judge(
            {"phase": "content", "empty": not text,
             "length": len(text),
             "error_source": "content_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_content_empty":
            raise CorrectionRuleError("规矩内容不能为空。")
        if verdict.get("action") == "refuse_content_long":
            raise CorrectionRuleError("规矩内容过长（上限 2000 字符）。")
        scope, kind = _scope_gate(bot)
        ts = float(now if now is not None else time.time())
        errors = {}
        source_text = ""
        try:
            source_text = (source or "").strip()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["source_probe"] = exc
        verdict = _judge(
            {"phase": "add_tail",
             "source_length": len(source_text),
             "error_source": "source_probe" if errors else None},
            errors)
        rule: Dict[str, Any] = {
            "id": f"rule-{uuid.uuid4().hex[:12]}",
            "bot": scope,
            "scope": kind,
            "content": text,
            "source": source_text[:int(verdict["source_keep"])],
            "status": STATUS_ACTIVE,
            "created_at": ts,
            "created_by": by_label or "owner",
            "revoked_at": None,
            "revoked_by": "",
            "revoke_reason": "",
            "history": [
                {"event": "created", "at": ts, "by": by_label or "owner"}
            ],
        }
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                rules = self._read_all()
                for existing in rules:
                    if (existing["status"] == STATUS_ACTIVE
                            and existing["bot"] == scope
                            and existing["content"] == text):
                        return dict(existing)
                if len(rules) >= 1000:
                    raise CorrectionRuleError("规矩库已达上限（1000 条），先撤销旧规矩。")
                rules.append(rule)
                self._write_all(rules)
        _audit(
            "correction_rule.add",
            by_label or "owner",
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
        errors: dict[str, BaseException] = {}
        scope_fact: dict[str, Any] = {
            "eq_lower": [False] * len(_GLOBAL_ALIASES),
            "eq_raw": [False] * len(_GLOBAL_ALIASES),
            "length": 0,
        }
        target_raw = ""
        probe_arg = effective_for if effective_for is not None else bot
        if probe_arg is not None and rule_label_or_none(probe_arg, max_len=10000) is None:
            raise CorrectionRuleError("Bot 名须为单行文本。")
        if probe_arg is not None:
            try:
                target_raw = (probe_arg or "").strip()
                scope_fact = _scope_fact(target_raw)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["scope_probe"] = exc
        verdict = _judge(
            {"phase": "list",
             "effective_present": effective_for is not None,
             "bot_present": bot is not None,
             "scope": scope_fact,
             "include_revoked": bool(include_revoked),
             "rows": [{
                 "bot_global": bool(r["bot"] == GLOBAL_SCOPE),
                 "bot_eq_target": bool(r["bot"] == target_raw),
                 "status_active": bool(
                     r["status"] == STATUS_ACTIVE),
             } for r in rules],
             "error_source": "scope_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_bot_long":
            raise CorrectionRuleError("Bot 名过长（上限 128 字符）。")
        return [dict(rules[index]) for index in verdict["indices"]]

    def get_rule(self, rule_id: str) -> Optional[Dict[str, Any]]:
        if rule_label_or_none(rule_id, max_len=200) is None:
            return None
        errors: dict[str, BaseException] = {}
        rid = ""
        try:
            rid = rule_id.strip()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["id_probe"] = exc
        rules = self._read_all() if not errors else []
        verdict = _judge(
            {"phase": "find",
             "matches": [bool(r["id"] == rid) for r in rules],
             "error_source": "id_probe" if errors else None},
            errors)
        if verdict.get("action") == "found":
            return dict(rules[int(verdict["index"])])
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
        if rule_label_or_none(rule_id, max_len=200) is None:
            raise CorrectionRuleError("规矩 id 须为单行文本。")
        by_label = rule_label_or_none(by, max_len=200) if by else "owner"
        if by_label is None:
            raise CorrectionRuleError("撤销人须为单行文本。")
        if reason and rule_text_or_none(reason, max_len=100000, multiline=True) is None:
            raise CorrectionRuleError("撤销原因须为文本。")
        errors: dict[str, BaseException] = {}
        rid = ""
        try:
            rid = rule_id.strip()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["id_probe"] = exc
        verdict = _judge(
            {"phase": "revoke_gate", "empty": not rid,
             "error_source": "id_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_missing_id":
            raise CorrectionRuleError("缺少规矩 id。")
        ts = float(now if now is not None else time.time())
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                rules = self._read_all()
                verdict = _judge(
                    {"phase": "revoke_find",
                     "matches": [bool(r["id"] == rid) for r in rules],
                     "revoked": [bool(
                         r["status"] == STATUS_REVOKED)
                         for r in rules],
                     "history_lens": [len(r["history"])
                                      for r in rules]},
                    {})
                if verdict.get("action") == "refuse_missing":
                    raise CorrectionRuleError(f"没有这条规矩：{rid}")
                target = rules[int(verdict["index"])]
                if verdict.get("action") == "idempotent":
                    return dict(target)
                errors = {}
                reason_text = ""
                try:
                    reason_text = reason or ""
                except BaseException as exc:  # noqa: BLE001
                    errors["reason_probe"] = exc
                tail = _judge(
                    {"phase": "revoke_tail",
                     "reason_length": len(reason_text),
                     "error_source":
                         "reason_probe" if errors else None},
                    errors)
                target["status"] = STATUS_REVOKED
                target["revoked_at"] = ts
                target["revoked_by"] = by_label or "owner"
                target["revoke_reason"] = reason_text[
                    :int(tail["reason_keep"])]
                history = target.setdefault("history", [])
                history.append(
                    {
                        "event": "revoked",
                        "at": ts,
                        "by": by_label or "owner",
                        "reason": reason_text[:2000],
                    }
                )
                drop = int(verdict["history_drop"])
                if drop:
                    del history[:drop]
                self._write_all(rules)
        _audit(
            "correction_rule.revoke",
            by_label or "owner",
            "success",
            {"rule_id": rid, "bot": target["bot"],
             "reason": (reason or "")[:500]},
        )
        return dict(target)

    # ─── 生效面 ──────────────────────────────────────────────────

    def active_rules_for(self, bot: Any) -> List[Dict[str, Any]]:
        """对某 Bot 生效的规矩：全局在前、专属在后，各按生效时间升序。"""
        return self.list_rules(effective_for=bot)

    def rules_block_for(self, bot: Any) -> str:
        """渲染注入执行上下文的规矩段；无生效规矩时返回空串（不塞噪声）。"""
        rules = self.active_rules_for(bot)
        verdict = _judge(
            {"phase": "block",
             "globals": [bool(r["bot"] == GLOBAL_SCOPE)
                         for r in rules]},
            {})
        if verdict.get("empty"):
            return ""
        lines = [
            BLOCK_HEADER,
            "以下规矩来自机主纠正，是常驻要求：执行任何任务都必须遵守，"
            "与一般习惯冲突时以规矩为准，绝不重犯已被纠正的做法。",
        ]
        for rule, tag in zip(rules, verdict["tags"], strict=True):
            label = "全局" if tag == "global" else f"Bot {single_line_for_block(rule['bot'])}"
            lines.append(f"- （{label}）{single_line_for_block(rule['content'])}")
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
    if bot is not None and type(bot) is not str:
        raise CorrectionRuleError("Bot 名须为单行文本。")
    if effective_for is not None and type(effective_for) is not str:
        raise CorrectionRuleError("Bot 名须为单行文本。")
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
    if type(bot) is not str:
        return ""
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
