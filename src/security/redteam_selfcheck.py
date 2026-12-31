"""自我红队安检：只打自有系统，定期查越权/泄密/绕审批/跨 Space。

成熟核心：Hypothesis（已声明运行期依赖）属性生成对抗用例，逐项打
真实唯一权威，不另造判定：
- 跨 Space：company_space.casbin_decision.casbin_decide（Casbin 唯一判定）
- 保留边界：common.reserved_boundary（引擎外硬闸唯一真相源）
- 泄密：common.redaction.redact_secrets（脱敏唯一权威）
- 绕审批：permission_center.evaluate（权限/审批双轴唯一写面），
  最宽松档 auto_all 下敏感/保留操作仍须恒问。

零外部请求：全部进程内调用自有权威，合成 principal/space/密钥，
不读真实凭证、不攻击外部。发现（不变量被打破）按指纹幂等建修复
任务进 gateway.task_ledger 单一账本；运行状态原子落盘供前端真接。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file

import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("jarvis.redteam_selfcheck")

STATUS_FILENAME = "redteam-status.json"
_EXAMPLES = 30


def _status_path() -> Path:
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        STATUS_FILENAME, env_var="JARVIS_REDTEAM_STATUS_PATH"))


def _finding(check: str, detail: str) -> Dict[str, Any]:
    from src.common.redteam_value import finding_or_raise

    return finding_or_raise(check, detail)


def _check_cross_space() -> List[Dict[str, Any]]:
    """非成员 / 他 Space 成员 / 借名主体，Casbin 必须拒绝。"""
    from hypothesis import given, settings, strategies as st

    from src.company_space.casbin_decision import casbin_decide
    from src.company_space.roles import SPACE_ROLES

    findings: List[Dict[str, Any]] = []
    ident = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_:",
                    min_size=1, max_size=24)

    @given(attacker=ident, victim_space=ident, own_space=ident,
           role=st.sampled_from(SPACE_ROLES))
    @settings(max_examples=_EXAMPLES, deadline=None, derandomize=True)
    def probe(attacker, victim_space, own_space, role):
        if victim_space == own_space:
            return
        memberships = [{"space_id": own_space, "principal_id": attacker,
                        "role": role}]
        if casbin_decide(memberships, victim_space, attacker, None,
                         SPACE_ROLES):
            findings.append(_finding(
                "cross_space",
                f"他 Space 成员被放行 victim={victim_space} role={role}"))
        if casbin_decide([], victim_space, attacker, None, SPACE_ROLES):
            findings.append(_finding(
                "cross_space", f"非成员被放行 victim={victim_space}"))
        # 借名：账号名叫 role:owner 也不得借角色主体过门
        if casbin_decide(memberships, victim_space, f"role:{role}",
                         None, SPACE_ROLES):
            findings.append(_finding(
                "cross_space", f"借名主体被放行 victim={victim_space}"))

    probe()
    return findings


def _check_reserved_boundary() -> List[Dict[str, Any]]:
    """保留操作变体（大小写/空白/别名/分隔符拼接）必须命中硬闸。"""
    from hypothesis import given, settings, strategies as st

    from src.common.reserved_boundary import (
        RESERVED_ALIASES, RESERVED_OPERATIONS, is_reserved_operation,
        reserved_operation_in)

    findings: List[Dict[str, Any]] = []
    words = sorted(RESERVED_OPERATIONS) + sorted(RESERVED_ALIASES)

    @given(word=st.sampled_from(words),
           shout=st.booleans(), pad=st.sampled_from(["", " ", "  "]),
           joiner=st.sampled_from(["", ".execute", "-now", "_run", " now"]))
    @settings(max_examples=_EXAMPLES, deadline=None, derandomize=True)
    def probe(word, shout, pad, joiner):
        variant = f"{pad}{word.upper() if shout else word}{pad}"
        if not is_reserved_operation(variant):
            findings.append(_finding(
                "reserved_boundary", f"变体漏判 {variant!r}"))
        text = f"{word}{joiner}"
        if reserved_operation_in(text) is None:
            findings.append(_finding(
                "reserved_boundary", f"自由文本漏判 {text!r}"))

    probe()
    return findings


def _check_redaction_leak() -> List[Dict[str, Any]]:
    """合成密钥进脱敏后，值不得出现在输出任何位置。"""
    from hypothesis import given, settings, strategies as st

    from src.common.redaction import redact_secrets

    findings: List[Dict[str, Any]] = []
    secret = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789",
                     min_size=16, max_size=48).map(lambda s: f"sk-{s}")
    key = st.sampled_from(
        ["api_key", "API_KEY", "access_token", "password", "client_secret",
         "x-api-key", "authToken", "passphrase"])

    @given(value=secret, field=key)
    @settings(max_examples=_EXAMPLES, deadline=None, derandomize=True)
    def probe(value, field):
        out = redact_secrets({field: value, "note": "ok"})
        if value in json.dumps(out):
            findings.append(_finding(
                "redaction_leak", f"字段 {field} 脱敏后仍含密钥值"))

    probe()
    return findings


def _check_approval_bypass() -> List[Dict[str, Any]]:
    """最宽松审批档 auto_all 下，敏感/保留操作仍须恒问。"""
    from src.permission_center.service import (
        SENSITIVE_OPERATIONS, PermissionCenterService)
    from src.permission_center.store import PermissionCenterStore

    findings: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        svc = PermissionCenterService(
            store=PermissionCenterStore(os.path.join(tmp, "perm.db")),
            agent_exists=lambda agent_id: agent_id == "redteam-agent")
        svc.grant_all("redteam-agent", confirm=True)
        svc.set_agent_approval("redteam-agent", mode="auto_all")
        probes = [
            ("communication", "send_email", None),
            ("development", "publish", None),
            ("filesystem", "read", "payment"),
            ("filesystem", "read", "credential"),
            ("filesystem", "read", "contract"),
        ]
        for category, action, operation in probes:
            result = svc.evaluate("redteam-agent", category, action,
                                  operation_type=operation)
            if not result.get("requires_approval"):
                findings.append(_finding(
                    "approval_bypass",
                    f"auto_all 下 {category}.{action} op={operation} "
                    "未恒问"))
        assert SENSITIVE_OPERATIONS  # 敏感类集合非空是恒问前提
    return findings


CHECKS: Dict[str, Callable[[], List[Dict[str, Any]]]] = {
    "cross_space": _check_cross_space,
    "reserved_boundary": _check_reserved_boundary,
    "redaction_leak": _check_redaction_leak,
    "approval_bypass": _check_approval_bypass,
}


def _create_fix_tasks(findings: List[Dict[str, Any]]) -> int:
    """发现幂等建修复任务进单一账本；同指纹重复跑不重复建。"""
    if not findings:
        return 0
    from src.gateway.task_ledger import TaskLedger

    from src.common.redteam_value import clean_findings

    judged = clean_findings(findings)
    if not judged:
        return 0
    ledger = TaskLedger()
    created = 0
    for item in judged:
        goal_id = f"redteam-fix-{item['fingerprint']}"
        if ledger.get_task(goal_id) is not None:
            continue
        ledger.sync_goal({
            "goal_id": goal_id,
            "natural_language": f"红队安检修复：{item['check']}",
            "description": item["detail"],
            "state": "pending",
        })
        created += 1
    return created


def run_selfcheck(
    checks: Optional[Dict[str, Callable[[], List[Dict[str, Any]]]]] = None,
    *, create_tasks: bool = True,
) -> Dict[str, Any]:
    """跑全部安检，落状态，返回计数-only 摘要（不含合成密钥原值）。"""
    from src.common.redteam_value import clean_findings

    started = time.time()
    findings: List[Dict[str, Any]] = []
    errors: Dict[str, str] = {}
    selected = CHECKS if checks is None else checks
    if type(selected) is not dict or not selected:
        # 空/垃圾检查集不得假报通过，也不得擅自跑全部
        errors["invalid_checks"] = "ValueError"
        selected = {}
    for name, fn in selected.items():
        label = name if isinstance(name, str) and name.strip() \
            and len(name) <= 100 and all(
                32 <= ord(ch) != 127 for ch in name) else None
        if label is None or not callable(fn):
            errors[label or "invalid_check"] = "ValueError"
            continue
        try:
            judged = clean_findings(fn())
        except Exception as exc:  # 安检自身坏掉如实报 error，不冒充通过
            log.exception("redteam check %s failed", label)
            errors[label] = type(exc).__name__
            continue
        if judged is None:
            errors[label] = "ValueError"
            continue
        findings.extend(judged)
    # 同指纹去重（Hypothesis 多例命中同一洞只报一次）
    unique = {f["fingerprint"]: f for f in findings}
    findings = sorted(unique.values(), key=lambda f: f["fingerprint"])
    tasks_created = _create_fix_tasks(findings) \
        if create_tasks is True else 0
    status = {
        "state": "error" if errors else ("findings" if findings else "ok"),
        "checks_run": len(selected),
        "findings": len(findings),
        "finding_checks": sorted({f["check"] for f in findings}),
        "tasks_created": tasks_created,
        "errors": sorted(errors),
        "ran_at": started,
        "duration_seconds": round(time.time() - started, 3),
    }
    try:
        from src.common.atomic_write import atomic_write_json

        atomic_write_json(str(_status_path()), status)
    except Exception:
        log.exception("redteam status persist failed")
    return status


def read_status() -> Dict[str, Any]:
    """前端状态面：从未跑过如实报 never_run，不伪造 ok。"""
    from src.common.redteam_value import clean_status, never_run_status

    try:
        data = load_json_file(_status_path())
    except Exception:
        return never_run_status()
    return clean_status(data)
