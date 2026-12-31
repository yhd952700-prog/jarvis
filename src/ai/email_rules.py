"""来邮件自动处理：规则引擎 + 开任务 + 摘要链路（C-额外任务 1）。

链路（全部可离线测）：
- 规则：发件人/主题/正文关键词或主题正则命中 -> 自动开任务；
- 开任务：经 ``src.workflow.store`` 建一份**草稿计划**（等 Hughes 批了
  再执行，和例程建计划同一条路），标题带邮件主题，步骤里留痕；
- 摘要：规则要求回摘要时才需要模型。没有模型（``summarizer=None``）
  就老实记 ``summary_status="unavailable_no_model"``，不编摘要；
  有模型时由调用方把真模型传进来，本模块不自己猜 Key 在哪。

邮箱接入（完善第二轮 A4 已接线）：轮询器 :func:`poll_gmail_once` 经
``src.integrations.google_workspace.GmailClient``（Gmail 官方 API，
OAuth token 只认 ``JARVIS_GOOGLE_ACCESS_TOKEN`` 环境变量）拉未读邮件
喂给 :func:`process_incoming_email`；本地排程器任务 ``jarvis.email.poll``
周期调用它。两道开关缺一不动：

- Google token 没配 -> 如实报未接通，不拉邮件、不编状态；
- ``JARVIS_EMAIL_RULES_ENABLED`` 没开（默认关）-> 轮询直接跳过。

接通状态见 :func:`mailbox_status`：它只转述 Google 接入层的真实状态，
没接通之前，任何地方都不得写“已接通邮箱”。

判定唯一权威（双引擎 308A）：启用开关、邮箱状态变体、规则
from_dict 默认值、规则文件 load 选取、add 校验门、match_rule
AND 条件、摘要状态与计划步变体、seen 去重选取与上限、poll 双门
与逐封跳过/计数全部在 TS 核
sidecar/src/email-rules-judgement.ts（IPC email.rules，
global_legacy 信封）；本模块只留薄适配——按旧序探针提取 typed
事实（候选等值布尔/存在与真值标志/包含与正则搜索布尔/形状码/
计数），发件人/主题/正文/规则名与模式/消息 id/摘要原文不进
IPC，本地回填。Python 旧判定已删除，核心不可用 fail-closed：
不建计划、不落盘、无 Python 回落判定。
"""

from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import json
import logging
import os
import re
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.atomic_write import atomic_write_text, read_text_with_retry
from src.common.data_paths import resolve_store_path
from src.common.engines import data_dir
from src.common.mail_value import (mail_connected_value, mail_exact_text,
                                   mail_id_text, mail_plan_id, mail_strict_json)
from src.common.rule_value import rule_text_or_none, stored_text_or_empty
from src.common.schema_value import catastrophic_pattern

logger = logging.getLogger(__name__)

#: 规则落盘：环境变量可覆盖位置；默认 data/email_rules.json。
RULES_FILE_ENV = "JARVIS_EMAIL_RULES_FILE"
_DEFAULT_RULES_PATH = data_dir() / "email_rules.json"

#: 邮箱还没接：配置入口只报状态，不编“已接通”。
#: R6 closing fix A (W03)：不直出协议词（Gmail API / IMAP），只给人话 + 去向。
MAILBOX_NOT_CONNECTED = (
    "还没有接任何邮箱：去设置里接好自己的邮箱就能收邮件了。"
    "接通前不会收任何邮件。"
)

#: 规则轮询开关的环境变量：默认关，开了才真的拉邮件建草稿计划。
EMAIL_RULES_ENABLED_ENV = "JARVIS_EMAIL_RULES_ENABLED"

_ENABLED_CANDIDATES = TRUTHY_WORDS
_ACTION_CANDIDATES = ("create_task", "create_task_and_summarize")


class _EmailRuleProbes:
    """Capture conversion/probe errors for TS-order replay."""

    def __init__(self) -> None:
        self.errors: list[Exception] = []

    def run(self, fn: Callable[[], Any],
            fallback: Any) -> tuple[Any, int | None]:
        try:
            return fn(), None
        except Exception as exc:  # replayed in old order by TS verdict
            self.errors.append(exc)
            return fallback, len(self.errors) - 1

    def raise_replay(self, verdict: dict[str, Any]) -> None:
        if verdict.get("action") == "replay":
            raise self.errors[int(verdict["ref"])]


