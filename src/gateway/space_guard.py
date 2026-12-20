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

from .account_context import AccountContext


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
    store = get_company_space_store()
    try:
        return store.resolve_space_context(
            space_id, context.principal, required_roles)
    except IsolationError:
        pass
    owners = list(context.subtree) if context.subtree else [context.principal]
    sp = store.get_space(space_id, owners) if space_id else None
    if sp and getattr(context, "is_root", False):
        ctx = SpaceContext(space_id=space_id,
                           principal_id=context.principal, role="owner",
                           company_id=sp["company_id"])
        if required_roles and not ctx.has_role(*tuple(required_roles)):
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        return ctx
    # 本人是成员但角色不足时上面已抛 IsolationError 且 sp 可见：
    # 区分 403（已知成员）与 404（非成员不泄漏）。
    if sp and store.get_membership(space_id, context.principal):
        raise HTTPException(403, detail={
            "code": "space_role_required",
            "message": "该操作需要更高的 Space 角色。"})
    raise _404()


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
    if getattr(context, "is_root", False):
        return sorted({context.principal,
                       *[str(p) for p in (context.subtree or ()) if p]})
    return [context.principal]


def viewer_space_principals(viewer, owners=None):
    """审批面 Space membership 判定用的 principal 集合（单权威）。

    与 ``space_principals`` 同口径（space-tighten）：非 root 祖先
    账号不得借下属 membership 进 Space——只认本人；root 保留子树
    管理视图、standalone 零账号保留 owners（含默认账号）既有口径，
    两者不回退。viewer 为 None 是内部调用，沿 owners 原样。
    账号归属（owner/approver/子树可见范围）不受本函数影响，
    调用方仍以 owners 做归属过滤，本集合只喂 membership 判定。"""
    if viewer is None:
        return list(owners) if owners is not None else None
    if getattr(viewer, "is_root", False) or getattr(
            viewer, "standalone", False):
        if owners is not None:
            return list(owners)
        return sorted({str(viewer.principal),
                       *[str(p) for p in (viewer.subtree or ()) if p]})
    return [str(viewer.principal)]


def principal_is_root(principal: str) -> bool:
    """主体是否 root/零账号本地主人（与 account_context standalone
    同口径）；判定故障按非 root 收窄。账号树已存在时树外主体
    （无节点 legacy 身份）不是 root——admin 声称不替代活树判定
    （backend-five24）。脚本令牌 ``human:<name>`` 形先归一。"""
    try:
        from ..kernels.identity import get_identity_manager, normalize_principal

        manager = get_identity_manager()
        node = manager.get_account(
            normalize_principal(str(principal or "")).strip())
        return bool(node is not None and node.is_root) or (
            node is None and not manager.account_nodes())
    except Exception:  # noqa: BLE001 - fail-closed
        return False


def entity_space_member_ok(principal: str, space_id,
                           *, is_root: bool = False) -> bool:
    """实体 Space 成员门（唯一判定，tasks/routines/reminders 共用）。

    实体 space_id 非空时，非 root 调用者须本人是该 Space 成员——
    owner 命中、子树命中、自报省略都不绕门（审批五六口径）；
    root 不限域；无 Space 的 legacy/global 实体沿既有 owner 口径，
    本门不放宽也不收窄。判定故障 fail-closed。"""
    cleaned = str(space_id or "").strip()
    if not cleaned or is_root:
        return True
    try:
        from ..company_space import get_company_space_store
        return get_company_space_store().get_membership(
            cleaned, str(principal or "")) is not None
    except Exception:  # noqa: BLE001 - fail-closed
        return False


def agent_space_member_ok(principal: str, agent_id,
                          *, is_root: bool = False) -> bool:
    """员工绑定 Space 的成员门（单权威，roster 等集合面共用）。

    员工 Space 由服务端 binding 推导（不靠客户端自报）；未绑员工
    （global_legacy/本体）沿既有账号口径放行，绑了 Space 的非
    root 调用者须本人是成员——owner/子树命中不绕门。判定故障
    fail-closed。"""
    cleaned = str(agent_id or "").strip()
    if not cleaned or is_root:
        return True
    try:
        from ..company_space import get_company_space_store
        binding = get_company_space_store().bot_binding(cleaned)
    except Exception:  # noqa: BLE001 - fail-closed
        return False
    if not binding:
        return True
    return entity_space_member_ok(
        principal, binding.get("space_id"), is_root=is_root)


