"""员工 ↔ 技能的真实绑定表（``jarvis_skill_bindings.json``）。

为什么单独一张表
----------------
过去"这个技能被谁用"是拿员工 ``default_capabilities`` 与技能声明的能力求
交集**推导**出来的。推导会把"员工有 file_write 能力"误读成"他在用这个技能"，
既不能证明绑定关系，也无法记录是谁、什么时候绑的。

本模块提供真实的多对多绑定：每条记录 ``(employee, employee_id, skill_id, created_at,
created_by)``：``employee_id`` 是不可变 Agent ID（关联键），
``employee`` 是展示名兼容旧行；旧行无 employee_id 时按唯一名
回填（``backfill_employee_ids``，备份+可回滚）。读取失败时**不做空表假象**（``strict=True`` 直接抛错），因为
把"读不出来"当成"没人用"会误删正在被员工使用的技能。

存储约定与 ``SkillStore`` 一致：``resolve_store_path`` + 原子写 + 进程内写锁。

绑定判定唯一权威是 TS 核心
``sidecar/src/skill-binding-judgement.ts``（双引擎 298A
真移植，判定形态 Paperclip MIT validators，IPC
``skill.binding``，global_legacy 信封）：list_all dict
过滤+created_at 稳定排序、employees_for_skill 选取/去重/
排序、skills_for_employee 空门+行匹配（id 精确优先、旧行
按名兼容）+skill 去重、binding 首命中、bind 幂等命中与旧行
补 id 决定+employee_id/actor 截断、unbind 空门+全匹配移除、
remove_skill 清除计数、rename_employee 门+casefold 命中。
此前 Python 判定已删，本模块只做旧序探针适配，typed facts
进 IPC（等值/真值布尔、排序秩、去重编码、文本长度），
employee/skill/actor 原文不进 IPC 本地回填；name_clean
（name.clean 核心）/账本 IO/锁/uuid/时钟/身份回填与回滚
留 Python。核心不可用上抛 fail-closed，绝不本地编造判定。
收窄登记：网关有界 plain str 输入与 JSON 形账本行。怪癖
保：bind 先清 skill 后清员工、unbind 全匹配移除取末命中且
写盘丢非 dict 行、remove_skill 非 dict 行计入清除数、
rename 不动非 dict 行。
"""

from __future__ import annotations

import logging
import threading
import uuid
from typing import Any, Dict, List, Optional

from src._time import utc_now_iso_z as _now
from src.common.atomic_write import JsonDocumentStoreMixin
from src.common.data_paths import workspace_store_path
from src.common.name_clean import clean_required_name
from src.common.principal_names import principal_or_none

logger = logging.getLogger(__name__)

_PROCESS_WRITE_LOCK = threading.Lock()
_EMPLOYEE_LIMIT = 120
_ACTOR_LIMIT = 120


class SkillBindingError(RuntimeError):
    """绑定表读/写失败：调用方必须当成"本次操作没有落盘"。"""


class SkillBindingConflict(ValueError):
    """绑定请求本身不合法（例如员工不存在）。"""


def _clean_name(value: Any, label: str, limit: int) -> str:
    return clean_required_name(value, label=label, limit=limit,
                               error=SkillBindingConflict)


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.common.skill_value import binding_verdict_or_none
    from src.dual_engine.skill_binding_judgement import (
        GLOBAL_SPACE,
        SkillBindingContractError,
        judge,
    )

    # skill-check-b: verdict backfill was unjudged (indices
    # [-1] renamed the wrong employee, removed=999 faked,
    # empty="false" read empty). Only the exact TS shape
    # consistent with the staged facts passes; garbage fails
    # closed before any row is touched.
    verdict = binding_verdict_or_none(
        judge("skill_binding", GLOBAL_SPACE, params), params)
    if verdict is None:
        raise SkillBindingContractError(
            "skill binding core refused: malformed verdict")
    return verdict