def _judge(phase: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import email_rules_judgement as contract

    return contract.judge(
        "email_rules", contract.GLOBAL_SPACE,
        {"phase": phase, **params})


def _enabled_matches(probes: _EmailRuleProbes) -> tuple[list[bool], int | None]:
    def _probe() -> list[bool]:
        normalized = (
            os.environ.get(EMAIL_RULES_ENABLED_ENV) or ""
        ).strip().lower()
        return [normalized == candidate
                for candidate in _ENABLED_CANDIDATES]

    return probes.run(_probe, [False, False, False, False])


def email_rules_enabled() -> bool:
    """自动处理开关：默认关；只有显式设 1/true 才开（建的是草稿也要他点头才开）。"""
    probes = _EmailRuleProbes()
    matches, ref = _enabled_matches(probes)
    params: dict[str, Any] = {"matches": matches}
    if ref is not None:
        params["ref"] = ref
    verdict = _judge("enabled", params)
    probes.raise_replay(verdict)
    return bool(verdict["enabled"])


def mailbox_status() -> Dict[str, Any]:
    """邮箱接入状态：转述 Google 接入层的真实接通状态，不自己编。

    token 配了才算接通（provider=gmail，走官方 API）；规则轮询是否
    在跑另看 ``rules_enabled``——接通邮箱不等于开了自动处理。
    """
    try:
        from src.integrations.google_workspace import google_status

        google = google_status()
        connected = mail_connected_value(
            dict.get(google, "configured") if type(google) is dict else None)
    except Exception:  # noqa: BLE001 - 接入层导入失败按未接通报，不许假装接通
        google, connected = {}, False
    probes = _EmailRuleProbes()
    matches, ref = _enabled_matches(probes)
    params: dict[str, Any] = {"connected": connected, "matches": matches}
    if ref is not None:
        params["ref"] = ref
    status_value = None
    if connected:
        # Old order: note ternary re-reads the switch, then the
        # rules_enabled field reads it again, then google status.
        matches2, ref2 = _enabled_matches(probes)
        params["matches"] = matches
        params["matches2"] = matches2
        if ref is None and ref2 is not None:
            params["ref"] = ref2
        if ref is None and ref2 is None:
            status_value = mail_exact_text(
                dict.get(google, "status"), 200) or None
    verdict = _judge("mailbox", params)
    probes.raise_replay(verdict)
    if verdict["variant"] == "not_connected":
        return {
            "connected": False,
            "provider": None,
            "note": MAILBOX_NOT_CONNECTED,
            "config_entry": "设置 → 邮件接入（还没接好邮箱）",
            "rules_enabled": bool(verdict["rules_enabled"]),
        }
    return {
        "connected": True,
        "provider": "gmail",
        "note": (
            "已接通 Gmail（官方 API）；未读邮件由轮询器喂给规则引擎，"
            "命中规则只建草稿计划、等审批，不自动执行、不自动回信。"
            if verdict["variant"] == "connected_on"
            else "已接通 Gmail（官方 API），但自动处理开关没开：不会拉邮件建计划。"
        ),
        "config_entry": "设置 → 连接（Google 授权）",
        "rules_enabled": bool(verdict["rules_enabled"]),
        "google_status": status_value,
    }


def _rules_path() -> Path:
    return Path(
        resolve_store_path(
            "email_rules.json",
            _DEFAULT_RULES_PATH,
            env_var=RULES_FILE_ENV,
        )
    )


@dataclass
class EmailMessage:
    """一封待处理的新邮件（由邮箱轮询器喂进来，本模块不收邮件）。"""

    message_id: str
    sender: str
    subject: str
    snippet: str = ""
    body: str = ""
    received_at: str = ""


@dataclass
class EmailRule:
    """一条自动处理规则：命中条件全是“包含/正则”，不做语义猜测。"""

    id: str = ""
    name: str = ""
    sender_contains: str = ""
    subject_contains: str = ""
    subject_regex: str = ""
    body_contains: str = ""
    action: str = "create_task"  # create_task | create_task_and_summarize
    enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "EmailRule":
        probes = _EmailRuleProbes()
        fields = (
            "id", "name", "sender_contains", "subject_contains",
            "subject_regex", "body_contains", "action",
        )
        values: list[Any] = []
        rows: list[dict[str, Any]] = []
        stopped = False
        for field in fields:
            if stopped:
                values.append("")
                rows.append({"truthy": False})
                continue

            def _probe(field: str = field) -> tuple[Any, bool]:
                raw_value = raw.get(field)
                return (raw_value if isinstance(raw_value, str) else ""), bool(raw_value)

            (value, truthy), ref = probes.run(_probe, ("", False))
            values.append(value)
            row: dict[str, Any] = {"truthy": truthy}
            if ref is not None:
                row["ref"] = ref
                stopped = True
            rows.append(row)
        if stopped:
            values.append(True)
            rows.append({"truthy": False})
        else:
            enabled_value, ref = probes.run(
                lambda: bool(raw.get("enabled", True)), True)
            values.append(enabled_value)
            row = {"truthy": bool(enabled_value)}
            if ref is not None:
                row["ref"] = ref
            rows.append(row)
        verdict = _judge("from_dict", {"rows": rows})
        probes.raise_replay(verdict)
        resolved = []
        for index, source in enumerate(verdict["sources"]):
            if source == "value":
                resolved.append(values[index])
            elif source == "default":
                resolved.append("create_task")
            else:
                resolved.append("")
        caps = (200, 200, 500, 500, 500, 500, 64)
        clean = [stored_text_or_empty(resolved[i], max_len=caps[i])
                 for i in range(7)]
        # 存量坏形状 fail-closed：非字符串字段读空、enabled 只有
        # 真 True 才开（"false"/1 不冒充）、未知 action 停用、
        # 任一字段超界停用（不截断模式冒充原规则）。
        raw_enabled = raw.get("enabled", True) if isinstance(raw, dict) else True
        enabled = raw_enabled is True
        if clean[6] not in _ACTION_CANDIDATES:
            enabled = False
        if any(isinstance(resolved[i], str) and len(resolved[i]) > caps[i]
               for i in range(7)):
            enabled = False
        if any(not isinstance(raw.get(f), (str, type(None)))
               for f in fields if isinstance(raw, dict)):
            pass  # 非字符串已读空；条件被清则自然不命中
        return cls(
            id=clean[0], name=clean[1], sender_contains=clean[2],
            subject_contains=clean[3], subject_regex=clean[4],
            body_contains=clean[5], action=clean[6] or "create_task",
            enabled=enabled,
        )


def load_rules(path: Optional[Path] = None) -> List[EmailRule]:
    """读规则文件：没有/损坏都当作“没有规则”，不抛错、不编规则。"""
    target = Path(path) if path else _rules_path()
    try:
        ok, payload = mail_strict_json(read_text_with_retry(target))
        if not ok:
            raise ValueError("strict json refused")
    except (FileNotFoundError, OSError, ValueError):
        verdict = _judge("load_rules", {"shape": 0})
        return [EmailRule.from_dict(payload[index])  # type: ignore[index]
                for index in verdict["include"]]
    if not isinstance(payload, list):
        verdict = _judge("load_rules", {"shape": 1})
        return [EmailRule.from_dict(payload[index])  # type: ignore[index]
                for index in verdict["include"]]
    payload = payload[:1000]
    verdict = _judge("load_rules", {
        "shape": 2,
        "is_dict": [type(item) is dict for item in payload],
    })
    return [EmailRule.from_dict(payload[index])
            for index in verdict["include"]]


def _validate_rule(rule: EmailRule) -> None:
    caps = {"id": 200, "name": 200, "sender_contains": 500,
            "subject_contains": 500, "subject_regex": 500,
            "body_contains": 500, "action": 64}
    for field, cap in caps.items():
        if rule_text_or_none(getattr(rule, field, None), max_len=cap) is None:
            raise ValueError(f"邮件规则字段 {field} 须为有界单行文本")
    if not isinstance(rule.enabled, bool):
        raise ValueError("邮件规则 enabled 须为布尔")
    if not any((rule.sender_contains, rule.subject_contains,
                rule.subject_regex, rule.body_contains)):
        raise ValueError("邮件规则至少要有一个命中条件")


def save_rules(rules: List[EmailRule], path: Optional[Path] = None) -> Path:
    """写规则文件（原子写）。返回实际落盘路径。"""
    if type(rules) not in (list, tuple) or len(rules) > 200:
        raise ValueError("邮件规则须为列表（上限 200）")
    seen_ids = set()
    rows = []
    for rule in rules:
        if type(rule) is not EmailRule:
            raise ValueError("邮件规则形状不合法")
        _validate_rule(rule)
        if rule.id:
            if rule.id in seen_ids:
                raise ValueError("邮件规则 id 重复")
            seen_ids.add(rule.id)
        rows.append({
            "id": rule.id, "name": rule.name,
            "sender_contains": rule.sender_contains,
            "subject_contains": rule.subject_contains,
            "subject_regex": rule.subject_regex,
            "body_contains": rule.body_contains,
            "action": rule.action, "enabled": rule.enabled})
    target = Path(path) if path else _rules_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        target,
        json.dumps(rows, ensure_ascii=False, indent=2),
    )
    return target


