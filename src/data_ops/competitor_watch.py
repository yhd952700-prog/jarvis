"""竞品监控薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B20）：changedetection.io Apache-2.0
=E 外部服务隔离 POC（抓取频率/robots/ToS/Space 隔离
POC 必测，登录态抓取 H）、Huginn MIT=F。合规口径：
**本模块不抓取**——只登记监视目标并对调用方经已有合规
渠道（rss_monitor/人工录入/批准抓取）取得的文本快照做
哈希+行级 diff；不绕反爬、不自动爬电商（电商域登记即
拒绝 fail-closed，购物比价 G 裁定同口径）、不带登录态。
快照只存哈希与行集摘要，跨 Space 按不存在。
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

_lock = threading.Lock()
MAX_WATCHES_PER_SPACE = 100
MAX_SNAPSHOT_CHARS = 200_000
MAX_DIFF_LINES = 50
# 电商平台域：自动监控/抓取拒绝（人工录入价格走 supplier_compare）
_ECOMMERCE_SUFFIXES = (
    "amazon.com", "amazon.co.uk", "amazon.de", "amazon.co.jp",
    "ebay.com", "aliexpress.com", "taobao.com", "tmall.com",
    "jd.com", "shopee.com", "shopee.sg", "shopee.com.my",
    "lazada.com", "lazada.com.my", "walmart.com", "etsy.com",
    "1688.com", "pinduoduo.com",
)


class WatchError(ValueError):
    """竞品监视非法操作（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise WatchError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "competitor-watch.json", env_var="JARVIS_COMPETITOR_WATCH_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"watches": []}
    if not isinstance(raw, dict):
        return {"watches": []}
    raw.setdefault("watches", [])
    return raw


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def validate_watch_url(url: Any) -> str:
    """仅公开 https、无凭据、非私网/元数据、非电商域。"""
    text = str(url or "").strip()
    parsed = urlparse(text)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host:
        raise WatchError("监视 URL 须为公开 https 地址")
    if parsed.username or parsed.password:
        raise WatchError("监视 URL 不得带凭据（登录态抓取不做）")
    if host in ("localhost",) or host.endswith(".local"):
        raise WatchError("监视 URL 不得指向本机/内网")
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        addr = None
    if addr is not None and not addr.is_global:
        raise WatchError("监视 URL 不得指向私网/元数据地址")
    if any(host == suffix or host.endswith("." + suffix)
           for suffix in _ECOMMERCE_SUFFIXES):
        raise WatchError("电商平台不自动监控（合规口径，人工录入走比价）")
    return text


def _find(state: dict[str, Any], watch_id: str,
          space: str) -> dict[str, Any]:
    for row in state["watches"]:
        if (isinstance(row, dict) and row.get("id") == watch_id
                and row.get("space_id") == space):
            return row
    raise WatchError("监视目标不存在")


def add_watch(*, space_id: str, name: str, url: str,
              path: Path | None = None) -> dict[str, Any]:
    space = _require_space(space_id)
    label = str(name or "").strip()
    if not label:
        raise WatchError("监视名称不能为空")
    checked_url = validate_watch_url(url)
    with _lock:
        state = _load(path)
        mine = [r for r in state["watches"]
                if isinstance(r, dict) and r.get("space_id") == space]
        if len(mine) >= MAX_WATCHES_PER_SPACE:
            raise WatchError("本 Space 监视目标已达上限")
        watch = {
            "id": f"cw_{uuid4().hex[:12]}", "space_id": space,
            "name": label[:120], "url": checked_url,
            "snapshot_hash": None, "snapshot_lines": [],
            "created_at": time.time(), "last_checked_at": None,
        }
        state["watches"].append(watch)
        _save(state, path)
    return {k: watch[k] for k in
            ("id", "space_id", "name", "url", "created_at")}


def list_watches(*, space_id: str,
                 path: Path | None = None) -> list[dict[str, Any]]:
    space = _require_space(space_id)
    state = _load(path)
    return [{
        "id": r["id"], "space_id": r["space_id"], "name": r["name"],
        "url": r["url"], "last_checked_at": r.get("last_checked_at"),
        "has_snapshot": r.get("snapshot_hash") is not None,
    } for r in state["watches"]
        if isinstance(r, dict) and r.get("space_id") == space]


def delete_watch(watch_id: str, *, space_id: str,
                 path: Path | None = None) -> None:
    space = _require_space(space_id)
    with _lock:
        state = _load(path)
        row = _find(state, watch_id, space)
        state["watches"].remove(row)
        _save(state, path)


def record_snapshot(watch_id: str, *, space_id: str, text: str,
                    path: Path | None = None) -> dict[str, Any]:
    """记录调用方合规取得的文本快照并与上一版 diff。

    本模块不发起任何网络请求；text 来源合规性由调用方
    既有渠道（rss/人工/批准抓取）负责。
    """
    space = _require_space(space_id)
    body = str(text or "")
    if len(body) > MAX_SNAPSHOT_CHARS:
        raise WatchError("快照文本超过上限")
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    digest = hashlib.sha256(
        "\n".join(lines).encode("utf-8")).hexdigest()
    with _lock:
        state = _load(path)
        row = _find(state, watch_id, space)
        first = row.get("snapshot_hash") is None
        changed = first or row.get("snapshot_hash") != digest
        old_lines = row.get("snapshot_lines") or []
        added = [line for line in lines if line not in old_lines]
        removed = [line for line in old_lines if line not in lines]
        row["snapshot_hash"] = digest
        row["snapshot_lines"] = lines[:2000]
        row["last_checked_at"] = time.time()
        _save(state, path)
    return {
        "watch_id": watch_id, "space_id": space,
        "changed": changed, "first": first,
        "added_lines": added[:MAX_DIFF_LINES] if changed else [],
        "removed_lines": removed[:MAX_DIFF_LINES] if changed else [],
        "snapshot_hash": digest,
    }