def _codes(values: list[str]) -> list[int]:
    seen: dict[str, int] = {}
    out = []
    for value in values:
        out.append(seen.setdefault(value, len(seen)))
    return out


def _ranks(values: list[str]) -> list[int]:
    order = {value: rank for rank, value in
             enumerate(sorted(set(values)))}
    return [order[value] for value in values]


def _match_facts(rows: list[Any], employee: str,
                 employee_id: str) -> dict[str, Any]:
    """Probe row-match inputs in legacy order; only
    equality/truthiness facts cross IPC."""
    target_id = str(employee_id or "").strip().casefold()
    target = str(employee or "").strip().casefold()
    row_id_nonempty, id_eq, name_eq, row_id_eq_name = [], [], [], []
    for row in rows:
        if not isinstance(row, dict):
            row_id_nonempty.append(False)
            id_eq.append(False)
            name_eq.append(False)
            row_id_eq_name.append(False)
            continue
        row_id = str(row.get("employee_id") or "").strip().casefold()
        row_name = str(row.get("employee") or "").strip().casefold()
        row_id_nonempty.append(bool(row_id))
        id_eq.append(row_id == target_id)
        name_eq.append(row_name == target)
        row_id_eq_name.append(row_id == target)
    return {
        "target_id_nonempty": bool(target_id),
        "target_name_nonempty": bool(target),
        "row_id_nonempty": row_id_nonempty,
        "id_eq": id_eq,
        "name_eq": name_eq,
        "row_id_eq_name": row_id_eq_name,
    }


