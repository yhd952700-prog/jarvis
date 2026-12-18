"""PyCasbin Space 判定（正式切换，2026-12-17；原 P0 影子双跑）。

正式口径：``CompanySpaceStore.resolve_space_context`` 的放行/拒绝由
PyCasbin（Apache-2.0，RBAC with domains，domain=space_id）与旧
membership 直判双判取交集（任一路拒绝即拒绝，2026-12-18 P1 收紧）。
policy 仍只由单一权威 ``space_memberships`` 派生（内存 Enforcer，
指纹缓存），不另存 policy 表、不双写；membership 增删/改角色后
指纹变化即重建，判定随之更新。

回滚：环境变量 ``JARVIS_CASBIN_ENFORCE=0``（或 off/false/no）回到
旧 membership 直判，Casbin 退回影子双跑只对比记录。默认开
（正式判定）；无法识别的取值按开处理并告警——打错字绝不静默
回滚到旧判定。

fail-closed：正式判定下缺包（pycasbin 未装）或判定异常一律抛
``CasbinDecisionError``，调用方转 IsolationError 拒绝，绝不
fail-open、绝不静默退回旧判定放行。回滚模式下影子异常仍只
计数不传播（旧影子语义逐字保留）。

影子差异日志保留：两种模式都把 Casbin 结果与旧直判结果对比，
差异进 ``shadow_stats()`` 计数、``recent_divergences()`` 记录与
logger ``jarvis.casbin_shadow`` 的 WARNING 行；记录里
``authoritative``=实际定版结果、``shadow``=另一路结果，另带
``legacy``/``casbin``/``enforced`` 明细。开关
``JARVIS_CASBIN_SHADOW=0`` 只关对比记录，不关正式判定。

policy 派生（不另存权威关系）：
- grouping ``g, principal:<principal>, role:<role>, <space_id>``
  来自该 principal 的全部 ``space_memberships`` 行（跨 Space 角色
  都在，靠 domain 隔离）；principal 主体一律加不可伪造的
  ``principal:`` 前缀——账号名即使叫 ``role:admin``，主体也是
  ``principal:role:admin``，与角色主体 ``role:admin`` 结构性
  不重叠，g 自匹配无法借名过门（P1 命名空间碰撞修复）；
- policy ``p, role:<role>, <space_id>, space, access`` 与
  ``p, role:<role>, <space_id>, space, role:<role>`` 为被请求
  Space 的四个合法角色各一条。

双判取交集：正式判定放行 = Casbin 放行 AND 旧 membership 直判
放行。任一路拒绝即拒绝——Casbin 派生/policy 异常放行不能越过
membership 角色上限，旧直判也不能越过 Casbin 拒绝。
"""
from __future__ import annotations

import hashlib
import logging
import os
import threading
import time
from collections import deque
from typing import Any, Dict, Iterable, List, Optional, Tuple

log = logging.getLogger("jarvis.casbin_shadow")

_MODEL_TEXT = """
[request_definition]
r = sub, dom, obj, act
[policy_definition]
p = sub, dom, obj, act
[role_definition]
g = _, _, _
[policy_effect]
e = some(where (p.eft == allow))
[matchers]
m = g(r.sub, p.sub, r.dom) && r.dom == p.dom && r.obj == p.obj && r.act == p.act
"""

_OFF_VALUES = ("0", "off", "false", "no", "")
_ON_VALUES = ("1", "on", "true", "yes")

_lock = threading.Lock()
_stats: Dict[str, int] = {"total": 0, "match": 0, "mismatch": 0,
                          "error": 0, "disabled": 0, "unavailable": 0}
_divergences: deque = deque(maxlen=200)
_enforcer_cache: Dict[str, Any] = {}
_warned_unavailable = False
_warned_enforce_value: Optional[str] = None


class CasbinDecisionError(RuntimeError):
    """正式判定不可用（缺包/异常）。调用方必须 fail-closed 拒绝。"""


def shadow_enabled() -> bool:
    return os.environ.get("JARVIS_CASBIN_SHADOW", "1").strip().lower() \
        not in _OFF_VALUES


