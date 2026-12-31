"""PyCasbin Space 判定（唯一判定引擎，2026-12-19 B-03 收敛）。

``CompanySpaceStore.resolve_space_context`` 的放行/拒绝由 PyCasbin
（Apache-2.0，RBAC with domains，domain=space_id）与 membership
直判双判取交集定版：任一路拒绝即拒绝，Casbin 派生/policy 异常
放行不能越过 membership 角色上限，membership 直判也不能越过
Casbin 拒绝。policy 只由单一权威 ``space_memberships`` 派生
（内存 Enforcer，指纹缓存），不另存 policy 表、不双写；成员
增删/改角色后指纹变化即重建，判定随之更新。

影子双跑与 env 回滚已删（浸泡证据：360 格全矩阵 mismatch=0、
4001 次对比 mismatch=0，见 JOURNAL-formal-casbin）。无运行时
开关可退回旧判定；回滚靠代码版本回退。

fail-closed：缺包（pycasbin 未装）或判定异常一律抛
``CasbinDecisionError``，调用方转 IsolationError 拒绝，绝不
fail-open、绝不静默退回 membership 直判放行。

policy 派生（不另存权威关系）：
- grouping ``g, principal:<principal>, role:<role>, <space_id>``
  来自该 principal 的全部 ``space_memberships`` 行（跨 Space
  角色都在，靠 domain 隔离）；principal 主体一律加不可伪造的
  ``principal:`` 前缀——账号名即使叫 ``role:admin``，主体也是
  ``principal:role:admin``，与角色主体结构性不重叠，g 自匹配
  无法借名过门（P1 命名空间碰撞修复）；
- policy ``p, role:<role>, <space_id>, space, access`` 与
  ``p, role:<role>, <space_id>, space, role:<role>`` 为被请求
  Space 的四个合法角色各一条。
"""
from __future__ import annotations

import functools
import hashlib
import logging
import threading
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..common.grant_value import grant_id_or_none
from ..common.member_value import member_row_out
from ..common.principal_names import principal_or_none
from ..common.rbac_value import required_roles_or_none, roles_or_none

log = logging.getLogger("jarvis.casbin_decision")

# Judgement memoisation (CI 53033426177 perf spot-check): the
# value judges are pure functions of bounded immutable inputs,
# but each resolve re-ran the full shadow-fold/secret-shape
# stack ~11x (grant/roles/required/principal), pushing hot-path
# p95 past 5ms.  Cache the verdicts; semantics unchanged.
_grant_id_cached = functools.lru_cache(maxsize=4096)(grant_id_or_none)
_roles_cached = functools.lru_cache(maxsize=256)(
    lambda roles: roles_or_none(list(roles)))
_required_cached = functools.lru_cache(maxsize=1024)(
    lambda required, roles: required_roles_or_none(
        list(required) if required is not None else None, list(roles)))
_principal_cached = functools.lru_cache(maxsize=4096)(principal_or_none)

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
_enforcer_cache: Dict[str, Any] = {}


class CasbinDecisionError(RuntimeError):
    """判定不可用（缺包/异常）。调用方必须 fail-closed 拒绝。"""


def reset_decision_cache() -> None:
    """测试用：清 Enforcer 缓存。"""
    with _lock:
        _enforcer_cache.clear()


def _build_enforcer(memberships: List[Dict[str, Any]], space_id: str,
                    roles: Tuple[str, ...]):
    """由 membership 行派生 Enforcer（带指纹缓存，成员变更即重建）。"""
    # member-check-b: only canonical membership rows derive
    # policy (legacy shadow/reserved/garbage rows never grant).
    memberships = [row for row in
                   (member_row_out(m) for m in memberships
                    if isinstance(m, dict)) if row]
    # rbac-check: fingerprint must include the role vocabulary --
    # a restricted-roles call must not reuse a full-role enforcer.
    fingerprint = hashlib.sha256(repr((
        space_id, tuple(roles),
        sorted((m["space_id"], m["principal_id"], m["role"])
               for m in memberships))).encode()).hexdigest()
    with _lock:
        cached = _enforcer_cache.get(fingerprint)
    if cached is not None:
        return cached
    import casbin  # 惰性导入：缺包 fail-closed（见 decide_space_access）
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
                _principal_subject(m["principal_id"]),
                f"role:{m['role']}", m["space_id"])
    with _lock:
        if len(_enforcer_cache) >= 512:
            _enforcer_cache.clear()
        _enforcer_cache[fingerprint] = enforcer
    return enforcer


def _principal_subject(principal_id: str) -> str:
    """Casbin 主体名：principal 一律加 ``principal:`` 前缀。"""
    return f"principal:{principal_id}"


def casbin_decide(memberships: List[Dict[str, Any]], space_id: str,
                  principal_id: str,
                  required_roles: Optional[Iterable[str]],
                  roles: Tuple[str, ...]) -> bool:
    """Casbin 判定：该 principal 在该 Space 是否应放行。

    rbac-check: garbage shapes read False, never crash and never
    widen -- a required-role list naming only unknown roles is a
    refusal, not "any member".
    """
    space_id = _grant_id_cached(space_id) \
        if type(space_id) is str else grant_id_or_none(space_id)
    vocab = _roles_cached(tuple(roles)) \
        if isinstance(roles, (list, tuple)) else roles_or_none(roles)
    if required_roles is None or isinstance(required_roles, (list, tuple)):
        required = _required_cached(
            tuple(required_roles) if required_roles is not None else None,
            tuple(roles) if isinstance(roles, (list, tuple)) else ())
    else:
        required = required_roles_or_none(required_roles, roles)
    if space_id is None or vocab is None or required is None \
            or not isinstance(memberships, (list, tuple)) \
            or len(memberships) > 100000:
        return False
    enforcer = _build_enforcer(list(memberships), space_id, vocab)
    subject = _principal_subject(
        (_principal_cached(principal_id)
         if type(principal_id) is str
         else principal_or_none(principal_id)) or "")
    if not required:
        return bool(enforcer.enforce(subject, space_id,
                                     "space", "access"))
    return any(enforcer.enforce(subject, space_id, "space",
                                f"role:{r}") for r in required)


def decide_space_access(store, space_id: str, principal_id: str,
                        required_roles: Optional[Iterable[str]],
                        roles: Tuple[str, ...],
                        membership_allow: bool) -> bool:
    """Space 放行/拒绝定版：Casbin 与 membership 直判取交集。

    缺包/异常抛 CasbinDecisionError（调用方 fail-closed 拒绝）。
    """
    try:
        memberships = store.list_memberships(principal_id) \
            if principal_id else []
        casbin_allow = casbin_decide(memberships, space_id, principal_id,
                                     required_roles, roles)
    except ImportError as exc:
        log.error("casbin unavailable (fail-closed deny): %r", exc)
        raise CasbinDecisionError(
            "casbin unavailable; denying (fail-closed)") from exc
    except Exception as exc:
        log.error("casbin decision error (fail-closed deny): %r", exc)
        raise CasbinDecisionError(
            "casbin decision failed; denying (fail-closed)") from exc
    return bool(casbin_allow) and membership_allow is True
