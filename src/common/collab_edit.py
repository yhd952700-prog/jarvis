"""实时协作编辑判定层（技术20，2026-12-23）。

裁定：Yjs（MIT）E→B + Hocuspocus（MIT）C 内嵌，状态落 Space
SQLite、共用鉴权；Automerge/Loro F；@y/redis AGPL 严禁
（REGISTER 架构补强节）。Yjs 本体未引入前先落零新依赖判定层：
版本向量比较（因果序/并发冲突识别）与在场（presence）过期
判定。文档真相仍归既有存储，本层不存文档、不作第二权威；
并发（concurrent）只报告，合并策略由调用方按产品规则裁定，
绝不静默覆盖。
"""
from __future__ import annotations


def _check_vector(vec: dict) -> None:
    if not isinstance(vec, dict):
        raise ValueError("version vector must be dict")
    for actor, count in vec.items():
        if not actor or not isinstance(count, int) \
                or isinstance(count, bool) or count < 0:
            raise ValueError("version vector entries must be actor->int>=0")


def compare_version_vectors(a: dict, b: dict) -> str:
    """返回 equal/ahead/behind/concurrent（a 相对 b）。"""
    _check_vector(a)
    _check_vector(b)
    actors = set(a) | set(b)
    a_gt = any(a.get(k, 0) > b.get(k, 0) for k in actors)
    b_gt = any(b.get(k, 0) > a.get(k, 0) for k in actors)
    if a_gt and b_gt:
        return "concurrent"
    if a_gt:
        return "ahead"
    if b_gt:
        return "behind"
    return "equal"


def presence_status(peers: list[dict], *, space_id: str, now: float,
                    ttl_seconds: float) -> dict:
    """同 Space 在场判定；他 Space 只计数不回显身份。"""
    if not space_id:
        raise ValueError("space_id required")
    online, expired, other = [], 0, 0
    for peer in peers:
        if peer.get("space_id") != space_id:
            other += 1
            continue
        last = peer.get("last_seen_utc")
        if not isinstance(last, (int, float)) or isinstance(last, bool):
            expired += 1
            continue
        if now - last <= ttl_seconds:
            online.append({"actor": peer.get("actor"),
                           "last_seen_utc": last})
        else:
            expired += 1
    return {"online": online, "expired": expired, "other_space": other}
