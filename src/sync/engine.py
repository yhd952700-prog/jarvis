"""同步引擎：捆绑包（bundle）的构建、校验与合并。

实体模型：``{kind, id, updated_at, deleted, payload, sha256}``。
合并规则（写死，不留模糊地带）：

- 本地没有 → 写入（applied）。
- 远端 ``updated_at`` 更新 → 覆盖（applied）；更旧 → 保留本地（kept）。
  「更新」按真实时刻判定（``src.common.iso_time.iso_order_key``，
  python-dateutil 唯一权威），绝不字符串直比——时区偏移/Z/naive
  混排时字面序与时刻序相反。
- 同一时刻但内容哈希不同 → **冲突**：保留本地、写冲突留痕
  （conflict），绝不静默覆盖或丢弃。
- 删除以墓碑（deleted + deleted_at）传播，同样服从上面的时刻比较；
  删除先到（本地尚无实体）也记墓碑，旧创建后到不得复活。
- 同一 bundle 内同 kind:id 重复出现（活实体+墓碑同包等）先按
  (时刻, 删除优先, sha) 折叠成唯一胜者，与包内顺序无关。
- ``conversations`` 类是 append-only：逐条合并、只增不改，同位置
  内容不同只留痕不覆盖（由适配器内部处理）。

bundle 自带整体 SHA-256，接收方先验签（防传输损坏/篡改）再合并；
逐实体 sha256 同样复算（谎报 sha 不得冒充 identical 静默丢弃）；
bundle 归属 owner 必须与本机账号一致，跨 owner/Space 整包拒绝。
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List

from ..common.iso_time import iso_order_key

BUNDLE_FORMAT = "jarvis.sync.v1"
APPEND_ONLY_KINDS = {"conversations"}


def entity_sha(payload: Any) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def make_entity(kind: str, entity_id: str, updated_at: str, payload: Dict[str, Any],
                *, deleted: bool = False) -> Dict[str, Any]:
    return {
        "kind": kind,
        "id": str(entity_id),
        "updated_at": str(updated_at or ""),
        "deleted": bool(deleted),
        "payload": payload if not deleted else {},
        "sha256": entity_sha(payload if not deleted else {}),
    }


def bundle_sha(bundle: Dict[str, Any]) -> str:
    body = {k: v for k, v in bundle.items() if k != "bundle_sha256"}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_bundle(node_id: str, owner: str, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
    bundle = {
        "format": BUNDLE_FORMAT,
        "node_id": node_id,
        "owner": owner,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "entities": entities,
    }
    bundle["bundle_sha256"] = bundle_sha(bundle)
    return bundle


def verify_bundle(bundle: Dict[str, Any], *, expected_owner: str | None = None) -> None:
    if not isinstance(bundle, dict) or bundle.get("format") != BUNDLE_FORMAT:
        raise ValueError("同步包格式不对")
    if bundle.get("bundle_sha256") != bundle_sha(bundle):
        raise ValueError("同步包校验失败（内容已损坏或被篡改），已拒绝合并")
    if expected_owner is not None and (
        not expected_owner or bundle.get("owner") != expected_owner
    ):
        # 不回显对方 owner：跨账号包整包拒绝，不合并、不留痕对方身份。
        raise ValueError("同步包归属与本机账号不一致，已拒绝合并")
    entities = bundle.get("entities") or []
    if not isinstance(entities, list):
        raise ValueError("同步包实体列表不对，已拒绝合并")
    for entity in entities:
        if not isinstance(entity, dict):
            raise ValueError("同步包实体不对，已拒绝合并")
        payload = {} if entity.get("deleted") else (entity.get("payload") or {})
        if entity.get("sha256") != entity_sha(payload):
            raise ValueError("同步包实体校验失败（内容与哈希不一致），已拒绝合并")


def _fold_duplicates(entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """同 kind:id 多份折叠为唯一胜者（append-only 类逐条并集不折叠）。

    胜者键 (时刻, 删除优先, sha256) 全序确定，与包内顺序无关：
    活实体与墓碑同包（删除后重建/未清墓碑）时新者胜、同刻删除胜，
    与逐条合并的最终态一致且重放幂等。
    """
    winners: Dict[Any, Dict[str, Any]] = {}
    order: List[Any] = []
    out: List[Dict[str, Any]] = []
    for entity in entities:
        kind = str(entity.get("kind") or "")
        entity_id = str(entity.get("id") or "")
        if not kind or not entity_id or kind in APPEND_ONLY_KINDS:
            out.append(entity)
            continue
        key = (kind, entity_id)
        rank = (
            iso_order_key(entity.get("updated_at")),
            1 if entity.get("deleted") else 0,
            str(entity.get("sha256") or ""),
        )
        if key not in winners:
            winners[key] = entity
            order.append(key)
            out.append(entity)
        else:
            current = winners[key]
            current_rank = (
                iso_order_key(current.get("updated_at")),
                1 if current.get("deleted") else 0,
                str(current.get("sha256") or ""),
            )
            if rank > current_rank:
                winners[key] = entity
                out[out.index(current)] = entity
    return out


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

    tombstone_at = getattr(adapter, "tombstone_at", None)
    record_tombstone = getattr(adapter, "record_tombstone", None)

    for entity in _fold_duplicates(list(bundle.get("entities") or [])):
        kind = str(entity.get("kind") or "")
        entity_id = str(entity.get("id") or "")
        if not kind or not entity_id:
            continue
        if kind in APPEND_ONLY_KINDS:
            outcome, conflicts = adapter.merge_append_only(kind, entity)
            for conflict in conflicts:
                conflict_logger(conflict)
                report["conflicts"].append(conflict)
                _bump(kind, "conflicts")
            _bump(kind, outcome)  # outcome ∈ applied/kept/identical
            continue

        remote_key = iso_order_key(entity.get("updated_at"))
        local = adapter.get(kind, entity_id)
        if entity.get("deleted"):
            existing_tomb = tombstone_at(kind, entity_id) if tombstone_at else None
            if local is None:
                if existing_tomb and iso_order_key(existing_tomb) >= remote_key:
                    _bump(kind, "identical")
                else:
                    # 删除先到也记墓碑：旧创建后到不得复活。
                    if record_tombstone:
                        record_tombstone(kind, entity_id, str(entity.get("updated_at") or ""))
                    _bump(kind, "deleted_applied")
            elif remote_key >= iso_order_key(local.get("updated_at")):
                adapter.delete(kind, entity_id)
                if record_tombstone:
                    record_tombstone(kind, entity_id, str(entity.get("updated_at") or ""))
                _bump(kind, "deleted_applied")
            else:
                _bump(kind, "kept")
            continue
        tomb = tombstone_at(kind, entity_id) if tombstone_at else None
        if tomb and iso_order_key(tomb) >= remote_key:
            _bump(kind, "kept")  # 已删除且不比墓碑新：不复活
            continue
        if local is None:
            adapter.put(kind, entity)
            _bump(kind, "applied")
            continue
        local_key = iso_order_key(local.get("updated_at"))
        if remote_key > local_key:
            adapter.put(kind, entity)
            _bump(kind, "applied")
        elif remote_key < local_key:
            _bump(kind, "kept")
        elif entity.get("sha256") == local.get("sha256"):
            _bump(kind, "identical")
        else:
            conflict = {
                "kind": kind,
                "id": entity_id,
                "reason": "same_timestamp_different_content",
                "kept": "local",
                "local_sha256": local.get("sha256"),
                "remote_sha256": entity.get("sha256"),
                "from_node": bundle.get("node_id") or "",
            }
            conflict_logger(conflict)
            report["conflicts"].append(conflict)
            _bump(kind, "conflicts")
    return report
