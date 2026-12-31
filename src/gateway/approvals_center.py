"""审批中心聚合面（``/v1/approvals-center*``）。

聚合，不另起第二套审批账：

* **工作流审批（``workflow_approvals``）是唯一可决账**：列表/汇总/
  决定全部读 ``src.workflow.store`` 并叠 Space membership 门
  （``approval_space_gate_visible`` 唯一判定，owner/approver 命中
  不放行跨 Space，root 全见），决定只走既有
  ``WorkflowRuntime.apply_approval_decision``；计数口径只准调用
  ``approvals.pending_approval_count``，不另写一份 SQL/查询。
* **闸门审批（``apr_*``，``/v1/gate-approvals``）是第二处分散点**：
  未决单已并入唯一账 ``workflow_approvals``（kind='ai_gate'，
  B21 真收敛：旧 ai_gate_approvals 表迁入后删除；带 space_id），
  但无 run_id，决定须走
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
  其余账不另起待决权威——试用期闸门单已并入 workflow_approvals
  （kind='ai_gate'，决定入口与计数仍绑 ProbationGate、引擎拒
  直批，中心只读聚合不双写）、permission_center ``approval_requests``（聊天卡
  一次性消费/认领语义与 workflow 节点语义不同；已只读聚合进
  中心 ``origin="permission_center"``/``can_decide=False``，决定
  仍走 ``/api/v2/approval-requests`` 唯一决定面、本面 409 不
  双写。可见性 fail-closed：root（PC 唯一决定权威）全见，非
  root 仅 space 绑单且 membership 命中可见，NULL-space 通用单
  对非 root 默认不可见——owners 含默认账号不放行跨账号泄漏。
  通用单写入 Space 回填已落地（backend-five6 分片 D：写面按 bot
  绑定解析，成员聚合扩至已回填通用单；无绑定 legacy 仍默认不可见）。
  B21 余账续清（2026-12-21 分片 A）：主机命令单已真并入唯一账
  ``workflow_approvals``（kind='host_command'，与 workflow 同库；
  旧 ``host_command_approvals`` 表迁入后 DROP 不双写；决定仍只走
  ApprovalInterface 指纹/一次性消费/禁自批入口，引擎与 store
  拒直批 409，本面不聚合不双计）。其余登记转 C 候选（承重证据，
  不冒充清零）：pc ``approval_requests``+``approval_claims``
  （聊天卡认领租约状态机，claim+consume 同库 BEGIN IMMEDIATE
  原子、参数指纹/resource/Space 绑定，拆账破 at-most-once）、
  pc ``agent_approvals``（逐员工审批策略绑定配置，PK agent_id
  upsert，非审批实例）、``_sovereignty`` grants（内存短 TTL
  能力凭据，重启丢 = fail-closed 须重批，故意不持久化，落账
  即变 fail-open）、常驻规则文件 ``approvals_center_rules.json``
  （allow-always 站立规则，非审批实例，入账会冒充待决单）。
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
  引用）。可决性/可见性唯一权威是 ``approval_can_decide`` /
  ``approval_visible_to``（approvers 非空为唯一名单、owner 不
  自批、approver 可见、ai_gate/host_command 本面不直批、过期
  不可决），本面不再复制判定；``_enrich`` 以
  ``classify_reversibility`` 与 ``_stamp_times`` 为共同底座。

挂载由收口员做；本模块只新建，不改任何已有文件。
"""

from __future__ import annotations
from src.common.atomic_write import read_bounded_text

import hashlib
import json
import logging
import math
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Sequence

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query

from src.workflow.engine import get_workflow_runtime
from .idempotency import idempotent_response
from src.common.filter_value import enum_filter, normalize_filter_text
from src.common.query_value import query_offset
from src.common.approval_value import (
    INVALID_IDENTITY, body_or_empty, identity_or_invalid,
    rule_record_or_none, scope_is_valid, targets_or_none, text_or_empty)
