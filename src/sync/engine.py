"""同步引擎：捆绑包（bundle）的构建、校验与合并。

冲突合并唯一权威：pycrdt（Yrs，MIT）CRDT。旧手写墙钟 LWW 已删除——
同戳冲突各保本地永不收敛、并发异戳静默丢弃、时钟偏移丢新改，三类
缺陷由 CRDT 的因果合并根治：

- 每个实体一个 CRDT Doc，Map 字段级寄存器；字段值以 canonical JSON
  字符串入 Map（Yrs 原生数字转 float 会丢类型，故不直存原生值）。
- 各 store 仍是当前值唯一真相；Doc 只是合并元数据（与墓碑/sent_shas
  同类，存 sync state，永不对外服务）。collect/merge 前先把 Doc 与
  store 当前值对账（reconcile），本地绕过同步层的改动先入 Doc，
  不造第二真相、不丢本地改动。
- 并发改不同字段 → 两边都保留；并发改同字段 → Yrs 确定性收敛
  （两台结果一致）并写冲突留痕，绝不静默。
- 删除以 ``__deleted__`` 标记寄存器传播：与并发编辑相遇 delete-wins
  并留痕；删除之后因果上重建（本地实体再现）移除标记复活。
- 乱序/重复到达天然幂等：已被本地 Doc 吸收的 update 再合并无变化。
- ``conversations`` 是 append-only 日志并集（store 无改写 turn 的
  API，改写聊天历史语义不当），逐条合并、只增不改，由适配器处理；
  它不是第二套实体冲突合并。

bundle 自带整体 SHA-256，接收方先验签（防传输损坏/篡改）再合并；
逐实体 sha256 同样复算（谎报 sha 不得冒充 identical 静默丢弃）；
bundle 归属 owner 必须与本机账号一致，跨 owner/Space 整包拒绝
（fail-closed，不回显对方身份）。
删除先到（本地尚无实体）也记墓碑并保存删除 Doc：旧创建/并发编辑
后到不得复活（tombstone-first）；因果上在删除之后重建才复活。
同一 bundle 内同 kind:id 重复出现逐条入 Doc 合并，CRDT 合并与
包内顺序无关、重放幂等，不再需要 LWW 折叠。
``updated_at`` 永不决定胜负；它只是展示/增量水位戳，比较时按
真实时刻（``src.common.iso_time.iso_order_key``，python-dateutil
唯一权威）判定，绝不字符串直比。
格式 jarvis.sync.v2：v1（LWW 时代）明确拒绝，不静默回退旧合并。
"""
from __future__ import annotations

import base64
import hashlib
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from pycrdt import Doc, Map

from ..common.iso_time import iso_order_key
from src.common.base64_codec import b64_decode
from src.common.sync_value import (DELETED_KEY, DELETED_MARKER,
                                   MAX_ENTITIES, bundle_shape_ok,
                                   clean_crdt_fields, crdt_b64_ok,
                                   entity_shape_ok, judged_client_id,
                                   json_shape_ok, label_or_none,
                                   scrub_credentials, stamp_or_none)

BUNDLE_FORMAT = "jarvis.sync.v2"
APPEND_ONLY_KINDS = {"conversations"}
_DELETED_KEY = DELETED_KEY
_MAP_NAME = "entity"


def entity_sha(payload: Any) -> str:
    if not json_shape_ok(payload):
        raise ValueError("entity payload must be JSON-shaped")
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def make_entity(kind: str, entity_id: str, updated_at: str, payload: Dict[str, Any],
                *, deleted: bool = False, crdt: Optional[str] = None) -> Dict[str, Any]:
    judged_kind = label_or_none(kind)
    judged_id = label_or_none(entity_id)
    judged_stamp = stamp_or_none(updated_at)
    if judged_kind is None or judged_id is None or judged_stamp is None:
        raise ValueError("entity kind/id/updated_at must be bounded labels")
    if not isinstance(deleted, bool) or not isinstance(payload, dict):
        raise ValueError("entity deleted must be bool and payload an object")
    if crdt is not None and not crdt_b64_ok(crdt):
        raise ValueError("entity crdt must be base64 text")
    if not json_shape_ok(payload):
        raise ValueError("entity payload must be JSON-shaped")
    entity = {
        "kind": judged_kind,
        "id": judged_id,
        "updated_at": judged_stamp,
        "deleted": deleted,
        "payload": payload if not deleted else {},
        "sha256": entity_sha(payload if not deleted else {}),
    }
    if crdt:
        entity["crdt"] = crdt
    return entity