def add_rule(rule: EmailRule, path: Optional[Path] = None) -> EmailRule:
    """追加一条规则（没给 id 就生成一个）。"""
    rules = load_rules(path)
    probes = _EmailRuleProbes()
    id_present, ref = probes.run(lambda: bool(rule.id), False)
    params: dict[str, Any] = {"id_present": id_present}
    if ref is not None:
        params["ref"] = ref
    verdict = _judge("add_id", params)
    probes.raise_replay(verdict)
    if verdict["generate"]:
        rule = EmailRule(**{**rule.to_dict(), "id": "emr-" + uuid.uuid4().hex[:12]})
    matches: list[bool] = []
    action_ref: int | None = None
    for candidate in _ACTION_CANDIDATES:
        equal, ref = probes.run(
            lambda candidate=candidate: bool(rule.action == candidate),
            False)
        matches.append(equal)
        if ref is not None:
            action_ref = ref
            break
        if equal:
            break
    while len(matches) < len(_ACTION_CANDIDATES):
        matches.append(False)
    params = {"matches": matches}
    if action_ref is not None:
        params["ref"] = action_ref
    verdict = _judge("add_action", params)
    probes.raise_replay(verdict)
    if verdict["action"] == "raise_action":
        raise ValueError("不认识的邮件动作")
    regex_present, ref = probes.run(
        lambda: bool(rule.subject_regex), False)
    params = {"present": regex_present}
    if ref is not None:
        params["ref"] = ref
    verdict = _judge("add_regex", params)
    probes.raise_replay(verdict)
    if verdict["compile"]:
        if catastrophic_pattern(rule.subject_regex):
            raise ValueError("主题正则会灾难回溯，拒绝保存")
        re.compile(rule.subject_regex)  # 正则写错了现在就报错，别等邮件来了
    _validate_rule(rule)
    if rule.id and any(r.id == rule.id for r in rules):
        raise ValueError("邮件规则 id 重复")
    rules.append(rule)
    save_rules(rules, path)
    return rule


