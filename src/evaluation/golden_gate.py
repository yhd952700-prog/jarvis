"""黄金任务回归门禁适配层（分片 C，Hughes 2026-12-19）。

唯一判定权威是分片 A 的 ``src/evaluation/golden_regression.py``
（考题集 + runner 评分走 llm_eval/Opik + 基线账本 + 回落阻断判定）。
本模块只做接口映射：把 A 的 ``check_gate()`` / ``golden_status()``
等契约名返回值归一化成门禁决策，绝不重写评分/回落判定、不造第二套。

口径（fail-closed）：
- A 模块尚未合并（ImportError）或明确无基线：``state=no_baseline``，
  放行但如实登记「未验」，绝不假装已通过黄金回归。
- 基线已设且最近运行 blocked/回落，或基线已设但无最近通过运行：
  ``allowed=False``，三道门（evolution deploy / selfupgrade /
  换模型·技能启用·草稿批准）一律阻断。
- A 在位但状态读不出/形状无法识别：``state=unknown``、``allowed=False``
  （fail-closed，等协调员对齐接口，不静默放行）。
"""
from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

# A 的契约函数名（按优先级探测；合并时协调员以 A 实际函数对齐本表）。
_CANDIDATE_FUNCS = (
    "check_gate",
    "golden_status",
    "gate_status",
    "regression_status",
    "get_status",
    "status",
)

_NO_BASELINE_STATES = {"no_baseline", "no-baseline", "not_set", "unset",
                       "none", "empty", "not_established"}
_BLOCKED_STATES = {"blocked", "regressed", "regression", "failed", "fail",
                   "below_baseline", "dropped"}
_PASSED_STATES = {"passed", "pass", "ok", "green", "within_baseline"}


@dataclass(frozen=True)
class GoldenGateDecision:
    allowed: bool
    state: str  # passed | blocked | no_baseline | unknown
    reason: str
    baseline_set: bool = False
    blocked: bool = False
    context: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "state": self.state,
            "reason": self.reason,
            "baseline_set": self.baseline_set,
            "blocked": self.blocked,
            "context": self.context,
        }


def _load_raw_status(context: str) -> Any:
    """调 A 的契约函数；模块缺失抛 ImportError 由调用方登记 no_baseline。"""
    # 先判模块是否存在：不存在=A 未合并（no_baseline）；存在但导入失败
    # =A 在位故障，必须 fail-closed，不能冒充无基线放行。
    spec = None
    for name in ("src.evaluation.golden_regression",
                 f"{__package__}.golden_regression" if __package__ else ""):
        if not name:
            continue
        try:
            spec = importlib.util.find_spec(name)
        except (ImportError, ValueError):
            spec = None
        if spec is not None:
            break
    if spec is None:
        raise ImportError("golden_regression not merged yet")
    module = importlib.import_module(spec.name)
    # A 实际接口（c52a18fd）：GoldenRegression(store_path).status()，
    # 账本路径与 golden_api 同一出口（同一账本，不造第二份）。
    cls = getattr(module, "GoldenRegression", None)
    if cls is not None:
        from ..common.data_paths import workspace_store_path

        path = workspace_store_path(
            "golden-regression.json", env_var="JARVIS_GOLDEN_STORE")
        return cls(store_path=str(path)).status()
    for fname in _CANDIDATE_FUNCS:
        fn = getattr(module, fname, None)
        if callable(fn):
            try:
                return fn()
            except TypeError:
                return fn(context)
    raise AttributeError(
        "golden_regression 在位但无契约函数 "
        f"{_CANDIDATE_FUNCS}，接口待协调员对齐")


def _as_dict(raw: Any) -> Optional[Dict[str, Any]]:
    if isinstance(raw, dict):
        return raw
    if raw is None or isinstance(raw, bool):
        return None
    # dataclass / 普通对象：只读已知字段，不猜测其它属性。
    keys = ("allowed", "ok", "passed", "blocked", "is_blocked",
            "baseline_set", "has_baseline", "baseline", "state", "status",
            "last_run", "latest_run", "recent_run", "detail", "reason",
            "message", "score", "baseline_score")
    out = {k: getattr(raw, k) for k in keys if hasattr(raw, k)}
    return out or None


def _truthy(value: Any) -> Optional[bool]:
    if value is None:
        return None
    return bool(value)