class SkillBindingStore(JsonDocumentStoreMixin):
    """绑定表读写。实例很轻，每个请求 new 一个即可。"""

    VERSION = 1
    _document_key = "bindings"
    _document_empty_value = list
    _document_label = "技能绑定表"
    _document_shape = "version/bindings"
    _document_error = SkillBindingError

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or self._default_store_path()
        self._lock = threading.RLock()

    @staticmethod
    def _default_store_path() -> str:
        return workspace_store_path("jarvis_skill_bindings.json")

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    def list_all(self) -> List[Dict[str, Any]]:
        document = self._load_document()
        rows = document["bindings"]
        verdict = _judge({
            "phase": "list_all",
            "is_dict": [isinstance(row, dict) for row in rows],
            "created_rank": _ranks([
                str(row.get("created_at") or "")
                if isinstance(row, dict) else ""
                for row in rows]),
        })
        return [rows[index] for index in verdict["indices"]]

    def employees_for_skill(self, skill_id: str) -> List[str]:
        rows = self.list_all()
        names = [str(row.get("employee") or "").strip()
                 for row in rows]
        verdict = _judge({
            "phase": "employees_for_skill",
            "skill_eq": [
                str(row.get("skill_id") or "") == skill_id
                for row in rows],
            "name_nonempty": [bool(name) for name in names],
            "name_code": _codes(names),
            "name_rank": _ranks(names),
        })
        return [names[index] for index in verdict["indices"]]

    def skills_for_employee(
        self, employee: str, employee_id: str = ""
    ) -> List[str]:
        gate = _judge({
            "phase": "target_gate",
            "target_name_nonempty": bool(
                str(employee or "").strip()),
            "target_id_nonempty": bool(
                str(employee_id or "").strip()),
        })
        if gate.get("empty"):
            return []
        rows = self.list_all()
        skills = [str(row.get("skill_id") or "").strip()
                  for row in rows]
        verdict = _judge({
            "phase": "skills_for_employee",
            **_match_facts(rows, employee, employee_id),
            "skill_nonempty": [bool(skill) for skill in skills],
            "skill_code": _codes(skills),
        })
        return [skills[index] for index in verdict["indices"]]

    def binding(
        self, skill_id: str, employee: str, employee_id: str = ""
    ) -> Optional[Dict[str, Any]]:
        rows = self.list_all()
        verdict = _judge({
            "phase": "binding",
            "skill_eq": [
                str(row.get("skill_id") or "") == skill_id
                for row in rows],
            **_match_facts(rows, employee, employee_id),
        })
        index = int(verdict["index"])
        return rows[index] if index >= 0 else None

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #
    def bind(
        self,
        *,
        skill_id: str,
        employee: Any,
        actor: str = "",
        employee_id: str = "",
    ) -> Dict[str, Any]:
        """幂等绑定：已存在时原样返回旧记录（不改 created_at/created_by）。

        新写入带 ``employee_id``（不可变 Agent ID）；命中无 id 的
        旧行时顺手把 id 补上（存量收敛，不改创建时间）。
        """
        clean_skill = _clean_name(skill_id, "技能 id", 128)
        clean_employee = _clean_name(employee, "员工名", _EMPLOYEE_LIMIT)
        raw_id = str(employee_id or "").strip()
        # Actor is a principal: container/role:/newline shapes
        # read empty (-> gate actor_unknown), human: spelling
        # canonicalises; never str() repr into created_by
        # (principal-check-e).
        raw_actor = principal_or_none(actor) or ""
        gate = _judge({
            "phase": "bind_gate",
            "employee_id_length": len(raw_id),
            "actor_length": len(raw_actor),
        })
        clean_employee_id = raw_id[:int(gate["employee_id_keep"])]
        clean_actor = raw_actor[:int(gate["actor_keep"])]
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                rows = document["bindings"]
                verdict = _judge({
                    "phase": "bind_match",
                    "is_dict": [isinstance(row, dict) for row in rows],
                    "skill_eq": [
                        isinstance(row, dict)
                        and str(row.get("skill_id") or "")
                        == clean_skill
                        for row in rows],
                    **_match_facts(
                        rows, clean_employee, clean_employee_id),
                    "row_id_empty": [
                        isinstance(row, dict)
                        and not str(
                            row.get("employee_id") or "").strip()
                        for row in rows],
                    "clean_id_nonempty": bool(clean_employee_id),
                })
                index = int(verdict["index"])
                if index >= 0:
                    row = rows[index]
                    if verdict.get("backfill_id"):
                        row["employee_id"] = clean_employee_id
                        row["updated_at"] = _now()
                        self._write_document(document)
                    return dict(row)
                record = {
                    "id": f"bind_{uuid.uuid4().hex[:12]}",
                    "skill_id": clean_skill,
                    "employee": clean_employee,
                    "employee_id": clean_employee_id,
                    "created_at": _now(),
                    "created_by": (
                        "unknown" if gate.get("actor_unknown")
                        else clean_actor),
                }
                document["bindings"].append(record)
                self._write_document(document)
                return dict(record)

    def unbind(
        self, *, skill_id: str, employee: str, employee_id: str = ""
    ) -> Optional[Dict[str, Any]]:
        gate = _judge({
            "phase": "target_gate",
            "target_name_nonempty": bool(
                str(employee or "").strip()),
            "target_id_nonempty": bool(
                str(employee_id or "").strip()),
        })
        if gate.get("empty"):
            return None
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                rows = document["bindings"]
                verdict = _judge({
                    "phase": "unbind",
                    "is_dict": [isinstance(row, dict) for row in rows],
                    "skill_eq": [
                        isinstance(row, dict)
                        and str(row.get("skill_id") or "") == skill_id
                        for row in rows],
                    **_match_facts(rows, employee, employee_id),
                })
                if verdict.get("action") == "empty":
                    return None
                removed_index = int(verdict["removed"])
                if removed_index < 0:
                    return None
                removed = dict(rows[removed_index])
                document["bindings"] = [
                    rows[index] for index in verdict["keep"]]
                self._write_document(document)
                return removed

    def remove_employee_bindings(
        self, employee: str, employee_id: str = ""
    ) -> int:
        """员工被删除时清掉他的全部技能绑定，返回清掉的条数。

        不清的后果：同名重建的新员工会继承旧员工的技能（权限残留）。
        复用既有判定面（skills_for_employee + unbind 逐条），不造
        第二判定；id 命中优先口径与 unbind 一致。
        """
        removed = 0
        for skill_id in self.skills_for_employee(employee, employee_id):
            if self.unbind(
                skill_id=skill_id, employee=employee,
                employee_id=employee_id,
            ) is not None:
                removed += 1
        return removed

    def remove_skill(self, skill_id: str) -> int:
        """技能被删除时清掉它的全部绑定，返回清掉的条数。"""
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                rows = document["bindings"]
                verdict = _judge({
                    "phase": "remove_skill",
                    "is_dict": [isinstance(row, dict) for row in rows],
                    "skill_eq": [
                        isinstance(row, dict)
                        and str(row.get("skill_id") or "") == skill_id
                        for row in rows],
                })
                removed = int(verdict["removed"])
                if removed:
                    document["bindings"] = [
                        rows[index] for index in verdict["keep"]]
                    self._write_document(document)
                return removed

    def rename_employee(self, old_name: str, new_name: str) -> int:
        """员工改名后同步绑定，避免绑定指向一个不存在的名字。"""
        old = str(old_name or "").strip()
        new = str(new_name or "").strip()
        gate = _judge({
            "phase": "rename_gate",
            "old_nonempty": bool(old),
            "new_nonempty": bool(new),
            "old_eq_new": old == new,
        })
        if not gate.get("proceed"):
            return 0
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                rows = document["bindings"]
                verdict = _judge({
                    "phase": "rename",
                    "old_nonempty": bool(old),
                    "new_nonempty": bool(new),
                    "old_eq_new": old == new,
                    "is_dict": [isinstance(row, dict) for row in rows],
                    "name_eq": [
                        isinstance(row, dict)
                        and str(row.get("employee") or "")
                        .strip().casefold() == old.casefold()
                        for row in rows],
                })
                indices = verdict["indices"]
                for index in indices:
                    rows[index]["employee"] = new
                    rows[index]["updated_at"] = _now()
                if indices:
                    self._write_document(document)
                return len(indices)

    # ------------------------------------------------------------------ #
    # 身份回填 / 回滚（身份面，留 Python）
    # ------------------------------------------------------------------ #

    def backfill_employee_ids(self, *, bots=(), employees=()) -> Dict[str, Any]:
        """存量绑定行补 employee_id：唯一名解析才补，重名/无此人跳过。

        改前整文件备份，返回含 ``backup_path``；回滚用
        :meth:`rollback_employee_id_backfill`。幂等。
        """
        from src.workbench.agent_identity import backup_file, canonical_agent_id

        bots = list(bots or ())
        employees = list(employees or ())
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                result: Dict[str, Any] = {
                    "backup_path": None,
                    "updated": 0,
                    "skipped_ambiguous": 0,
                    "skipped_unknown": 0,
                }
                for row in document["bindings"]:
                    if not isinstance(row, dict):
                        continue
                    if str(row.get("employee_id") or "").strip():
                        continue
                    resolution = canonical_agent_id(
                        row.get("employee"), bots=bots, employees=employees
                    )
                    if resolution.ambiguous:
                        result["skipped_ambiguous"] += 1
                        continue
                    if not resolution.agent_id:
                        result["skipped_unknown"] += 1
                        continue
                    row["employee_id"] = resolution.agent_id
                    row["updated_at"] = _now()
                    result["updated"] += 1
                if result["updated"]:
                    # 有变更才备份（启动迁移每轮调用不产生备份垃圾）。
                    result["backup_path"] = backup_file(self.path)
                    self._write_document(document)
                return result

    def rollback_employee_id_backfill(self, backup_path: str) -> None:
        """回滚绑定回填：整文件恢复备份（备份保留不删）。"""
        from src.workbench.agent_identity import rollback_file

        with _PROCESS_WRITE_LOCK:
            with self._lock:
                rollback_file(self.path, backup_path)