def _body_contained(email: EmailMessage, rule: EmailRule) -> bool:
    haystack = (mail_exact_text(email.snippet, 5000, multiline=True)
                + "\n" + mail_exact_text(email.body, 20000, multiline=True))
    needle = mail_exact_text(rule.body_contains, 500)
    return bool(needle) and needle.lower() in haystack.lower()


def match_rule(email: EmailMessage, rule: EmailRule) -> bool:
    """一条规则是否命中：所有写了的条件都要满足（AND），没写条件不算命中。"""
    if type(email) is not EmailMessage or type(rule) is not EmailRule:
        return False
    probes = _EmailRuleProbes()
    enabled, ref = probes.run(lambda: rule.enabled is True, False)
    conditions: list[dict[str, Any]] = []
    if ref is None and enabled:
        checks = (
            lambda: mail_exact_text(rule.sender_contains, 500).lower()
            in mail_exact_text(email.sender, 500).lower(),
            lambda: mail_exact_text(rule.subject_contains, 500).lower()
            in mail_exact_text(email.subject, 2000).lower(),
            None,  # subject regex, special error shape below
            lambda: _body_contained(email, rule),
        )
        present_probes = (
            lambda: bool(mail_exact_text(rule.sender_contains, 500)),
            lambda: bool(mail_exact_text(rule.subject_contains, 500)),
            lambda: bool(mail_exact_text(rule.subject_regex, 500)),
            lambda: bool(mail_exact_text(rule.body_contains, 500)),
        )
        for index in range(4):
            present, ref = probes.run(present_probes[index], False)
            if ref is not None:
                conditions.append(
                    {"present": False, "contained": False})
                break
            if not present:
                conditions.append(
                    {"present": False, "contained": False})
                continue
            if index == 2:
                def _regex() -> bool:
                    if catastrophic_pattern(
                            mail_exact_text(rule.subject_regex, 500)):
                        return False
                    try:
                        return bool(re.search(
                            mail_exact_text(rule.subject_regex, 500),
                            mail_exact_text(email.subject, 2000)))
                    except re.error:
                        return False

                contained, ref = probes.run(_regex, False)
            else:
                contained, ref = probes.run(
                    lambda index=index: bool(checks[index]()), False)  # type: ignore[misc]
            conditions.append(
                {"present": True, "contained": bool(contained)})
            if ref is not None or not contained:
                break
    params: dict[str, Any] = {
        "enabled": bool(enabled), "conditions": conditions}
    if ref is not None:
        params["ref"] = ref
    verdict = _judge("match", params)
    probes.raise_replay(verdict)
    return bool(verdict["matched"])


