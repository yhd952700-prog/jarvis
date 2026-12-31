"""Space 双 store 收敛 Adapter（P0 分片1，2026-12-17）。

唯一权威：company_spaces + space_memberships（company_space.db）。
旧协作空间 /v1/spaces（spaces.db: spaces/space_members/space_tasks）
降为兼容面：
* 写一律落权威 store —— 建空间 = create_company（原子建公司+其唯一
  Space+owner membership），成员 = space_memberships，任务墙 =
  space_records(kind='space_task', JSON payload)，介绍 =
  space_records(kind='space_intro')。禁止双权威写入。
* 存量 legacy 空间只读可见（source='legacy'），写操作抛
  LegacySpaceReadOnly；经 migrate_legacy_spaces() 回填映射进权威后，
  legacy id 作别名解析到权威 Space，list 不重复出现。
* 响应形状与旧 /v1/spaces 一致（space_id/name/intro/owner/
  created_at/updated_at/members[{principal,role,joined_at}]/tasks，
  列表 member_count/task_count），只增 company_id/source/legacy 字段。
* 可见性不放宽：权威 Space 须 membership 命中或 owner 在
  principals（root 子树口径沿旧）；非成员/跨 Space 返回 None（404）。
"""
from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any, Collection, Dict, List, Optional

from ..company_space.roles import (LEGACY_SPACE_ASSIGNABLE_ROLES,
                                   SPACE_WRITE_ROLES, parse_space_role)
from ..common.principal_names import principals_or_empty
from ..common.sqlite_connection import connect_sqlite_readonly
from ..common.space_value import space_id_or_none, space_name_or_none
from ..common.wall_value import (
    wall_intro_or_none, wall_intro_out, wall_person_or_none,
    wall_status_or_none, wall_task_out, wall_title_or_none)
from ..company_space.store import (
    CompanySpaceStore, DuplicateCompanyName, IsolationError)
from .store import SPACE_TASK_STATUSES, SpaceStore

TASK_KIND = "space_task"
INTRO_KIND = "space_intro"


class LegacySpaceReadOnly(Exception):
    """对未回填的 legacy 协作空间的写操作（双权威写入禁止）。"""


class SpaceHasBots(Exception):
    """删权威 Space 时仍有绑定员工（不级联删员工）。"""


def converge_enabled() -> bool:
    """唯一权威已定版（正式包门2）：恒 True。

    JARVIS_SPACE_CONVERGE 环境变量不再复活 legacy 写路径——旧
    spaces.db 只读可见、写 409，全部写只落权威表。保留函数名
    供既有调用方兼容；回滚靠代码版本回退，不靠运行时 flag
    制造第二写权威。"""
    return True


