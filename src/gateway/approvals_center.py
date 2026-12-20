"""审批中心聚合面（``/v1/approvals-center*``）。

聚合，不另起第二套审批账：

* **工作流审批（``workflow_approvals``）是唯一可决账**：列表/汇总/
  决定全部读 ``src.workflow.store`` 并叠 Space membership 门
  （``approval_space_gate_visible`` 唯一判定，owner/approver 命中
  不放行跨 Space，root 全见），决定只走既有
  ``WorkflowRuntime.apply_approval_decision``；计数口径只准调用
  ``approvals.pending_approval_count``，不另写一份 SQL/查询。
* **闸门审批（``apr_*``，``/v1/gate-approvals``）是第二处分散点**：
  未决单已落 ``ai_gate_approvals`` 表（workflow 台账同库，重启
  不丢；B-06 已补 space_id 列+写入解析），但无 run_id，决定须走
  ``ProbationGate.decide`` 唯一计数/放权入口——本面只在注入
  ``gate_factory`` 时把它**只读聚合**进列表/汇总
  （``origin="gate"``，``can_decide=False``），决定仍须走
  ``/v1/gate-approvals``（本面收到 ``apr_*`` 的决定请求一律 409，
  不复制承载员工定位逻辑、不假装能批）。聚合叠加 Space
  membership 判定：带 space_id 的单仅该 Space 成员可见，账号
  子树含默认账号不再全见（B-06 泄漏面收敛）。未注入 gate 时本面只有
  工作流账，如实不拼凑。
* **五账定版（B-06，工程内定）**：待决唯一权威 =
  ``workflow_approvals``（唯一带 Space/agent/amount 且被前端
  审批中心可决读的账；decision_approval / MCP 写流 / integrations
  闸门已全部汇入此账）；档位与逐项策略权威 = permission_center；
  其余三账不另起待决权威——``ai_gate_approvals``（试用期闸门，
  决定入口与计数绑定；B-06 Space 列+判定面已清，剩余：决定面
  未并入中心）、permission_center ``approval_requests``（聊天卡
  一次性消费/认领语义与 workflow 节点语义不同；已只读聚合进
  中心 ``origin="permission_center"``/``can_decide=False``，决定
  仍走 ``/api/v2/approval-requests`` 唯一决定面、本面 409 不
  双写。可见性 fail-closed：root（PC 唯一决定权威）全见，非
  root 仅 space 绑单且 membership 命中可见，NULL-space 通用单
  对非 root 默认不可见——owners 含默认账号不放行跨账号泄漏。
  通用单写入 Space 回填已落地（backend-five6 分片 D：写面按 bot
  绑定解析，成员聚合扩至已回填通用单；无绑定 legacy 仍默认不可见）、
  ``_sovereignty`` grants（短 TTL 能力凭据，内存态重启丢 =
  fail-closed 须重批，故意不持久化）与常驻规则文件 /
  ``host_command_approvals``（规则与主机命令凭据，非待决账）。
* **常驻允许规则（allow-always）不复用主机命令白名单**：
  ``host_command_allowlist`` 是 program/subcommands/arg_patterns
  的命令白名单（Owner 专属、文件型、管“能跑什么”），与审批的
  kind + 动作/目标指纹不是同一语义，硬复用会把审批放行条件
  错写成命令形状。规则另存 ``approvals_center_rules.json``
  （数据目录，``JARVIS_APPROVALS_CENTER_RULES_FILE`` 可覆盖；
  原子写 + 文件锁，与 host allowlist 同一种落盘方式），作用域
  为审批 kind + 动作/目标指纹（SHA-256），可列出、可撤销。
  指纹含 Space / agent / 金额上限（止血线2）：规则只命中同一
  Space、同一 agent、金额不超过源审批金额（上限）的同类审批；
  跨 Space 同动作同目标不命中、不自动批准。保留边界操作
  （付款/购买/合同/支出/API Key）创建与命中双排除（F5）。
  无作用域字段的存量旧规则 fail-closed 永不命中，须重新
  allow-always 建新规则（旧规则作用域未知，静默迁移即放宽）。
* **三档语义**：allow-once（等同现有 approve，只批这一次）、
  allow-always（先 approve，再持久化一条常驻规则）、deny（等同
  现有 reject）。本批不做“到货自动批准”：规则只做命中标记
  （列表条目带 ``matched_rule``）+ 显式 ``POST /apply-rules``
  触发；自动批准列为后续项。
* **404/403 语义与 ``approvals.py`` 一致**：看不见的审批一律 404
  （不区分没有与无权）；可见但无处置权 403；已决重复处置 409。
* **鉴权/owner 口径复用 ``approvals.py`` 的模块级函数**
  （``_owners_for``/``_principal``/``_is_root``/
  ``pending_approval_count``/``classify_reversibility``，import
  引用）。注意：``_enrich`` 与 ``_can_decide`` 在 ``approvals.py``
  里是 ``build_router`` 的闭包、模块级 import 不到，本面按同一
  逻辑各写一份（``_enrich``/``_can_decide``），并以
  ``classify_reversibility`` 与 ``_stamp_times`` 为共同底座，
  字段含义与之一致；这不是第二套口径，是闭包不可 import 的
  如实复刻。

挂载由收口员做；本模块只新建，不改任何已有文件。
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query

from src.workflow.engine import get_workflow_runtime
from .idempotency import idempotent_response
from src.common.iso_time import parse_iso_datetime
from src.workflow.store import (
    APPROVAL_STATUSES,
    TERMINAL_APPROVAL_STATUSES,
    get_workflow_store,
)
from src.common.reserved_boundary import (
    approval_reserved_operation,
    rule_reserved_operation,
)
from .approvals import (
    DecisionRequest,
    _is_root,
    _owners_for,
    _principal,
    approval_space_gate_visible,
    classify_reversibility,
    filter_approvals_space_gate,
    pending_approval_count,
)

logger = logging.getLogger(__name__)

RULES_FILENAME = "approvals_center_rules.json"
RULES_FILE_ENV = "JARVIS_APPROVALS_CENTER_RULES_FILE"
MAX_RULES = 200


# ── 常驻允许规则存储（新文件，不动 store.py / 不动已有表）───────

def rules_path(explicit: Optional[str] = None) -> str:
    """规则文件路径：显式传入 > 环境变量 > 数据目录默认。"""
    if explicit:
        return str(explicit)
    from src.common.data_paths import repo_root, resolve_store_path

    return resolve_store_path(
        RULES_FILENAME,
        repo_root() / "data" / RULES_FILENAME,
        env_var=RULES_FILE_ENV,
    )


# 金额未知哨兵：字段有值但不可解析/非有限/为负 —— 与「无金额」
# (None) 严格区分，未知金额永不命中常驻规则（fail-closed）。
_AMOUNT_UNKNOWN = object()
_USE_APPROVAL_AMOUNT = object()


def _amount_value(raw: Any) -> Any:
    """金额归一化：None=无金额；float=有效金额；哨兵=未知。"""
    if raw is None or raw == "":
        return None
    if isinstance(raw, bool):
        return _AMOUNT_UNKNOWN
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return _AMOUNT_UNKNOWN
    if not math.isfinite(value) or value < 0:
        return _AMOUNT_UNKNOWN
    return value


def approval_space_id(approval: Dict[str, Any]) -> str:
    return str(approval.get("space_id") or "")


def approval_agent_id(approval: Dict[str, Any]) -> str:
    """agent 绑定：显式 agent_id 优先，存量审批回退 proposer /
    submitted_by，使旧单也有 agent 作用域而非全员同桶。"""
    return str(
        approval.get("agent_id")
        or approval.get("proposer")
        or approval.get("submitted_by")
        or ""
    )


def approval_fingerprint(
    approval: Dict[str, Any], amount_cap: Any = _USE_APPROVAL_AMOUNT
) -> str:
    """动作/目标/作用域指纹：kind + operation + action_text +
    排序后 targets + space_id + agent_id + amount_cap。

    同一指纹 = 同一 Space、同一 agent 的同类审批动作落在同一组
    目标上，且金额上限相同；allow-always 与 apply-rules 只按指纹
    命中，不按标题/理由等自由文本匹配。跨 Space / 跨 agent 指纹
    必不同，不自动批准。

    ``amount_cap`` 缺省取审批自身金额（建规则时即以源审批金额为
    上限）；命中校验时传入规则的上限重算，再另行校验候选金额
    不超过上限——上限内的较小金额可命中，超上限不可。
    """
    targets = approval.get("targets") or []
    if not isinstance(targets, (list, tuple)):
        targets = [targets]
    if amount_cap is _USE_APPROVAL_AMOUNT:
        amount_cap = _amount_value(approval.get("amount"))
    else:
        amount_cap = _amount_value(amount_cap)
    canonical = {
        "kind": str(approval.get("kind") or ""),
        "operation": str(approval.get("operation") or ""),
        "action_text": str(approval.get("action_text") or ""),
        "targets": sorted(str(item) for item in targets),
        "space_id": approval_space_id(approval),
        "agent_id": approval_agent_id(approval),
        # 未知金额按 None 入指纹：建出的规则上限为 None，只命中
        # 无金额审批，源审批自身（金额未知）亦不命中——fail-closed。
        "amount_cap": amount_cap if isinstance(amount_cap, float) else None,
    }
    blob = json.dumps(canonical, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _load_rules(path: str) -> List[Dict[str, Any]]:
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as exc:
        logger.warning("approvals-center rules unreadable (%s): %s", path, exc)
        return []
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        logger.warning("approvals-center rules corrupt (%s): %s", path, exc)
        return []
    if not isinstance(payload, dict) or not isinstance(payload.get("rules"), list):
        logger.warning("approvals-center rules bad shape (%s)", path)
        return []
    rules = []
    for item in payload["rules"]:
        if isinstance(item, dict) and item.get("rule_id") and item.get("fingerprint"):
            rules.append(dict(item))
    return rules


def _save_rules(path: str, rules: List[Dict[str, Any]]) -> None:
    from src.common.atomic_write import atomic_write_text, exclusive_file_lock

    payload = {
        "version": 1,
        "updated_at": time.time(),
        "rules": rules,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    with exclusive_file_lock(f"{path}.lock", description="审批中心常驻规则"):
        atomic_write_text(path, text)


def _match_rule(rules: Sequence[Dict[str, Any]], approval: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    # F5/P0-2 保留边界前置闸（命中侧）：保留操作永不命中常驻规则，
    # 存量规则若指向保留操作同样不命中——只能逐件由 Hughes 批准。
    if approval_reserved_operation(approval):
        return None
    amount = _amount_value(approval.get("amount"))
    if amount is _AMOUNT_UNKNOWN:
        # 金额未知：无法证明在任何上限内，永不自动批准。
        return None
    for rule in rules:
        if rule_reserved_operation(rule):
            continue
        # 止血线2：无作用域字段的存量旧规则 fail-closed 永不命中
        # （旧指纹不含 Space/agent/上限，作用域未知）；须重新
        # allow-always 建带作用域的新规则。
        if not {"space_id", "agent_id", "amount_cap"} <= set(rule):
            continue
        cap = _amount_value(rule.get("amount_cap"))
        if cap is _AMOUNT_UNKNOWN:
            continue
        # 金额上限校验：无上限规则（源审批无金额）只命中无金额
        # 审批；有上限须候选金额非空且不超过上限。
        if cap is None:
            if amount is not None:
                continue
        elif amount is None or amount > cap:
            continue
        # 按规则上限重算指纹：Space/agent/动作/目标任一不同即
        # 指纹不同，跨 Space 同动作同目标不命中。
        if str(rule.get("fingerprint") or "") == approval_fingerprint(
            approval, amount_cap=cap
        ):
            return dict(rule)
    return None


def _no_viewer() -> None:  # pragma: no cover
    return None


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    rules_file: Optional[str] = None,
    gate_factory: Optional[Callable[[], Any]] = None,
    pc_factory: Optional[Callable[[], Any]] = None,
) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    _rules_file = rules_path(rules_file)
    router = APIRouter(prefix="/v1/approvals-center", tags=["approvals-center"])

    def _store():
        return get_workflow_store()

    def _runtime():
        return get_workflow_runtime()

    def _rules() -> List[Dict[str, Any]]:
        return _load_rules(_rules_file)

    # ── 鉴权/可见性：复用 approvals.py 的模块级口径 ──────────
    # _can_decide 在 approvals.py 里是闭包、import 不到，按同一逻辑
    # 复刻：root 可决；approvers 名单命中可决；否则归属账号可决。

    def _can_decide(approval: Dict[str, Any], viewer: Any) -> bool:
        if _is_root(viewer):
            return True
        if not approval_space_gate_visible(approval, viewer):
            return False
        principal = _principal(viewer)
        if not principal:
            return False
        approvers = approval.get("approvers") or []
        if approvers and principal in approvers:
            return True
        return principal == str(approval.get("owner_account_id") or "")

    def _require_approval(approval_id: str, viewer: Any) -> Dict[str, Any]:
        approval = _store().get_approval(approval_id)
        owners = _owners_for(viewer)
        if approval is None or (
            owners is not None and approval.get("owner_account_id") not in owners
        ) or not approval_space_gate_visible(approval, viewer, owners):
            raise HTTPException(
                status_code=404,
                detail={"code": "approval_not_found", "message": f"审批不存在：{approval_id}"},
            )
        return approval

    def _gate_pending(viewer: Any) -> List[Dict[str, Any]]:
        """只读聚合闸门待批（apr_*）；取不到/未注入按空集，不假装有单。"""
        if gate_factory is None:
            return []
        try:
            gate = gate_factory()
            if gate is None:
                return []
            requests = gate.workflow.pending()
        except Exception:  # noqa: BLE001 - 闸门读失败不阻断中心列表
            logger.warning("approvals-center gate pending unavailable", exc_info=True)
            return []
        owners = _owners_for(viewer)
        items: List[Dict[str, Any]] = []
        for req in requests or []:
            # B-06 Space 判定：带 space_id 的单仅成员可见（账号子树
            # 含默认账号不放行跨 Space）；legacy 单沿旧口径——owners
            # 含默认账号或 root 才聚合。owners=None 为内部调用全见。
            req_space = str(getattr(req, "space_id", "") or "")
            if owners is not None:
                if req_space:
                    from src.ai.approval import approval_space_visible
                    from .space_guard import viewer_space_principals

                    # 第十三批：非 root 祖先不借下属 membership 聚合。
                    if not approval_space_visible(
                            req_space,
                            viewer_space_principals(viewer, owners)):
                        continue
                elif not _is_root(viewer):
                    from .ai_management import default_account_id

                    if default_account_id() not in owners:
                        continue
            status = getattr(req, "status", None)
            status_value = status.value if status is not None and hasattr(status, "value") else str(status or "pending")
            created = getattr(req, "created_at", None)
            created_at = None
            if created is not None:
                try:
                    created_at = created.timestamp()  # datetime
                except (AttributeError, TypeError, ValueError):
                    created_at = None
            item = {
                "approval_id": str(getattr(req, "id", "") or ""),
                "run_id": "",
                "step_id": "",
                "node_id": "",
                "def_id": "",
                "title": str(getattr(req, "subject", "") or ""),
                "operation": str(getattr(req, "action", "") or ""),
                "reason": "",
                "approvers": [],
                "status": status_value,
                "submitted_by": str(getattr(req, "requester", "") or ""),
                "owner_account_id": "",
                "decided_by": "",
                "comment": "",
                "created_at": created_at,
                "expires_at": None,
                "decided_at": None,
                "kind": "ai",
                "proposer": "",
                "impact": "",
                "consequence": "",
                "targets": [],
                "action_text": str(getattr(req, "action", "") or ""),
                "origin": "gate",
                "ref_id": "",
                "superseded_by": "",
                "risk_level": str(getattr(req, "risk_level", "") or ""),
                "space_id": req_space or None,
            }
            items.append(item)
        return items

    def _pc_pending(viewer: Any) -> List[Dict[str, Any]]:
        """只读聚合 PC 待批（approval_requests）；未注入/读失败按空集。

        唯一账仍是 permission_center，本面不写、不决。可见性
        fail-closed：内部调用（owners=None）与 root 全见（root 是
        PC 唯一决定权威，聚合即为其处置视图）；非 root 仅
        space_id 非空且 membership 命中（复用 B-06
        approval_space_visible 唯一判定），NULL-space 通用单默认
        不可见——无绑定 legacy 单不聚合给非 root（回填单按成员聚合），
        owners 含默认账号不放行。过期 pending 不聚合（决定面
        懒过期语义不变，存量行不删）。
        """
        if pc_factory is None:
            return []
        try:
            svc = pc_factory()
            if svc is None:
                return []
            rows = svc.list_approval_requests(status="pending")
        except Exception:  # noqa: BLE001 - PC 读失败不阻断中心列表
            logger.warning("approvals-center pc pending unavailable", exc_info=True)
            return []
        owners = _owners_for(viewer)
        root = _is_root(viewer)
        from datetime import datetime, timezone

        now_iso = datetime.now(timezone.utc).isoformat()
        items: List[Dict[str, Any]] = []
        for row in rows or []:
            expires_at = str(row.get("expires_at") or "")
            if expires_at and expires_at < now_iso:
                continue
            req_space = str(row.get("space_id") or "")
            if owners is not None and not root:
                if not req_space:
                    continue
                from src.ai.approval import approval_space_visible
                from .space_guard import viewer_space_principals

                # 第十三批：非 root 祖先不借下属 membership 聚合。
                if not approval_space_visible(
                        req_space, viewer_space_principals(viewer, owners)):
                    continue
            created_ts = None
            created_raw = str(row.get("created_at") or "")
            if created_raw:
                try:
                    created_ts = parse_iso_datetime(created_raw).timestamp()
                except ValueError:
                    created_ts = None
            expires_ts = None
            if expires_at:
                try:
                    expires_ts = parse_iso_datetime(expires_at).timestamp()
                except ValueError:
                    expires_ts = None
            items.append({
                "approval_id": str(row.get("request_id") or ""),
                "run_id": "",
                "step_id": "",
                "node_id": "",
                "def_id": "",
                "title": str(row.get("title") or ""),
                "operation": str(row.get("action") or ""),
                "reason": str(row.get("detail") or ""),
                "approvers": [],
                "status": str(row.get("status") or "pending"),
                "submitted_by": str(row.get("agent_id") or ""),
                "owner_account_id": "",
                "decided_by": "",
                "comment": "",
                "created_at": created_ts,
                "expires_at": expires_ts,
                "decided_at": None,
                "kind": str(row.get("category") or "permission"),
                "proposer": str(row.get("agent_id") or ""),
                "agent_id": str(row.get("agent_id") or ""),
                "impact": "",
                "consequence": "",
                "targets": [str(row["resource"])] if row.get("resource") else [],
                "action_text": str(row.get("action") or ""),
                "origin": "permission_center",
                "ref_id": str(row.get("request_id") or ""),
                "superseded_by": "",
                "risk_level": "reserved" if row.get("reserved") else "",
                "space_id": req_space or None,
            })
        return items

    def _readonly_origin(approval_id: str, viewer: Any) -> Optional[str]:
        """只读聚合单（gate/PC）命中返回 origin；决定面据此 409。"""
        if gate_factory is not None and any(
            str(item.get("approval_id") or "") == approval_id
            for item in _gate_pending(viewer)
        ):
            return "gate"
        if pc_factory is not None and any(
            str(item.get("approval_id") or "") == approval_id
            for item in _pc_pending(viewer)
        ):
            return "permission_center"
        return None

    def _readonly_decide_409(origin: str) -> HTTPException:
        if origin == "gate":
            return HTTPException(
                status_code=409,
                detail={
                    "code": "gate_approval_not_decidable_here",
                    "message": "闸门审批（apr_*）请走 /v1/gate-approvals 决定，本面只做只读聚合",
                },
            )
        return HTTPException(
            status_code=409,
            detail={
                "code": "pc_approval_not_decidable_here",
                "message": "权限中心审批请走 /api/v2/approval-requests 决定，本面只做只读聚合",
            },
        )

    def _enrich(approval: Dict[str, Any], viewer: Any, rules: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """与 approvals._enrich 同字段 + 中心扩展字段。

        复刻说明见模块 docstring：_stamp_times / remaining_seconds /
        reversibility / run 四组字段与 approvals.py 逐一对应；另加
        source / matched_rule / can_decide（中心列表即带可决性，
        免得前端再调详情）。
        """
        from .workflow import _stamp_times

        item = _stamp_times(dict(approval))
        expires_at = approval.get("expires_at")
        remaining = None
        if expires_at is not None:
            remaining = max(0, int(float(expires_at) - time.time()))
        item["remaining_seconds"] = remaining
        item["reversibility"] = classify_reversibility(approval)
        # 注意：workflow_approvals 表自带 source 列（"user_said" 等动作来源），
        # 聚合来源另用 origin 字段，绝不覆盖原 source 列。
        source = str(approval.get("origin") or "workflow")
        item["origin"] = source
        if source in ("gate", "permission_center"):
            item["run"] = None
        else:
            run = _store().get_run(str(approval.get("run_id") or ""))
            if run is not None:
                item["run"] = {
                    "run_id": run["run_id"],
                    "name": run.get("name", ""),
                    "status": run.get("status", ""),
                    "def_id": run.get("def_id", ""),
                    "current_node_id": run.get("current_node_id"),
                    "submitted_by": run.get("submitted_by", ""),
                }
            else:
                item["run"] = None
        matched = (_match_rule(rules, approval)
                   if source not in ("gate", "permission_center") else None)
        item["matched_rule"] = matched
        item["can_decide"] = (
            approval.get("status") == "pending"
            and source not in ("gate", "permission_center")
            and _can_decide(approval, viewer)
        )
        return item

    def _audit_event(
        action: str,
        *,
        principal_id: str,
        outcome: str,
        details: Dict[str, Any],
        correlation_id: str,
    ) -> Dict[str, Any]:
        """Write an approvals-center audit event; return whether it landed.

        Delegates to the engine's fail-closed ``_audit`` (Phase 1 item 2):
        transient failures are retried with backoff, an ultimate failure is
        escalated to the durable alert file + an ERROR log. These are
        secondary telemetry (the canonical decided event is fail-closed
        inside ``apply_approval_decision``), so callers do not branch on
        the return value — the point is that a failure is no longer a
        warning-only swallow.
        """
        from src.workflow.engine import _audit as _workflow_audit

        return _workflow_audit(
            action,
            principal_id=principal_id,
            outcome=outcome,
            details=details,
            correlation_id=correlation_id,
        )

    def _decide(
        approval_id: str,
        decision: str,
        payload: Optional[DecisionRequest],
        viewer: Any,
        *,
        via_rule_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        # 闸门单（apr_*）只在 gate 聚合里可见、store 里没有：先判 gate，
        # 免得它落进 404（“没有”与“在另一账上不可决”是两回事）。
        readonly = _readonly_origin(approval_id, viewer)
        if readonly is not None:
            raise _readonly_decide_409(readonly)
        approval = _require_approval(approval_id, viewer)
        if approval["status"] in TERMINAL_APPROVAL_STATUSES:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_already_decided",
                    "message": f"该审批已是 {approval['status']}，不能重复处理",
                },
            )
        if not _can_decide(approval, viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_an_approver", "message": "你不在本审批的审批人范围内"},
            )
        comment = (payload.comment if payload else "") or ""
        if via_rule_id:
            comment = f"{comment} [allow-always rule {via_rule_id}]".strip()
        try:
            _runtime().apply_approval_decision(
                approval_id,
                decision=decision,
                decided_by=_principal(viewer) or "anonymous",
                comment=comment,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=int(getattr(exc, "status_code", 500) or 500),
                detail={
                    "code": str(getattr(exc, "code", "approval_failed") or "approval_failed"),
                    "message": str(getattr(exc, "message", "") or exc),
                },
            )
        _audit_event(
            "approvals_center.decided",
            principal_id=_principal(viewer) or "system",
            outcome="success" if decision == "approved" else "deny",
            details={
                "approval_id": approval_id,
                "kind": approval.get("kind", ""),
                "decision": decision,
                "via_rule": via_rule_id or "",
                "comment": comment,
            },
            correlation_id=approval_id,
        )
        updated = _store().get_approval(approval_id) or approval
        item = _enrich(updated, viewer, _rules())
        item["can_decide"] = False
        return {"approval": item}

    def _create_rule(approval: Dict[str, Any], viewer: Any) -> Dict[str, Any]:
        # F5/P0-2 保留边界前置闸（创建侧）：保留操作禁止建常驻规则。
        reserved = approval_reserved_operation(approval)
        if reserved:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "reserved_operation_rule_forbidden",
                    "message": (
                        f"保留边界操作（{reserved}：付款/购买/合同/支出/API Key）"
                        "始终须 Hughes 逐件批准，不能创建常驻允许规则；"
                        "请改用 allow-once 逐件批准"
                    ),
                },
            )
        rules = _rules()
        fingerprint = approval_fingerprint(approval)
        for rule in rules:
            if str(rule.get("fingerprint") or "") == fingerprint:
                return {"rule": dict(rule), "created": False}
        if len(rules) >= MAX_RULES:
            raise HTTPException(
                status_code=409,
                detail={"code": "rule_limit", "message": f"常驻规则最多 {MAX_RULES} 条，请先撤销不用的规则"},
            )
        amount = _amount_value(approval.get("amount"))
        rule = {
            "rule_id": f"rule_{uuid.uuid4().hex[:12]}",
            "kind": str(approval.get("kind") or ""),
            "fingerprint": fingerprint,
            "operation": str(approval.get("operation") or ""),
            "action_text": str(approval.get("action_text") or ""),
            "targets": sorted(str(item) for item in (approval.get("targets") or [])),
            "title": str(approval.get("title") or ""),
            # 作用域绑定（止血线2）：Space/agent/金额上限与指纹同源；
            # 金额未知时上限为 None（只命中无金额审批，fail-closed）。
            "space_id": approval_space_id(approval),
            "agent_id": approval_agent_id(approval),
            "amount_cap": amount if isinstance(amount, float) else None,
            "created_by": _principal(viewer) or "system",
            "created_at": time.time(),
            "source_approval_id": str(approval.get("approval_id") or ""),
        }
        rules.append(rule)
        _save_rules(_rules_file, rules)
        _audit_event(
            "approvals_center.rule_created",
            principal_id=_principal(viewer) or "system",
            outcome="success",
            details={
                "rule_id": rule["rule_id"],
                "kind": rule["kind"],
                "fingerprint": fingerprint,
                "operation": rule["operation"],
                "targets": rule["targets"],
                "space_id": rule["space_id"],
                "agent_id": rule["agent_id"],
                "amount_cap": rule["amount_cap"],
                "source_approval_id": rule["source_approval_id"],
            },
            correlation_id=rule["rule_id"],
        )
        return {"rule": rule, "created": True}

    # ── 汇总：pending 计数只准调 pending_approval_count ────────
    # 其余分桶（by_status/by_kind/by_reversibility）复用同一
    # list_approvals 查询（同库同方法，不另写 SQL）；每档上限 200，
    # 与 pending_approval_count 的上限一致，超限时计数为“200+”语义
    # 的下界——本面如实返回 200 档内的计数，不虚报全量。

    @router.get("/summary")
    def center_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owners = _owners_for(viewer)
        pending_count = pending_approval_count(owners, viewer)
        pending = filter_approvals_space_gate(
            _store().list_approvals(status="pending", owners=owners, limit=200),
            viewer, owners)
        now = time.time()
        overdue = 0
        soon = 0
        for item in pending:
            expires_at = item.get("expires_at")
            if expires_at is None:
                continue
            remaining = float(expires_at) - now
            if remaining <= 0:
                overdue += 1
            elif remaining <= 300:
                soon += 1
        by_status: Dict[str, int] = {}
        by_kind: Dict[str, int] = {}
        by_reversibility: Dict[str, int] = {}
        for status in APPROVAL_STATUSES:
            rows = filter_approvals_space_gate(
                _store().list_approvals(status=status, owners=owners, limit=200),
                viewer, owners)
            by_status[status] = len(rows)
            for row in rows:
                kind = str(row.get("kind") or "workflow")
                by_kind[kind] = by_kind.get(kind, 0) + 1
                level = classify_reversibility(row).get("level", "irreversible")
                by_reversibility[level] = by_reversibility.get(level, 0) + 1
        rules = _rules()
        matched_pending = sum(
            1 for item in pending if _match_rule(rules, item) is not None
        )
        gate_pending = _gate_pending(viewer)
        pc_pending = _pc_pending(viewer)
        return {
            "pending": pending_count,
            "overdue": overdue,
            "due_within_5m": soon,
            "by_status": by_status,
            "by_kind": by_kind,
            "by_reversibility": by_reversibility,
            "matched_pending": matched_pending,
            "rules": len(rules),
            "gate_pending": len(gate_pending),
            "pc_pending": len(pc_pending),
        }

    # ── 常驻规则：列出 / 撤销（定义在 /{id} 之前，免得被当成 id）──

    @router.get("/rules")
    def list_rules(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        rules = _rules()
        return {"rules": rules, "count": len(rules)}

    @router.delete("/rules/{rule_id}")
    def delete_rule(rule_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        rules = _rules()
        target = None
        for rule in rules:
            if str(rule.get("rule_id") or "") == rule_id:
                target = rule
                break
        if target is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "rule_not_found", "message": f"规则不存在：{rule_id}"},
            )
        principal = _principal(viewer)
        if viewer is not None and not _is_root(viewer) and principal != str(target.get("created_by") or ""):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_rule_owner", "message": "只有规则创建人或 Owner 能撤销这条规则"},
            )
        kept = [rule for rule in rules if str(rule.get("rule_id") or "") != rule_id]
        _save_rules(_rules_file, kept)
        _audit_event(
            "approvals_center.rule_revoked",
            principal_id=principal or "system",
            outcome="success",
            details={"rule_id": rule_id, "kind": target.get("kind", "")},
            correlation_id=rule_id,
        )
        return {"removed": rule_id, "count": len(kept)}

    # ── 列表：按 run_id/kind 分组堆叠 ──────────────────────────

    @router.get("")
    def list_center(
        status: Optional[str] = Query(default="pending"),
        run_id: Optional[str] = Query(default=None),
        kind: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=300),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        if status == "pending":
            try:
                _runtime().expire_overdue()
            except Exception:  # noqa: BLE001 - 过期扫描失败不阻断查看
                logger.exception("approvals-center expire before list failed")
        owners = _owners_for(viewer)
        approvals = filter_approvals_space_gate(
            _store().list_approvals(
                status=status, owners=owners, run_id=run_id,
                limit=limit + offset, offset=0),
            viewer, owners)[offset:offset + limit]
        if kind:
            approvals = [item for item in approvals if str(item.get("kind") or "") == kind]
        rules = _rules()
        enriched = [_enrich(item, viewer, rules) for item in approvals]
        if (status is None or status == "pending") and not run_id and not kind:
            enriched.extend(
                _enrich(item, viewer, rules) for item in _gate_pending(viewer)
            )
            enriched.extend(
                _enrich(item, viewer, rules) for item in _pc_pending(viewer)
            )
        groups: List[Dict[str, Any]] = []
        by_key: Dict[str, Dict[str, Any]] = {}
        for item in enriched:
            key = f"{item.get('run_id') or ''}\x00{item.get('kind') or ''}"
            group = by_key.get(key)
            if group is None:
                group = {
                    "run_id": item.get("run_id") or None,
                    "kind": item.get("kind") or "",
                    "source": item.get("origin") or "workflow",
                    "count": 0,
                    "approvals": [],
                }
                by_key[key] = group
                groups.append(group)
            group["count"] += 1
            group["approvals"].append(item)
        return {
            "groups": groups,
            "total": len(enriched),
            "pending": pending_approval_count(_owners_for(viewer), viewer),
            "status": status,
        }

    # ── 显式 apply-rules（本批只做显式触发，不自动批准）────────

    @router.post("/apply-rules")
    def apply_rules(
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        rules = _rules()
        if not rules:
            return {"approved": [], "approved_ids": [], "skipped": [], "matched": 0}
        owners = _owners_for(viewer)
        pending = filter_approvals_space_gate(
            _store().list_approvals(
                status="pending", owners=owners, limit=200),
            viewer, owners)
        approved: List[Dict[str, Any]] = []
        approved_ids: List[str] = []
        skipped: List[Dict[str, Any]] = []
        matched = 0
        comment_base = (payload.comment if payload else "") or ""
        for item in pending:
            rule = _match_rule(rules, item)
            if rule is None:
                continue
            matched += 1
            approval_id = str(item.get("approval_id") or "")
            if not _can_decide(item, viewer):
                skipped.append({"approval_id": approval_id, "reason": "not_an_approver"})
                continue
            comment = f"{comment_base} [allow-always rule {rule['rule_id']}]".strip()
            try:
                _runtime().apply_approval_decision(
                    approval_id,
                    decision="approved",
                    decided_by=_principal(viewer) or "anonymous",
                    comment=comment,
                )
            except Exception as exc:  # noqa: BLE001 - 单条失败不阻断其余
                skipped.append(
                    {"approval_id": approval_id, "reason": str(getattr(exc, "message", "") or exc)}
                )
                continue
            _audit_event(
                "approvals_center.rule_applied",
                principal_id=_principal(viewer) or "system",
                outcome="success",
                details={
                    "approval_id": approval_id,
                    "rule_id": rule["rule_id"],
                    "kind": item.get("kind", ""),
                },
                correlation_id=approval_id,
            )
            updated = _store().get_approval(approval_id) or item
            approved.append(_enrich(updated, viewer, rules))
            approved_ids.append(approval_id)
        return {
            "approved": approved,
            "approved_ids": approved_ids,
            "skipped": skipped,
            "matched": matched,
        }

    # ── 三档决定 ──────────────────────────────────────────────

    @router.post("/{approval_id}/allow-once")
    def allow_once(
        approval_id: str,
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """allow-once（Idempotency-Key 同键同体回放原决定；无键重复仍 409）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            f"/v1/approvals-center/{approval_id}/allow-once",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, "approved", payload, viewer))

    @router.post("/{approval_id}/allow-always")
    def allow_always(
        approval_id: str,
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """allow-always（Idempotency-Key 同键同体回放原决定+规则，
        不重复建规则；无键重复仍 409）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            f"/v1/approvals-center/{approval_id}/allow-always",
            payload.model_dump() if payload else {}, 200,
            lambda: _allow_always_once(approval_id, payload, viewer))

    def _allow_always_once(
        approval_id: str,
        payload: Optional[DecisionRequest],
        viewer: Any,
    ):
        # F5：保留边界在决定之前判定——保留操作 allow-always 直接
        # 403 且不落决定（Hughes 仍可 allow-once 逐件批准）。
        # 规则落盘在决定之前：落盘失败则决定不发生、规则不生效；
        # 决定失败则回滚刚建的规则，不留孤儿常驻规则。
        readonly = _readonly_origin(approval_id, viewer)
        if readonly is not None:
            raise _readonly_decide_409(readonly)
        approval = _require_approval(approval_id, viewer)
        if approval["status"] in TERMINAL_APPROVAL_STATUSES:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_already_decided",
                    "message": f"该审批已是 {approval['status']}，不能重复处理",
                },
            )
        if not _can_decide(approval, viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_an_approver", "message": "你不在本审批的审批人范围内"},
            )
        try:
            created = _create_rule(approval, viewer)
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001 - 规则落盘失败不生效、不决定
            logger.exception("approvals-center rule persist failed")
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "rule_persist_failed",
                    "message": "常驻规则落盘失败，规则未生效、本次未批准，请稍后重试",
                },
            ) from exc
        try:
            result = _decide(approval_id, "approved", payload, viewer)
        except Exception:
            if created.get("created"):
                # 决定未成立：回滚刚落盘的规则（best-effort，失败留痕）。
                try:
                    kept = [
                        rule for rule in _rules()
                        if str(rule.get("rule_id") or "")
                        != str(created["rule"].get("rule_id") or "")
                    ]
                    _save_rules(_rules_file, kept)
                except Exception:  # noqa: BLE001
                    logger.exception(
                        "approvals-center rule rollback failed: %s",
                        created["rule"].get("rule_id"),
                    )
            raise
        result["rule"] = created["rule"]
        result["rule_created"] = created["created"]
        return result

    @router.post("/{approval_id}/deny")
    def deny(
        approval_id: str,
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """deny（Idempotency-Key 同键同体回放原决定；无键重复仍 409）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST",
            f"/v1/approvals-center/{approval_id}/deny",
            payload.model_dump() if payload else {}, 200,
            lambda: _decide(approval_id, "rejected", payload, viewer))

    return router


__all__ = ["build_router", "approval_fingerprint", "rules_path"]