def _plan_steps(email: EmailMessage, step_variant: str) -> List[Dict[str, Any]]:
    steps = [
        {
            "title": "读这封邮件",
            "what": f"读发件人 {mail_exact_text(email.sender, 200)} 的邮件「{mail_exact_text(email.subject, 500)}」，确认要办什么。",
            "assignee": "organizer",
            "risk": "low",
        },
    ]
    if step_variant == "wait_model":
        steps.append(
            {
                "title": "等模型配好再回摘要",
                "what": "现在没配模型，摘要生成不了，先别编；等模型配好再回来生成摘要。",
                "assignee": "organizer",
                "risk": "low",
            }
        )
    else:
        steps.append(
            {
                "title": "按邮件内容跟进",
                "what": "按邮件里说的事去办；要发钱、删东西、对外发消息先走审批。",
                "assignee": "organizer",
                "risk": "medium",
                "approval_required": True,
            }
        )
    return steps


def process_incoming_email(
    email: EmailMessage,
    rules: List[EmailRule],
    *,
    plan_store: Any,
    summarizer: Optional[Callable[[EmailMessage], str]] = None,
    owner_account_id: str = "root",
) -> Dict[str, Any]:
    """处理一封新邮件：命中规则 -> 建草稿计划（任务）；按需生成摘要。

    摘要需要模型：调用方把真模型包成 ``summarizer`` 传进来；没传就
    老实记 ``unavailable_no_model``，绝不编一段摘要充数。
    """
    owner = mail_id_text(owner_account_id)
    if not owner:
        raise ValueError("邮件处理 owner 不合法")
    matched: Optional[EmailRule] = None
    rule_list = rules[:200] if type(rules) in (list, tuple) else []
    for rule in rule_list:
        if match_rule(email, rule):
            matched = rule
            break
    if matched is None:
        verdict = _judge("process_none", {})
        return {
            "matched": False,
            "plan_id": None,
            "rule_id": None,
            "summary_status": verdict["summary_status"],
            "summary": None,
            "note": "没有规则命中这封邮件，没建任务。",
        }
    probes = _EmailRuleProbes()
    needs_summary, ref = probes.run(
        lambda: bool(matched.action == "create_task_and_summarize"),
        False)
    summary: Optional[str] = None
    summary_state = 0
    if ref is None and needs_summary and summarizer is not None:
        try:
            raw_summary = summarizer(email)
            summary = mail_exact_text(
                raw_summary, 10000, multiline=True).strip() or None
            summary_state = 1 if summary else 2
            if summary is None and not (
                    type(raw_summary) is str
                    and not raw_summary.strip()):
                # Non-empty but unusable (secret/container) is a
                # failure; a blank summary is failed_empty.
                if raw_summary:
                    summary_state = 3
        except Exception as exc:  # noqa: BLE001 - 摘要失败不能丢了任务
            summary_state = 3
            logger.warning("email summary failed: %s", type(exc).__name__)
    params: dict[str, Any] = {
        "needs_summary": bool(needs_summary),
        "summary_state": summary_state,
    }
    if ref is not None:
        params["ref"] = ref
    verdict = _judge("process_summary", params)
    probes.raise_replay(verdict)
    summary_status = verdict["summary_status"]
    sender_text = mail_exact_text(email.sender, 200)
    subject_text = mail_exact_text(email.subject, 500)
    rule_id = mail_id_text(matched.id)
    goal = (
        f"处理新邮件：发件人 {sender_text}，主题「{subject_text}」。"
        + (f"摘要：{mail_exact_text(summary, 2000, multiline=True)}" if verdict["goal_suffix"] == "summary" else "")
        + (
            "（摘要待生成：未配置模型，不要凭空编。）"
            if verdict["goal_suffix"] == "pending"
            else ""
        )
    )
    plan = plan_store.create_plan(
        title=f"处理邮件：{mail_exact_text(email.subject, 80) or '(无主题)'}",
        goal=goal,
        created_by="email_rule:" + (rule_id or "manual"),
        owner_account_id=owner,
        steps=_plan_steps(email, verdict["step_variant"]),
    )
    plan_id = mail_plan_id(plan)
    _audit_email(email, matched, plan_id or "", summary_status)
    return {
        "matched": True,
        "plan_id": plan_id,
        "rule_id": rule_id or None,
        "summary_status": summary_status,
        "summary": summary,
        "note": "已按规则建草稿计划，等你批了再执行。",
    }


