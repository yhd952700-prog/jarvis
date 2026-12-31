"""Space / 账号隔离守卫（fullaudit-F3）。

背景：Model Hub / Permission Center 此前只有 ``_require_human``，任一已
认证成员（viewer）都能改删 Provider、用他人 Secret 探活、grant-all
任意员工、批准审批单。且各员工级端点不认 ``?space_id=``，在甲公司
上下文带乙员工 id 改删会被静默执行（参数被忽略）。

口径：
- 根账号（含零账号 standalone 本地会话，``is_root``）是管理面主人，
  全通——Hughes 本地使用不受影响。
- 成员只能读自己员工的绑定/权限/审批策略；管理写（Provider、
  global-default、grant-all、pause、approve 等）一律 403。
- 带 ``space_id`` 上下文时，员工不在该 Space 一律中性 404
  （与不存在同形，不泄露存在性）。
"""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException

from ..common.member_value import (
    member_gate_id, member_gate_name, member_gate_names,
    member_gate_rows, member_gate_space, member_root_flag,
    member_space_id_or_none, required_roles_or_none)
from ..common.principal_names import principal_or_none, principals_or_empty
from .account_context import AccountContext
from ..company_space.roles import SPACE_WRITE_ROLES


def _attr(obj, name, default=None):
    """Judged attribute read: evil property hooks fail closed."""
    try:
        return getattr(obj, name, default)
    except Exception:  # noqa: BLE001
        return default


def _ctx_principal(context):
    return principal_or_none(_attr(context, "principal"))


def _ctx_root(context) -> bool:
    return member_root_flag(_attr(context, "is_root", False))


def _ctx_principals(context):
    principal = _ctx_principal(context)
    if _ctx_root(context):
        judged = set(principals_or_empty(_attr(context, "subtree")))
        if principal:
            judged.add(principal)
        return sorted(judged)
    return [principal] if principal else []


def _404() -> HTTPException:
    return HTTPException(404, detail={"code": "company_or_space_not_found",
                                      "message": "找不到该员工/Space"})


def require_space_context(context: AccountContext, space_id: str,
                          required_roles=None):
    """SpaceContext 网关校验：服务端验 space_memberships。

    - 调用者本人是成员 -> 返回其真实角色上下文；角色不足 403。
    - 根账号且 Space 在其子树可见（既有口径，含零账号本地）->
      owner 等效上下文，不破坏 Hughes 本地全通。
    - 其余（非成员/跨 Space/不存在）-> 中性 404，不泄漏存在性。
    """
    from ..company_space import (IsolationError, SpaceContext,
                                 get_company_space_store)
    # member-check-e: judged space/principal/roles; garbage space
    # is a neutral 404, bare-string role is ONE role, only real
    # True is root.
    judged_space = member_gate_space(space_id)
    principal = _ctx_principal(context)
    if not judged_space or principal is None:
        raise _404()
    roles = required_roles_or_none(required_roles)
    store = get_company_space_store()
    try:
        return store.resolve_space_context(judged_space, principal, roles)
    except IsolationError:
        pass
    except Exception:  # noqa: BLE001 - judgement fault fail-closed
        raise _404() from None
    try:
        sp = store.get_space(judged_space, _ctx_principals(context))
    except Exception:  # noqa: BLE001
        sp = None
    if type(sp) is dict and _ctx_root(context):
        company_id = member_space_id_or_none(sp.get("company_id"))
        ctx = SpaceContext(space_id=judged_space,
                           principal_id=principal, role="owner",
                           company_id=company_id or "")
        if roles is not None and not ctx.has_role(*roles):
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        return ctx
    # 本人是成员但角色不足时上面已抛 IsolationError 且 sp 可见：
    # 区分 403（已知成员）与 404（非成员不泄漏）。
    try:
        member = store.get_membership(judged_space, principal) if sp else None
    except Exception:  # noqa: BLE001
        member = None
    if sp and member:
        raise HTTPException(403, detail={
            "code": "space_role_required",
            "message": "该操作需要更高的 Space 角色。"})
    raise _404()


