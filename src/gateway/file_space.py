"""文件面 Space 隔离：隔离单位从账号树升级为 company_space space_id。

布局（一 Space 一文件区）
------------------------
* ``<workspace>/spaces/<space_id>/shared/...``        —— Space 共享区
  （公共区按 Space 隔离：成员读写，viewer 只读，非成员猜 ID 全拒）。
* ``<workspace>/spaces/<space_id>/accounts/<owner>/...`` —— 员工私有区
  （本人读写；同 Space 其他成员也拒，私有与共享分明；根子树只读）。
* ``<workspace>/accounts/<owner>/...``                —— 旧账号私有区，
  非破坏迁移前兼容读；迁移（复制 + ``file_space_map`` 映射）后私有根
  切到 Space 内，旧路径原样保留不删、不改历史 ID。

服务端推导，不靠客户端自报
--------------------------
调用者属于哪些 Space 只看 ``space_memberships``（本人）与员工
``bot_bindings``（owner 侧）；根账号对子树内 owner 的 Space 有
owner 等效管理视图（与 ``space_guard.require_space_context`` 同口径）。
客户端传的 ``space_id`` 只是多 Space 时的选择提示，进门先验
membership，非成员一律中性 404（与不存在同形）。

无 company_space 数据（零账号/单机老部署）时本模块全部返回空，
文件面保持旧账号树口径逐字不变。
"""
from __future__ import annotations

import logging
import os
import re
import shutil
from typing import Any, Dict, List, Optional, Tuple

#: space_id 进路径前必须过此形（真实 id 为 ``sp-<hex>``；放宽到
#: 安全字符集兼容历史/测试 id，拒绝分隔符与 ``..`` 穿越）。
from src.common.file_value import (
    judged_area,
    judged_flag,
    judged_label,
    judged_manifest,
    judged_principal,
    judged_principals,
    judged_relpath,
    judged_role,
    judged_row,
    judged_space_id,
)

logger = logging.getLogger(__name__)

_STORAGE_RE = re.compile(
    r"(?:\.db|\.sqlite|\.sqlite3)(?:-shm|-wal|-journal)?[ .]*$",
    re.IGNORECASE)


def _is_storage_name(name: str) -> bool:
    # ADS stem judges too: ``a.db:ads`` is the db file on Windows.
    return bool(_STORAGE_RE.search(name.split(":", 1)[0]))


def valid_space_id(space_id: Optional[str]) -> bool:
    return judged_space_id(space_id) is not None


def _store():
    """已有公司库才返回 store；无库返回 None 且绝不建库。"""
    try:
        from ..company_space import company_space_store_if_exists

        return company_space_store_if_exists()
    except Exception:  # noqa: BLE001 - 文件面不能因公司库故障 500
        logger.warning("company_space store unavailable", exc_info=True)
        return None


# ─── 服务端推导：谁属于哪些 Space ─────────────────────────────


def space_role_for(principal: str, subtree, is_root: bool,
                   space_id: str) -> Optional[str]:
    """调用者在该 Space 的真实角色；非成员/不存在返回 None。

    本人 membership 为准；根账号且 Space 的 owner 在其子树内时
    owner 等效（Hughes 本地管理视图，与 space_guard 同口径）。
    """
    if not valid_space_id(space_id):
        return None
    store = _store()
    if store is None:
        return None
    try:
        space = judged_row(store.get_space(space_id))
        if not space:
            return None
        membership = judged_row(store.get_membership(space_id, principal))
        if membership:
            return judged_role(membership.get("role"))
        if judged_flag(is_root):
            owners = judged_principals(subtree)
            judged = judged_principal(principal)
            if judged:
                owners.add(judged)
            if judged_principal(space.get("owner")) in owners:
                return "owner"
            # 子树成员是该 Space 成员时根亦可管理（list_spaces 口径）。
            if store.get_space(space_id, sorted(owners)):
                return "owner"
    except Exception:  # noqa: BLE001 - 判定失败 fail-closed
        logger.warning("space role lookup failed", exc_info=True)
        return None
    return None


