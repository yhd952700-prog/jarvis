"""PyCasbin 影子判定（P0 分片2，2026-12-17）。

单一权威仍是现有权限系统：``CompanySpaceStore.resolve_space_context``
的放行/拒绝结果原样返回/抛出，本模块只在旁边用 PyCasbin
（Apache-2.0，RBAC with domains，domain=space_id）复算同一问题并
记录一致/差异，绝不改变现行结果。影子自身任何异常都被吞掉并计数，
不向请求路径传播。

policy 派生（不另存权威关系）：
- grouping ``g, <principal>, role:<role>, <space_id>`` 来自该
  principal 的全部 ``space_memberships`` 行（跨 Space 角色都在，
  靠 domain 隔离——这正是要影子验证的性质）；
- policy ``p, role:<role>, <space_id>, space, access`` 与
  ``p, role:<role>, <space_id>, space, role:<role>`` 为被请求
  Space 的四个合法角色各一条。

开关：环境变量 ``JARVIS_CASBIN_SHADOW``，默认开（影子无副作用）；
设为 ``0/off/false/no`` 关闭。差异可查：``shadow_stats()`` 计数 +
``recent_divergences()`` 最近差异记录 + logger
``jarvis.casbin_shadow`` 的 WARNING 行。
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

_lock = threading.Lock()
_stats: Dict[str, int] = {"total": 0, "match": 0, "mismatch": 0,
                          "error": 0, "disabled": 0, "unavailable": 0}
_divergences: deque = deque(maxlen=200)
_enforcer_cache: Dict[str, Any] = {}
_warned_unavailable = False


def shadow_enabled() -> bool:
    return os.environ.get("JARVIS_CASBIN_SHADOW", "1").strip().lower() \
        not in ("0", "off", "false", "no", "")


def shadow_stats() -> Dict[str, Any]:
    """影子计数快照（含一致率；total=实际完成对比的次数）。"""
    with _lock:
        s = dict(_stats)
    s["agreement_rate"] = (s["match"] / s["total"]) if s["total"] else None
    return s


def recent_divergences(limit: int = 50) -> List[Dict[str, Any]]:
    with _lock:
        return list(_divergences)[-limit:]


def reset_shadow_state() -> None:
    """测试用：清计数/差异/缓存。"""
    global _warned_unavailable
    with _lock:
        for k in _stats:
            _stats[k] = 0
        _divergences.clear()
        _enforcer_cache.clear()
        _warned_unavailable = False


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
    import casbin  # 惰性导入：缺包只让影子 unavailable，不拖垮主路径
    model = casbin.Model()
    model.load_model_from_text(_MODEL_TEXT)
    enforcer = casbin.Enforcer(model)
    for role in roles:
        enforcer.add_policy(f"role:{role}", space_id, "space", "access")
        enforcer.add_policy(f"role:{role}", space_id, "space",
                            f"role:{role}")
    for m in memberships:
        if m["role"] in roles:
            enforcer.add_grouping_policy(
                m["principal_id"], f"role:{m['role']}", m["space_id"])
    with _lock:
        if len(_enforcer_cache) >= 512:
            _enforcer_cache.clear()
        _enforcer_cache[fingerprint] = enforcer
    return enforcer


def casbin_decide(memberships: List[Dict[str, Any]], space_id: str,
                  principal_id: str,
                  required_roles: Optional[Iterable[str]],
                  roles: Tuple[str, ...]) -> bool:
    """纯影子判定：该 principal 在该 Space 是否应放行。"""
    enforcer = _build_enforcer(memberships, space_id, roles)
    required = [str(r) for r in (required_roles or []) if str(r or "")]
    if not required:
        return bool(enforcer.enforce(principal_id, space_id,
                                     "space", "access"))
    return any(enforcer.enforce(principal_id, space_id, "space",
                                f"role:{r}") for r in required)


def shadow_compare(store, space_id: str, principal_id: str,
                   required_roles: Optional[Iterable[str]],
                   authoritative_allow: bool,
                   roles: Tuple[str, ...]) -> None:
    """与现行结果对比并记录。永不抛错、永不影响调用方结果。"""
    global _warned_unavailable
    if not shadow_enabled():
        with _lock:
            _stats["disabled"] += 1
        return
    try:
        memberships = store.list_memberships(principal_id) \
            if principal_id else []
        shadow_allow = casbin_decide(memberships, space_id, principal_id,
                                     required_roles, roles)
    except ImportError:
        with _lock:
            _stats["unavailable"] += 1
            warn = not _warned_unavailable
            _warned_unavailable = True
        if warn:
            log.warning("casbin shadow unavailable: pycasbin not "
                        "installed; authoritative path unaffected")
        return
    except Exception as exc:  # 影子故障只计数，绝不传播
        with _lock:
            _stats["error"] += 1
        log.warning("casbin shadow error (ignored): %r", exc)
        return
    required = [str(r) for r in (required_roles or []) if str(r or "")]
    with _lock:
        _stats["total"] += 1
        if shadow_allow == authoritative_allow:
            _stats["match"] += 1
            return
        _stats["mismatch"] += 1
        record = {"ts": time.time(), "space_id": space_id,
                  "principal_id": principal_id,
                  "required_roles": required,
                  "authoritative": authoritative_allow,
                  "shadow": shadow_allow}
        _divergences.append(record)
    log.warning("casbin shadow divergence: %s", record)
