"""同步状态：节点身份、配对端、增量水位、墓碑与冲突留痕。

状态文件 ``<data>/sync/state.json``（0600）。本机签发的配对令牌只存
SHA-256 哈希；发起方保存的对端令牌是凭据，落盘前经机器绑定包装
（Windows DPAPI 用户级，非 Windows 显式 RAW 降级，与 backup.key 同一
权威 ``src.security.encryption.wrap_machine_bound``），状态文件里绝不
出现明文令牌；旧版明文 ``token`` 字段在下一次保存时迁移为包装形态
并删除。同步总开关默认关（``enabled: false``）——用户显式开启才跑。
"""
from __future__ import annotations
from src.common.atomic_write import load_json_file, read_tail_bytes

import hashlib
import hmac
import json
import secrets
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..common.atomic_write import exclusive_file_lock
from ..common.iso_time import iso_order_key
from ..common.pairing_value import (
    peer_name_or_raise,
    peer_token_or_raise,
    peer_url_or_raise,
    principal_or_none,
)
from ..common.sync_value import (
    clean_conflict, clean_crdt_docs, clean_tombstones, label_or_none,
    stamp_or_none,
)
from ..common.token_value import hash_hex_or_none, token_text_or_none

_LOCK = threading.RLock()


def sync_dir() -> Path:
    from ..common.data_paths import data_root

    root = data_root()
    if root is not None:
        return Path(root) / "sync"
    return Path.home() / ".jarvis" / "sync"


def _state_path() -> Path:
    return sync_dir() / "state.json"


def _default_state() -> Dict[str, Any]:
    return {
        "node_id": f"node-{uuid.uuid4().hex[:12]}",
        "enabled": False,
        # 本机同步归属账号（签发配对令牌时记下）：对端面凭令牌进来时用它
        # 决定读写哪个账号的数据——配对是同一用户两台设备之间的事。
        "owner": "",
        # 我方签发的配对令牌（只存哈希）：对端拿明文令牌来交换时校验。
        "pairing_token_hashes": [],
        # 我方保存的对端：{name, base_url, token_wrapped(机器绑定凭据), last_sync_at, watermark}
        "peers": [],
        # 已删除实体的墓碑：{kind: {entity_id: deleted_at_iso}}
        "tombstones": {},
        # 设置实体的本地版本戳（与文件 mtime 取大者为准）
        "settings_stamp": "",
        # CRDT 合并元数据：{"<owner>:<kind>:<id>": base64 update}。
        # 只是合并账本（同墓碑/sent_shas 类），当前值真相仍在各 store；
        # 丢失时由 store 当前值重建 Doc，降级为新因果起点，不丢数据。
        "crdt_docs": {},
    }


#: 对端令牌机器绑定熵：与备份/模型密钥互不通用。
PEER_TOKEN_PURPOSE = b"jarvis-sync-peer-v1"


def _wrap_peer_token(token: str) -> str:
    from ..security.encryption import wrap_machine_bound

    return wrap_machine_bound(
        str(token).encode("utf-8"), purpose=PEER_TOKEN_PURPOSE
    ).decode("ascii")


def peer_token(peer: Dict[str, Any]) -> str:
    """对端令牌明文（仅内存）：解包装形态；旧明文形态兼容读一次，
    下一次 save_state 即迁移删除。解不开抛 ValueError（fail-closed，
    不把包装文本当令牌用）。"""
    if not isinstance(peer, dict):
        raise ValueError("对端记录形状不对，请重新登记该对端")
    wrapped = peer.get("token_wrapped")
    wrapped = wrapped if isinstance(wrapped, str) else ""
    if wrapped:
        from ..security.encryption import (
            MachineBoundKeyError, unwrap_machine_bound,
        )

        try:
            plain, _mode = unwrap_machine_bound(
                wrapped, purpose=PEER_TOKEN_PURPOSE)
            return plain.decode("utf-8")
        except (MachineBoundKeyError, ValueError, UnicodeDecodeError) as exc:
            raise ValueError(
                "对端令牌在本机解不开（可能换了机器或用户），"
                "请重新登记该对端") from exc
    # 旧明文形态同登记口径判定：带空白/超长/容器读空，
    # 不把垃圾当凭据用（下一次保存即迁移删除）。
    try:
        return peer_token_or_raise(peer.get("token"))
    except ValueError:
        return ""