def context_space_role(context, space_id: str) -> Optional[str]:
    return space_role_for(context.principal, context.subtree,
                          context.is_root, space_id)


def caller_spaces(context) -> List[Dict[str, Any]]:
    """服务端推导的调用者 Space 清单（membership + 根子树管理视图）。"""
    store = _store()
    if store is None:
        return []
    out: Dict[str, Dict[str, Any]] = {}
    try:
        for raw in store.list_memberships(context.principal) or []:
            m = judged_row(raw)
            if m is None:
                continue
            sid = judged_space_id(m.get("space_id"))
            role = judged_role(m.get("role"))
            if sid is None or role is None:
                continue
            space = judged_row(store.get_space(sid)) or {}
            out[sid] = {
                "space_id": sid,
                "company_id": judged_label(m.get("company_id")),
                "name": judged_label(space.get("name")),
                "role": role,
            }
        if judged_flag(context.is_root):
            owners_set = judged_principals(context.subtree)
            judged = judged_principal(context.principal)
            if judged:
                owners_set.add(judged)
            owners = sorted(owners_set)
            for raw in store.list_spaces(owners) or []:
                space = judged_row(raw)
                if space is None:
                    continue
                sid = judged_space_id(space.get("space_id"))
                if sid is not None and sid not in out:
                    out[sid] = {
                        "space_id": sid,
                        "company_id": judged_label(space.get("company_id")),
                        "name": judged_label(space.get("name")),
                        "role": "owner",
                    }
    except Exception:  # noqa: BLE001
        logger.warning("caller spaces lookup failed", exc_info=True)
        return list(out.values())
    return sorted(out.values(), key=lambda s: s["space_id"])


def owner_space_ids(owner: str, store=None) -> List[str]:
    """owner（账号 principal 或员工 bot_id）所属 Space，服务端推导。

    顺序：员工绑定 Space 优先（员工归属权威），其后 membership
    按加入时间。无公司库/无归属返回空（旧账号口径）。
    """
    owner = judged_principal(owner)
    if owner is None:
        return []
    store = store or _store()
    if store is None:
        return []
    out: List[str] = []
    try:
        binding = judged_row(store.bot_binding(owner))
        if binding:
            sid = judged_space_id(binding.get("space_id"))
            if sid is not None:
                out.append(sid)
        for raw in store.list_memberships(owner) or []:
            m = judged_row(raw)
            if m is None:
                continue
            sid = judged_space_id(m.get("space_id"))
            if sid is not None and sid not in out:
                out.append(sid)
    except Exception:  # noqa: BLE001
        logger.warning("owner spaces lookup failed", exc_info=True)
    return out


def primary_space_id(owner: str) -> Optional[str]:
    ids = owner_space_ids(owner)
    return ids[0] if ids else None


def space_owner(space_id: str) -> Optional[str]:
    """Space 所属公司 owner principal（删除审批人推导用）。"""
    store = _store()
    if store is None or not valid_space_id(space_id):
        return None
    try:
        space = judged_row(store.get_space(space_id))
    except Exception:  # noqa: BLE001
        return None
    return judged_principal(space.get("owner")) if space else None


def legacy_private_allowed(principal: str, subtree, is_root: bool,
                           owner: str) -> bool:
    """旧 ``accounts/<owner>`` 跨 Space 守卫（账号树规则之外的第二道）。

    owner 未进任何 Space 时旧口径放行（账号树规则仍在上层把关）；
    owner 已属 Space 时，调用者须本人/共享 Space/根子树管理视图，
    否则即使猜中旧路径也拒——旧数据不因迁移前形态绕过 Space 隔离。
    """
    owner = judged_principal(owner)
    if owner is None:
        return False
    if owner == judged_principal(principal):
        return True
    spaces = owner_space_ids(owner)
    if not spaces:
        return True
    if judged_flag(is_root) and owner in judged_principals(subtree):
        return True
    return any(
        space_role_for(principal, subtree, is_root, sid) is not None
        for sid in spaces)


# ─── 物理布局 ─────────────────────────────────────────────────