def bundle_sha(bundle: Dict[str, Any]) -> str:
    if not isinstance(bundle, dict) or not json_shape_ok(bundle):
        raise ValueError("bundle must be a JSON-shaped object")
    body = {k: v for k, v in bundle.items() if k != "bundle_sha256"}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_bundle(node_id: str, owner: str, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
    judged_node = label_or_none(node_id) if node_id else ""
    judged_owner = label_or_none(owner) if owner else ""
    if judged_node is None or judged_owner is None \
            or not isinstance(entities, list) \
            or len(entities) > MAX_ENTITIES \
            or not all(entity_shape_ok(e) for e in entities):
        raise ValueError("bundle node/owner/entities must be judged shapes")
    bundle = {
        "format": BUNDLE_FORMAT,
        "node_id": judged_node,
        "owner": judged_owner,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "entities": entities,
    }
    bundle["bundle_sha256"] = bundle_sha(bundle)
    return bundle


def verify_bundle(bundle: Dict[str, Any], *, expected_owner: str | None = None) -> None:
    if not isinstance(bundle, dict) or bundle.get("format") != BUNDLE_FORMAT:
        raise ValueError("同步包格式不对（需要 jarvis.sync.v2，请把两台设备升级到同一版本）")
    if bundle.get("bundle_sha256") != bundle_sha(bundle):
        raise ValueError("同步包校验失败（内容已损坏或被篡改），已拒绝合并")
    if expected_owner is not None and (
        not expected_owner or bundle.get("owner") != expected_owner
    ):
        # 不回显对方 owner：跨账号包整包拒绝，不合并、不留痕对方身份。
        raise ValueError("同步包归属与本机账号不一致，已拒绝合并")
    if not bundle_shape_ok(bundle):
        raise ValueError("同步包格式不对（需要 jarvis.sync.v2，请把两台设备升级到同一版本）")
    entities = bundle.get("entities") or []
    if not isinstance(entities, list) or len(entities) > MAX_ENTITIES:
        raise ValueError("同步包实体列表不对，已拒绝合并")
    for entity in entities:
        if not entity_shape_ok(entity):
            raise ValueError("同步包实体不对，已拒绝合并")
        payload = {} if entity.get("deleted") else (entity.get("payload") or {})
        if entity.get("sha256") != entity_sha(payload):
            raise ValueError("同步包实体校验失败（内容与哈希不一致），已拒绝合并")


# --------------------------------------------------------------------- #
# CRDT Doc 对账 / 合并（唯一合并权威）
# --------------------------------------------------------------------- #
def _load_doc(update_b64: Optional[str], client_id: Optional[int] = None) -> Doc:
    judged_client = None
    if client_id is not None:
        judged_client = judged_client_id(client_id)
        if judged_client is None:
            raise ValueError("crdt client_id must be a judged u64")
    doc = Doc(client_id=judged_client) if judged_client else Doc()
    if update_b64:
        if not crdt_b64_ok(update_b64):
            raise ValueError("crdt update must be base64 text")
        try:
            doc.apply_update(b64_decode(update_b64))
        except Exception:
            raise ValueError("crdt update is not a valid update") from None
    return doc


def _materialize(doc: Doc) -> Tuple[Dict[str, Any], bool, bool]:
    fields = doc.get(_MAP_NAME, type=Map)
    return clean_crdt_fields(dict(fields))


def _encode(doc: Doc) -> str:
    return base64.b64encode(doc.get_update()).decode("ascii")


def reconcile_doc(update_b64: Optional[str], payload: Optional[Dict[str, Any]],
                  *, deleted: bool = False,
                  client_id: Optional[int] = None) -> Tuple[str, Dict[str, Any], bool]:
    """把 Doc 与 store 当前值对账，返回 (doc_b64, 物化 payload, 是否已删)。

    payload 非 None = 实体在 store 中存在（本地真相）：字段差异写入
    Doc、消失字段删键、删除标记移除（因果后重建复活）。
    deleted=True = 本地已删：写删除标记，字段保留供冲突留痕/复活。
    两者皆否 = 仅载入已有 Doc 原样返回。
    """
    if type(deleted) is not bool:
        raise ValueError("entity deleted must be bool")
    doc = _load_doc(update_b64, client_id)
    fields = doc.get(_MAP_NAME, type=Map)
    if deleted:
        if dict(fields).get(_DELETED_KEY) != DELETED_MARKER:
            with doc.transaction():
                fields[_DELETED_KEY] = DELETED_MARKER
    elif payload is not None:
        if type(payload) is not dict or not json_shape_ok(payload):
            raise ValueError("entity payload must be JSON-shaped")
        # Credentials never enter the Doc ledger; the one ambiguous
        # __deleted__ encoding (int 1 == legacy marker) is dropped
        # rather than propagated as a deletion.
        clean_payload = scrub_credentials(payload)
        if type(clean_payload) is not dict:
            clean_payload = {}
        if type(clean_payload.get(_DELETED_KEY)) is int \
                and clean_payload.get(_DELETED_KEY) == 1:
            clean_payload.pop(_DELETED_KEY, None)
        wanted = {
            key: json.dumps(value, ensure_ascii=False, sort_keys=True)
            for key, value in clean_payload.items()
        }
        current = dict(fields)
        with doc.transaction():
            if _DELETED_KEY in current:
                del fields[_DELETED_KEY]
            for key, encoded in wanted.items():
                if current.get(key) != encoded:
                    fields[key] = encoded
            for key in current:
                if key != _DELETED_KEY and key not in wanted:
                    del fields[key]
    materialized, is_deleted, _scrubbed = _materialize(doc)
    return _encode(doc), materialized, is_deleted


def merge_docs(local_b64: Optional[str], remote_b64: str,
               *, client_id: Optional[int] = None) -> Tuple[str, Dict[str, Any], bool, bool]:
    """合并远端 update 进本地 Doc。

    返回 (merged_b64, 物化 payload, 是否已删, 是否并发分叉)。
    并发分叉 = 两边各有对方未见的操作。以 pycrdt 自身的 state
    vector 是否因吸收对方 update 而变化为准（不手写向量时钟
    比较；delta 字节长不可靠——无新 struct 时 delete-set 仍
    使 delta 非空，重放会被误判并发）。
    """
    local = _load_doc(local_b64, client_id)
    remote = _load_doc(remote_b64)
    local_state_before = local.get_state()
    remote_state_before = remote.get_state()
    remote.apply_update(b64_decode(_encode(local)))
    local_has_new = remote.get_state() != remote_state_before
    local.apply_update(b64_decode(remote_b64))
    remote_has_new = local.get_state() != local_state_before
    payload, deleted, scrubbed = _materialize(local)
    merged_b64 = _encode(local)
    if scrubbed:
        # Credential fields a peer crafted into the Doc are purged
        # from the ledger before it is saved/propagated, not merely
        # hidden from the materialized payload.
        merged_b64, _p, _d = reconcile_doc(
            merged_b64, payload, client_id=client_id)
        if deleted:
            merged_b64, _p, _d = reconcile_doc(
                merged_b64, None, deleted=True, client_id=client_id)
    return merged_b64, payload, deleted, bool(remote_has_new and local_has_new)


def merge_bundle(bundle: Dict[str, Any], adapter: Any, *, conflict_logger,
                 expected_owner: str | None = None) -> Dict[str, Any]:
    """把远端 bundle 合并进本地（经适配器落盘），返回逐项报告。"""
    verify_bundle(bundle, expected_owner=expected_owner)
    report: Dict[str, Any] = {
        "from_node": bundle.get("node_id") or "",
        "applied": 0,
        "kept": 0,
        "identical": 0,
        "deleted_applied": 0,
        "conflict_count": 0,
        "conflicts": [],
        "by_kind": {},
    }

    def _bump(kind: str, key: str) -> None:
        bucket = report["by_kind"].setdefault(
            kind, {"applied": 0, "kept": 0, "identical": 0, "conflicts": 0, "deleted_applied": 0}
        )
        bucket[key] += 1
        if key == "conflicts":
            report["conflict_count"] += 1
        else:
            report[key] += 1

    def _conflict(kind: str, entity_id: str, reason: str, local_sha: Any,
                  remote_sha: Any, winner_sha: Any) -> None:
        conflict = {
            "kind": kind,
            "id": entity_id,
            "reason": reason,
            "kept": "crdt_winner",
            "local_sha256": local_sha,
            "remote_sha256": remote_sha,
            "winner_sha256": winner_sha,
            "from_node": bundle.get("node_id") or "",
        }
        conflict_logger(conflict)
        report["conflicts"].append(conflict)
        _bump(kind, "conflicts")

    # 墓碑账本（tombstone-first）：删除先到也要记账，防旧创建复活；
    # 账本只是传播/报告面，胜负仍只由 CRDT Doc 决定。
    tombstone_at = getattr(adapter, "tombstone_at", None)
    record_tombstone = getattr(adapter, "record_tombstone", None)

    for entity in bundle.get("entities") or []:
        kind = str(entity.get("kind") or "")
        entity_id = str(entity.get("id") or "")
        if not kind or not entity_id:
            continue
        if kind in APPEND_ONLY_KINDS:
            outcome, conflicts = adapter.merge_append_only(kind, entity)
            if outcome not in ("applied", "kept", "identical"):
                outcome = "kept"
            if type(conflicts) is not list:
                conflicts = []
            for conflict in conflicts[:1000]:
                conflict_logger(conflict)
                report["conflicts"].append(conflict)
                _bump(kind, "conflicts")
            _bump(kind, outcome)  # outcome ∈ applied/kept/identical
            continue

        remote_crdt = entity.get("crdt")
        if not remote_crdt:
            # 无 CRDT update 的实体不回退任何旧合并：留痕并保留本地。
            _conflict(kind, entity_id, "missing_crdt_update",
                      None, entity.get("sha256"), None)
            _bump(kind, "kept")
            continue

        local = adapter.get(kind, entity_id)
        local_payload = dict(local.get("payload") or {}) if local else None
        # 本地 Doc 账本为权威（已吸收的操作都在账本里）；实体自带
        # crdt 只是传输副本，可能比账本旧，只作账本缺失时兜底——
        # 否则重放同一 bundle 会误判并发、重复冲突留痕。
        local_doc = adapter.local_doc(kind, entity_id) or (local or {}).get("crdt")
        had_local_doc = bool(local_doc)
        had_tombstone = bool(tombstone_at and tombstone_at(kind, entity_id))
        try:
            if local is None and local_doc:
                # 已知实体在本地 store 缺席 = 本地已删（删除可能还没
                # 经过 collect 消失检测入 Doc）：先写删除标记再合并，
                # 否则远端并发编辑会把本地删除复活。本地账本损坏
                # 同样只保留本地，不拖垮整包。
                local_doc, _p, _d = reconcile_doc(
                    local_doc, None, deleted=True,
                    client_id=adapter.client_id())
            merged_b64, merged_payload, merged_deleted, concurrent = merge_docs(
                local_doc, remote_crdt, client_id=adapter.client_id()
            )
        except Exception:  # noqa: BLE001 - 损坏的 update 不拖垮整包
            _conflict(kind, entity_id, "invalid_crdt_update",
                      (local or {}).get("sha256"), entity.get("sha256"), None)
            _bump(kind, "kept")
            continue
        adapter.save_doc(kind, entity_id, merged_b64)

        remote_payload = {} if entity.get("deleted") else dict(entity.get("payload") or {})
        winner_sha = entity_sha({} if merged_deleted else merged_payload)
        diverged = concurrent and (
            merged_deleted != bool(entity.get("deleted"))
            or (not merged_deleted and merged_payload != remote_payload)
            or (local_payload is not None and not merged_deleted
                and merged_payload != local_payload)
            or (merged_deleted and local_payload is not None)
        )
        if diverged:
            _conflict(
                kind, entity_id,
                "concurrent_delete_edit" if merged_deleted else "concurrent_edit_merged",
                (local or {}).get("sha256"), entity.get("sha256"), winner_sha,
            )

        if merged_deleted:
            if local is not None:
                adapter.delete(kind, entity_id)
                if record_tombstone:
                    record_tombstone(kind, entity_id, str(entity.get("updated_at") or ""))
                _bump(kind, "deleted_applied")
            elif not entity.get("deleted"):
                # 删除胜过后到的旧创建/并发编辑：保留删除（kept）。
                _bump(kind, "kept")
            elif had_local_doc or had_tombstone:
                _bump(kind, "identical")  # 已知已删，重放幂等
            else:
                # 删除先到：记墓碑 + 已保存删除 Doc，旧创建后到不复活。
                if record_tombstone:
                    record_tombstone(kind, entity_id, str(entity.get("updated_at") or ""))
                _bump(kind, "deleted_applied")
            continue
        if local_payload is not None and merged_payload == local_payload:
            _bump(kind, "identical" if remote_payload == local_payload else "kept")
            continue
        # 展示戳取真实时刻最大者（iso_order_key），不按字符串直比；
        # 戳只作展示/水位，不参与胜负判定。
        stamp = max(
            (
                str(entity.get("updated_at") or ""),
                str((local or {}).get("updated_at") or ""),
                str(merged_payload.get("updated_at") or ""),
            ),
            key=iso_order_key,
        )
        adapter.put(kind, make_entity(kind, entity_id, stamp, merged_payload,
                                      crdt=merged_b64))
        _bump(kind, "applied")
    return report