def space_read_gate(ctx: AccountContext, space_id: str) -> str:
    """Space 读门单权威：成员校验后原样返回 space_id。

    此前六个 *_api 各抄一份 _read_gate/_write_gate，写门漏带
    SPACE_WRITE_ROLES 的副本会让 viewer 写端点静默放行；收归
    本处，六面 alias 导入，调用点零改。
    """
    require_space_context(ctx, space_id)
    return space_id


def space_write_gate(ctx: AccountContext, space_id: str) -> str:
    """Space 写门单权威：成员校验 + 写角色（viewer 只读）。"""
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


def space_read_gate_for(get_require):
    """Read gate bound to a face's own require_space_context.

    The six *_api faces alias-imported the gates above, so their
    module-level ``require_space_context`` (the seam every gateway
    test and face-level override patches) was bypassed and real
    store lookups 404'd valid spaces (ci-other-cluster-a29).
    Gate logic stays here; only the require lookup is per-face.
    """

    def _read_gate(ctx: AccountContext, space_id: str) -> str:
        get_require()(ctx, space_id)
        return space_id
    return _read_gate


def space_write_gate_for(get_require):
    """Write gate bound to a face's own require_space_context."""

    def _write_gate(ctx: AccountContext, space_id: str) -> str:
        get_require()(ctx, space_id, SPACE_WRITE_ROLES)
        return space_id
    return _write_gate


def space_principals(context: AccountContext):
    """Space 可见性判定用的 principal 集合（space-tighten）。

    此前各面把 ``context.subtree`` 整棵传给 ``get_space(owners=...)``，
    store 把「子树任一人是 owner/member」算作调用者可见——非 root
    祖先账号无 membership 也能进下属的 Space（跨 Space 越权），
    下属的 membership 反向泄漏给上级。收紧后：非 root 只认本人
    membership/owner；root 保留整棵子树管理视图（Hughes 本地全通，
    与 require_space_context 的 root 等效 owner 同口径）。
    账号树可见性（员工/会话列表的子树范围）不受此函数影响。
    """
    return _ctx_principals(context)


def viewer_space_principals(viewer, owners=None):
    """审批面 Space membership 判定用的 principal 集合（单权威）。

    与 ``space_principals`` 同口径（space-tighten）：非 root 祖先
    账号不得借下属 membership 进 Space——只认本人；root 保留子树
    管理视图、standalone 零账号保留 owners（含默认账号）既有口径，
    两者不回退。viewer 为 None 是内部调用，沿 owners 原样。
    账号归属（owner/approver/子树可见范围）不受本函数影响，
    调用方仍以 owners 做归属过滤，本集合只喂 membership 判定。"""
    if viewer is None:
        return sorted(principals_or_empty(owners)) if owners is not None else None
    if member_root_flag(_attr(viewer, "is_root", False)) or member_root_flag(
            _attr(viewer, "standalone", False)):
        if owners is not None:
            return sorted(principals_or_empty(owners))
        judged = set(principals_or_empty(_attr(viewer, "subtree")))
        principal = principal_or_none(_attr(viewer, "principal"))
        if principal:
            judged.add(principal)
        return sorted(judged)
    principal = principal_or_none(_attr(viewer, "principal"))
    return [principal] if principal else []


def principal_is_root(principal: str) -> bool:
    """主体是否 root/零账号本地主人（与 account_context standalone
    同口径）；判定故障按非 root 收窄。账号树已存在时树外主体
    （无节点 legacy 身份）不是 root——admin 声称不替代活树判定
    （backend-five24）。脚本令牌 ``human:<name>`` 形先归一。"""
    judged = principal_or_none(principal)
    if judged is None:
        return False
    try:
        from ..kernels.identity import get_identity_manager

        manager = get_identity_manager()
        node = manager.get_account(judged)
        if node is not None:
            return member_root_flag(_attr(node, "is_root", False))
        return not manager.account_nodes()
    except Exception:  # noqa: BLE001 - fail-closed
        return False