def enforce_enabled() -> bool:
    """正式判定开关：默认开；仅明确的 off 值回滚旧判定。"""
    global _warned_enforce_value
    raw = os.environ.get("JARVIS_CASBIN_ENFORCE", "1").strip().lower()
    if raw in _OFF_VALUES:
        return False
    if raw in _ON_VALUES:
        return True
    with _lock:
        warn = _warned_enforce_value != raw
        _warned_enforce_value = raw
    if warn:
        log.warning("unrecognized JARVIS_CASBIN_ENFORCE=%r; "
                    "treating as enforced (fail-closed)", raw)
    return True


def shadow_stats() -> Dict[str, Any]:
    """对比计数快照（含一致率；total=实际完成对比的次数）。"""
    with _lock:
        s = dict(_stats)
    s["agreement_rate"] = (s["match"] / s["total"]) if s["total"] else None
    s["enforced"] = enforce_enabled()
    return s


def recent_divergences(limit: int = 50) -> List[Dict[str, Any]]:
    with _lock:
        return list(_divergences)[-limit:]


def reset_shadow_state() -> None:
    """测试用：清计数/差异/缓存。"""
    global _warned_unavailable, _warned_enforce_value
    with _lock:
        for k in _stats:
            _stats[k] = 0
        _divergences.clear()
        _enforcer_cache.clear()
        _warned_unavailable = False
        _warned_enforce_value = None


def _build_enforcer(memberships: List[Dict[str, Any]], space_id: str,
                    roles: Tuple[str, ...]):
    """由 membership 行派生 Enforcer（带指纹缓存，成员变更即重建）。"""
    fingerprint = hashlib.sha256(repr((
        space_id,
        sorted((m["space_id"], m["principal_id"], m["role"])
               for m in memberships))).encode()).hexdigest()
    with _lock:
        cached = _enforcer_cache.get(fingerprint)
    if cached is not None:
        return cached
    import casbin  # 惰性导入：缺包在正式判定下 fail-closed（见下）
    model = casbin.Model()
    model.load_model_from_text(_MODEL_TEXT)
    enforcer = casbin.Enforcer(model)
    for role in roles:
        enforcer.add_policy(f"role:{role}", space_id, "space", "access")
        enforcer.add_policy(f"role:{role}", space_id, "space",
                            f"role:{role}")
    for m in memberships:
        if m["role"] in roles:
            # 主体命名空间隔离:principal 加前缀,防 principal_id 字面
            # "role:owner" 与角色主体碰撞绕过角色门(全量审计 F1)
            enforcer.add_grouping_policy(
                _principal_subject(m["principal_id"]),
                f"role:{m['role']}", m["space_id"])
    with _lock:
        if len(_enforcer_cache) >= 512:
            _enforcer_cache.clear()
        _enforcer_cache[fingerprint] = enforcer
    return enforcer


def _principal_subject(principal_id: str) -> str:
    """Casbin 主体名：principal 一律加 ``principal:`` 前缀。

    角色主体是 ``role:<role>``；principal 主体带此前缀后，账号名
    ``role:admin`` 的主体为 ``principal:role:admin``，永远不等于
    角色主体，g(r.sub, p.sub) 自匹配借名过门结构性不可能。
    """
    return f"principal:{principal_id}"


def casbin_decide(memberships: List[Dict[str, Any]], space_id: str,
                  principal_id: str,
                  required_roles: Optional[Iterable[str]],
                  roles: Tuple[str, ...]) -> bool:
    """Casbin 判定：该 principal 在该 Space 是否应放行。"""
    enforcer = _build_enforcer(memberships, space_id, roles)
    subject = _principal_subject(principal_id)
    required = [str(r) for r in (required_roles or []) if str(r or "")]
    if not required:
        return bool(enforcer.enforce(subject, space_id,
                                     "space", "access"))
    return any(enforcer.enforce(subject, space_id, "space",
                                f"role:{r}") for r in required)