def agent_name_space_member_ok(principal: str, name,
                               *, is_root: bool = False) -> bool:
    """员工名 -> Space 成员门（单权威，shared_threads/goals 共用）。

    参与者/指派字段只存员工名时，按唯一名解析到 employee_id /
    workbench Bot id 再走 ``agent_space_member_ok``；解析不到的
    自由文本（legacy 参与者名）沿既有口径放行，绑了 Space 的
    非 root 调用者须本人是成员——owner/子树命中不绕门。"""
    cleaned = str(name or "").strip()
    if not cleaned or is_root:
        return True
    candidates = []
    try:
        from ..ai.employee_store import EmployeeStore
        for row in EmployeeStore().list_summaries():
            if str(row.get("name") or "") == cleaned:
                candidates.append(str(row.get("employee_id") or ""))
    except Exception:  # noqa: BLE001 - 解析故障不放宽绑定判定
        pass
    try:
        from ..workbench.store import get_workbench_store
        resolution = get_workbench_store().resolve_bot_ref(cleaned)
        if getattr(resolution, "agent_id", ""):
            candidates.append(str(resolution.agent_id))
    except Exception:  # noqa: BLE001
        pass
    return all(agent_space_member_ok(principal, candidate,
                                     is_root=is_root)
               for candidate in candidates if candidate)


def bot_group_space_member_ok(principal: str, group_id,
                              *, is_root: bool = False,
                              workbench=None) -> bool:
    """员工分组 Space 成员门（单权威，workbench 分组面/同步共用）。

    分组无自身 space_id，组内员工的 Space 绑定即其 Space（同
    群聊口径）：任一成员员工 space-bound 且调用者非该 Space
    成员，整组不可见/不可写——祖先借下属 owner、被移出成员
    owner 本人不绕门；空组/无绑定员工的 legacy 分组沿账号
    口径，root 不限域。判定故障 fail-closed。"""
    cleaned = str(group_id or "").strip()
    if not cleaned or is_root:
        return True
    try:
        store = workbench
        if store is None:
            from ..workbench.store import get_workbench_store

            store = get_workbench_store()
        refs = store.group_member_refs(cleaned)
    except Exception:  # noqa: BLE001 - fail-closed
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
    if is_root or not isinstance(item, dict):
        return True
    ids = [item.get("assigned_employee_id"), item.get("avatar_bot_id")]
    names = [item.get("assigned_employee")]
    for name in item.get("assigned_employees") or []:
        names.append(name)
    for bucket in item.get("employees") or []:
        if isinstance(bucket, dict):
            names.append(bucket.get("employee"))
    agent_ids = [item.get("assigned_agent")]
    for task in item.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        ids.append(task.get("assigned_employee_id"))
        names.append(task.get("assigned_employee"))
        agent_ids.append(task.get("assigned_agent"))
    for agent_id in agent_ids:
        if not agent_id:
            continue
        # assigned_agent 本身即绑 Space 的 Bot id 时直查绑定
        # （backend-five23：导出面无员工映射注入时不绕门；未绑
        # agent 沿既有口径放行）。
        ids.append(str(agent_id))
        if employee_id_for_agent is not None:
            ids.append(employee_id_for_agent(str(agent_id)))
        if employee_name_for_agent is not None:
            names.append(employee_name_for_agent(str(agent_id)))
    return (all(agent_space_member_ok(principal, i) for i in ids if i)
            and all(agent_name_space_member_ok(principal, n)
                    for n in names if n))


def artifact_goals_space_member_ok(principal: str, goals,
                                   *, is_root: bool = False) -> bool:
    """工作区产物 Space 成员门（单权威，导出/文件清单共用）。

    产物本身无 Space 绑定列，归属经引用它的 goal 推导：任一引用
    goal 对调用者可见（未绑员工/本人仍是成员）即放行；全部引用
    goal 都指派 space-bound 员工且调用者非成员（被移出 owner
    本人/祖先）即过滤。无引用 goal 的 legacy 产物沿既有 owner
    口径，root 不限域。判定仍归 ``goal_space_member_ok``。"""
    if is_root:
        return True
    rows = [g for g in (goals or ()) if isinstance(g, dict)]
    if not rows:
        return True
    return any(goal_space_member_ok(principal, goal) for goal in rows)


def viewer_visible_space_ids(viewer):
    """列表/计数面的允许 Space 清单（单权威，tasks/workflow 共用）。

    内部无 viewer 调用与 root 返回 None 不限域；非 root 只认本人
    membership 清单（祖先借下属 membership、owner 命中都不进
    清单）；判定故障 fail-closed 只剩无 Space 行。viewer 为
    GoalViewer 形状（principal/is_root），不 import 其类型防环。"""
    if viewer is None or getattr(viewer, "is_root", False):
        return None
    try:
        from ..company_space import get_company_space_store
        return [str(m.get("space_id") or "")
                for m in get_company_space_store().list_memberships(
                    str(getattr(viewer, "principal", "") or ""))]
    except Exception:  # noqa: BLE001 - fail-closed
        return []