def entity_space_member_ok(principal: str, space_id,
                           *, is_root: bool = False) -> bool:
    """实体 Space 成员门（唯一判定，tasks/routines/reminders 共用）。

    实体 space_id 非空时，非 root 调用者须本人是该 Space 成员——
    owner 命中、子树命中、自报省略都不绕门（审批五六口径）；
    root 不限域；无 Space 的 legacy/global 实体沿既有 owner 口径，
    本门不放宽也不收窄。判定故障 fail-closed。"""
    cleaned = member_gate_space(space_id)
    if cleaned is None:
        return False
    if not cleaned or member_root_flag(is_root):
        return True
    judged = principal_or_none(principal)
    if judged is None:
        return False
    try:
        from ..company_space import get_company_space_store
        return get_company_space_store().get_membership(
            cleaned, judged) is not None
    except Exception:  # noqa: BLE001 - fail-closed
        return False


def agent_space_member_ok(principal: str, agent_id,
                          *, is_root: bool = False) -> bool:
    """员工绑定 Space 的成员门（单权威，roster 等集合面共用）。

    员工 Space 由服务端 binding 推导（不靠客户端自报）；未绑员工
    （global_legacy/本体）沿既有账号口径放行，绑了 Space 的非
    root 调用者须本人是成员——owner/子树命中不绕门。判定故障
    fail-closed。"""
    cleaned = member_gate_id(agent_id)
    if cleaned is None:
        return False
    if not cleaned or member_root_flag(is_root):
        return True
    try:
        from ..company_space import get_company_space_store
        binding = get_company_space_store().bot_binding(cleaned)
    except Exception:  # noqa: BLE001 - fail-closed
        return False
    if binding is None or binding == {}:
        return True
    if type(binding) is not dict:
        return False
    return entity_space_member_ok(
        principal, binding.get("space_id"), is_root=is_root)


def agent_name_space_member_ok(principal: str, name,
                               *, is_root: bool = False) -> bool:
    """员工名 -> Space 成员门（单权威，shared_threads/goals 共用）。

    参与者/指派字段只存员工名时，按唯一名解析到 employee_id /
    workbench Bot id 再走 ``agent_space_member_ok``；解析不到的
    自由文本（legacy 参与者名）沿既有口径放行，绑了 Space 的
    非 root 调用者须本人是成员——owner/子树命中不绕门。"""
    cleaned = member_gate_name(name)
    if cleaned is None:
        return False
    if not cleaned or member_root_flag(is_root):
        return True
    candidates = []
    try:
        from ..ai.employee_store import EmployeeStore
        rows = EmployeeStore().list_summaries()
        if type(rows) in (list, tuple):
            for row in rows[:1000]:
                if type(row) is dict and member_gate_name(
                        row.get("name")) == cleaned:
                    candidates.append(row.get("employee_id"))
    except Exception:  # noqa: BLE001 - 解析故障不放宽绑定判定
        pass
    try:
        from ..workbench.store import get_workbench_store
        resolution = get_workbench_store().resolve_bot_ref(cleaned)
        agent_id = _attr(resolution, "agent_id", "")
        if agent_id:
            candidates.append(agent_id)
    except Exception:  # noqa: BLE001
        pass
    return all(agent_space_member_ok(principal, candidate,
                                     is_root=is_root)
               for candidate in candidates
               if candidate is not None and candidate != "")