def normalize_status(raw: Any, context: str = "") -> GoldenGateDecision:
    """把 A 的返回值归一化为门禁决策（纯映射，不重算分数）。"""
    if isinstance(raw, bool):
        if raw:
            return GoldenGateDecision(True, "passed", "黄金回归门通过",
                                      baseline_set=True, context=context)
        return GoldenGateDecision(False, "blocked", "黄金回归门阻断（check_gate=False）",
                                  baseline_set=True, blocked=True, context=context)
    data = _as_dict(raw)
    if not data:
        return GoldenGateDecision(
            False, "unknown",
            "黄金回归状态无法识别（空/未知形状），fail-closed 阻断，待接口对齐",
            context=context)

    detail = str(data.get("detail") or data.get("reason")
                 or data.get("message") or "").strip()
    if not detail and data.get("reasons"):
        detail = "; ".join(str(r) for r in data["reasons"])
    state = str(data.get("state") or data.get("status") or "").strip().lower()
    baseline_set = _truthy(data.get("baseline_set"))
    if baseline_set is None:
        baseline_set = _truthy(data.get("has_baseline"))
    if baseline_set is None and data.get("baseline") is not None:
        baseline_set = True
    if baseline_set is None and "baseline_score" in data:
        # A status() 形状：baseline_score=None 即无基线（A 自身 blocked=True
        # 是 bootstrap 口径；C 门口径无基线登记放行、不阻断既有流程）。
        baseline_set = data.get("baseline_score") is not None

    if state in _NO_BASELINE_STATES or baseline_set is False:
        return GoldenGateDecision(
            True, "no_baseline",
            detail or "黄金回归基线未设：未验放行（如实登记，不假装已通过）",
            baseline_set=False, context=context)

    blocked = _truthy(data.get("blocked"))
    if blocked is None:
        blocked = _truthy(data.get("is_blocked"))
    if blocked or state in _BLOCKED_STATES:
        return GoldenGateDecision(
            False, "blocked",
            detail or "黄金回归分数回落/最近运行 blocked，阻断",
            baseline_set=True, blocked=True, context=context)

    allowed = _truthy(data.get("allowed"))
    if allowed is None:
        allowed = _truthy(data.get("ok"))
    if allowed is False:
        return GoldenGateDecision(
            False, "blocked", detail or "黄金回归门判定不放行，阻断",
            baseline_set=bool(baseline_set), blocked=True, context=context)

    # 最近运行是否通过（A 账本字段的映射，不重算）。
    last = data.get("last_run") or data.get("latest_run") or data.get("recent_run")
    last_passed: Optional[bool] = None
    if isinstance(last, dict):
        last_passed = _truthy(last.get("passed"))
        if last_passed is None and _truthy(last.get("blocked")):
            last_passed = False
        lstate = str(last.get("state") or last.get("status") or "").lower()
        if lstate in _BLOCKED_STATES:
            return GoldenGateDecision(
                False, "blocked",
                detail or "黄金回归最近运行 blocked/回落，阻断",
                baseline_set=True, blocked=True, context=context)
        if last_passed is None and lstate in _PASSED_STATES:
            last_passed = True
    passed = _truthy(data.get("passed"))
    if passed is None:
        passed = last_passed
    if passed is None and state in _PASSED_STATES:
        passed = True
    if passed is None and blocked is False and baseline_set and (
            data.get("last_score") is not None
            or data.get("last_run_at") is not None):
        # A status()：基线已设 + blocked=False + 有最近运行分数 = 通过。
        passed = True

    if baseline_set:
        if passed:
            return GoldenGateDecision(
                True, "passed", detail or "黄金回归最近运行通过",
                baseline_set=True, context=context)
        return GoldenGateDecision(
            False, "blocked",
            detail or "黄金回归基线已设但无最近通过运行，fail-closed 阻断",
            baseline_set=True, blocked=True, context=context)
    if passed or allowed:
        return GoldenGateDecision(
            True, "passed", detail or "黄金回归门通过",
            baseline_set=bool(baseline_set), context=context)
    return GoldenGateDecision(
        False, "unknown",
        detail or "黄金回归状态无法判定基线/通过与否，fail-closed 阻断",
        context=context)


def check_golden_gate(
    context: str = "",
    status_provider: Optional[Callable[[], Any]] = None,
) -> GoldenGateDecision:
    """三道门共用的唯一检查入口。

    ``status_provider`` 仅供测试注入 A 的返回值形状；生产走 A 契约函数。
    """
    try:
        raw = status_provider() if status_provider is not None \
            else _load_raw_status(context)
    except ImportError:
        decision = GoldenGateDecision(
            True, "no_baseline",
            "黄金回归模块/基线未就绪（golden_regression 未合并）："
            "未验放行，如实登记，不假装已通过",
            baseline_set=False, context=context)
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
        return decision
    except Exception as exc:  # A 在位但读状态失败：fail-closed
        decision = GoldenGateDecision(
            False, "unknown",
            f"黄金回归状态读取失败（{type(exc).__name__}: {exc}），fail-closed 阻断",
            context=context)
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
        return decision
    decision = normalize_status(raw, context=context)
    if decision.state == "no_baseline":
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
    return decision


def golden_status(context: str = "") -> Dict[str, Any]:
    """归一化状态字典（供 API/前端计数面复用同一判定）。"""
    return check_golden_gate(context).to_dict()
