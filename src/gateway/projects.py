"""Projects 产品面 —— 把"目标/任务"组织成真实可管理的项目容器。

为什么要有这个模块
------------------
内核审计（KERNEL-PRODUCT-CAPABILITY.md §19/§23）把 "Projects" 列为 Top-3 #1 产品缺口：
JARVIS 能下目标、AI 员工能跑任务，但**没有任何"项目"概念把这些目标归类、归属、呈现给
人类**。一个声称"AI OS"却连"我的项目"都没有的产品，谈不上可组织、可管理、可交付。

这里补齐的正是那一层：
* 项目是人类主权创建的（挂人类令牌门禁，绝不匿名建项目），并按
  `owner_account_id` 做归属隔离：主账号可读整棵子树，成员只读/删自己的；
  越权一律中性 404（与"资源不存在或无权访问"同文案）；
* 目标在创建时可挂到某个项目（project_id），真实落盘到两处：
  - 目标的执行记录（AIStateManager._goals）写入 project_id；
  - 项目的 goal_ids 列表（ProjectStore）追加该 goal_id；
* 读取面如实返回项目下的真实目标摘要（state / 任务计数），没有目标就返回 count=0、
  goals=[]，绝不伪装成"有进展"。

诚实边界
--------
* 本模块只做"项目容器 + 目标归类"，不发明任何执行能力；目标的真实执行仍由
  src/gateway/ai_management.py 的执行内核负责。
* 项目元数据存储为受 JARVIS_WORKSPACE_ROOT 约束的 JSON（与 _goals 同源），fail-closed。
"""

from __future__ import annotations

import copy
import json
import logging
import os
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from ..common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from ..common.data_paths import workspace_store_path
from ..common.singleton import SingletonMixin
from ..common.input_guard import validate_description_field, validate_name_field
from ..common.restore_value import judged_restore_id as _judged_project_id
from ..kernels.identity import _accounts
from .account_context import deny
from .idempotency import idempotent_response
from .policy import principal_may_write, require_bearer_payload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/projects", tags=["projects"])


# ── 项目存储（JSON，工作区根约束，fail-closed） ─────────────────


class ProjectNameConflict(Exception):
    """同一账号下已存在同名项目（按去空白、大小写不敏感比较）。"""


def _name_key(name: Any) -> str:
    return str(name or "").strip().casefold()