def space_dir(workspace_root: str, space_id: str) -> str:
    sid = judged_space_id(space_id)
    if sid is None:
        raise ValueError("invalid space_id")
    return os.path.join(workspace_root, "spaces", sid)


def shared_dir(workspace_root: str, space_id: str) -> str:
    return os.path.join(space_dir(workspace_root, space_id), "shared")


def space_private_dir(workspace_root: str, space_id: str, owner: str) -> str:
    judged = judged_principal(owner)
    if judged is None:
        raise ValueError("invalid owner")
    return os.path.join(space_dir(workspace_root, space_id),
                        "accounts", judged)


def legacy_private_dir(workspace_root: str, owner: str) -> str:
    judged = judged_principal(owner)
    if judged is None:
        raise ValueError("invalid owner")
    return os.path.join(workspace_root, "accounts", judged)


def private_root(workspace_root: str, space_id: str,
                 owner: str) -> Tuple[str, Optional[str]]:
    """Space 内私有根解析：返回 ``(物理根, 旧路径回退根或 None)``。

    已迁移（有映射）或 Space 私有区已存在（员工新产物已落）时以
    Space 内为准，旧区作只读回退（迁移前文件仍可读，迁移合并后
    自然收敛）；两者皆无时仍指旧区（兼容读，写入口会按需建
    Space 区——见 files 写路径的 ``ensure_space_private``）。
    """
    new_root = space_private_dir(workspace_root, space_id, owner)
    old_root = legacy_private_dir(workspace_root, owner)
    store = _store()
    mapped = False
    if store is not None:
        try:
            mapped = store.get_file_space_map(owner, space_id) is not None
        except Exception:  # noqa: BLE001
            mapped = False
    if mapped or os.path.isdir(new_root):
        return new_root, (old_root if os.path.isdir(old_root) else None)
    return old_root, None


def parse_space_rel(rel: str) -> Optional[Tuple[str, str, str, str]]:
    """解析 ``spaces/<sid>/(shared|accounts/<owner>)/<inner>``。

    返回 ``(space_id, area, owner, inner)``，area 为
    ``shared``/``private``/``space_root``；不是 spaces 路径返回
    None；形似 spaces 但结构非法返回 ``("", "invalid", "", "")``
    交调用方中性 404（不把猜测结构当普通文件路径放行）。
    """
    from src.common.sanitize_value import judged_text

    text = judged_text(rel)
    if text is None:
        return None
    if type(rel) is not str:
        return None
    parts = [p for p in text.replace("\\", "/").split("/") if p]
    if not parts:
        return None
    if parts[0] != "spaces":
        # Case-shadow ``Spaces/...`` is the same directory on
        # Windows; reading it as an ordinary path bypassed the
        # space gate (file-check-c).
        if parts[0].casefold() == "spaces":
            return ("", "invalid", "", "")
        return None
    if len(parts) == 1:
        return ("", "spaces_root", "", "")
    sid = judged_space_id(parts[1])
    if sid is None:
        return ("", "invalid", "", "")
    if len(parts) == 2:
        return (sid, "space_root", "", "")
    if parts[2] == "shared":
        inner = "/".join(parts[3:])
        if inner and judged_relpath(inner) != inner:
            return ("", "invalid", "", "")
        return (sid, "shared", "", inner)
    if parts[2] == "accounts":
        if len(parts) == 3:
            return (sid, "accounts_root", "", "")
        owner = judged_principal(parts[3])
        if owner is None:
            return ("", "invalid", "", "")
        inner = "/".join(parts[4:])
        if inner and judged_relpath(inner) != inner:
            return ("", "invalid", "", "")
        return (sid, "private", owner, inner)
    return ("", "invalid", "", "")


# ─── 非破坏迁移 / 回滚 ────────────────────────────────────────