def bot_group_space_member_ok(principal: str, group_id,
                              *, is_root: bool = False,
                              workbench=None) -> bool:
    """员工分组 Space 成员门（单权威，workbench 分组面/同步共用）。

    分组无自身 space_id，组内员工的 Space 绑定即其 Space（同
    群聊口径）：任一成员员工 space-bound 且调用者非该 Space
    成员，整组不可见/不可写——祖先借下属 owner、被移出成员
    owner 本人不绕门；空组/无绑定员工的 legacy 分组沿账号
    口径，root 不限域。判定故障 fail-closed。"""
    cleaned = member_gate_id(group_id)
    if cleaned is None:
        return False
    if not cleaned or member_root_flag(is_root):
        return True
    try:
        store = workbench
        if store is None:
            from ..workbench.store import get_workbench_store

            store = get_workbench_store()
        raw_refs = store.group_member_refs(cleaned)
        refs = member_gate_rows(raw_refs) if raw_refs is not None else None
    except Exception:  # noqa: BLE001 - fail-closed
        return False
    if refs is None:
        return False
    return all(
        agent_space_member_ok(principal, ref.get("id"))
        and entity_space_member_ok(principal, ref.get("space_id"))
        for ref in refs
    )


def goal_space_member_ok(principal: str, item,
                         *, is_root: bool = False,
                         employee_id_for_agent=None,
                         employee_name_for_agent=None) -> bool:
    """Goal Space 成员门（单权威，goals/projects/org-export 共用）。

    goal 指派给 space-bound 员工时，非 root 调用者须本人是该
    Space 成员——祖先借下属 owner、被移出成员 owner 本人不绕门；
    未指派/未绑员工沿账号口径。指派字段的员工解析（agent id ->
    employee id/name）由调用方注入既有映射，不在此另造解析。"""
    if member_root_flag(is_root):
        return True
    if type(item) is not dict:
        return False
    assigned = member_gate_names(item.get("assigned_employees"))
    buckets = member_gate_rows(item.get("employees"))
    tasks = member_gate_rows(item.get("tasks"))
    if assigned is None or buckets is None or tasks is None:
        return False
    ids = [item.get("assigned_employee_id"), item.get("avatar_bot_id")]
    names = [item.get("assigned_employee"), *assigned]
    for bucket in buckets:
        names.append(bucket.get("employee"))
    agent_ids = [item.get("assigned_agent")]
    for task in tasks:
        ids.append(task.get("assigned_employee_id"))
        names.append(task.get("assigned_employee"))
        agent_ids.append(task.get("assigned_agent"))
        task_assigned = member_gate_names(task.get("assigned_employees"))
        if task_assigned is None:
            return False
        names.extend(task_assigned)
    for agent_id in agent_ids:
        if agent_id is None or agent_id == "":
            continue
        judged_agent = member_gate_id(agent_id)
        if not judged_agent:
            return False
        # assigned_agent 本身即绑 Space 的 Bot id 时直查绑定
        # （backend-five23：导出面无员工映射注入时不绕门；未绑
        # agent 沿既有口径放行）。
        ids.append(judged_agent)
        for callback, sink in ((employee_id_for_agent, ids),
                               (employee_name_for_agent, names)):
            if callback is None:
                continue
            if not callable(callback):
                return False
            try:
                sink.append(callback(judged_agent))
            except Exception:  # noqa: BLE001 - fail-closed
                return False
    return (all(agent_space_member_ok(principal, i) for i in ids
                if i is not None and i != "")
            and all(agent_name_space_member_ok(principal, n)
                    for n in names if n is not None and n != ""))


def artifact_goals_space_member_ok(principal: str, goals,
                                   *, is_root: bool = False) -> bool:
    """工作区产物 Space 成员门（单权威，导出/文件清单共用）。

    产物本身无 Space 绑定列，归属经引用它的 goal 推导：任一引用
    goal 对调用者可见（未绑员工/本人仍是成员）即放行；全部引用
    goal 都指派 space-bound 员工且调用者非成员（被移出 owner
    本人/祖先）即过滤。无引用 goal 的 legacy 产物沿既有 owner
    口径，root 不限域。判定仍归 ``goal_space_member_ok``。"""
    if member_root_flag(is_root):
        return True
    if goals is None:
        return True
    rows = member_gate_rows(goals)
    if rows is None:
        return False
    if not rows:
        return True
    return any(goal_space_member_ok(principal, goal) for goal in rows)