class ProjectStore(SingletonMixin):
    """项目元数据存储单例（与 AIStateManager._goals 同源、同约束）。

    线程安全，供 FastAPI 端点与执行内核调用。项目是人类主权创建、可读可删的
    轻量容器；真正的"工作"仍是目标（goal），挂在 project_id 之下。
    """

    _instance: Optional["ProjectStore"] = None

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._projects: Dict[str, Dict[str, Any]] = {}
        self._inner_lock = threading.Lock()
        self._load()

    @staticmethod
    def _default_path() -> str:
        """默认项目库位置（与 _goals 同源：WORKSPACE_ROOT > DATA_DIR > 仓库根）。"""
        return workspace_store_path("jarvis_projects.json")

    def _read_disk(self, path: str) -> Optional[Dict[str, Dict[str, Any]]]:
        """锁内重读磁盘；文件不存在返回 ``{}``，读不动/不是对象返回 ``None``。"""
        if not os.path.exists(path):
            return {}
        try:
            data = json.loads(read_text_with_retry(path))
        except Exception as exc:
            logger.warning("ProjectStore: load failed: %s", exc)
            return None
        if not isinstance(data, dict):
            return None
        return {
            str(pid): entry
            for pid, entry in data.items()
            if isinstance(entry, dict)
        }

    def _mutate_and_persist(self, mutate) -> Tuple[Any, bool]:
        """在进程锁 + OS 文件锁内「重读磁盘 → 改 → 原子整份写回」。

        只拿进程内锁时，两个网关进程同时建项目会各自持有旧快照，后写者把
        先写者的项目整份覆盖掉（经典 lost update）。这里用
        ``exclusive_file_lock`` 跨进程串行化，并在锁内**重新读盘合并**，
        保证每个进程都基于最新状态做增量；``atomic_write_text`` 提供唯一
        temp + fsync + 重试 replace，半截文件不会出现在读者眼里。
        """
        path = self._default_path()
        with self._inner_lock:
            state: Optional[Dict[str, Any]] = None
            outcome = None
            try:
                with exclusive_file_lock(path + ".lock", description="项目库"):
                    disk = self._read_disk(path)
                    if disk is None:
                        # 磁盘损坏时沿用内存态，绝不把"读不懂"当成"空库"清空。
                        state = copy.deepcopy(self._projects)
                    else:
                        state = {
                            pid: copy.deepcopy(entry)
                            for pid, entry in disk.items()
                        }
                    outcome = mutate(state)
                    serialized: Dict[str, Any] = {}
                    for pid, entry in state.items():
                        try:
                            json.dumps(entry, ensure_ascii=False)
                            serialized[pid] = entry
                        except (TypeError, ValueError):
                            serialized[pid] = {"__unserializable__": str(entry)}
                    atomic_write_text(
                        path, json.dumps(serialized, indent=2, ensure_ascii=False)
                    )
                    persisted = True
            except Exception as exc:
                # 落盘（含拿不到 OS 锁/目录不可建）失败绝不打断请求，但如实返回。
                # 关键：**不提交内存**。否则一条持久化失败的记录会留在内存里，
                # 后续 GET /projects 会持续 400（PROJECT_LIST_FAILED），
                # 只能手工归档那条毒记录才恢复。
                logger.error("ProjectStore: persist failed (%s): %s", path, exc)
                persisted = False
                if state is None:
                    # 锁都没拿到：本次变更完全不生效，仅用于返回给调用方判断。
                    state = copy.deepcopy(self._projects)
                    try:
                        outcome = mutate(state)
                    except Exception:  # noqa: BLE001 - 返回原始错误即可
                        outcome = None
            if persisted:
                self._projects = state
            return outcome, persisted

    def _load(self) -> None:
        """从持久化 JSON 重新加载（不存在则 no-op）。"""
        data = self._read_disk(self._default_path())
        if data is not None:
            self._projects = data

    def create(
        self,
        name: str,
        description: str,
        creator: Optional[str] = None,
        owner_account_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """创建一个项目（人类主权操作）。

        ``owner_account_id`` 是授权归属（缺省回退到 ``creator``，兼容老调用方）；
        读写可见性一律以它为准，绝不由客户端请求体决定。
        """
        pid = str(uuid.uuid4())[:8]
        owner = str(owner_account_id or creator or "").strip()
        created = time.time()
        project = {
            "project_id": pid,
            "name": name,
            "description": description or "",
            "created_at": created,
            "updated_at": created,
            "archived_at": None,
            "goal_ids": [],
            "creator": creator,
            "owner_account_id": owner,
        }

        def mutate(state: Dict[str, Any]) -> str:
            # 同名判定必须在锁内、基于磁盘最新状态做：两个并发进程同时建
            # 同名项目时，只有先落盘的那个成功，后写者拿到冲突而不是静默重复。
            wanted = _name_key(name)
            for existing in state.values():
                if not isinstance(existing, dict):
                    continue
                if project_owner(existing) != owner:
                    continue
                if _name_key(existing.get("name")) == wanted:
                    return "conflict"
            state[pid] = project
            return "created"

        outcome, persisted = self._mutate_and_persist(mutate)
        if outcome == "conflict":
            raise ProjectNameConflict(name)
        # 落盘结果只标注在响应副本上，不进内存态（避免 list/get 带出陈旧值）。
        result = dict(project)
        result["persisted"] = persisted
        return result

    def get(self, project_id: str) -> Optional[Dict[str, Any]]:
        judged = _judged_project_id(project_id)
        if judged is None:
            return None
        with self._inner_lock:
            p = self._projects.get(judged)
            return dict(p) if isinstance(p, dict) else None

    def list_projects(self) -> List[Dict[str, Any]]:
        with self._inner_lock:
            return [dict(p) for p in self._projects.values()]

    def exists(self, project_id: str) -> bool:
        judged = _judged_project_id(project_id)
        if judged is None:
            return False
        with self._inner_lock:
            return judged in self._projects

    def add_goal(self, project_id: str, goal_id: str) -> bool:
        """把一个目标挂到项目下（执行内核在创建目标时调用）。"""
        project_id = _judged_project_id(project_id)
        goal_id = _judged_project_id(goal_id)
        if project_id is None or goal_id is None:
            return False

        def mutate(state: Dict[str, Any]) -> bool:
            project = state.get(project_id)
            if not isinstance(project, dict):
                return False
            goal_ids = project.get("goal_ids")
            if not isinstance(goal_ids, list):
                goal_ids = []
                project["goal_ids"] = goal_ids
            if goal_id not in goal_ids:
                goal_ids.append(goal_id)
                project["updated_at"] = time.time()
            return True

        ok, _persisted = self._mutate_and_persist(mutate)
        return bool(ok)

    def remove_goal(self, project_id: str, goal_id: str) -> bool:
        project_id = _judged_project_id(project_id)
        goal_id = _judged_project_id(goal_id)
        if project_id is None or goal_id is None:
            return False

        def mutate(state: Dict[str, Any]) -> bool:
            project = state.get(project_id)
            if not isinstance(project, dict):
                return False
            goal_ids = project.get("goal_ids")
            if not isinstance(goal_ids, list):
                goal_ids = []
                project["goal_ids"] = goal_ids
            if goal_id in goal_ids:
                goal_ids.remove(goal_id)
                project["updated_at"] = time.time()
            return True

        ok, _persisted = self._mutate_and_persist(mutate)
        return bool(ok)

    def archive(self, project_id: str) -> Tuple[bool, bool]:
        """归档项目（仅隐藏于默认列表，不删任何数据）。返回 (存在, 落盘成功)。"""
        project_id = _judged_project_id(project_id)
        if project_id is None:
            return False, False

        def mutate(state: Dict[str, Any]) -> bool:
            project = state.get(project_id)
            if not isinstance(project, dict):
                return False
            now = time.time()
            project["archived_at"] = now
            project["updated_at"] = now
            return True

        return self._mutate_and_persist(mutate)

    def restore(self, project_id: str) -> Tuple[bool, bool]:
        """恢复归档项目（清空 ``archived_at``）。返回 (存在, 落盘成功)。"""
        project_id = _judged_project_id(project_id)
        if project_id is None:
            return False, False

        def mutate(state: Dict[str, Any]) -> bool:
            project = state.get(project_id)
            if not isinstance(project, dict):
                return False
            now = time.time()
            project["archived_at"] = None
            project["updated_at"] = now
            return True

        return self._mutate_and_persist(mutate)

    def delete(self, project_id: str) -> Tuple[bool, bool]:
        """删除项目。返回 (existed, persisted)：项目是否存在、落盘是否成功。"""
        project_id = _judged_project_id(project_id)
        if project_id is None:
            return False, False

        def mutate(state: Dict[str, Any]) -> bool:
            if project_id not in state:
                return False
            del state[project_id]
            return True

        existed, persisted = self._mutate_and_persist(mutate)
        return bool(existed), bool(persisted)


# ── 账号归属与可见性（越权一律中性 404） ─────────────────────

def _default_account_id() -> str:
    """本机默认账号（仅用于解释没有归属字段的历史项目）。"""
    from .ai_management import default_account_id

    return default_account_id()


def project_owner(project: Optional[Dict[str, Any]]) -> str:
    """项目的归属账号：显式 owner 优先，其次创建者，最后本机默认账号。"""
    if not isinstance(project, dict):
        return _default_account_id()
    raw = str(project.get("owner_account_id") or project.get("creator") or "").strip()
    return raw or _default_account_id()


def _visibility_entry(project: Dict[str, Any]) -> Dict[str, Any]:
    """包成 GoalViewer 认识的形状（它按 owner_account_id 判定可见性）。"""
    return {"owner_account_id": project_owner(project)}


def _projects_viewer(
    x_jarvis_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> Any:
    """FastAPI 依赖：经核验令牌 -> 账号视角（懒导入避免循环依赖）。"""
    from .ai_management import viewer_from_payload

    return viewer_from_payload(
        require_bearer_payload(x_jarvis_token, authorization)
    )


def _projects_write_viewer(
    x_jarvis_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> Any:
    """Write variant of :func:`_projects_viewer`: viewer (read-only) 403."""
    from .ai_management import viewer_from_payload
    from .policy import require_write_principal

    payload = require_bearer_payload(x_jarvis_token, authorization)
    require_write_principal(payload=payload)
    return viewer_from_payload(payload)


def _not_found() -> HTTPException:
    """统一中性 404：不存在与越权在响应上完全不可区分。"""
    return deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def account_sees_project(project: Dict[str, Any], account: str) -> bool:
    """账号是否可见该项目（自己 + 主账号的整棵子树；老数据归本机默认账号）。"""
    owner = project_owner(project)
    if owner == account:
        return True
    try:
        from src.kernels.identity import get_identity_manager

        manager = get_identity_manager()
        node = manager.get_account(account)
    except Exception:  # 账号内核不可用：只收窄到"自己"
        return owner == _default_account_id()
    if node is None:  # 老部署/单机令牌：历史项目归本机默认账号
        return owner == _default_account_id()
    if owner in tuple(manager.subtree_principals(account)):
        return True
    return False


def exists_for(project_id: str, account: str) -> bool:
    """挂目标前的归属校验：项目必须在该账号的可见范围内。"""
    project = ProjectStore().get(project_id)
    return project is not None and account_sees_project(project, account)


# ── 目标↔项目 关联（读取真实目标，不发明） ─────────────────────

def _raw_goals_for_project(
    project_id: str, viewer: Any = None
) -> List[Dict[str, Any]]:
    """返回挂在某项目下的真实目标条目（热集合 + 已归档分片）。

    项目的 ``goal_ids`` 是"曾经挂上来过"的事实；但目标进入终态后会被移出内存
    热集合、写入归档分片（``AIStateManager`` 的 bounded hot set）。只读 ``_goals``
    会让"项目里的产出"在目标归档后凭空消失 —— 这里把归档索引一并合并，保证
    项目视图始终反映真实历史。
    """
    try:
        from .ai_management import AIStateManager

        mgr = AIStateManager()
    except Exception as exc:
        logger.warning("projects: cannot read goals for %s: %s", project_id, exc)
        return []
    items: List[Dict[str, Any]] = []
    with mgr._goal_lock:
        for entry in mgr._goals.values():
            if isinstance(entry, dict) and entry.get("project_id") == project_id:
                items.append(dict(entry))
    active_ids = {item.get("goal_id") for item in items}
    try:
        archived = mgr._load_archived_summaries()
    except Exception as exc:  # 归档索引读不动时如实退化，不丢热集合
        logger.warning("projects: archived goals unavailable: %s", exc)
        archived = {}
    for goal_id, summary in archived.items():
        if goal_id in active_ids or not isinstance(summary, dict):
            continue
        if summary.get("project_id") != project_id:
            continue
        entry = dict(summary)
        if "artifacts" not in entry:
            # 老归档索引没有产物字段：按需回查完整条目（只有老数据才会走到）。
            try:
                full = mgr._find_archived_goal(goal_id) or {}
            except Exception:
                full = {}
            entry["artifacts"] = full.get("artifacts") or []
            entry["artifact_owners"] = full.get("artifact_owners") or {}
            entry["updated_at"] = full.get("updated_at")
        items.append(entry)

    if viewer is not None:
        # 项目详情里的目标摘要同样按账号可见性过滤：分享一个项目容器，
        # 不等于把别人挂在里面的目标内容一起公开。Space 门同十八批
        # goals 面（space_guard.goal_space_member_ok 单权威，经
        # _goal_space_ok）：祖先非成员/被移出成员不见 space-bound
        # goal 的标题/计数/产物，容器本身沿账号口径。
        items = [item for item in items
                 if viewer.sees(item) and mgr._goal_space_ok(item, viewer)]
    return items


# ── 项目汇总判定（双引擎 126A：TS 唯一权威） ──────────────────
# 任务计数/产物过滤/产出去重与归属选择/最近活动/预览截断/列表排序
# 只在 sidecar/src/project-summary.ts 判定，Python 旧判定已删。本层只
# 抽 typed facts（任务状态串、产物形状/去重键/归属存在性、时间戳事实）
# 并按索引/选择本地回填名称、标题、路径与归属；项目名、目标标题、
# 产物路径、账号 id 不过 IPC。核心不可用 fail-closed，不编造汇总。


def _encode_value(raw: Any) -> dict[str, Any]:
    """排序键垃圾值的 typed 编码（list/dict/set 比较口径在 TS）。"""
    if raw is None:
        return {"t": "none"}
    if isinstance(raw, bool):
        return {"t": "bool", "v": raw}
    if isinstance(raw, int):
        return {"t": "int", "v": str(raw)}
    if isinstance(raw, float):
        if raw != raw:
            return {"t": "float", "v": "nan"}
        if raw == float("inf"):
            return {"t": "float", "v": "inf"}
        if raw == float("-inf"):
            return {"t": "float", "v": "-inf"}
        return {"t": "float", "v": raw}
    if isinstance(raw, str):
        return {"t": "str", "v": raw}
    if isinstance(raw, list):
        return {"t": "list",
                "v": [_encode_value(item) for item in raw]}
    if isinstance(raw, tuple):
        return {"t": "tuple",
                "v": [_encode_value(item) for item in raw]}
    if isinstance(raw, dict):
        return {"t": "dict", "v": [
            [_encode_value(k), _encode_value(v)]
            for k, v in raw.items()]}
    if isinstance(raw, (set, frozenset)):
        return {"t": type(raw).__name__,
                "v": [_encode_value(item) for item in raw]}
    return {"t": "other", "type_name": type(raw).__name__}


def _stamp_fact(raw: Any, *, with_value: bool = False) -> dict[str, Any]:
    """时间戳 typed fact（不做 float 判定，强转口径在 TS 核心）。"""
    if raw is None:
        return {"kind": "none", "truthy": False,
                "type_name": "NoneType"}
    if isinstance(raw, bool):
        return {"kind": "bool", "value": raw, "truthy": raw,
                "type_name": "bool"}
    if isinstance(raw, int):
        return {"kind": "int", "value": str(raw),
                "truthy": bool(raw), "type_name": "int"}
    if isinstance(raw, float):
        if raw != raw:
            value: Any = "nan"
        elif raw == float("inf"):
            value = "inf"
        elif raw == float("-inf"):
            value = "-inf"
        else:
            value = raw
        return {"kind": "float", "value": value,
                "truthy": bool(raw), "type_name": "float"}
    if isinstance(raw, str):
        return {"kind": "str", "value": raw,
                "truthy": bool(raw), "type_name": "str"}
    fact = {"kind": "other", "truthy": bool(raw),
            "type_name": type(raw).__name__}
    if with_value:
        fact["value"] = _encode_value(raw)
    return fact


def _collection_facts(raw: Any, *, present: bool) -> dict[str, Any]:
    """集合形状事实：缺失/假值/可迭代条目/不可迭代真值。"""
    if not present:
        return {"kind": "missing", "count": 0, "entries": []}
    if not raw:
        return {"kind": "falsy", "count": 0, "entries": []}
    if isinstance(raw, dict):
        return {"kind": "dict", "count": len(raw),
                "entries": list(raw.keys())}
    if isinstance(raw, str):
        return {"kind": "str", "count": len(raw),
                "entries": list(raw)}
    if isinstance(raw, (list, tuple, set, frozenset)):
        entries = list(raw)
        return {"kind": "list", "count": len(entries),
                "entries": entries}
    return {"kind": "other", "count": 0, "entries": [],
            "type_name": type(raw).__name__}


def _goal_facts(item: dict[str, Any]) -> dict[str, Any]:
    import hashlib

    tasks = _collection_facts(
        item.get("tasks", []), present="tasks" in item)
    task_entries = []
    for entry in tasks.pop("entries"):
        if isinstance(entry, dict):
            status = entry.get("status")
            task_entries.append({
                "is_dict": True,
                "status": status if isinstance(status, str) else None,
                "type_name": "dict",
            })
        else:
            task_entries.append({
                "is_dict": False, "status": None,
                "type_name": type(entry).__name__,
            })
    tasks["entries"] = task_entries

    owners = item.get("artifact_owners")
    owners_map = owners if isinstance(owners, dict) else {}
    artifacts = _collection_facts(
        item.get("artifacts"), present=True)
    if artifacts["kind"] == "missing":
        artifacts["kind"] = "falsy"
    artifact_entries = []
    for entry in artifacts.pop("entries"):
        if isinstance(entry, str):
            # 路径规范化是抽取事实（同会议链接正则）：只把去重键
            # 与形状过 IPC，路径本身本地回填。
            normalized = entry.replace("\\", "/").strip().strip("/")
            owner_value = owners_map.get(normalized)
            artifact_entries.append({
                "is_str": True,
                "strip_nonempty": bool(entry.strip()),
                "normalized_nonempty": bool(normalized),
                "dedupe_key": hashlib.sha256(
                    normalized.encode("utf-8")).hexdigest()
                if normalized else "",
                "owner_truthy": bool(owner_value),
                "owner_stripped_nonempty": bool(
                    str(owner_value).strip()) if owner_value else False,
            })
        else:
            artifact_entries.append({
                "is_str": False, "strip_nonempty": False,
                "normalized_nonempty": False, "dedupe_key": "",
                "owner_truthy": False,
                "owner_stripped_nonempty": False,
            })
    artifacts["entries"] = artifact_entries

    explicit_owner = str(
        item.get("owner_account_id") or item.get("creator")
        or "").strip()
    return {
        "has_goal_id": "goal_id" in item,
        "has_state": "state" in item,
        "tasks": tasks,
        "artifacts": artifacts,
        "owners_is_dict": isinstance(owners, dict),
        "owner_explicit": bool(explicit_owner),
        "updated": _stamp_fact(item.get("updated_at")),
        "created": _stamp_fact(item.get("created_at")),
    }


def _normalized_path(raw: str) -> str:
    return raw.replace("\\", "/").strip().strip("/")


def _judge_projects(
    batch: list[tuple[dict[str, Any], list[dict[str, Any]], bool]],
    *, sort: bool,
) -> dict[str, Any]:
    from src.common.summary_value import project_verdict_or_none
    from src.dual_engine.project_summary import (
        GLOBAL_SPACE, ProjectSummaryContractError,
        ProjectSummaryRefusalError, judge)

    params = {
        "sort": sort,
        "projects": [
            {
                "preview": preview,
                "updated": _stamp_fact(project.get("updated_at")),
                "created": _stamp_fact(project.get("created_at"),
                                       with_value=True),
                "goals": [_goal_facts(item) for item in goals],
            }
            for project, goals, preview in batch
        ],
    }
    try:
        plan = judge("summarize", GLOBAL_SPACE, params)
        # project-check: verdict refill was unjudged -- order /
        # artifact / output indices wrapped to another goal's
        # files, fake counts and a container last_activity
        # rode. Only a TS-shaped verdict lining up with the
        # local batch facts refills; garbage fail-closed.
        shape = [{
            "preview": preview,
            "artifact_counts": [
                len(list(item.get("artifacts"))) if isinstance(
                    item.get("artifacts"),
                    (list, tuple, set, frozenset, dict, str)) else 0
                for item in goals],
        } for _project, goals, preview in batch]
        judged = project_verdict_or_none(plan, shape)
        if judged is None:
            raise ProjectSummaryContractError(
                "project summary core refused: malformed verdict")
        return judged
    except ProjectSummaryRefusalError as exc:
        if exc.reason.startswith("python_error:"):
            error_type = exc.reason.split(":", 1)[1]
            if error_type == "KeyError":
                raise KeyError(
                    str(exc).strip("'")) from exc
            mapped = {
                "AttributeError": AttributeError,
                "TypeError": TypeError,
                "OverflowError": OverflowError,
            }.get(error_type)
            if mapped is not None:
                raise mapped(str(exc)) from exc
        raise


def _goal_summary_out(
    item: dict[str, Any], judged: dict[str, Any],
) -> dict[str, Any]:
    artifacts = item.get("artifacts")
    entries = list(artifacts) if isinstance(
        artifacts, (list, tuple, set, frozenset, dict, str)) else []
    owners = item.get("artifact_owners")
    return {
        "goal_id": item["goal_id"],
        "state": item["state"],
        "natural_language": item.get("natural_language", ""),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "task_count": judged["task_count"],
        "completed_tasks": judged["completed_tasks"],
        "failed_tasks": judged["failed_tasks"],
        "owner_account_id": project_owner(item),
        "artifacts": [entries[i] for i in judged["artifact_indices"]],
        "artifact_owners": owners if judged["owners_is_dict"] else {},
    }


def _enrich_projects(
    projects: list[tuple[dict[str, Any], bool]],
    viewer: Any = None, *, sort: bool = False,
) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """批量汇总（一次 IPC）：返回 (enriched, goal_summaries) 列表，
    sort 时按 TS 核心判定顺序。"""
    batch = [
        (project,
         _raw_goals_for_project(project["project_id"], viewer),
         preview)
        for project, preview in projects
    ]
    return _enrich_batch(batch, sort=sort)


def _enrich_batch(
    batch: list[tuple[dict[str, Any], list[dict[str, Any]], bool]],
    *, sort: bool,
) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    plan = _judge_projects(batch, sort=sort)
    results: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    for (project, goals, _preview), entry in zip(
            batch, plan["entries"]):
        enriched = dict(project)
        goal_summaries = [
            _goal_summary_out(item, judged)
            for item, judged in zip(goals, entry["goals"])
        ]
        outputs = []
        for out in entry["outputs"]:
            goal = goals[out["goal"]]
            raw = list(goal.get("artifacts") or [])[out["artifact"]]
            path = _normalized_path(raw)
            if out["owner"] == "artifact":
                owners = goal.get("artifact_owners")
                owner = str(
                    (owners if isinstance(owners, dict) else {})
                    .get(path)).strip()
            elif out["owner"] == "goal":
                owner = project_owner(goal)
            else:
                owner = _default_account_id()
            outputs.append({
                "path": path,
                "owner": owner,
                "goal_id": goal.get("goal_id"),
            })
        enriched["goal_count"] = entry["goal_count"]
        last = entry["last_activity"]
        if last.get("kind") == "float":
            value = last.get("value")
            enriched["last_activity_at"] = (
                float(value) if isinstance(value, str) else value)
        else:
            enriched["last_activity_at"] = None
        enriched["output_count"] = entry["output_count"]
        enriched["outputs"] = outputs
        enriched["outputs_truncated"] = entry["outputs_capped"]
        results.append((enriched, goal_summaries))
    return [results[i] for i in plan["order"]]


def _goals_for_project(
    project_id: str, viewer: Any = None
) -> list[dict[str, Any]]:
    """项目下目标摘要（判定在 TS 核心，见 _enrich_batch）。"""
    goals = _raw_goals_for_project(project_id, viewer)
    _enriched, summaries = _enrich_batch(
        [({"project_id": project_id}, goals, False)], sort=False)[0]
    return summaries


# ── 请求/响应模型 ──────────────────────────────────────────────
MAX_PROJECT_NAME = 200
MAX_PROJECT_DESCRIPTION = 2000


class ProjectCreateRequest(BaseModel):
    """创建项目的请求体（中文校验文案，超长与空名都不会变成 500）。"""
    name: str = Field(..., description="项目名称")
    description: str = Field("", description="项目描述")

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return validate_name_field(
            value, "项目名称", max_chars=MAX_PROJECT_NAME)

    @field_validator("description")
    @classmethod
    def _validate_description(cls, value: str) -> str:
        return validate_description_field(
            value, "项目描述", max_chars=MAX_PROJECT_DESCRIPTION)


# ── REST 端点 ─────────────────────────────────────────────────

@router.post("")
def create_project(
    req: ProjectCreateRequest,
    viewer: Any = Depends(_projects_write_viewer),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """人类主权创建一个项目（容器），归属固定为令牌主体。
    Idempotency-Key 同键同体回放原项目；无键同名仍 409。"""
    return idempotent_response(
        viewer.principal, idempotency_key, "POST", "/v1/projects",
        req.model_dump(), 200,
        lambda: _create_project_once(req, viewer))


def _create_project_once(req: ProjectCreateRequest, viewer: Any) -> Dict[str, Any]:
    # R5-1: projects are shared/global state -- a viewer (read-only
    # scopes only) may not create them.
    if not principal_may_write(viewer.principal):
        raise deny(403, "WRITE_ROLE_REQUIRED", "该操作需要管理员或管理者权限，只读账号不能执行。")
    store = ProjectStore()
    try:
        project = store.create(
            req.name,
            req.description,
            creator=viewer.principal,
            owner_account_id=viewer.principal,
        )
    except ProjectNameConflict:
        raise deny(
            409,
            "project_name_taken",
            "同一账号下已有同名项目。请换一个名称，或先归档/删除旧项目。",
        )
    logger.info(
        "Project created by %s: %s (%s)",
        viewer.principal,
        project["project_id"],
        req.name,
    )
    return project


@router.get("")
def list_projects(
    include_archived: bool = Query(False, description="是否包含已归档项目"),
    view_account: Optional[str] = Query(
        None, description="主账号可按某个成员账号的视角过滤（成员只能看自己）"
    ),
    viewer: Any = Depends(_projects_viewer),
) -> Dict[str, Any]:
    """列出**当前账号可见**的项目：主账号看整棵子树，成员只看自己。"""
    store = ProjectStore()
    target = (view_account or "").strip() or None
    if target is not None:
        # 视角切换只允许在可见范围内发生；越权与"账号不存在"同为中性 404。
        allowed = target == viewer.principal or (
            viewer.is_root and target in viewer.subtree
        )
        if not allowed:
            raise _not_found()

    visible = [
        p for p in store.list_projects() if viewer.sees(_visibility_entry(p))
    ]
    if target is not None:
        visible = [p for p in visible if project_owner(p) == target]
    if not include_archived:
        visible = [p for p in visible if not p.get("archived_at")]

    # 最近有活动的排前面；没有活动时间的排最后（排序判定在 TS 核心）。
    enriched = [
        item for item, _goals in _enrich_projects(
            [(p, True) for p in visible], viewer, sort=True)
    ]
    for item in enriched:
        item["view_account"] = target
    return {"projects": enriched, "count": len(enriched), "view_account": target}


@router.get("/{project_id}")
def get_project(
    project_id: str,
    viewer: Any = Depends(_projects_viewer),
) -> Dict[str, Any]:
    """获取项目详情，并附带其下的真实目标与产出（越权与不存在同为中性 404）。"""
    store = ProjectStore()
    project = store.get(project_id)
    if project is None or not viewer.sees(_visibility_entry(project)):
        raise _not_found()
    project, goals = _enrich_projects(
        [(project, False)], viewer)[0]
    project["goals"] = goals
    project["goal_count"] = len(goals)
    return project


@router.post("/{project_id}/archive")
def archive_project(
    project_id: str,
    viewer: Any = Depends(_projects_write_viewer),
) -> Dict[str, Any]:
    """归档项目：只是从默认列表隐藏，不删目标、不删产出；可随时恢复。"""
    store = ProjectStore()
    project = store.get(project_id)
    if project is None or not viewer.owns(_visibility_entry(project)):
        raise _not_found()
    existed, persisted = store.archive(project_id)
    if not existed:
        raise _not_found()
    updated = store.get(project_id) or {}
    return {
        "project_id": project_id,
        "archived_at": updated.get("archived_at"),
        "ok": True,
        "persisted": persisted,
    }


@router.post("/{project_id}/restore")
def restore_project(
    project_id: str,
    viewer: Any = Depends(_projects_write_viewer),
) -> Dict[str, Any]:
    """恢复归档项目（写操作同样只作用于自己的项目）。"""
    store = ProjectStore()
    project = store.get(project_id)
    if project is None or not viewer.owns(_visibility_entry(project)):
        raise _not_found()
    existed, persisted = store.restore(project_id)
    if not existed:
        raise _not_found()
    return {"project_id": project_id, "archived_at": None, "ok": True, "persisted": persisted}


@router.delete("/{project_id}")
def delete_project(
    project_id: str,
    force: bool = Query(False, description="目标仍关联时仍强制删除（需先看过影响面）"),
    viewer: Any = Depends(_projects_write_viewer),
) -> Dict[str, Any]:
    """删除一个项目，并一致地清理其下目标的 project_id 归属。

    写操作只作用于**自己的**项目（主账号也不例外，避免误删子树项目）；
    越权与不存在同为中性 404。

    有目标关联时**先拒绝**（409，附影响面），只有调用方明确 ``force=true``
    才继续：删除会解除目标与项目的归属，但绝不删除目标本身。这样"删除"
    不会悄无声息地把一个装满历史项目的容器清空。
    """
    store = ProjectStore()
    project = store.get(project_id)
    if project is None or not viewer.owns(_visibility_entry(project)):
        raise _not_found()
    goal_ids = list(project.get("goal_ids", []) or [])
    # Space 门内的关联 goal 对调用者不可见时，删除会解除其项目
    # 关联（对 Space 实体的副作用）——中性 404 零副作用，成员/
    # root 沿既有影响面口径。
    if goal_ids:
        try:
            from .ai_management import AIStateManager

            _mgr = AIStateManager()
            with _mgr._goal_lock:
                _entries = [dict(e) for e in _mgr._goals.values()
                            if isinstance(e, dict)
                            and e.get("project_id") == project_id]
            if any(viewer.sees(e) and not _mgr._goal_space_ok(e, viewer)
                   for e in _entries):
                raise _not_found()
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001 - 判定故障 fail-closed
            logger.warning("delete_project: space gate failed: %s", exc)
            raise _not_found() from exc
    linked = _raw_goals_for_project(project_id, viewer)
    if linked and not force:
        sample = [
            str(goal.get("natural_language") or "")[:120]
            for goal in linked[:5]
        ]
        raise deny(
            409,
            "project_has_goals",
            (
                f"该项目下还有 {len(linked)} 个目标。删除项目只会解除归属，"
                "目标本身与其产出不会被删除；删除后这些目标将不再属于任何项目。"
                "可先归档保留记录，或确认影响面后强制删除。"
            ),
            goal_count=len(linked),
            goals=sample,
        )
    if goal_ids:
        try:
            from .ai_management import AIStateManager

            mgr = AIStateManager()
            with mgr._goal_lock:
                for gid in goal_ids:
                    entry = mgr._goals.get(gid)
                    if entry is not None and entry.get("project_id") == project_id:
                        entry = dict(entry)
                        entry["project_id"] = None
                        mgr._goals[gid] = entry
            mgr._save_goals()
        except Exception as exc:  # cleanup must never break the delete
            logger.warning("delete_project: goal cleanup failed: %s", exc)
    _, persisted = store.delete(project_id)
    logger.info("Project deleted by %s: %s", viewer.principal, project_id)
    return {
        "removed": project_id,
        "ok": True,
        "persisted": persisted,
        "goal_count": len(linked),
    }