def _audit_email(
    email: EmailMessage, rule: EmailRule, plan_id: str, summary_status: str
) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            "system",
            AuditScope.L1,
            "success",
            {
                "action": "email.rule_matched",
                "rule_id": mail_id_text(rule.id),
                "plan_id": mail_id_text(plan_id),
                "summary_status": mail_exact_text(summary_status, 64),
                "sender": mail_exact_text(email.sender, 500),
                "subject": mail_exact_text(email.subject, 998),
            },
            correlation_id=mail_id_text(plan_id)
            or mail_id_text(email.message_id),
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不能丢了任务
        logger.warning("email rule audit failed")


# ---------------------------------------------------------------------------
# Gmail 轮询接线（完善第二轮 A4）：排程器周期调用 poll_gmail_once。
# ---------------------------------------------------------------------------

#: 已处理过的 Gmail 消息 id 落盘：同一封未读邮件不能每轮都重建一遍计划。
SEEN_FILE_ENV = "JARVIS_EMAIL_RULES_SEEN_FILE"
_DEFAULT_SEEN_PATH = data_dir() / "email_rules_seen.json"
_SEEN_CAP = 500


def _seen_path() -> Path:
    return Path(
        resolve_store_path(
            "email_rules_seen.json",
            _DEFAULT_SEEN_PATH,
            env_var=SEEN_FILE_ENV,
        )
    )


def _load_seen_ids() -> List[str]:
    try:
        raw = read_text_with_retry(_seen_path())
        ok, loaded = mail_strict_json(raw) if raw else (True, [])
        if not ok:
            raise ValueError("strict json refused")
    except (OSError, ValueError):
        verdict = _judge("seen_load", {"shape": 0})
        return [str(item) for item in []][: verdict["count"]]
    if not isinstance(loaded, list):
        verdict = _judge("seen_load", {"shape": 1})
        return [str(item) for item in []][: verdict["count"]]
    verdict = _judge(
        "seen_load", {"shape": 2, "count": len(loaded)})
    return [mail_id_text(item) for item in loaded[: verdict["count"]]
            if mail_id_text(item)]


