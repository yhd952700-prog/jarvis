"""身份映射只读 Adapter（UI/UX 2.0 第 1 步补充决议）。

背景：系统里同时存在三套「AI 员工」身份——

1. **workbench bots**（``src/workbench/store.py``，SQLite ``bots`` 表）：
   UI/UX 2.0 的**权威**身份。员工列表、组织图、聊天会话
   （``workbench-{bot_id}``）都以它为准，新建/改名/删除只写这里。
2. **employees**（``src/ai/employee_store.py``，JSON
   ``jarvis_employees.json``，按名字键控，另有稳定 ``employee_id``）：
   旧 AI Employee 体系，``/v1/employees/*`` 与名册在读。
3. **team members**（``src/team/store.py``，SQLite ``team_members``
   表，``member_id`` 主键 + ``owner`` + ``kind``）：旧小队成员体系，
   ``src/gateway/team.py`` 的成员接口在读。

取消多头写入（本模块的立场，也是补充决议的口径）：

- 新身份**只写 workbench bots** 一处；employees / team members
  不再作为新员工的写入目标，不做双写、不同步回写。
- 旧两套只**只读保留**：旧 ID 原样保留在映射表里供历史数据
  （任务、记忆、预算等按旧 ID/旧名关联的记录）对照查询，
  本模块**绝不写旧库**——不调用任何 save/create/update/delete，
  只调用各 store 的只读列举口。
- 映射是**对照表**不是合并：同名不等于同一人。匹配只按
  「旧 ID 与 Bot id 完全相等」或「同 owner + 规范化同名」
  两条确定性规则；对不上、一个旧身份对多个 Bot、多条旧记录
  挤同一个 Bot、ID 对上但名字对不上等，一律标 ``conflict``
  交人裁决，绝不自动合并、绝不猜。

输出 ``build_identity_mapping`` / ``collect_identity_mapping``
返回同一结构（纯 dict，可直接 JSON 序列化）::

    {
      "authoritative_source": "workbench_bots",
      "read_only": True,
      "write_policy": "...取消多头写入说明...",
      "entries": [
        {
          "canonical_id": Bot id 或 None（无权威对应）,
          "canonical_source": "workbench_bots" 或 None,
          "display_name": 展示名,
          "owner": 归属账号（未知为空串）,
          "match_key": "owner|规范化名字"（匹配键，可复算）,
          "match_status": "matched" | "workbench_only"
                          | "legacy_only" | "conflict",
          "conflict": bool,
          "conflicts": [冲突代码, ...],
          "candidate_canonical_ids": [歧义时的候选 Bot id, ...],
          "sources": {
            "workbench": Bot 记录摘要或 None,
            "employees": [旧员工记录摘要, ...],
            "team_members": [旧成员记录摘要, ...],
          },
          "legacy_ids": {"employees": [...], "team_members": [...]},
        }, ...
      ],
      "summary": {各状态计数与三套总数},
    }

旧 ID 保留口径：employees 以 ``employee_id`` 为旧 ID（老数据
没有时退回名字键，与 ``Employee.stable_id()`` 同口径，名字键
另存 ``legacy_name_key``）；team members 以 ``member_id`` 为
旧 ID。摘要只带身份字段（id/名字/owner/状态类），不带密钥、
提示词等无关内容。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List, Sequence

from src.common.identity_value import (
    identity_rows_or_empty,
    identity_text_or_empty,
    principals_or_empty,
)

_log = logging.getLogger(__name__)

#: 三套身份的来源标识（输出里原样出现，前端/审计据此区分）。
SOURCE_WORKBENCH = "workbench_bots"
SOURCE_EMPLOYEES = "employees"
SOURCE_TEAM_MEMBERS = "team_members"

#: 取消多头写入说明：随映射表一起输出，调用方展示/留档时不丢口径。
WRITE_POLICY = (
    "取消多头写入：workbench bots 是唯一权威身份，新建/修改只写它；"
    "employees 与 team members 只读保留旧 ID 供历史对照，"
    "不双写、不回写、不自动合并；冲突项标 conflict 交人裁决。"
)


def _text(value: Any) -> str:
    # Container/bool/int fields read empty, never str()-ify into
    # a repr identity that matches a real record (identity-check-b).
    return identity_text_or_empty(value)


def _field_text(record: Any, *keys: str) -> str:
    """First valid identity text among candidate fields, else ""."""
    for key in keys:
        judged = _text(_get(record, key))
        if judged:
            return judged
    return ""


def _norm_name(value: Any) -> str:
    """名字规范化（匹配键用）：去首尾空白、内部空白折叠、casefold。"""
    return " ".join(_text(value).split()).casefold()


def _match_key(owner: str, name: str) -> str:
    return f"{_text(owner)}|{_norm_name(name)}"


def _get(record: Any, *keys: str) -> Any:
    """从 dict 或对象上按候选键名取值（旧两套字段名不统一）。"""
    for key in keys:
        # Exact dict only: evil subclass hooks never run (e).
        if type(record) is dict:
            value = dict.get(record, key)
        elif isinstance(record, dict):
            continue
        else:
            try:
                value = getattr(record, key, None)
            except Exception:
                continue
        if value not in (None, ""):
            return value
    return ""


def _bot_summary(bot: Any) -> Dict[str, Any]:
    return {
        "id": _field_text(bot, "id", "bot_id"),
        "name": _field_text(bot, "name"),
        "owner": _field_text(bot, "owner", "owner_principal"),
        "department": _field_text(bot, "department"),
        "parent_agent_id": _field_text(bot, "parent_agent_id"),
    }


def _employee_summary(record: Any) -> Dict[str, Any]:
    name = _field_text(record, "name")
    employee_id = _field_text(record, "employee_id", "id")
    return {
        # 旧 ID 保留：有稳定 employee_id 用它，老数据退回名字键
        # （与 Employee.stable_id() 同口径）。
        "id": employee_id or name,
        "employee_id": employee_id,
        "legacy_name_key": name,
        "name": name,
        "owner": _field_text(
            record, "owner_account_id", "owner", "owner_principal"
        ),
        "employment_status": _field_text(record, "employment_status"),
        "role_description": _field_text(record, "role_description"),
    }


def _team_member_summary(record: Any) -> Dict[str, Any]:
    return {
        "id": _field_text(record, "member_id", "id"),
        "name": _field_text(record, "name", "display_name"),
        "owner": _field_text(record, "owner", "owner_principal"),
        "kind": _field_text(record, "kind", "role"),
        # Only a real bool rides out; "false"/garbage reads None.
        "active": (
            _get(record, "active")
            if isinstance(_get(record, "active"), bool) else None
        ),
    }


def _owner_compatible(legacy_owner: str, bot_owner: str) -> bool:
    """同 owner 才按名字匹配；旧记录 owner 未知（空）时不因 owner 否决。

    老 employees 数据可能没有 owner_account_id——那时名字是唯一
    线索，允许匹配但歧义（同名多 Bot）仍标 conflict。
    """
    return not legacy_owner or not bot_owner or legacy_owner == bot_owner


def build_identity_mapping(
    bots: Iterable[Any] = (),
    employees: Iterable[Any] = (),
    team_members: Iterable[Any] = (),
) -> Dict[str, Any]:
    """三套身份记录 → 映射表（纯函数，不读库、不写任何地方）。

    ``bots`` / ``employees`` / ``team_members`` 接受 dict 或带
    同名字段的对象（Employee 实例等）。匹配规则见模块 docstring。
    """
    bot_rows = [_bot_summary(bot) for bot in identity_rows_or_empty(bots)]
    bot_rows = [row for row in bot_rows if row["id"]]
    legacy_rows: List[Dict[str, Any]] = []
    for record in identity_rows_or_empty(employees):
        summary = _employee_summary(record)
        if summary["id"] or summary["name"]:
            summary["_source"] = SOURCE_EMPLOYEES
            legacy_rows.append(summary)
    for record in identity_rows_or_empty(team_members):
        summary = _team_member_summary(record)
        if summary["id"] or summary["name"]:
            summary["_source"] = SOURCE_TEAM_MEMBERS
            legacy_rows.append(summary)

    entries: List[Dict[str, Any]] = []
    by_bot_id: Dict[str, Dict[str, Any]] = {}
    for bot in bot_rows:
        entry: Dict[str, Any] = {
            "canonical_id": bot["id"],
            "canonical_source": SOURCE_WORKBENCH,
            "display_name": bot["name"],
            "owner": bot["owner"],
            "match_key": _match_key(bot["owner"], bot["name"]),
            "match_status": "workbench_only",
            "conflict": False,
            "conflicts": [],
            "candidate_canonical_ids": [],
            "sources": {
                "workbench": bot,
                "employees": [],
                "team_members": [],
            },
            "legacy_ids": {"employees": [], "team_members": []},
        }
        entries.append(entry)
        by_bot_id[bot["id"]] = entry

    # 重复 canonical id：同一 id 两条权威记录是冲突，不静默覆盖。
    id_groups: Dict[str, List[Dict[str, Any]]] = {}
    for entry in entries:
        id_groups.setdefault(entry["canonical_id"], []).append(entry)
    for group in id_groups.values():
        if len(group) > 1:
            for entry in group:
                entry["conflicts"].append("duplicate_workbench_id")

    # 同 owner 同名多 Bot：名字匹配天然歧义，先在 Bot 条目上标记。
    name_groups: Dict[str, List[Dict[str, Any]]] = {}
    for entry in entries:
        name_groups.setdefault(entry["match_key"], []).append(entry)
    for group in name_groups.values():
        if len(group) > 1:
            for entry in group:
                entry["conflicts"].append("duplicate_workbench_name")

    legacy_only: Dict[str, Dict[str, Any]] = {}

    def _legacy_entry(row: Dict[str, Any]) -> Dict[str, Any]:
        """无权威对应的旧身份条目；同 owner 同名的两套旧记录并一行。"""
        key = _match_key(row["owner"], row["name"])
        entry = legacy_only.get(key)
        if entry is None:
            entry = {
                "canonical_id": None,
                "canonical_source": None,
                "display_name": row["name"],
                "owner": row["owner"],
                "match_key": key,
                "match_status": "legacy_only",
                "conflict": False,
                "conflicts": [],
                "candidate_canonical_ids": [],
                "sources": {
                    "workbench": None,
                    "employees": [],
                    "team_members": [],
                },
                "legacy_ids": {"employees": [], "team_members": []},
            }
            legacy_only[key] = entry
            entries.append(entry)
        return entry

    for row in legacy_rows:
        source = row.pop("_source")
        # 规则 1：旧 ID 与 Bot id 完全相等（最强匹配）。
        candidates: List[Dict[str, Any]] = []
        matched_by = ""
        if row["id"] and row["id"] in by_bot_id:
            candidates = [by_bot_id[row["id"]]]
            matched_by = "id"
        else:
            # 规则 2：同 owner（或旧 owner 未知）+ 规范化同名。
            candidates = [
                entry
                for entry in entries
                if entry["canonical_id"] is not None
                and _norm_name(row["name"])
                and _norm_name(entry["display_name"]) == _norm_name(row["name"])
                and _owner_compatible(row["owner"], entry["owner"])
            ]
            matched_by = "name" if candidates else ""

        if len(candidates) == 1:
            entry = candidates[0]
            entry["sources"][source].append(row)
            entry["legacy_ids"][source].append(row["id"])
            if matched_by == "id" and _norm_name(row["name"]) != _norm_name(
                entry["display_name"]
            ):
                # ID 对上、名字对不上：仍按 ID 归到该 Bot，但标冲突
                # （可能是改名未同步，也可能是 ID 被复用）。
                entry["conflicts"].append("id_name_mismatch")
            if (
                row["owner"]
                and entry["owner"]
                and row["owner"] != entry["owner"]
            ):
                entry["conflicts"].append("owner_mismatch")
        elif len(candidates) > 1:
            entry = _legacy_entry(row)
            entry["sources"][source].append(row)
            entry["legacy_ids"][source].append(row["id"])
            entry["conflicts"].append("ambiguous_name_match")
            for candidate in candidates:
                if candidate["canonical_id"] not in entry[
                    "candidate_canonical_ids"
                ]:
                    entry["candidate_canonical_ids"].append(
                        candidate["canonical_id"]
                    )
        else:
            # 同名但 owner 不同：不是同一个人，标 owner_mismatch
            # 提醒对照者别按名字误认。
            same_name_other_owner = bool(_norm_name(row["name"])) and any(
                entry["canonical_id"] is not None
                and _norm_name(entry["display_name"]) == _norm_name(row["name"])
                for entry in entries
            )
            entry = _legacy_entry(row)
            entry["sources"][source].append(row)
            entry["legacy_ids"][source].append(row["id"])
            if same_name_other_owner:
                entry["conflicts"].append("owner_mismatch")

    for entry in entries:
        # 同一套旧体系里多条记录挤到同一个条目：冲突（旧库内部
        # 就有重名/重复，不自动挑一条当正身）。
        for source in (SOURCE_EMPLOYEES, SOURCE_TEAM_MEMBERS):
            if len(entry["sources"][source]) > 1:
                entry["conflicts"].append(f"multiple_{source}_records")
        entry["conflicts"] = sorted(set(entry["conflicts"]))
        entry["conflict"] = bool(entry["conflicts"])
        has_legacy = bool(
            entry["sources"][SOURCE_EMPLOYEES]
            or entry["sources"][SOURCE_TEAM_MEMBERS]
        )
        if entry["conflict"]:
            entry["match_status"] = "conflict"
        elif entry["canonical_id"] is not None and has_legacy:
            entry["match_status"] = "matched"
        elif entry["canonical_id"] is not None:
            entry["match_status"] = "workbench_only"
        else:
            entry["match_status"] = "legacy_only"

    entries.sort(
        key=lambda e: (
            e["canonical_id"] is None,
            e["match_key"],
            e["canonical_id"] or "",
        )
    )
    summary = {
        "workbench_bots": len(bot_rows),
        "employees": sum(
            1 for e in entries for _ in e["sources"][SOURCE_EMPLOYEES]
        ),
        "team_members": sum(
            1 for e in entries for _ in e["sources"][SOURCE_TEAM_MEMBERS]
        ),
        "entries": len(entries),
        "matched": sum(1 for e in entries if e["match_status"] == "matched"),
        "workbench_only": sum(
            1 for e in entries if e["match_status"] == "workbench_only"
        ),
        "legacy_only": sum(
            1 for e in entries if e["match_status"] == "legacy_only"
        ),
        "conflict": sum(1 for e in entries if e["match_status"] == "conflict"),
    }
    return {
        "authoritative_source": SOURCE_WORKBENCH,
        "read_only": True,
        "write_policy": WRITE_POLICY,
        "entries": entries,
        "summary": summary,
    }


# --------------------------------------------------------------------------- #
# 真实数据源只读汇总
# --------------------------------------------------------------------------- #


def _read_workbench_bots(
    principals: Sequence[str], store: Any = None
) -> List[Dict[str, Any]]:
    if store is None:
        from .store import get_workbench_store

        store = get_workbench_store()
    return list(store.list_bots(list(principals)))


def _read_employees(store: Any = None) -> List[Dict[str, Any]]:
    """只读 employees：优先读原始 JSON 文档（不构造 Employee、
    不触发记忆管理器），退回 load_many / list_employees 只读口。

    无论哪条路都不调用 save/create/remove——旧库零写入。
    """
    if store is None:
        from src.ai.employee_store import EmployeeStore

        store = EmployeeStore()
    load_store = getattr(store, "_load_store", None)
    if callable(load_store):
        document = load_store()
        if not isinstance(document, dict):
            return []
        employees_doc = document.get("employees")
        if not isinstance(employees_doc, dict):
            return []
        records = []
        for name, data in employees_doc.items():
            if isinstance(data, dict):
                record = dict(data)
                record.setdefault("name", name)
                records.append(record)
        return records
    load_many = getattr(store, "load_many", None)
    if callable(load_many):
        return list(load_many())
    list_employees = getattr(store, "list_employees", None)
    if callable(list_employees):
        return [{"name": name} for name in identity_rows_or_empty(
            list_employees()) if _text(name)]
    return []


def _read_team_members(
    principals: Sequence[str], store: Any = None
) -> List[Dict[str, Any]]:
    """只读 team members：按 owner 逐个 list_members（网关成员
    接口同数据源 ``src/team/store.py``），按 member_id 去重。"""
    if store is None:
        from src.team.store import get_squad_task_store

        store = get_squad_task_store()
    seen: Dict[str, Dict[str, Any]] = {}
    for principal in principals:
        for member in identity_rows_or_empty(
                store.list_members(principal)):
            member_id = _field_text(member, "member_id", "id")
            if member_id and member_id not in seen:
                seen[member_id] = member
    return list(seen.values())


def collect_identity_mapping(
    principals: Sequence[str],
    *,
    workbench_store: Any = None,
    employee_store: Any = None,
    team_store: Any = None,
) -> Dict[str, Any]:
    """从三套真实 store 只读汇总映射表。

    ``principals`` 是调用者可见的主体集合（与 workbench
    ``list_bots`` 同口径）：Bot 与 team members 只读这些主体
    名下的；employees 旧库无主体过滤口，全量读回后靠 owner
    字段在映射里区分（owner 不符标 conflict，不冒认）。

    任一旧数据源读失败只记日志、该套按空处理并在结果
    ``source_errors`` 里如实标注，绝不编造、绝不写旧库重试。
    """
    principals = principals_or_empty(principals)
    errors: Dict[str, str] = {}

    def _guarded(source: str, reader: Any) -> List[Any]:
        try:
            return reader()
        except Exception as exc:  # noqa: BLE001 - 只读汇总降级
            _log.warning("identity mapping: read %s failed", source, exc_info=True)
            errors[source] = f"{type(exc).__name__}: {exc}"
            return []

    bots = _guarded(
        SOURCE_WORKBENCH,
        lambda: _read_workbench_bots(principals, workbench_store),
    )
    employees = _guarded(
        SOURCE_EMPLOYEES, lambda: _read_employees(employee_store)
    )
    team_members = _guarded(
        SOURCE_TEAM_MEMBERS,
        lambda: _read_team_members(principals, team_store),
    )
    mapping = build_identity_mapping(bots, employees, team_members)
    if errors:
        mapping["source_errors"] = errors
    return mapping


__all__ = [
    "SOURCE_WORKBENCH",
    "SOURCE_EMPLOYEES",
    "SOURCE_TEAM_MEMBERS",
    "WRITE_POLICY",
    "build_identity_mapping",
    "collect_identity_mapping",
]