def _record_comparison(space_id: str, principal_id: str,
                       required_roles: Optional[Iterable[str]],
                       legacy_allow: bool, casbin_allow: bool,
                       enforced: bool) -> None:
    """两路结果对比记录（差异日志）。对比关时只计 disabled。"""
    if not shadow_enabled():
        with _lock:
            _stats["disabled"] += 1
        return
    required = [str(r) for r in (required_roles or []) if str(r or "")]
    with _lock:
        _stats["total"] += 1
        if casbin_allow == legacy_allow:
            _stats["match"] += 1
            return
        _stats["mismatch"] += 1
        record = {"ts": time.time(), "space_id": space_id,
                  "principal_id": principal_id,
                  "required_roles": required,
                  # 正式判定 = 双判交集；回滚 = 旧直判。
                  "authoritative": (casbin_allow and legacy_allow)
                  if enforced else legacy_allow,
                  "shadow": legacy_allow if enforced else casbin_allow,
                  "legacy": legacy_allow, "casbin": casbin_allow,
                  "enforced": enforced}
        _divergences.append(record)
    log.warning("casbin shadow divergence: %s", record)


def _note_unavailable() -> None:
    global _warned_unavailable
    with _lock:
        _stats["unavailable"] += 1
        warn = not _warned_unavailable
        _warned_unavailable = True
    if warn:
        log.warning("casbin unavailable: pycasbin not installed")


def shadow_compare(store, space_id: str, principal_id: str,
                   required_roles: Optional[Iterable[str]],
                   authoritative_allow: bool,
                   roles: Tuple[str, ...]) -> None:
    """回滚模式影子对比：旧直判定版，Casbin 只复算记录。
    永不抛错、永不影响调用方结果（旧影子语义逐字保留）。"""
    if not shadow_enabled():
        with _lock:
            _stats["disabled"] += 1
        return
    try:
        memberships = store.list_memberships(principal_id) \
            if principal_id else []
        casbin_allow = casbin_decide(memberships, space_id, principal_id,
                                     required_roles, roles)
    except ImportError:
        _note_unavailable()
        return
    except Exception as exc:  # 影子故障只计数，绝不传播
        with _lock:
            _stats["error"] += 1
        log.warning("casbin shadow error (ignored): %r", exc)
        return
    _record_comparison(space_id, principal_id, required_roles,
                       authoritative_allow, casbin_allow, enforced=False)


def decide_space_access(store, space_id: str, principal_id: str,
                        required_roles: Optional[Iterable[str]],
                        roles: Tuple[str, ...],
                        legacy_allow: bool) -> bool:
    """Space 放行/拒绝定版。

    正式判定（默认）：双判取交集——Casbin 与旧 membership 直判
    都放行才放行，任一路拒绝即拒绝（P1 命名空间碰撞修复：
    Casbin 侧异常放行不得越过 membership 角色上限）；缺包/异常
    抛 CasbinDecisionError（调用方 fail-closed 拒绝，绝不退回
    旧判定放行）。
    回滚（JARVIS_CASBIN_ENFORCE=0）：返回旧直判结果，Casbin
    影子对比记录，影子故障不影响结果。
    """
    if not enforce_enabled():
        shadow_compare(store, space_id, principal_id, required_roles,
                       legacy_allow, roles)
        return legacy_allow
    try:
        memberships = store.list_memberships(principal_id) \
            if principal_id else []
        casbin_allow = casbin_decide(memberships, space_id, principal_id,
                                     required_roles, roles)
    except ImportError as exc:
        _note_unavailable()
        log.error("casbin enforce unavailable (fail-closed deny): %r",
                  exc)
        raise CasbinDecisionError(
            "casbin unavailable; denying (fail-closed)") from exc
    except Exception as exc:
        with _lock:
            _stats["error"] += 1
        log.error("casbin enforce error (fail-closed deny): %r", exc)
        raise CasbinDecisionError(
            "casbin decision failed; denying (fail-closed)") from exc
    _record_comparison(space_id, principal_id, required_roles,
                       legacy_allow, casbin_allow, enforced=True)
    return casbin_allow and legacy_allow