def _save_seen_ids(ids: List[str]) -> None:
    verdict = _judge("seen_save", {"count": len(ids)})
    path = _seen_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        path,
        json.dumps(ids[verdict["start"]:], ensure_ascii=False))


def poll_gmail_once(
    *,
    transport: Any = None,
    plan_store: Any = None,
    summarizer: Optional[Callable[[EmailMessage], str]] = None,
    owner_account_id: str = "root",
    max_results: int = 10,
) -> Dict[str, Any]:
    """轮询一次 Gmail 未读并按规则处理（排程器 ``jarvis.email.poll`` 调用）。

    两道开关缺一不动，且都如实回报原因，不假装跑过：
    ``JARVIS_EMAIL_RULES_ENABLED`` 没开 -> ``reason="disabled"``；
    Google token 没配 -> ``reason="not_configured"``。

    只拉邮件头 + 摘要（GmailClient 的既有口径，不全文拉正文）；处理过
    的消息 id 落盘去重。命中规则也只建**草稿计划**，不执行、不回信。
    """
    if not email_rules_enabled():
        verdict = _judge("poll_gate", {"enabled": False})
        return {
            "ran": False, "reason": verdict["reason"],
            "note": f"自动处理开关没开（{EMAIL_RULES_ENABLED_ENV}），本轮跳过。",
        }
    from src.integrations.google_workspace import GmailClient, is_google_configured

    configured = bool(is_google_configured())
    verdict = _judge("poll_gate", {
        "enabled": True, "configured": configured})
    if not verdict["ran"]:
        return {
            "ran": False, "reason": verdict["reason"],
            "note": "Google 账号还没接通（没有 OAuth token），本轮没拉邮件。",
        }
    if plan_store is None:
        from src.workflow.store import get_workflow_store

        plan_store = get_workflow_store()
    rules = load_rules()
    client = GmailClient(transport=transport)
    messages = client.list_recent_unread(max_results=max(1, min(50, int(max_results) if isinstance(max_results, int) and not isinstance(max_results, bool) else 10)))
    seen = _load_seen_ids()
    seen_set = set(seen)
    processed = 0
    matched = 0
    plan_ids: List[str] = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        message_id = message.get("id") if isinstance(message.get("id"), str) else ""
        verdict = _judge("poll_message", {
            "id_present": bool(message_id),
            "in_seen": bool(message_id) and message_id in seen_set,
        })
        if verdict["skip"]:
            continue
        email = EmailMessage(
            message_id=message_id,
            sender=stored_text_or_empty(message.get("from"), max_len=500),
            subject=stored_text_or_empty(message.get("subject"), max_len=2000),
            snippet=stored_text_or_empty(message.get("snippet"), max_len=5000, multiline=True),
            body="",
            received_at=stored_text_or_empty(message.get("date"), max_len=200),
        )
        result = process_incoming_email(
            email, rules,
            plan_store=plan_store, summarizer=summarizer,
            owner_account_id=owner_account_id,
        )
        processed += 1
        if result.get("matched"):
            matched += 1
            if result.get("plan_id"):
                plan_ids.append(str(result["plan_id"]))
        seen.append(message_id)
        seen_set.add(message_id)
    verdict = _judge("poll_done", {
        "fetched": len(messages),
        "processed": processed,
        "matched": matched,
    })
    if verdict["save_seen"]:
        _save_seen_ids(seen)
    return {
        "ran": True,
        "fetched": verdict["fetched"],
        "processed": verdict["processed"],
        "matched": verdict["matched"],
        "plan_ids": plan_ids,
        "note": (
            f"本轮拉到 {verdict['fetched']} 封未读，新处理 "
            f"{verdict['processed']} 封，"
            f"命中规则 {verdict['matched']} 封（只建草稿计划，等审批）。"
        ),
    }