def viewer_visible_space_ids(viewer):
    """列表/计数面的允许 Space 清单（单权威，tasks/workflow 共用）。

    内部无 viewer 调用与 root 返回 None 不限域；非 root 只认本人
    membership 清单（祖先借下属 membership、owner 命中都不进
    清单）；判定故障 fail-closed 只剩无 Space 行。viewer 为
    GoalViewer 形状（principal/is_root），不 import 其类型防环。"""
    if viewer is None or member_root_flag(_attr(viewer, "is_root", False)):
        return None
    principal = principal_or_none(_attr(viewer, "principal"))
    if principal is None:
        return []
    try:
        from ..company_space import get_company_space_store
        rows = get_company_space_store().list_memberships(principal)
    except Exception:  # noqa: BLE001 - fail-closed
        return []
    if type(rows) not in (list, tuple):
        return []
    out = []
    for row in rows[:1000]:
        if type(row) is not dict:
            continue
        space_id = member_space_id_or_none(row.get("space_id"))
        if space_id and space_id not in out:
            out.append(space_id)
    return out


def viewer_visible_space_ids_for_principal(principal: str):
    """只有 principal 字符串时的可见 Space 清单（单权威）。

    任务台账腿（搜索/导出/总览/搁置/小结等只按 owners 查台账的
    面）共用：root 不限域 None，非 root 只认本人 membership，
    被移出成员 owner 本人不绕门。判定仍归
    ``viewer_visible_space_ids``，此处只补 principal -> viewer
    形状，不造第二判定。"""
    from types import SimpleNamespace

    viewer = SimpleNamespace(
        principal=principal_or_none(principal) or "",
        is_root=principal_is_root(principal))
    return viewer_visible_space_ids(viewer)


def require_owner_admin(context: AccountContext) -> None:
    """管理面写/读：仅根账号（含零账号本地会话）。"""
    if not _ctx_root(context):
        raise HTTPException(403, detail={
            "code": "owner_required",
            "message": "该管理操作仅限主人账号。"})


def _visible_bot(context: AccountContext, agent_id: str):
    judged = member_gate_id(agent_id)
    if not judged:
        return None
    try:
        from ..workbench.store import get_workbench_store
        principals = sorted(principals_or_empty(_attr(context, "subtree")))
        if not principals:
            principal = _ctx_principal(context)
            principals = [principal] if principal else []
        if not principals:
            return None
        return get_workbench_store().get_bot(principals, judged)
    except Exception:
        return None


def require_agent_read(context: AccountContext, agent_id: str,
                       space_id: Optional[str] = None) -> None:
    """员工级只读：根全通；成员仅自己可见的员工，否则 404。
    带 Space 上下文时先服务端验本人 membership（space-tighten：
    此前只验员工在该 Space，被移出成员/祖先账号仍可借员工归属
    进入该 Space 上下文）。"""
    judged_space = member_gate_space(space_id)
    if judged_space is None or member_gate_id(agent_id) is None:
        raise _404()
    if judged_space:
        require_space_context(context, judged_space)
    if not _ctx_root(context) and _visible_bot(context, agent_id) is None:
        raise _404()
    assert_agent_in_space(agent_id, judged_space)


def require_agent_admin(context: AccountContext, agent_id: str,
                        space_id: Optional[str] = None) -> None:
    """员工级管理写：仅根；带 Space 上下文时员工须在该 Space，
    且该 Space 须在根子树内可见（require_space_context）。"""
    require_owner_admin(context)
    judged_space = member_gate_space(space_id)
    if judged_space is None or member_gate_id(agent_id) is None:
        raise _404()
    if judged_space:
        require_space_context(context, judged_space)
    assert_agent_in_space(agent_id, judged_space)