def _copy_tree_no_overwrite(src: str, dst: str, dry_run: bool,
                            report: Dict[str, Any]) -> List[str]:
    """复制 src 树到 dst，绝不覆盖已有文件；返回本次复制的相对路径。

    符号链接一律跳过并记入 report（链接目标归属不明，复制会把
    空间外内容带进 Space）；运行期数据库文件跳过（与文件面口径一致）。
    """
    copied: List[str] = []
    for dirpath, dirnames, filenames in os.walk(src):
        dirnames[:] = sorted(
            d for d in dirnames
            if not os.path.islink(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            if _is_storage_name(name):
                continue
            s = os.path.join(dirpath, name)
            if os.path.islink(s) or not os.path.isfile(s):
                report.setdefault("skipped_symlinks", []).append(
                    os.path.relpath(s, src).replace(os.sep, "/"))
                continue
            rel = os.path.relpath(s, src).replace(os.sep, "/")
            d = os.path.join(dst, *rel.split("/"))
            if os.path.exists(d):
                report["skipped_existing"] = \
                    report.get("skipped_existing", 0) + 1
                continue
            copied.append(rel)
            if not dry_run:
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(s, d)
    return copied


def migrate_legacy_accounts(workspace_root: str, store=None,
                            dry_run: bool = False,
                            include_public: bool = True) -> Dict[str, Any]:
    """旧账号文件区 -> Space 文件区迁移（复制 + 映射，绝不删旧数据）。

    * ``accounts/<owner>``：owner 所属主 Space（员工绑定优先，其次
      最早 membership）复制到 ``spaces/<sid>/accounts/<owner>`` 并
      写 ``file_space_map``。多 Space owner 只迁主 Space——私有文件
      复制进多个 Space 等于跨 Space 扩散，其余 Space 从空私有区起。
    * owner 无 Space：不迁，记入 ``unmapped``（旧路径继续兼容读）。
    * 工作区公共区（根下非 accounts/spaces/.data 文件）：全库恰有
      一个 Space 时复制进其 shared 并写映射；多 Space 时归属歧义，
      跳过并报告，绝不猜。
    * 幂等：重跑只补缺失文件，manifest 取并集；dry_run 只报计划。
    """
    dry_run = judged_flag(dry_run)
    include_public = judged_flag(include_public)
    store = store or _store()
    report: Dict[str, Any] = {
        "dry_run": dry_run, "migrated": [], "unmapped": [],
        "public": None, "skipped_existing": 0, "skipped_symlinks": [],
    }
    if store is None:
        report["error"] = "no company_space store; nothing to migrate"
        return report
    accounts_root = os.path.join(workspace_root, "accounts")
    owners = []
    if os.path.isdir(accounts_root):
        owners = sorted(
            n for n in os.listdir(accounts_root)
            if os.path.isdir(os.path.join(accounts_root, n))
            and not os.path.islink(os.path.join(accounts_root, n)))
    for owner in owners:
        spaces = owner_space_ids(owner, store=store)
        if not spaces:
            report["unmapped"].append(
                {"owner": owner, "reason": "owner has no space"})
            continue
        sid = spaces[0]
        src = legacy_private_dir(workspace_root, owner)
        dst = space_private_dir(workspace_root, sid, owner)
        copied = _copy_tree_no_overwrite(src, dst, dry_run, report)
        existing = judged_row(store.get_file_space_map(owner, sid))
        manifest = list(dict.fromkeys(
            list(copied) + (judged_manifest(existing.get("manifest"))
                            if existing else [])))
        if not dry_run:
            store.put_file_space_map(
                owner, sid, "private", f"accounts/{owner}",
                f"spaces/{sid}/accounts/{owner}", manifest)
        report["migrated"].append({
            "owner": owner, "space_id": sid,
            "also_member_of": spaces[1:],
            "copied": len(copied),
            "legacy_rel": f"accounts/{owner}",
            "new_rel": f"spaces/{sid}/accounts/{owner}",
        })
    if include_public:
        report["public"] = _migrate_public(workspace_root, store,
                                           dry_run, report)
    return report


def _migrate_public(workspace_root: str, store, dry_run: bool,
                    report: Dict[str, Any]) -> Dict[str, Any]:
    spaces = [r for r in (store.list_all_spaces() or [])
              if judged_row(r) is not None]
    if len(spaces) != 1:
        return {"skipped": True,
                "reason": f"{len(spaces)} spaces; public area ownership "
                "ambiguous, not guessed"}
    sid = judged_space_id(spaces[0].get("space_id"))
    if sid is None:
        return {"skipped": True, "reason": "invalid space_id"}
    dst = shared_dir(workspace_root, sid)
    copied: List[str] = []
    for name in sorted(os.listdir(workspace_root)) \
            if os.path.isdir(workspace_root) else []:
        if name in ("accounts", "spaces", ".data"):
            continue
        src = os.path.join(workspace_root, name)
        if os.path.islink(src) or _is_storage_name(name):
            continue
        if os.path.isdir(src):
            sub = _copy_tree_no_overwrite(
                src, os.path.join(dst, name), dry_run, report)
            copied += [f"{name}/{r}" for r in sub]
        elif os.path.isfile(src):
            if os.path.exists(os.path.join(dst, name)):
                report["skipped_existing"] = \
                    report.get("skipped_existing", 0) + 1
                continue
            copied.append(name)
            if not dry_run:
                os.makedirs(dst, exist_ok=True)
                shutil.copy2(src, os.path.join(dst, name))
    existing = judged_row(store.get_file_space_map("", sid, "shared"))
    manifest = list(dict.fromkeys(
        list(copied) + (judged_manifest(existing.get("manifest"))
                        if existing else [])))
    if not dry_run:
        store.put_file_space_map("", sid, "shared", "",
                                 f"spaces/{sid}/shared", manifest)
    return {"skipped": False, "space_id": sid, "copied": len(copied),
            "new_rel": f"spaces/{sid}/shared"}


def rollback_file_space(workspace_root: str, owner: str, space_id: str,
                        area: str = "private", store=None) -> Dict[str, Any]:
    """回滚一份映射：新区文件回拷旧区（不覆盖），再删映射行。

    新区文件保留不删（非破坏）；删映射后文件面私有根切回旧区，
    回拷保证迁移后在新区产生的文件在旧区也可读。重复回滚幂等。
    """
    area_judged = judged_area(area)
    sid = judged_space_id(space_id)
    owner_judged = judged_principal(owner) if area_judged == "private" \
        else ("" if owner == "" else judged_principal(owner))
    if area_judged is None or sid is None or owner_judged is None:
        return {"rolled_back": False, "reason": "invalid rollback identity"}
    area, space_id, owner = area_judged, sid, owner_judged
    store = store or _store()
    if store is None:
        return {"rolled_back": False, "reason": "no company_space store"}
    mapping = store.get_file_space_map(owner, space_id, area)
    if mapping is None:
        return {"rolled_back": False, "reason": "no mapping"}
    report: Dict[str, Any] = {"skipped_existing": 0,
                              "skipped_symlinks": []}
    if area == "shared":
        src = shared_dir(workspace_root, space_id)
        dst = workspace_root
        copied = []
        for name in sorted(os.listdir(src)) if os.path.isdir(src) else []:
            # Reserved roots inside shared must not plant files
            # into legacy accounts/ spaces/ .data (file-check-c).
            if name.casefold() in ("accounts", "spaces", ".data"):
                continue
            s = os.path.join(src, name)
            if os.path.islink(s):
                continue
            if os.path.isdir(s):
                sub = _copy_tree_no_overwrite(
                    s, os.path.join(dst, name), False, report)
                copied += [f"{name}/{r}" for r in sub]
            elif os.path.isfile(s) and not os.path.exists(
                    os.path.join(dst, name)):
                shutil.copy2(s, os.path.join(dst, name))
                copied.append(name)
    else:
        src = space_private_dir(workspace_root, space_id, owner)
        dst = legacy_private_dir(workspace_root, owner)
        copied = _copy_tree_no_overwrite(src, dst, False, report) \
            if os.path.isdir(src) else []
    store.delete_file_space_map(owner, space_id, area)
    return {"rolled_back": True, "owner": owner, "space_id": space_id,
            "area": area, "copied_back": len(copied),
            "note": "space file area retained on disk; mapping removed, "
                    "legacy path is authoritative again"}