def viewer_visible_space_ids_for_principal(principal: str):
    """只有 principal 字符串时的可见 Space 清单（单权威）。

    任务台账腿（搜索/导出/总览/搁置/小结等只按 owners 查台账的
    面）共用：root 不限域 None，非 root 只认本人 membership，
    被移出成员 owner 本人不绕门。判定仍归
    ``viewer_visible_space_ids``，此处只补 principal -> viewer
    形状，不造第二判定。"""
    from types import SimpleNamespace

    viewer = SimpleNamespace(
        principal=str(principal or ""),
        is_root=principal_is_root(str(principal or "")))
    return viewer_visible_space_ids(viewer)


def require_owner_admin(context: AccountContext) -> None:
    """管理面写/读：仅根账号（含零账号本地会话）。"""
    if not context.is_root:
        raise HTTPException(403, detail={
            "code": "owner_required",
            "message": "该管理操作仅限主人账号。"})


def _visible_bot(context: AccountContext, agent_id: str):
    try:
        from ..workbench.store import get_workbench_store
        principals = list(context.subtree) if context.subtree else [context.principal]
        return get_workbench_store().get_bot(principals, agent_id)
    except Exception:
        return None


def require_agent_read(context: AccountContext, agent_id: str,
                       space_id: Optional[str] = None) -> None:
    """员工级只读：根全通；成员仅自己可见的员工，否则 404。
    带 Space 上下文时先服务端验本人 membership（space-tighten：
    此前只验员工在该 Space，被移出成员/祖先账号仍可借员工归属
    进入该 Space 上下文）。"""
    if space_id:
        require_space_context(context, space_id)
    if not context.is_root and _visible_bot(context, agent_id) is None:
        raise _404()
    assert_agent_in_space(agent_id, space_id)


def require_agent_admin(context: AccountContext, agent_id: str,
                        space_id: Optional[str] = None) -> None:
    """员工级管理写：仅根；带 Space 上下文时员工须在该 Space，
    且该 Space 须在根子树内可见（require_space_context）。"""
    require_owner_admin(context)
    if space_id:
        require_space_context(context, space_id)
    assert_agent_in_space(agent_id, space_id)


def assert_agent_in_space(agent_id: str, space_id: Optional[str]) -> None:
    if not space_id:
        return
    from ..company_space import JARVIS_AGENT_ID, get_company_space_store
    store = get_company_space_store()
    if str(agent_id or "").strip() == JARVIS_AGENT_ID:
        # 本体归属=全部空间：真实存在的 Space 上下文不误报跨
        # Space；假 Space 仍中性 404。成员读本体仍先被
        # require_agent_read 可见性拦下、admin 仍仅根，本体
        # 不因此获得跨 Space 读写后门。
        if not store.get_space(space_id):
            raise _404()
        return
    binding = store.bot_binding(agent_id)
    if not binding or binding.get("space_id") != space_id:
        raise _404()


def space_bot_ids_owned(context: AccountContext, space_id: Optional[str]):
    """Space -> 员工集合；Space 不存在/不属于调用者子树 -> 中性 404。

    realfix2-B 的列表过滤只校验存在性（当时无账号上下文）；F3 补
    归属校验，成员拿他人 space_id 列表一律 404。
    """
    if not space_id:
        return None
    from ..company_space import get_company_space_store
    # membership 权威校验（根子树可见等效 owner）；非成员 404。
    require_space_context(context, space_id)
    store = get_company_space_store()
    return {b["bot_id"] for b in store.bots_in_space(space_id)}


def require_existing_space(space_id: Optional[str],
                           owners=None) -> None:
    """给定 Space 上下文必须真实存在（owners 给定时须属于 owners），
    否则中性 404——假 Space 不得借 legacy 全局可见绕过门控。"""
    if not space_id:
        return
    from ..company_space import assert_ownership_space_exists
    try:
        assert_ownership_space_exists(
            {"space_id": space_id}, owners=owners)
    except LookupError:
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
    if space_id:
        require_space_context(context, space_id)
        return space_id
    if space_id == "":
        return ""
    return None if getattr(context, "is_root", True) else ""


def own_bot_ids(context: AccountContext):
    """成员自己员工 id 集合（根返回 None = 不过滤）。"""
    if context.is_root:
        return None
    try:
        from ..workbench.store import get_workbench_store
        principals = list(context.subtree) if context.subtree else [context.principal]
        bots = get_workbench_store().list_bots(principals, include_archived=True)
        return {str(b["id"]) for b in bots}
    except Exception:
        return set()
