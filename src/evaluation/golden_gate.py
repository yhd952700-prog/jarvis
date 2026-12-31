"""黄金任务回归门禁适配层（分片 C，Hughes 2026-12-19）。

评分唯一权威是分片 A 的 ``src/evaluation/golden_regression.py``
（考题集 + runner 评分走 llm_eval/Opik + 基线账本 + 回落阻断判定）；
归一化门禁判定唯一权威是 TS 核心 ``sidecar/src/golden-gate.ts``
（双引擎 82 批 A，Python 旧判定已删）。本模块只做适配：抽 A 的
``check_gate()`` / ``golden_status()`` 返回值的类型化事实过 IPC
（raw_kind/state 枚举串/三态标志/在位布尔，detail 自由文本、分数、
时间戳绝不过 IPC），按 TS 回的 reason_code + use_detail 在本地渲染
原文案，绝不重写评分/回落/归一化判定、不造第二套。核心不可用
fail-closed 返回 unknown/blocked，绝不编 passed/no_baseline。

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

# 真阻断开关：默认关（基线未建立期行为不变，no_baseline 未验放行）；
# 首基线 eligible 建立后置 1，三门对无基线态一律真阻断。
ENFORCE_ENV = "JARVIS_GOLDEN_GATE_ENFORCE"


def golden_gate_enforced() -> bool:
    # flag-check: switch judgement sole authority env_flag.
    from src.common.env_parse import env_flag
    return env_flag(ENFORCE_ENV, default=False)


def _apply_enforce(decision: "GoldenGateDecision") -> "GoldenGateDecision":
    if decision.state == "no_baseline" and golden_gate_enforced():
        return GoldenGateDecision(
            False, decision.state,
            decision.reason + "（真阻断开关已开：无基线阻断）",
            baseline_set=False, blocked=True, context=decision.context)
    return decision


# A 的契约函数名（按优先级探测；合并时协调员以 A 实际函数对齐本表）。
_CANDIDATE_FUNCS = (
    "check_gate",
    "golden_status",
    "gate_status",
    "regression_status",
    "get_status",
    "status",
)


@dataclass(frozen=True)
class GoldenGateDecision:
    def __post_init__(self):
        from src.common.golden_value import (
            golden_context, golden_flag, golden_state, golden_text)

        object.__setattr__(self, "allowed", golden_flag(self.allowed))
        object.__setattr__(self, "state", golden_state(self.state))
        object.__setattr__(
            self, "reason",
            golden_text(self.reason, 1000) or "黄金回归状态无法判定")
        object.__setattr__(
            self, "baseline_set", golden_flag(self.baseline_set))
        object.__setattr__(self, "blocked", golden_flag(self.blocked))
        object.__setattr__(
            self, "context", golden_context(self.context))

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


class _GoldenModuleMissing(ImportError):
    """golden_regression 模块确实不存在（未合并）——唯一可按
    no_baseline 未验放行的导入失败；导入链其他 ImportError 是
    在位故障，fail-closed。"""


def _load_raw_status(context: str,
                     expected_model: Optional[str] = None) -> Any:
    """调 A 的契约函数；模块缺失抛 _GoldenModuleMissing 登记
    no_baseline，其余导入失败原样上抛 fail-closed。"""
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
        raise _GoldenModuleMissing("golden_regression not merged yet")
    module = importlib.import_module(spec.name)
    # A 实际接口（c52a18fd）：GoldenRegression(store_path).status()，
    # 账本路径与 golden_api 同一出口（同一账本，不造第二份）。
    cls = getattr(module, "GoldenRegression", None)
    if cls is not None:
        from ..common.data_paths import workspace_store_path

        path = workspace_store_path(
            "golden-regression.json", env_var="JARVIS_GOLDEN_STORE")
        return cls(store_path=str(path)).status(
            expected_model=expected_model)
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
    if type(raw) is dict:
        return raw
    if raw is None or type(raw) is bool:
        return None
    # dataclass / 普通对象：只读已知字段，不猜测其它属性。
    keys = ("allowed", "ok", "passed", "blocked", "is_blocked",
            "baseline_set", "has_baseline", "baseline", "state", "status",
            "last_run", "latest_run", "recent_run", "detail", "reason",
            "message", "score", "baseline_score")
    from src.common.policy_value import safe_attr

    out = {}
    for k in keys:
        value = safe_attr(raw, k)
        if value is not None:
            out[k] = value
    return out or None


def _truthy(value: Any) -> Optional[bool]:
    # Only real bools are facts: bool("false") is True and would
    # send a fake allowed/passed fact to the TS judgement
    # (evolution-check); garbage reads unknown, fail-closed.
    return value if type(value) is bool else None


# reason_code -> 本地原文案（判定在 TS 核心；use_detail 时以本地
# detail 文本优先，与删除前 Python 判定逐字一致）。
_REASON_TEXT = {
    "bool_passed": "黄金回归门通过",
    "bool_blocked": "黄金回归门阻断，检查未通过",
    "unknown_shape": "黄金回归状态无法识别（空/未知形状），fail-closed 阻断，待接口对齐",
    "no_baseline": "黄金回归基线未设，未验放行，如实登记，不假装已通过",
    "blocked": "黄金回归分数回落/最近运行 blocked，阻断",
    "not_allowed": "黄金回归门判定不放行，阻断",
    "last_blocked": "黄金回归最近运行 blocked/回落，阻断",
    "passed": "黄金回归最近运行通过",
    "baseline_no_pass": "黄金回归基线已设但无最近通过运行，fail-closed 阻断",
    "gate_passed": "黄金回归门通过",
    "unknown": "黄金回归状态无法判定基线/通过与否，fail-closed 阻断",
}


def _facts(raw: Any) -> tuple[dict[str, Any], str]:
    """抽类型化事实（不判定）：detail 文本只留本地渲染。"""
    if type(raw) is bool:
        return {"raw_kind": "bool_true" if raw else "bool_false"}, ""
    data = _as_dict(raw)
    if not data:
        return {"raw_kind": "empty"}, ""
    from src.common.golden_value import golden_detail, golden_text

    detail = golden_detail(data)
    last = data.get("last_run") or data.get("latest_run") or data.get("recent_run")
    last_is_dict = type(last) is dict
    facts: dict[str, Any] = {
        "raw_kind": "data",
        "state": golden_text(
            data.get("state") if type(data.get("state")) is str
            else data.get("status"), 50).lower(),
        "baseline_set": _truthy(data.get("baseline_set")),
        "has_baseline": _truthy(data.get("has_baseline")),
        "baseline_present": data.get("baseline") is not None,
        "baseline_score_key_present": "baseline_score" in data,
        "baseline_score_nonnull": data.get("baseline_score") is not None,
        "blocked": _truthy(data.get("blocked")),
        "is_blocked": _truthy(data.get("is_blocked")),
        "allowed": _truthy(data.get("allowed")),
        "ok": _truthy(data.get("ok")),
        "passed": _truthy(data.get("passed")),
        "last_is_dict": last_is_dict,
        "last_passed": _truthy(last.get("passed")) if last_is_dict else None,
        "last_blocked_truthy": bool(_truthy(last.get("blocked"))) if last_is_dict else False,
        "last_state": (golden_text(
            last.get("state") if type(last.get("state")) is str
            else last.get("status"), 50).lower()
            if last_is_dict else ""),
        "last_score_nonnull": data.get("last_score") is not None,
        "last_run_at_nonnull": data.get("last_run_at") is not None,
    }
    return facts, detail


def normalize_status(raw: Any, context: str = "") -> GoldenGateDecision:
    """把 A 的返回值归一化为门禁决策（判定唯一权威 TS 核心）。"""
    from src.dual_engine.golden_gate import GLOBAL_SPACE, default_client

    facts, detail = _facts(raw)
    try:
        verdict = default_client().call("normalize", GLOBAL_SPACE, facts)
    except Exception as exc:  # 核心不可用：fail-closed，不编判定
        logger.warning("golden gate [%s]: core unavailable: %s",
                       context or "-", exc)
        return GoldenGateDecision(
            False, "unknown",
            "黄金回归判定核心不可用，fail-closed 阻断，不编造判定结果",
            context=context)
    if type(verdict) is not dict:
        return GoldenGateDecision(
            False, "unknown",
            "黄金回归判定核心回包无法识别，fail-closed 阻断",
            context=context)
    from src.common.golden_value import golden_text

    reason_code = golden_text(verdict.get("reason_code"), 50)
    reason = _REASON_TEXT.get(reason_code, _REASON_TEXT["unknown"])
    if verdict.get("use_detail") is True and detail:
        reason = detail
    return GoldenGateDecision(
        verdict.get("allowed") is True,
        verdict.get("state"),
        reason,
        baseline_set=verdict.get("baseline_set") is True,
        blocked=verdict.get("blocked") is True,
        context=context)


def check_golden_gate(
    context: str = "",
    status_provider: Optional[Callable[[], Any]] = None,
    expected_model: Optional[str] = None,
) -> GoldenGateDecision:
    """三道门共用的唯一检查入口。

    ``status_provider`` 仅供测试注入 A 的返回值形状；生产走 A 契约函数。
    ``expected_model`` 把通过绑定到当前模型：last_run 过期或模型
    与基线/期望不一致时 A 的 status 已 fail-closed blocked，
    本层只归一化，不另判。
    """
    from src.common.golden_value import golden_context

    context = golden_context(context)
    try:
        raw = status_provider() if status_provider is not None \
            else _load_raw_status(context, expected_model)
    except _GoldenModuleMissing:
        decision = GoldenGateDecision(
            True, "no_baseline",
            "黄金回归模块或基线未就绪，未验放行，如实登记，"
            "不假装已通过",
            baseline_set=False, context=context)
        decision = _apply_enforce(decision)
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
        return decision
    except Exception as exc:  # A 在位但读状态失败：fail-closed
        decision = GoldenGateDecision(
            False, "unknown",
            f"黄金回归状态读取失败（{type(exc).__name__}），fail-closed 阻断",
            context=context)
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
        return decision
    decision = _apply_enforce(normalize_status(raw, context=context))
    if decision.state == "no_baseline":
        logger.warning("golden gate [%s]: %s", context or "-", decision.reason)
    return decision


def golden_status(context: str = "",
                  expected_model: Optional[str] = None,
                  ) -> Dict[str, Any]:
    """归一化状态字典（供 API/前端计数面复用同一判定）。"""
    return check_golden_gate(
        context, expected_model=expected_model).to_dict()