def assert_agent_in_space(agent_id: str, space_id: Optional[str]) -> None:
    judged_space = member_gate_space(space_id)
    if judged_space is None:
        raise _404()
    if not judged_space:
        return
    judged_agent = member_gate_id(agent_id)
    if not judged_agent:
        raise _404()
    from ..company_space import JARVIS_AGENT_ID, get_company_space_store
    store = get_company_space_store()
    if judged_agent == JARVIS_AGENT_ID:
        # 本体归属=全部空间：真实存在的 Space 上下文不误报跨
        # Space；假 Space 仍中性 404。成员读本体仍先被
        # require_agent_read 可见性拦下、admin 仍仅根，本体
        # 不因此获得跨 Space 读写后门。
        try:
            exists = store.get_space(judged_space)
        except Exception:  # noqa: BLE001
            exists = None
        if not exists:
            raise _404()
        return
    try:
        binding = store.bot_binding(judged_agent)
    except Exception:  # noqa: BLE001
        binding = None
    if type(binding) is not dict or member_gate_space(
            binding.get("space_id")) != judged_space:
        raise _404()


def space_bot_ids_owned(context: AccountContext, space_id: Optional[str]):
    """Space -> 员工集合；Space 不存在/不属于调用者子树 -> 中性 404。

    realfix2-B 的列表过滤只校验存在性（当时无账号上下文）；F3 补
    归属校验，成员拿他人 space_id 列表一律 404。
    """
    judged_space = member_gate_space(space_id)
    if judged_space is None:
        raise _404()
    if not judged_space:
        return None
    from ..company_space import get_company_space_store
    # membership 权威校验（根子树可见等效 owner）；非成员 404。
    require_space_context(context, judged_space)
    store = get_company_space_store()
    try:
        rows = store.bots_in_space(judged_space)
    except Exception:  # noqa: BLE001
        raise _404() from None
    if type(rows) not in (list, tuple):
        return set()
    out = set()
    for row in rows[:1000]:
        if type(row) is dict:
            bot_id = member_gate_id(row.get("bot_id"))
            if bot_id:
                out.add(bot_id)
    return out


def require_existing_space(space_id: Optional[str],
                           owners=None) -> None:
    """给定 Space 上下文必须真实存在（owners 给定时须属于 owners），
    否则中性 404——假 Space 不得借 legacy 全局可见绕过门控。"""
    judged_space = member_gate_space(space_id)
    if judged_space is None:
        raise _404()
    if not judged_space:
        return
    from ..company_space import assert_ownership_space_exists
    judged_owners = (sorted(principals_or_empty(owners))
                     if owners is not None else None)
    try:
        assert_ownership_space_exists(
            {"space_id": judged_space}, owners=judged_owners)
    except LookupError:
        raise _404() from None
    except Exception:  # noqa: BLE001 - fail-closed neutral
        raise _404() from None


def effective_space_scope(context: AccountContext,
                          space_id: Optional[str]):
    """全部空间不限域的最小面（space-write-validate 审计收敛）：
    - 给定 space_id：服务端验本人 membership（根子树可见等效
      owner），非成员/跨 Space 中性 404（space-tighten：此前只验
      owner 在调用者子树，祖先无 membership 可进、被邀成员反被拒）；
    - 省略：仅根账号（Owner 全部空间管理视图）不限域 None；
      成员省略只看 global_legacy（""），不得看全量；
    - 显式 ""：只看 global_legacy。"""
    judged_space = member_gate_space(space_id)
    if judged_space is None:
        raise _404()
    if judged_space:
        require_space_context(context, judged_space)
        return judged_space
    if space_id == "":
        return ""
    return None if _ctx_root(context) else ""


def own_bot_ids(context: AccountContext):
    """成员自己员工 id 集合（根返回 None = 不过滤）。"""
    if _ctx_root(context):
        return None
    try:
        from ..workbench.store import get_workbench_store
        principals = sorted(principals_or_empty(_attr(context, "subtree")))
        if not principals:
            principal = _ctx_principal(context)
            principals = [principal] if principal else []
        if not principals:
            return set()
        bots = get_workbench_store().list_bots(principals, include_archived=True)
    except Exception:
        return set()
    if type(bots) not in (list, tuple):
        return set()
    out = set()
    for bot in bots[:1000]:
        if type(bot) is dict:
            bot_id = member_gate_id(bot.get("id"))
            if bot_id:
                out.add(bot_id)
    return out