def _peer_rows(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = state.get("peers") if isinstance(state, dict) else None
    if not isinstance(rows, list):
        return []
    return [p for p in rows if isinstance(p, dict)]


def _migrate_peer_tokens(state: Dict[str, Any]) -> None:
    """保存前把旧明文 token 迁移为 token_wrapped 并删明文字段。

    垃圾行跳过不崩保存；非字符串/带空白的旧 token 不包装
    冒充凭据，删明文后该对端须重新登记（fail-closed）。"""
    for peer in _peer_rows(state):
        plain = peer.pop("token", None)
        if plain and not peer.get("token_wrapped"):
            try:
                judged = peer_token_or_raise(plain)
            except ValueError:
                continue
            peer["token_wrapped"] = _wrap_peer_token(judged)


def load_state() -> Dict[str, Any]:
    with _LOCK:
        path = _state_path()
        if path.exists():
            try:
                data = load_json_file(path)
                if isinstance(data, dict):
                    state = _default_state()
                    state.update(data)
                    # 存量形状清洗：enabled 只有真 True 开同步，
                    # 垃圾 peers/tombstones/crdt_docs 不崩状态面。
                    state["enabled"] = state.get("enabled") is True
                    state["peers"] = _peer_rows(state)
                    hashes = state.get("pairing_token_hashes")
                    state["pairing_token_hashes"] = (
                        [h for h in (hash_hex_or_none(e) for e in hashes) if h]
                        if isinstance(hashes, list) else [])
                    state["tombstones"] = clean_tombstones(
                        state.get("tombstones"))
                    state["crdt_docs"] = clean_crdt_docs(
                        state.get("crdt_docs"))
                    if label_or_none(state.get("node_id")) is None:
                        state["node_id"] = _default_state()["node_id"]
                    state["owner"] = principal_or_none(
                        state.get("owner")) or ""
                    return state
            except (OSError, ValueError):
                pass
        return _default_state()


def save_state(state: Dict[str, Any]) -> None:
    if not isinstance(state, dict):
        raise ValueError("sync state must be a mapping")
    state = dict(state)
    state["owner"] = principal_or_none(state.get("owner")) or ""
    state["enabled"] = state.get("enabled") is True
    state["peers"] = _peer_rows(state)
    hashes = state.get("pairing_token_hashes")
    state["pairing_token_hashes"] = (
        [h for h in (hash_hex_or_none(e) for e in hashes) if h]
        if isinstance(hashes, list) else [])
    try:
        json.dumps(state, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("sync state must be JSON-shaped") from exc
    _migrate_peer_tokens(state)
    with _LOCK:
        path = _state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        from ..common.atomic_write import atomic_write_text

        atomic_write_text(
            path, json.dumps(state, ensure_ascii=False, indent=1))


def hash_token(token: str) -> str:
    judged = token_text_or_none(token)
    if judged is None:
        raise ValueError("pairing token must be a bounded label")
    return hashlib.sha256(judged.encode("utf-8")).hexdigest()


def create_pairing_token(owner: str = "") -> str:
    """签发一个配对令牌：明文只返回这一次，本机只存哈希。"""
    token = secrets.token_urlsafe(32)
    state = load_state()
    stored = state.get("pairing_token_hashes")
    hashes = [item for item in
              (hash_hex_or_none(entry) for entry in stored)
              if item] if isinstance(stored, list) else []
    hashes.append(hash_token(token))
    state["pairing_token_hashes"] = hashes[-10:]
    if owner:
        judged_owner = principal_or_none(owner)
        if judged_owner is None:
            raise ValueError("pairing owner must be a bounded label")
        state["owner"] = judged_owner
    save_state(state)
    return token


def verify_pairing_token(token: str) -> bool:
    judged = token_text_or_none(token)
    if judged is None:
        return False
    state = load_state()
    stored = state.get("pairing_token_hashes")
    if not isinstance(stored, list):
        return False
    digest = hash_token(judged)
    return any(
        hmac.compare_digest(digest, item)
        for item in (hash_hex_or_none(entry) for entry in stored)
        if item)


def set_enabled(enabled: bool) -> Dict[str, Any]:
    state = load_state()
    # 只有真 True 开同步："false" 等假值字符串绝不读开。
    state["enabled"] = enabled is True
    save_state(state)
    return state


def _judged_peer_name(value: Any) -> Optional[str]:
    try:
        return peer_name_or_raise(value)
    except ValueError:
        return None


def _peer_name_matches(peer: Dict[str, Any], judged: str) -> bool:
    # Stored shadow spelling (fullwidth) is the same peer:
    # raw equality left two rows and get/update hit the
    # stale one (pairing-check-d).
    return _judged_peer_name(peer.get("name")) == judged


def add_peer(name: str, base_url: str, token: str) -> Dict[str, Any]:
    judged_name = peer_name_or_raise(name)
    judged_url = peer_url_or_raise(base_url)
    judged_token = peer_token_or_raise(token)
    state = load_state()
    peers = [p for p in _peer_rows(state)
             if not _peer_name_matches(p, judged_name)]
    peers.append(
        {
            "name": judged_name,
            "base_url": judged_url,
            "token_wrapped": _wrap_peer_token(judged_token),
            "last_sync_at": "",
            "watermark": "",
        }
    )
    state["peers"] = peers
    save_state(state)
    return state


def get_peer(name: str) -> Optional[Dict[str, Any]]:
    judged = peer_name_or_raise(name) if isinstance(name, str) else None
    if judged is None:
        return None
    for peer in _peer_rows(load_state()):
        if _peer_name_matches(peer, judged):
            return peer
    return None


# update_peer 只许同步进度字段：token/name/base_url 等身份
# 字段不经此面改（明文 token 更不落盘，登记走 add_peer）。
_PEER_UPDATE_FIELDS = ("last_sync_at", "watermark", "sent_shas")


def update_peer(name: str, **fields: Any) -> None:
    judged = peer_name_or_raise(name)
    updates = {}
    for key in _PEER_UPDATE_FIELDS:
        if key not in fields:
            continue
        value = fields[key]
        if key == "sent_shas":
            if isinstance(value, dict) and all(
                    isinstance(k, str) and isinstance(v, str)
                    for k, v in value.items()):
                updates[key] = dict(value)
        elif isinstance(value, str) and len(value) <= 128:
            updates[key] = value
    state = load_state()
    for peer in _peer_rows(state):
        if _peer_name_matches(peer, judged):
            peer.update(updates)
    save_state(state)


def record_tombstone(kind: str, entity_id: str, deleted_at: str) -> None:
    judged_kind = label_or_none(kind)
    judged_id = label_or_none(entity_id)
    judged_at = stamp_or_none(deleted_at)
    if judged_kind is None or judged_id is None or judged_at is None:
        raise ValueError("tombstone kind/id/deleted_at must be bounded labels")
    state = load_state()
    bucket = state["tombstones"].setdefault(judged_kind, {})
    if iso_order_key(judged_at) >= iso_order_key(bucket.get(judged_id)):
        bucket[judged_id] = judged_at
    save_state(state)


def tombstones(kind: str) -> Dict[str, str]:
    judged = label_or_none(kind)
    if judged is None:
        return {}
    return dict(load_state()["tombstones"].get(judged) or {})


_CONFLICT_IDENTITY = (
    "kind", "id", "reason", "local_sha256", "remote_sha256",
    "turn", "role", "from_node",
)


def log_conflict(record: Dict[str, Any]) -> bool:
    """冲突留痕：追加到 conflicts.jsonl，永不覆盖、永不静默。

    同一冲突重放（每轮同步都撞同一分叉）只留痕一次：按身份字段
    与既有留痕去重，返回是否新写入。报告层计数不受影响。
    """
    cleaned = clean_conflict(record)
    if cleaned is None:
        return False
    identity = tuple(cleaned.get(k) for k in _CONFLICT_IDENTITY)
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **cleaned}
    path = sync_dir() / "conflicts.jsonl"
    # 去重读必须与追加同锁：读在锁外时两个进程都查不到既有行，
    # 同一冲突各追加一行，去重承诺落空。线程锁只覆盖本进程，
    # 再加跨进程文件锁（append-sweep）。
    with _LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        with exclusive_file_lock(f"{path}.lock", description="同步冲突留痕"):
            for existing in read_conflicts(1000):
                if tuple(existing.get(k) for k in _CONFLICT_IDENTITY) == identity:
                    return False
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return True


def read_conflicts(limit: int = 50) -> List[Dict[str, Any]]:
    path = sync_dir() / "conflicts.jsonl"
    if not path.exists():
        return []
    judged_limit = limit if isinstance(limit, int) and not isinstance(
        limit, bool) and limit > 0 else 50
    # Bounded tail: only the newest conflicts are shown, so a huge
    # conflicts.jsonl must not load whole to keep the last lines.
    try:
        tail = read_tail_bytes(path, 4 * 1024 * 1024).decode(
            "utf-8", errors="replace")
    except OSError:
        return []
    lines = tail.splitlines()[-judged_limit:]
    out: List[Dict[str, Any]] = []
    for line in lines:
        try:
            cleaned = clean_conflict(json.loads(line))
        except ValueError:
            continue
        if cleaned is not None:
            out.append(cleaned)
    return out


def client_id() -> int:
    """本机 CRDT client id：由 node_id 确定性派生，跨重启稳定。

    稳定 client id 避免每次对账都新增一个 client 使 state vector
    无界膨胀；两台设备 node_id 不同，client id 天然不同。
    """
    node = str(load_state().get("node_id") or "")
    digest = hashlib.sha256(node.encode("utf-8")).digest()
    return int.from_bytes(digest[:6], "big") or 1


def crdt_doc(key: str) -> Optional[str]:
    judged = label_or_none(key, 512)
    return load_state()["crdt_docs"].get(judged) if judged else None


def crdt_docs() -> Dict[str, str]:
    return dict(load_state()["crdt_docs"])


def save_crdt_docs(docs: Dict[str, str]) -> None:
    """批量落盘 CRDT Doc（collect/merge 一轮只写一次状态文件）。"""
    if not docs:
        return
    state = load_state()
    merged = dict(state["crdt_docs"])
    merged.update(clean_crdt_docs(docs))
    state["crdt_docs"] = merged
    save_state(state)