class ConvergedSpaces:
    def __init__(self, auth: CompanySpaceStore,
                 legacy: Optional[SpaceStore] = None,
                 legacy_read_observer=None):
        self.auth = auth
        self.legacy = legacy
        # legacy 读观察计数（第五期删面前证据）：组合根注入，
        # 缺省不计（单元构造不写生产观察库）；只计数不改行为，
        # observer 抛错一律吞掉，绝不拖垮读路径。
        self._legacy_read_observer = legacy_read_observer

    def _observe_legacy(self, kind: str) -> None:
        if self._legacy_read_observer is None:
            return
        try:
            self._legacy_read_observer(kind)
        except Exception:  # noqa: BLE001 - 计数绝不改行为
            pass

    # ---------------------------------------------------------- 视图组装
    def _tasks(self, space_id: str) -> List[Dict[str, Any]]:
        # wall-check: payload shape judged by wall_value; one
        # bad row is not a task and never crashes the view.
        # Duplicate item_id rows are one wall task (first wins,
        # the ledger projects one); every backing record id is
        # kept so update/delete act on all of them and a shadow
        # row cannot resurrect a deleted task.
        tasks: List[Dict[str, Any]] = []
        seen: Dict[str, Dict[str, Any]] = {}
        for rec in self.auth.records(space_id, TASK_KIND):
            try:
                raw = json.loads(rec["payload"])
            except (ValueError, TypeError):
                continue
            item = wall_task_out(raw, space_id=space_id,
                                 record_id=rec["record_id"])
            if item is None:
                continue
            first = seen.get(item["item_id"])
            if first is not None:
                first["_record_ids"].append(rec["record_id"])
                continue
            item["_record_ids"] = [rec["record_id"]]
            seen[item["item_id"]] = item
            tasks.append(item)
        tasks.sort(key=lambda t: t["created_at"])
        return tasks

    @staticmethod
    def _public_task(item: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in item.items() if not k.startswith("_")}

    def _intro(self, space_id: str) -> str:
        recs = self.auth.records(space_id, INTRO_KIND)
        return wall_intro_out(recs[-1]["payload"]) if recs else ""

    def _view(self, sp: Dict[str, Any], *, detail: bool) -> Dict[str, Any]:
        space_id = sp["space_id"]
        members = [{
            "space_id": space_id,
            "principal": m["principal_id"],
            "role": m["role"],
            "joined_at": m["created_at"],
        } for m in self.auth.list_members(space_id)]
        tasks = self._tasks(space_id)
        updated = max([sp["created_at"]]
                      + [t.get("updated_at") or 0 for t in tasks])
        view: Dict[str, Any] = {
            "space_id": space_id,
            "company_id": sp["company_id"],
            "name": sp["name"],
            "intro": self._intro(space_id),
            "owner": sp["owner"],
            "created_at": sp["created_at"],
            "updated_at": updated,
            "source": "company_space",
            "legacy": False,
        }
        if detail:
            view["members"] = members
            view["tasks"] = [self._public_task(t) for t in tasks]
        else:
            view["member_count"] = len(members)
            view["task_count"] = len(tasks)
        return view

    @staticmethod
    def _legacy_view(space: Dict[str, Any], *, detail: bool) -> Dict[str, Any]:
        view = {
            "space_id": space["space_id"],
            "company_id": "",
            "name": space["name"],
            "intro": space.get("intro") or "",
            "owner": space["owner"],
            "created_at": space["created_at"],
            "updated_at": space["updated_at"],
            "source": "legacy",
            "legacy": True,
        }
        if detail:
            view["members"] = space.get("members") or []
            view["tasks"] = space.get("tasks") or []
        else:
            view["member_count"] = space.get("member_count", 0)
            view["task_count"] = space.get("task_count", 0)
        return view

    # ---------------------------------------------------------- 解析
    def _resolve_auth_id(self, space_id: str) -> Optional[str]:
        """权威 id 直通；legacy id 已映射则别名解析；否则 None。"""
        space_id = space_id_or_none(space_id)
        if not space_id:
            return None
        if self.auth.get_space(space_id):
            return space_id
        mapped = self.auth.get_legacy_map(space_id)
        return mapped["space_id"] if mapped else None

    def is_legacy_unmapped(self, space_id: str) -> bool:
        space_id = space_id_or_none(space_id)
        return (bool(space_id) and self.legacy is not None
                and self._resolve_auth_id(space_id) is None
                and self.legacy.get_space(space_id) is not None)

    # ---------------------------------------------------------- 读
    def list_spaces(self, principals: Collection[str]) -> List[Dict[str, Any]]:
        principals = sorted(principals_or_empty(principals))
        items = [self._view(sp, detail=False)
                 for sp in self.auth.list_spaces(principals)]
        if self.legacy is not None:
            mapped = {m["legacy_space_id"]
                      for m in self.auth.list_legacy_maps()}
            served_legacy = False
            for space in self.legacy.list_spaces(principals):
                if space["space_id"] not in mapped:
                    items.append(self._legacy_view(space, detail=False))
                    served_legacy = True
            if served_legacy:
                self._observe_legacy("list_legacy")
        items.sort(key=lambda s: s["created_at"], reverse=True)
        return items

    def get_space(self, space_id: str,
                  principals: Collection[str]) -> Optional[Dict[str, Any]]:
        space_id = space_id_or_none(space_id)
        if not space_id:
            return None
        principals = sorted(principals_or_empty(principals))
        auth_id = self._resolve_auth_id(space_id)
        if auth_id is not None:
            sp = self.auth.get_space(auth_id, principals)
            if sp is None:
                return None
            view = self._view(sp, detail=True)
            if auth_id != space_id:
                view["legacy_space_id"] = space_id
                self._observe_legacy("alias_resolved")
            return view
        if self.legacy is not None:
            space = self.legacy.get_space(space_id, principals=principals)
            if space is not None:
                self._observe_legacy("get_legacy")
                return self._legacy_view(space, detail=True)
        return None

    # ---------------------------------------------------------- 写（权威）
    def _require_auth(self, space_id: str) -> str:
        judged = space_id_or_none(space_id)
        auth_id = self._resolve_auth_id(judged) if judged else None
        if auth_id is None:
            if judged and self.is_legacy_unmapped(judged):
                self._observe_legacy("write_rejected_legacy")
                raise LegacySpaceReadOnly(judged)
            raise LookupError(judged or "")
        return auth_id

    def create_space(self, owner: str, name: str,
                     intro: str = "") -> Dict[str, Any]:
        """建空间 = 建公司+唯一 Space+owner membership（同事务）。

        同 owner 同名抛 DuplicateCompanyName（权威同名语义，网关 409）。
        """
        intro = wall_intro_or_none(intro)
        if intro is None:
            raise ValueError("空间介绍不合法")
        company = self.auth.create_company(name, owner)
        if intro:
            self.auth.add_record(company["space_id"], INTRO_KIND, intro)
        view = self.get_space(company["space_id"], [owner])
        assert view is not None
        return view

    def delete_space(self, space_id: str,
                     principals: Collection[str]) -> bool:
        auth_id = self._require_auth(space_id)
        sp = self.auth.get_space(auth_id)
        if sp is None:
            return False
        try:
            return self.auth.delete_company(
                sp["company_id"], sorted(principals_or_empty(principals)))
        except IsolationError as exc:
            raise SpaceHasBots(str(exc)) from exc

    def add_member(self, space_id: str, principal: str,
                   role: str = "member") -> Optional[Dict[str, Any]]:
        role = parse_space_role(role) or ""
        if role not in LEGACY_SPACE_ASSIGNABLE_ROLES:
            raise ValueError("role 只能是 member 或 admin")
        auth_id = self._require_auth(space_id)
        existing = self.auth.get_membership(auth_id, principal)
        if existing is None:
            m = self.auth.add_member(auth_id, principal, role)
        elif existing["role"] == "owner":
            m = existing  # 不借兼容面降级 owner（收紧，不放宽）
        else:
            m = self.auth.set_member_role(auth_id, principal, role)
        return {"space_id": auth_id, "principal": m["principal_id"],
                "role": m["role"], "joined_at": m["created_at"]}

    def remove_member(self, space_id: str, principal: str) -> bool:
        auth_id = self._require_auth(space_id)
        sp = self.auth.get_space(auth_id)
        from ..common.principal_names import normalize_principal
        if sp is not None and normalize_principal(sp["owner"]) == \
                normalize_principal(principal):
            return False
        try:
            return self.auth.remove_member(auth_id, principal)
        except IsolationError:
            return False

    def add_task(self, space_id: str, title: str, created_by: str,
                 assignee: str = "") -> Optional[Dict[str, Any]]:
        title = wall_title_or_none(title)
        if title is None:
            raise ValueError("任务标题不能为空")
        assignee = wall_person_or_none(assignee)
        created_by = wall_person_or_none(created_by)
        if assignee is None or not created_by:
            raise ValueError("任务负责人/创建人不合法")
        auth_id = self._require_auth(space_id)
        now = time.time()
        item = {
            "item_id": f"stask-{uuid.uuid4().hex[:12]}",
            "space_id": auth_id, "title": title, "status": "todo",
            "assignee": assignee,
            "created_by": created_by, "created_at": now, "updated_at": now,
        }
        self.auth.add_record(auth_id, TASK_KIND, json.dumps(item))
        return item

    def _find_task(self, auth_id: str,
                   item_id: str) -> Optional[Dict[str, Any]]:
        for item in self._tasks(auth_id):
            if item.get("item_id") == item_id:
                return item
        return None

    def get_task(self, item_id: str,
                 space_id: str) -> Optional[Dict[str, Any]]:
        auth_id = self._resolve_auth_id(space_id)
        if auth_id is None:
            return None
        item = self._find_task(auth_id, item_id)
        return self._public_task(item) if item else None

    def update_task(self, item_id: str, space_id: str,
                    **fields: Any) -> Optional[Dict[str, Any]]:
        auth_id = self._require_auth(space_id)
        item = self._find_task(auth_id, item_id)
        if item is None:
            return None
        if "title" in fields:
            title = wall_title_or_none(fields["title"])
            if title is None:
                raise ValueError("任务标题不能为空")
            item["title"] = title
        if "status" in fields:
            status = wall_status_or_none(fields["status"])
            if status is None:
                raise ValueError(
                    f"任务状态只能是 {', '.join(SPACE_TASK_STATUSES)}")
            item["status"] = status
        if "assignee" in fields:
            assignee = wall_person_or_none(fields["assignee"])
            if assignee is None:
                raise ValueError("任务负责人不合法")
            item["assignee"] = assignee
        item["updated_at"] = time.time()
        record_ids = item.pop("_record_ids")
        item.pop("_record_id", None)
        updated = False
        for record_id in record_ids:
            updated = self.auth.update_record_payload(
                record_id, auth_id, json.dumps(item)) or updated
        if not updated:
            return None
        return self._public_task(item)

    def delete_task(self, item_id: str, space_id: str) -> bool:
        auth_id = self._require_auth(space_id)
        item = self._find_task(auth_id, item_id)
        if item is None:
            return False
        deleted = False
        for record_id in item["_record_ids"]:
            deleted = self.auth.delete_record(
                record_id, auth_id) or deleted
        return deleted


