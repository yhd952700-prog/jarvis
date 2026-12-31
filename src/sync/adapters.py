"""同步适配器：把核心状态映射成引擎的实体模型。

- ``workbench_bots`` / ``workbench_groups``：工作台存储；合并走
  engine 的 pycrdt CRDT（字段级），写入走存储的同步专用 upsert。
- ``conversations``：append-only 逐条合并（见引擎说明）。
- ``knowledge_docs``：走与备份导出/导入同一套知识服务接口
  （list_documents / document_chunks / ingest），实体 id 用去归属前缀的
  document_id；服务不可用（无 embedding）时整类降级为报错上报，不拖垮
  其它类同步。
- ``account_settings``：设置文件整体一个实体，版本戳 = 状态戳与文件
  mtime 的较新者。
- ``tasks``：任务台账即多机离线队列唯一真相（pending 即排队，
  SQLite 落盘断网关机不丢）；同步只搬运台账行，异机 running
  落地转 pending 续跑，凭证字段剥除只留引用。
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from ..common.atomic_write import atomic_write_text
from ..common.iso_time import iso_epoch_or_none, iso_order_key
from ..common.principal_names import HUMAN_ID_PREFIX, normalize_principal
from ..common.sync_value import clean_turns, label_or_none, payload_or_none, scrub_credentials
from . import state as sync_state
from .engine import entity_sha, make_entity, reconcile_doc

KINDS = ("workbench_groups", "workbench_bots", "conversations", "knowledge_docs", "account_settings", "tasks")

# 凭证明文永不上同步包：判定归 sync_value 唯一权威。


def _scrub_credentials(value: Any) -> Any:
    return scrub_credentials(value)


def _iso_from_epoch(value: float) -> str:
    # 判定归 timestamp_value：存量 inf/天文/bool 读空（最旧），
    # 绝不 OverflowError 崩整批同步、bool 绝不读成 1970。
    from ..common.timestamp_value import epoch_utc_iso_or_empty

    return epoch_utc_iso_or_empty(value)


def _bot_payload(row: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(row)
    payload["avatar_url"] = ""  # 头像二进制不同步（与导出包口径一致）
    payload.pop("owner", None)
    return _scrub_credentials(payload)


def _group_payload(row: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(row)
    payload.pop("owner", None)
    return _scrub_credentials(payload)


class SyncAdapter:
    def __init__(self, owner: str, *, workbench=None, conversations=None,
                 knowledge_service=None, task_ledger=None):
        self.owner = normalize_principal(owner)
        self._workbench = workbench
        self._conversations = conversations
        self._knowledge_service = knowledge_service
        self._task_ledger = task_ledger
        # 本轮待落盘的 CRDT Doc（collect/merge 结束由 service 统一 flush，
        # 避免逐实体重写状态文件）。
        self._pending_docs: Dict[str, str] = {}

    # -- CRDT Doc 账本 ----------------------------------------------------
    def _doc_key(self, kind: str, entity_id: str) -> str:
        return f"{self.owner}:{kind}:{entity_id}"

    def client_id(self) -> int:
        return sync_state.client_id()

    def local_doc(self, kind: str, entity_id: str) -> Optional[str]:
        key = self._doc_key(kind, entity_id)
        return self._pending_docs.get(key) or sync_state.crdt_doc(key)

    def save_doc(self, kind: str, entity_id: str, doc_b64: str) -> None:
        self._pending_docs[self._doc_key(kind, entity_id)] = doc_b64

    def _reconcile_or_fresh(self, doc_b64, payload, *, deleted=False):
        # A poisoned ledger Doc (invalid update / judged-out fields)
        # must not crash collect/put/delete forever: store current
        # value is truth, so rebuild the Doc from it and overwrite
        # the ledger entry on flush.
        try:
            return reconcile_doc(doc_b64, payload, deleted=deleted,
                                 client_id=self.client_id())
        except ValueError:
            return reconcile_doc(None, payload, deleted=deleted,
                                 client_id=self.client_id())

    def flush_docs(self) -> None:
        sync_state.save_crdt_docs(self._pending_docs)
        self._pending_docs = {}

    def _attach_crdt(self, entity: Dict[str, Any]) -> Dict[str, Any]:
        """把实体与本地 Doc 对账并附上 update（合并权威的输入）。"""
        kind, entity_id = entity["kind"], entity["id"]
        doc_b64, _payload, _deleted = self._reconcile_or_fresh(
            self.local_doc(kind, entity_id),
            None if entity.get("deleted") else dict(entity.get("payload") or {}),
            deleted=entity.get("deleted") is True,
        )
        self.save_doc(kind, entity_id, doc_b64)
        entity["crdt"] = doc_b64
        return entity

    # -- 懒加载真实存储 -------------------------------------------------
    @property
    def workbench(self):
        if self._workbench is None:
            from ..workbench.store import WorkbenchStore

            self._workbench = WorkbenchStore()
        return self._workbench

    @property
    def conversations(self):
        if self._conversations is None:
            from ..ai.conversation_store import ConversationStore

            self._conversations = ConversationStore()
        return self._conversations

    @property
    def task_ledger(self):
        if self._task_ledger is None:
            from ..gateway.task_ledger import get_task_ledger

            self._task_ledger = get_task_ledger()
        return self._task_ledger

    def _task_payload(self, row: Dict[str, Any]) -> Dict[str, Any]:
        payload = _scrub_credentials(dict(row))
        payload.pop("subtask_progress", None)
        # 来源节点随包走：接收方据此判定异机 running 需转 pending 续跑。
        payload["origin_node"] = str(
            sync_state.load_state().get("node_id") or "")
        return payload

    def _knowledge(self):
        if self._knowledge_service is None:
            from ..knowledge.documents import get_knowledge_service

            self._knowledge_service = get_knowledge_service()
        return self._knowledge_service

    # -- Space 成员门（backend-five22，判定收敛 space_guard 单权威） --
    def _is_root(self) -> bool:
        from ..gateway.space_guard import principal_is_root

        return principal_is_root(self.owner)

    def _space_ok(self, space_id) -> bool:
        from ..gateway.space_guard import entity_space_member_ok

        return entity_space_member_ok(
            self.owner, space_id, is_root=self._is_root())

    def _bot_ok(self, bot_id, row_space_id="") -> bool:
        from ..gateway.space_guard import agent_space_member_ok

        return (agent_space_member_ok(
            self.owner, bot_id, is_root=self._is_root())
            and self._space_ok(row_space_id))

    def _group_ok(self, group_id) -> bool:
        from ..gateway.space_guard import bot_group_space_member_ok

        return bot_group_space_member_ok(
            self.owner, group_id, is_root=self._is_root(),
            workbench=self.workbench)

    def _session_ok(self, session_key: str) -> bool:
        """会话 Space 门：chat_sessions 元数据 space_id + 归属员工
        绑定双查；无元数据 legacy 会话沿既有口径。"""
        try:
            meta = self.conversations.get_chat_session(
                session_key, self.owner)
        except Exception:  # noqa: BLE001 - 元数据读不到按 legacy
            meta = None
        if not meta:
            return True
        return (self._space_ok(meta.get("space_id"))
                and self._bot_ok(meta.get("agent_id") or ""))

    def _knowledge_scope(self):
        from ..knowledge.documents import KnowledgeScope

        # 无归属历史只归 root/零账号（knowledge_context 同口径）；
        # 成员只同步自己的文档，Space 文档再按行 space_id 成员门
        # 过滤（_collect_knowledge），被移出后不再出包。
        root = self._is_root()
        return KnowledgeScope(
            principal=self.owner,
            owners=(self.owner,),
            include_unowned=root,
            owns_legacy=root,
            unowned_writes=True,
        )

    # -- collect ---------------------------------------------------------
    def collect(self, kind: str, since: str = "") -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        # present_ids 含被 Space 门过滤但仍存活的实体：消失检测只认
        # 真删除，被移出成员的存活实体绝不误判删除传播墓碑。
        present_ids = set()
        if kind == "workbench_bots":
            # include_archived：归档是字段状态不是删除；不含归档会让
            # 下面的消失检测把归档误判为删除并传播墓碑。
            for row in self.workbench.list_bots([self.owner], include_archived=True):
                present_ids.add(row["id"])
                if not self._bot_ok(row["id"], row.get("space_id")):
                    continue
                entities.append(make_entity(kind, row["id"], row.get("updated_at") or "", _bot_payload(row)))
        elif kind == "workbench_groups":
            for row in self.workbench.list_groups([self.owner]):
                present_ids.add(row["id"])
                if not self._group_ok(row["id"]):
                    continue
                entities.append(make_entity(kind, row["id"], row.get("updated_at") or "", _group_payload(row)))
        elif kind == "conversations":
            store = self.conversations
            # allow_legacy 只给 root（旧键无主体段，成员开放即暴露
            # 他人会话）；known_principals 排除他人新键冒充 legacy。
            known = [self.owner]
            try:
                from ..kernels.identity import get_identity_manager

                known = list(get_identity_manager().account_nodes()) or known
            except Exception:  # noqa: BLE001 - 账号表读不到沿 owner 口径
                pass
            for name in store.list_session_ids(
                    self.owner, known_principals=known,
                    allow_legacy=self._is_root()):
                # list_session_ids 返回会话名；实体 id 用完整存储键，两台
                # 设备才能对上同一会话（新键 jarvis-{owner}-{name}，
                # 旧键 jarvis-{name}，按有数据的那个为准）。
                for key in (f"jarvis-{self.owner}-{name}",
                            f"jarvis-{HUMAN_ID_PREFIX}{self.owner}-{name}",
                            f"jarvis-{name}"):
                    entity = self._session_entity(key)
                    if entity is not None:
                        if self._session_ok(key):
                            entities.append(entity)
                        break
        elif kind == "knowledge_docs":
            entities, present_ids = self._collect_knowledge()
        elif kind == "account_settings":
            # 整机策略文件（自助注册/闲置锁）HTTP 面 root-only，
            # 同步面同口径（二十五批）：成员 owner 不出包；present
            # 仍登记防消失检测误判删除传播墓碑。
            entity = self._settings_entity()
            if entity is not None:
                present_ids.add(entity["id"])
                if self._is_root():
                    entities.append(entity)
        elif kind == "tasks":
            # 离线队列：owner 精确匹配才出包（无主/他人任务不外泄）；
            # 归档行 include 在内（list_tasks 不过滤 archived），
            # 消失检测才不会把归档误判删除。
            offset = 0
            while True:
                page = self.task_ledger.list_tasks(
                    owners=[self.owner], limit=500, offset=offset,
                    sort_by="created_at", sort_order="asc")
                rows = page.get("items") or []
                for row in rows:
                    present_ids.add(row["task_id"])
                    if not self._space_ok(row.get("space_id")):
                        continue
                    entities.append(make_entity(
                        kind, row["task_id"], row.get("updated_at") or "",
                        self._task_payload(row)))
                offset += len(rows)
                if not rows or offset >= int(page.get("total") or 0):
                    break
        else:
            return []

        if kind != "conversations":
            entities = [self._attach_crdt(e) for e in entities]
            # 删除传播：显式墓碑 + 消失检测（曾同步过的实体不在 store
            # 里了 = 本地已删；旧实现 record_tombstone 无生产调用方，
            # 删除从不传播）。消失只认本 owner 的 Doc 账本，不跨账号。
            present = present_ids | {e["id"] for e in entities}
            explicit = sync_state.tombstones(kind)
            prefix = f"{self.owner}:{kind}:"
            known = {
                key[len(prefix):]
                for key in {**sync_state.crdt_docs(), **self._pending_docs}
                if key.startswith(prefix)
            }
            for entity_id in sorted((known | set(explicit)) - present):
                entities.append(self._attach_crdt(make_entity(
                    kind, entity_id, explicit.get(entity_id, ""), {}, deleted=True,
                )))
        if since:
            since_key = iso_order_key(since)
            entities = [e for e in entities if iso_order_key(e.get("updated_at")) > since_key]
        return entities

    def _session_entity(self, session_id: str) -> Optional[Dict[str, Any]]:
        turns = self.conversations.load_turns(session_id)
        if not turns:
            return None
        clean = clean_turns(turns)
        if not clean:
            return None
        stamps = [t.get("created_at") for t in turns if isinstance(t, dict)
                  and isinstance(t.get("created_at"), (int, float))
                  and not isinstance(t.get("created_at"), bool)]
        updated = _iso_from_epoch(max(stamps) if stamps else 0)
        payload = {"turns": clean}
        return make_entity("conversations", session_id, updated, payload)

    def _collect_knowledge(self):
        """返回 (可见实体, 全部存活 id)：被 Space 门过滤的文档仍
        计入存活，消失检测不误判删除。"""
        service = self._knowledge()
        scope = self._knowledge_scope()
        from ..gateway.data_portability import _strip_owner_prefix

        entities: List[Dict[str, Any]] = []
        present_ids = set()
        offset = 0
        while True:
            page = service.list_documents(limit=200, offset=offset, scope=scope)
            rows = page.get("documents") or []
            total = int(page.get("total") or 0)
            for row in rows:
                full_id = str(row.get("document_id") or "")
                if not full_id:
                    continue
                present_ids.add(_strip_owner_prefix(full_id, self.owner))
                if not self._space_ok(row.get("space_id")):
                    continue
                chunks = service.document_chunks(full_id, scope=scope).get("chunks") or []
                text = "\n\n".join(
                    str(c.get("text") or "") for c in chunks if str(c.get("text") or "").strip()
                )
                payload = {
                    "title": str(row.get("title") or ""),
                    "source": str(row.get("source") or ""),
                    "text": text,
                }
                entities.append(
                    make_entity(
                        "knowledge_docs",
                        _strip_owner_prefix(full_id, self.owner),
                        str(row.get("updated_at") or row.get("modified_at") or ""),
                        payload,
                    )
                )
            offset += len(rows)
            if not rows or offset >= total:
                break
        return entities, present_ids

    def _knowledge_existing_space_ok(self, entity_id: str) -> bool:
        """put/delete 前查存量文档的 Space：被移出成员不得覆盖/
        删除甲 Space 文档（payload 不带 space_id，只能查存量行）。"""
        service = self._knowledge()
        scope = self._knowledge_scope()
        from ..gateway.data_portability import _strip_owner_prefix

        offset = 0
        while True:
            page = service.list_documents(limit=200, offset=offset, scope=scope)
            rows = page.get("documents") or []
            total = int(page.get("total") or 0)
            for row in rows:
                full_id = str(row.get("document_id") or "")
                if _strip_owner_prefix(full_id, self.owner) == entity_id:
                    return self._space_ok(row.get("space_id"))
            offset += len(rows)
            if not rows or offset >= total:
                return True

    def _settings_entity(self) -> Optional[Dict[str, Any]]:
        from ..gateway.account_settings import _settings_path, load_settings

        payload = _scrub_credentials(load_settings())
        path = _settings_path()
        mtime_iso = ""
        try:
            mtime_iso = _iso_from_epoch(os.path.getmtime(path))
        except OSError:
            pass
        stamp = max(
            (sync_state.load_state().get("settings_stamp") or "", mtime_iso),
            key=iso_order_key,
        )
        if not payload and not stamp:
            return None
        return make_entity("account_settings", "account_settings", stamp, payload)

    # -- get -------------------------------------------------------------
    def get(self, kind: str, entity_id: str) -> Optional[Dict[str, Any]]:
        if kind == "workbench_bots":
            row = self.workbench.get_bot([self.owner], entity_id)
            if row is None or not self._bot_ok(entity_id,
                                               row.get("space_id")):
                return None
            return self._attach_crdt(
                make_entity(kind, entity_id, row.get("updated_at") or "", _bot_payload(row)))
        if kind == "workbench_groups":
            row = self.workbench.get_group([self.owner], entity_id)
            if row is None or not self._group_ok(entity_id):
                return None
            return self._attach_crdt(
                make_entity(kind, entity_id, row.get("updated_at") or "", _group_payload(row)))
        if kind == "knowledge_docs":
            for entity in self._collect_knowledge()[0]:
                if entity["id"] == entity_id:
                    return self._attach_crdt(entity)
            return None
        if kind == "account_settings":
            if not self._is_root():
                return None
            entity = self._settings_entity()
            if entity and entity["id"] == entity_id:
                return self._attach_crdt(entity)
            return None
        if kind == "tasks":
            row = self.task_ledger.get_task(entity_id)
            if row is None or str(
                row.get("owner_account_id") or ""
            ) != str(self.owner or ""):
                return None
            if not self._space_ok(row.get("space_id")):
                return None
            return self._attach_crdt(make_entity(
                kind, entity_id, row.get("updated_at") or "",
                self._task_payload(row)))
        return None

    # -- put / delete ------------------------------------------------------
    def _write_ok(self, kind: str, entity_id: str,
                  payload: Optional[Dict[str, Any]] = None) -> bool:
        """写腿 Space 门：payload 自报 space_id 与存量实体绑定
        双查，被移出成员/非成员祖先零副作用（Doc 账本也不写）。"""
        payload = payload or {}
        if kind == "workbench_bots":
            if not self._bot_ok(entity_id, payload.get("space_id")):
                return False
            # 存量须无域查：只查本 owner 时他人同 id 行不可见，
            # put 会按 id 覆盖并抢走 owner（groups 已同口径修复）。
            row = self.workbench.get_bot_unscoped(entity_id)
            if row is not None and str(
                    row.get("owner") or "") != str(self.owner or ""):
                return False
            return row is None or self._bot_ok(
                entity_id, row.get("space_id"))
        if kind == "tasks":
            if not self._space_ok(payload.get("space_id")):
                return False
            row = self.task_ledger.get_task(entity_id)
            return row is None or self._space_ok(row.get("space_id"))
        if kind == "knowledge_docs":
            return self._knowledge_existing_space_ok(entity_id)
        if kind == "workbench_groups":
            existing = self.workbench.get_group_unscoped(entity_id)
            if existing is not None and str(
                    existing.get("owner") or "") != str(self.owner or ""):
                return False
            return self._group_ok(entity_id)
        if kind == "account_settings":
            return self._is_root()
        return True

    def put(self, kind: str, entity: Dict[str, Any]) -> None:
        if not isinstance(entity, dict):
            return
        entity_id = label_or_none(entity.get("id"))
        payload = payload_or_none(entity.get("payload"))
        if entity_id is None or payload is None:
            return
        entity = {**entity, "id": entity_id}
        payload = _scrub_credentials(payload)
        if not self._write_ok(kind, entity_id, payload):
            return
        if kind == "workbench_bots":
            payload["id"] = entity["id"]
            payload["updated_at"] = entity.get("updated_at") or payload.get("updated_at")
            self.workbench.upsert_bot_for_sync(self.owner, payload)
        elif kind == "workbench_groups":
            payload["id"] = entity["id"]
            payload["updated_at"] = entity.get("updated_at") or payload.get("updated_at")
            self.workbench.upsert_group_for_sync(self.owner, payload)
        elif kind == "knowledge_docs":
            service = self._knowledge()
            scope = self._knowledge_scope()
            text = payload.get("text")
            if not isinstance(text, str):
                return
            service.ingest(
                text,
                doc_id=entity["id"],
                metadata={
                    "source": label_or_none(payload.get("source")) or "sync",
                    "title": label_or_none(payload.get("title"), 512) or "",
                    "imported_from": "jarvis.sync.v2",
                },
                owner_account_id=scope.write_owner,
            )
        elif kind == "tasks":
            payload["task_id"] = entity["id"]
            payload["updated_at"] = (
                entity.get("updated_at") or payload.get("updated_at"))
            self.task_ledger.import_sync_task(
                _scrub_credentials(payload),
                owner=self.owner,
                origin_node=label_or_none(payload.get("origin_node")) or "",
                local_node=str(
                    sync_state.load_state().get("node_id") or ""),
            )
        elif kind == "account_settings":
            from ..gateway.account_settings import _settings_path

            path = _settings_path()
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            atomic_write_text(
                path, json.dumps(payload, ensure_ascii=False, indent=1))
            stamp = str(entity.get("updated_at") or "")
            state = sync_state.load_state()
            state["settings_stamp"] = stamp
            sync_state.save_state(state)
            # naive 存量戳按 UTC 读（与 iso_order_key 同口径）。
            ts = iso_epoch_or_none(stamp) if stamp else None
            if ts:
                try:
                    os.utime(path, (ts, ts))
                except OSError:
                    pass
        # Doc 与刚写入的 store 值对账（以合并后 Doc 为基，吸收
        # put 时补的 id/updated_at 等字段差异）。
        doc_b64, _p, _d = self._reconcile_or_fresh(
            entity.get("crdt") or self.local_doc(kind, entity["id"]),
            payload,
        )
        self.save_doc(kind, entity["id"], doc_b64)

    def delete(self, kind: str, entity_id: str) -> None:
        if label_or_none(entity_id) is None:
            return
        if not self._write_ok(kind, entity_id):
            return
        # Doc 先写删除标记（合并账本），再删 store 当前值。
        doc_b64, _p, _d = self._reconcile_or_fresh(
            self.local_doc(kind, entity_id), None, deleted=True,
        )
        self.save_doc(kind, entity_id, doc_b64)
        if kind == "workbench_bots":
            self.workbench.delete_bot([self.owner], entity_id)
        elif kind == "workbench_groups":
            self.workbench.delete_group([self.owner], entity_id)
        elif kind == "knowledge_docs":
            service = self._knowledge()
            scope = self._knowledge_scope()
            local = self.get(kind, entity_id)
            if local is not None:
                # get 用的 id 是去前缀的；删除需要全 id——从列表里找回全 id。
                from ..gateway.data_portability import _strip_owner_prefix

                offset = 0
                while True:
                    page = service.list_documents(limit=200, offset=offset, scope=scope)
                    rows = page.get("documents") or []
                    total = int(page.get("total") or 0)
                    for row in rows:
                        full_id = str(row.get("document_id") or "")
                        if _strip_owner_prefix(full_id, self.owner) == entity_id:
                            service.delete_document(full_id, scope=scope)
                            return
                    offset += len(rows)
                    if not rows or offset >= total:
                        break
        elif kind == "tasks":
            row = self.task_ledger.get_task(entity_id)
            if row is not None and str(
                row.get("owner_account_id") or ""
            ) == str(self.owner or ""):
                self.task_ledger.delete_task(entity_id)
        elif kind == "account_settings":
            from ..gateway.account_settings import _settings_path

            try:
                os.remove(_settings_path())
            except OSError:
                pass

    # -- tombstones（引擎删除先到/防复活判定面） --------------------------
    def tombstone_at(self, kind: str, entity_id: str) -> Optional[str]:
        return sync_state.tombstones(kind).get(entity_id)

    def record_tombstone(self, kind: str, entity_id: str, deleted_at: str) -> None:
        sync_state.record_tombstone(kind, entity_id, deleted_at)

    # -- conversations: append-only ---------------------------------------
    def merge_append_only(self, kind: str, entity: Dict[str, Any]):
        """逐条合并聊天记录：缺的补上，同（turn, role）内容不同只留痕。"""
        if not isinstance(entity, dict):
            return "kept", []
        session_id = label_or_none(entity.get("id"), 512)
        if session_id is None or not self._session_ok(session_id):
            return "kept", []
        store = self.conversations
        local_turns = {}
        try:
            for turn in clean_turns(store.load_turns(session_id)):
                local_turns[(turn["turn"], turn["role"])] = turn["content"]
        except Exception:  # noqa: BLE001 - 新会话读不到按空处理
            local_turns = {}
        conflicts: List[Dict[str, Any]] = []
        appended = 0
        payload = payload_or_none(entity.get("payload")) or {}
        for turn in clean_turns(payload.get("turns")):
            key = (turn["turn"], turn["role"])
            content = turn["content"]
            if key not in local_turns:
                store.append(session_id, key[0], key[1], content, owner_principal=self.owner)
                appended += 1
            elif local_turns[key] != content:
                conflicts.append(
                    {
                        "kind": kind,
                        "id": session_id,
                        "reason": "append_only_turn_differs",
                        "kept": "local",
                        "turn": key[0],
                        "role": key[1],
                        "local_sha256": entity_sha(local_turns[key]),
                        "remote_sha256": entity_sha(content),
                    }
                )
        outcome = "applied" if appended else ("kept" if conflicts else "identical")
        return outcome, conflicts