from src.common.iso_time import iso_epoch_or_none
from src.workflow.store import (
    APPROVAL_STATUSES,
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
    approval_audit_event,
    approval_can_decide,
    approval_decide_precheck,
    approval_effective_status,
    approval_visible_to,
    classify_reversibility,
    pending_approval_count,
    visible_approvals,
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
    if not isinstance(approval, dict):
        return INVALID_IDENTITY
    return identity_or_invalid(approval.get("space_id"))


def approval_agent_id(approval: Dict[str, Any]) -> str:
    """agent 绑定：显式 agent_id 优先，存量审批回退 proposer /
    submitted_by，使旧单也有 agent 作用域而非全员同桶。"""
    if not isinstance(approval, dict):
        return INVALID_IDENTITY
    return identity_or_invalid(
        approval.get("agent_id")
        or approval.get("proposer")
        or approval.get("submitted_by"))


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
    judged_targets = targets_or_none(
        approval.get("targets") if isinstance(approval, dict) else None)
    targets = judged_targets if judged_targets is not None else [INVALID_IDENTITY]
    if amount_cap is _USE_APPROVAL_AMOUNT:
        amount_cap = _amount_value(approval.get("amount"))
    else:
        amount_cap = _amount_value(amount_cap)
    canonical = {
        "kind": text_or_empty(approval.get("kind"), 64),
        "operation": text_or_empty(approval.get("operation")),
        "action_text": body_or_empty(approval.get("action_text")),
        "targets": targets,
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
        raw = read_bounded_text(path)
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
        judged = rule_record_or_none(item)
        if judged is not None:
            rules.append(judged)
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
    if not scope_is_valid(approval):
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
    write_dependency: Optional[Callable[..., Any]] = None,
    rules_file: Optional[str] = None,
    gate_factory: Optional[Callable[[], Any]] = None,
    pc_factory: Optional[Callable[[], Any]] = None,
) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    _rules_file = rules_path(rules_file)
    router = APIRouter(prefix="/v1/approvals-center", tags=["approvals-center"])

    def _store():
        return get_workflow_store()

    def _runtime():
        return get_workflow_runtime()

    def _rules() -> List[Dict[str, Any]]:
        return _load_rules(_rules_file)

    # ── 鉴权/可见性：复用 approvals.py 的模块级唯一判定 ──────
    # 可决性/可见性只此一份（approval_can_decide/approval_visible_to），
    # 本面不再复制闭包逻辑——两份判定漂移正是自批/approver 不可见的根。

    _can_decide = approval_can_decide

    def _require_approval(approval_id: str, viewer: Any) -> Dict[str, Any]:
        approval = _store().get_approval(approval_id)
        if approval is None or not approval_visible_to(approval, viewer):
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
            req_space = identity_or_invalid(getattr(req, "space_id", ""))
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
            raw_status = getattr(status, "value", status)
            status_value = text_or_empty(raw_status, 64) or "pending"
            created = getattr(req, "created_at", None)
            created_at = None
            if created is not None:
                try:
                    created_at = created.timestamp()  # datetime
                except (AttributeError, TypeError, ValueError):
                    created_at = None
            item = {
                "approval_id": text_or_empty(getattr(req, "id", ""), 128),
                "run_id": "",
                "step_id": "",
                "node_id": "",
                "def_id": "",
                "title": text_or_empty(getattr(req, "subject", "")),
                "operation": body_or_empty(getattr(req, "action", "")),
                "reason": "",
                "approvers": [],
                "status": status_value,
                "submitted_by": text_or_empty(getattr(req, "requester", ""), 200),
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
                "action_text": body_or_empty(getattr(req, "action", "")),
                "origin": "gate",
                "ref_id": "",
                "superseded_by": "",
                "risk_level": text_or_empty(getattr(req, "risk_level", ""), 64),
                "space_id": req_space if req_space and req_space != INVALID_IDENTITY else None,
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
        items: List[Dict[str, Any]] = []
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            from src.common.expiry import iso_expired

            expires_at = text_or_empty(row.get("expires_at"), 64)
            if iso_expired(row.get("expires_at")):
                continue
            req_space = identity_or_invalid(row.get("space_id"))
            if owners is not None and not root:
                if not req_space:
                    continue
                from src.ai.approval import approval_space_visible
                from .space_guard import viewer_space_principals

                # 第十三批：非 root 祖先不借下属 membership 聚合。
                if not approval_space_visible(
                        req_space, viewer_space_principals(viewer, owners)):
                    continue
            # naive 存量行按 UTC 读（本仓口径），不按本机时区挪。
            created_raw = text_or_empty(row.get("created_at"), 64)
            created_ts = iso_epoch_or_none(created_raw) if created_raw else None
            expires_ts = iso_epoch_or_none(expires_at) if expires_at else None
            items.append({
                "approval_id": text_or_empty(row.get("request_id"), 128),
                "run_id": "",
                "step_id": "",
                "node_id": "",
                "def_id": "",
                "title": text_or_empty(row.get("title")),
                "operation": body_or_empty(row.get("action")),
                "reason": body_or_empty(row.get("detail")),
                "approvers": [],
                "status": text_or_empty(row.get("status"), 64) or "pending",
                "submitted_by": text_or_empty(row.get("agent_id"), 200),
                "owner_account_id": "",
                "decided_by": "",
                "comment": "",
                "created_at": created_ts,
                "expires_at": expires_ts,
                "decided_at": None,
                "kind": text_or_empty(row.get("category"), 64) or "permission",
                "proposer": text_or_empty(row.get("agent_id"), 200),
                "agent_id": text_or_empty(row.get("agent_id"), 200),
                "impact": "",
                "consequence": "",
                "targets": [t] if (t := text_or_empty(row.get("resource"))) else [],
                "action_text": body_or_empty(row.get("action")),
                "origin": "permission_center",
                "ref_id": text_or_empty(row.get("request_id"), 128),
                "superseded_by": "",
                "risk_level": "reserved" if row.get("reserved") is True else "",
                "space_id": req_space if req_space and req_space != INVALID_IDENTITY else None,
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
        if isinstance(expires_at, (int, float)) and not isinstance(expires_at, bool):
            try:
                delta = float(expires_at) - time.time()
            except (OverflowError, ValueError):
                delta = math.nan
            if math.isfinite(delta):
                remaining = max(0, int(delta))
        item["remaining_seconds"] = remaining
        item["reversibility"] = classify_reversibility(approval)
        # 注意：workflow_approvals 表自带 source 列（"user_said" 等动作来源），
        # 聚合来源另用 origin 字段，绝不覆盖原 source 列。
        source = text_or_empty(approval.get("origin"), 64) or "workflow"
        item["origin"] = source
        if source in ("gate", "permission_center"):
            item["run"] = None
        else:
            run = _store().get_run(text_or_empty(approval.get("run_id"), 128))
            if run is not None:
                item["run"] = {
                    "run_id": text_or_empty(run.get("run_id"), 128),
                    "name": text_or_empty(run.get("name")),
                    "status": text_or_empty(run.get("status"), 64),
                    "def_id": text_or_empty(run.get("def_id"), 128),
                    "current_node_id": text_or_empty(
                        run.get("current_node_id"), 128) or None,
                    "submitted_by": text_or_empty(
                        run.get("submitted_by"), 200),
                }
            else:
                item["run"] = None
        matched = (_match_rule(rules, approval)
                   if source not in ("gate", "permission_center") else None)
        item["matched_rule"] = matched
        item["can_decide"] = (
            source not in ("gate", "permission_center")
            and _can_decide(approval, viewer)
        )
        return item

    _audit_event = approval_audit_event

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
        # 终态/特殊 kind/过期先于审计预检 409。
        approval_decide_precheck(approval)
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
            raw_code = getattr(exc, "status_code", 500)
            status_code = raw_code if isinstance(raw_code, int) and not isinstance(raw_code, bool) and 400 <= raw_code <= 599 else 500
            raise HTTPException(
                status_code=status_code,
                detail={
                    "code": text_or_empty(getattr(exc, "code", ""), 64) or "approval_failed",
                    "message": text_or_empty(getattr(exc, "message", "")) or "审批决定失败",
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
        if not scope_is_valid(approval):
            raise HTTPException(status_code=422, detail={
                "code": "invalid_approval_scope",
                "message": "审批作用域形状无效，不能创建常驻规则"})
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
            "kind": text_or_empty(approval.get("kind"), 64),
            "fingerprint": fingerprint,
            "operation": text_or_empty(approval.get("operation")),
            "action_text": body_or_empty(approval.get("action_text")),
            "targets": targets_or_none(approval.get("targets")) or [],
            "title": text_or_empty(approval.get("title")),
            # 作用域绑定（止血线2）：Space/agent/金额上限与指纹同源；
            # 金额未知时上限为 None（只命中无金额审批，fail-closed）。
            "space_id": approval_space_id(approval),
            "agent_id": approval_agent_id(approval),
            "amount_cap": amount if isinstance(amount, float) else None,
            "created_by": _principal(viewer) or "system",
            "created_at": time.time(),
            "source_approval_id": text_or_empty(approval.get("approval_id"), 128),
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

    # ── 汇总：与 approvals.summary 同一可见全集口径 ──────────
    # visible_approvals 先过滤（owner∪approver + Space 门）后计数，
    # pending/by_status 按有效状态分桶（过期 pending 进 expired），
    # 跨 Space 单既不泄漏也不挤占；不再有 200 截断下界。

    @router.get("/summary")
    def center_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owners = _owners_for(viewer)
        rows = visible_approvals(viewer, owners, store=_store())
        now = time.time()
        overdue = 0
        soon = 0
        by_status: Dict[str, int] = {s: 0 for s in APPROVAL_STATUSES}
        by_kind: Dict[str, int] = {}
        by_reversibility: Dict[str, int] = {}
        pending: List[Dict[str, Any]] = []
        for row in rows:
            effective = approval_effective_status(row, now=now)
            if effective in by_status:
                by_status[effective] += 1
            if effective == "pending":
                pending.append(row)
            kind = text_or_empty(row.get("kind"), 64) or "workflow"
            by_kind[kind] = by_kind.get(kind, 0) + 1
            level = classify_reversibility(row).get("level", "irreversible")
            by_reversibility[level] = by_reversibility.get(level, 0) + 1
            if str(row.get("status") or "") != "pending":
                continue
            expires_at = row.get("expires_at")
            if expires_at is None:
                continue
            if isinstance(expires_at, bool) or not isinstance(expires_at, (int, float)):
                continue
            try:
                remaining = float(expires_at) - now
            except (OverflowError, ValueError):
                continue
            if not math.isfinite(remaining):
                continue
            if remaining <= 0:
                overdue += 1
            elif remaining <= 300:
                soon += 1
        pending_count = by_status["pending"]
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
        offset = query_offset(offset)
        try:
            status = enum_filter(status, APPROVAL_STATUSES)
            kind = normalize_filter_text(kind)
            run_id = normalize_filter_text(run_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_status",
                "message": f"未知审批状态：{status}；可选 "
                           f"{', '.join(APPROVAL_STATUSES)}"}) from exc
        if status == "pending":
            try:
                _runtime().expire_overdue()
            except Exception:  # noqa: BLE001 - 过期扫描失败不阻断查看
                logger.exception("approvals-center expire before list failed")
        owners = _owners_for(viewer)
        # 先全集过滤（Space/有效状态/kind）后切片，跨 Space 与异
        # kind 单都挤不掉目标单。
        visible = visible_approvals(
            viewer, owners, status=status, run_id=run_id,
            kind=kind or None, store=_store())
        approvals = visible[offset:offset + limit]
        rules = _rules()
        enriched = [_enrich(item, viewer, rules) for item in approvals]
        extra_total = 0
        if (status is None or status == "pending") and not run_id and not kind:
            gate = _gate_pending(viewer)
            pc = _pc_pending(viewer)
            extra_total = len(gate) + len(pc)
            # gate/pc 只在第一页聚合：翻页重复出现会让同一单
            # 被数多次、total 与实际条数对不上。
            if offset == 0:
                enriched.extend(_enrich(item, viewer, rules) for item in gate)
                enriched.extend(_enrich(item, viewer, rules) for item in pc)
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
            "count": len(enriched),
            "total": len(visible) + extra_total,
            "pending": pending_approval_count(_owners_for(viewer), viewer),
            "status": status,
        }

    # ── 显式 apply-rules（本批只做显式触发，不自动批准）────────

    @router.post("/apply-rules")
    def apply_rules(
        payload: Optional[DecisionRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        rules = _rules()
        if not rules:
            return {"approved": [], "approved_ids": [], "skipped": [], "matched": 0}
        owners = _owners_for(viewer)
        pending = visible_approvals(
            viewer, owners, status="pending", store=_store())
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
                    {"approval_id": approval_id, "reason": text_or_empty(getattr(exc, "message", "")) or "apply_failed"}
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
        viewer: Any = Depends(write_dependency),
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
        viewer: Any = Depends(write_dependency),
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
        # 终态/特殊 kind/过期在建规则之前 409（不留孤儿规则/审计）。
        approval_decide_precheck(approval)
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
        viewer: Any = Depends(write_dependency),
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