# -------------------------------------------------------------- 回填迁移
def _legacy_rows(legacy_path: str) -> List[Dict[str, Any]]:
    """只读读 legacy 库全部空间/成员/任务；库或表不存在返回 []，
    绝不为迁移副作用建库。"""
    if not isinstance(legacy_path, str) or not legacy_path \
            or not os.path.isfile(legacy_path):
        return []
    conn = connect_sqlite_readonly(legacy_path, row_factory=True)
    try:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if "spaces" not in tables:
            return []
        spaces = [dict(r) for r in conn.execute(
            "SELECT * FROM spaces ORDER BY created_at")]
        for space in spaces:
            space["members"] = [dict(r) for r in conn.execute(
                "SELECT * FROM space_members WHERE space_id=? "
                "ORDER BY joined_at", (space["space_id"],))] \
                if "space_members" in tables else []
            space["tasks"] = [dict(r) for r in conn.execute(
                "SELECT * FROM space_tasks WHERE space_id=? "
                "ORDER BY created_at", (space["space_id"],))] \
                if "space_tasks" in tables else []
        return spaces
    finally:
        conn.close()


def migrate_legacy_spaces(auth: CompanySpaceStore, legacy_path: str,
                          *, dry_run: bool = False) -> Dict[str, Any]:
    """legacy 协作空间 -> 权威 Space 回填（幂等，可重跑）。

    每空间：无映射则 create_company(owner, name) 并立即落
    legacy_space_map（崩溃重跑不重复建公司），再对账补成员/任务墙/
    介绍（已存在跳过）。同 owner 同名冲突时新公司名加 legacy 后缀
    并在报告 renamed 明示，不静默合并两空间。legacy 库只读不改。
    """
    # space-check: only real True is a dry run ("false" migrates).
    dry_run = dry_run is True
    report: Dict[str, Any] = {
        "dry_run": dry_run, "legacy_total": 0, "created": 0,
        "already_mapped": 0, "members_copied": 0, "tasks_copied": 0,
        "renamed": [], "mappings": [],
    }
    rows = _legacy_rows(legacy_path)
    report["legacy_total"] = len(rows)
    for space in rows:
        legacy_id = space_id_or_none(space.get("space_id"))
        if legacy_id is None or legacy_id != space.get("space_id"):
            report["spaces_skipped_invalid_id"] = \
                report.get("spaces_skipped_invalid_id", 0) + 1
            continue
        mapped = auth.get_legacy_map(legacy_id)
        if mapped:
            report["already_mapped"] += 1
            auth_id, company_id = mapped["space_id"], mapped["company_id"]
        elif dry_run:
            report["created"] += 1
            report["mappings"].append(
                {"legacy_space_id": legacy_id, "space_id": None,
                 "company_id": None})
            continue
        else:
            from ..common.owner_value import owner_principal_or_none
            if space_name_or_none(space.get("name")) is None:
                # 一行垃圾 legacy 名不拖垮整批迁移，计数明示跳过。
                report["spaces_skipped_invalid_name"] = \
                    report.get("spaces_skipped_invalid_name", 0) + 1
                continue
            if owner_principal_or_none(space.get("owner")) is None:
                # legacy 坏 owner（空/保留名）：计数明示跳过，不建
                # 无主公司、不拖垮整批迁移（owner-check 2026-12-26）。
                report["spaces_skipped_invalid_owner"] = \
                    report.get("spaces_skipped_invalid_owner", 0) + 1
                continue
            judged_name = space_name_or_none(space.get("name"))
            try:
                company = auth.create_company(judged_name, space["owner"])
            except DuplicateCompanyName:
                # ci55: parenthesised suffix is a wrapped
                # spelling the name judge refuses, so the
                # rename retry died with "name required".
                suffix = f" - {legacy_id[-6:]}"
                new_name = judged_name[:256 - len(suffix)] + suffix
                company = auth.create_company(new_name, space["owner"])
                report["renamed"].append(
                    {"legacy_space_id": legacy_id, "from": judged_name,
                     "to": new_name})
            auth_id, company_id = company["space_id"], company["company_id"]
            auth.put_legacy_map(legacy_id, auth_id, company_id)
            report["created"] += 1
        report["mappings"].append(
            {"legacy_space_id": legacy_id, "space_id": auth_id,
             "company_id": company_id})
        if dry_run:
            continue
        # 对账补齐（重跑幂等：已有成员/任务/介绍跳过）。
        for member in space["members"]:
            from ..common.principal_names import principal_or_none
            principal = principal_or_none(member.get("principal"))
            if principal is None:
                # role: 保留名/坏 principal 不回填进权威 membership
                # （Casbin 命名空间碰撞 P1）；计数明示，不静默丢、
                # 不拖垮整批迁移。
                report["members_skipped_reserved"] = \
                    report.get("members_skipped_reserved", 0) + 1
                continue
            if auth.get_membership(auth_id, principal) is None:
                role = member["role"] if member["role"] in \
                    SPACE_WRITE_ROLES else "member"
                auth.add_member(auth_id, principal, role)
                report["members_copied"] += 1
        existing_tasks = {t.get("item_id") for t in
                          ConvergedSpaces(auth)._tasks(auth_id)}
        for task in space["tasks"]:
            if task["item_id"] in existing_tasks:
                continue
            item = wall_task_out(
                {k: task.get(k) for k in (
                    "item_id", "title", "status", "assignee",
                    "created_by", "created_at", "updated_at")},
                space_id=auth_id, record_id="")
            if item is None or not item["title"]:
                report["tasks_skipped_invalid"] = \
                    report.get("tasks_skipped_invalid", 0) + 1
                continue
            item.pop("_record_id", None)
            auth.add_record(auth_id, TASK_KIND, json.dumps(item))
            report["tasks_copied"] += 1
        intro = wall_intro_out(space.get("intro"))
        if intro and not ConvergedSpaces(auth)._intro(auth_id):
            auth.add_record(auth_id, INTRO_KIND, intro)
    return report


__all__ = ["ConvergedSpaces", "LegacySpaceReadOnly", "SpaceHasBots",
           "converge_enabled", "migrate_legacy_spaces"]
