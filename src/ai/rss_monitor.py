"""RSS/Atom 主动监测摄入（能力差距分片B，P1，Hughes 长期能力扩展）。

成熟开源真装入、唯一权威收敛，不造第二解析/第二调度/第二通知：

* 解析：feedparser 6.0.14（BSD-2-Clause，传递 feedparser-sgmllib
  PSF-2.0）唯一权威，RSS 0.9x/1.0/2.0、Atom 0.3/1.0 同一出口；
  本模块不手写 XML/feed 解析，feedparser 缺失即 fail-closed
  ``parse_error``，绝不回落自研解析冒充。
* 调度：挂既有 ``jarvis.bot.patrol`` 巡检链（LocalScheduler 唯一
  宿主），巡检每轮调 ``poll_due`` 只拉到期源；本模块不自带调度器。
* SSRF：复用 ``src.ai.net_guard.assert_safe_runtime_target`` 三层
  守卫（私网/环回/链路本地默认拒，DNS 解析后逐地址分类、解析结果
  线程级固定防 rebinding）；重定向逐跳复检；订阅登记时先做形状+
  字面地址校验，拉取时再走完整守卫。登记校验不做 DNS（离线可登
  记、拉取时守卫兜底），字面私网地址登记即拒。
* 账本：单一 ``rss-monitor.json``（atomic_write_json 原子落盘）；
  订阅与条目必带 ``space_id``，条目去重键 =
  sha256(space_id + guid|link|title+published)，同 Space 跨源去重、
  跨 Space 独立不串。
* 通知：新条目经既有 ``alert_push.emit_patrol_event`` 台账去重
  呈现（不碰 observability/alerts sink 面）；只提醒不代执行，
  对外发送恒走审批，本模块不发送任何对外内容。
* 失败诚实分档：``ok`` / ``not_modified``（304，非失败）/
  ``http_error`` / ``network_error`` / ``parse_error`` /
  ``ssrf_blocked``，逐源落 ``last_status`` 与连续失败计数，
  绝不把失败冒充成功或空 feed。
"""
from __future__ import annotations

import calendar
import hashlib
import html
import ipaddress
import json
import logging
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("jarvis.rss_monitor")

MIN_INTERVAL_SECONDS = 300
MAX_INTERVAL_SECONDS = 7 * 24 * 3600
DEFAULT_INTERVAL_SECONDS = 3600
_MAX_ENTRIES_PER_SPACE = 2000
_MAX_BODY_BYTES = 5 * 1024 * 1024
_FETCH_TIMEOUT = 15.0
_USER_AGENT = "JarvisRSSMonitor/1.0 (+https://liuhaoglobal.com)"
_LOCK = threading.Lock()

FAILURE_STATUSES = ("http_error", "network_error", "parse_error",
                    "ssrf_blocked")


class RssError(ValueError):
    """RSS 监测契约非法（fail-closed）。"""


class RssBlocked(RssError):
    """SSRF 守卫拒绝目标。"""


@dataclass
class FetchResult:
    status: int
    body: bytes = b""
    headers: Dict[str, str] = field(default_factory=dict)


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "rss-monitor.json", env_var="JARVIS_RSS_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    target = _store_path(path)
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return {"subscriptions": [], "entries": []}
    if not isinstance(raw, dict):
        return {"subscriptions": [], "entries": []}
    raw.setdefault("subscriptions", [])
    raw.setdefault("entries", [])
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    # 每 Space 条目封顶，防账本无限膨胀；按 fetched_at 留最新。
    by_space: Dict[str, List[Dict[str, Any]]] = {}
    for entry in state["entries"]:
        by_space.setdefault(str(entry.get("space_id")), []).append(entry)
    kept: List[Dict[str, Any]] = []
    for rows in by_space.values():
        rows.sort(key=lambda e: float(e.get("fetched_at") or 0))
        kept.extend(rows[-_MAX_ENTRIES_PER_SPACE:])
    state["entries"] = kept
    atomic_write_json(_store_path(path), state)


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise RssError("订阅必须带 space_id（Space 隔离，fail-closed）")
    return space


def validate_feed_url(url: Any) -> str:
    """登记时形状+字面地址校验（不做 DNS；拉取时 net_guard 全验）。"""
    value = str(url or "").strip()
    if not value:
        raise RssError("订阅源 URL 不能为空")
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise RssError("订阅源只支持 http/https 地址，已拒绝。")
    if parsed.username or parsed.password:
        raise RssError("订阅源地址不能包含用户名或密码，已拒绝。")
    host = parsed.hostname
    if not host:
        raise RssError("订阅源地址缺少合法主机名，已拒绝。")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        address = None
    if address is not None:
        from src.ai.net_guard import classify_address

        ip_class, segment = classify_address(address)
        if ip_class == "A":
            raise RssBlocked(
                f"订阅源指向私网/本机地址（{segment}），已按安全策略拒绝。")
    return value


def _validate_interval(value: Any) -> int:
    try:
        interval = int(value)
    except (TypeError, ValueError):
        raise RssError("拉取间隔必须是秒数") from None
    if interval < MIN_INTERVAL_SECONDS or interval > MAX_INTERVAL_SECONDS:
        raise RssError(
            f"拉取间隔须在 {MIN_INTERVAL_SECONDS}–{MAX_INTERVAL_SECONDS} 秒之间")
    return interval


def add_subscription(*, space_id: str, name: str, url: str,
                     interval_seconds: int = DEFAULT_INTERVAL_SECONDS,
                     enabled: bool = True,
                     path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    name = str(name or "").strip()
    if not name:
        raise RssError("订阅源必须有名称")
    clean_url = validate_feed_url(url)
    interval = _validate_interval(interval_seconds)
    sub = {
        "id": uuid.uuid4().hex[:16],
        "space_id": space,
        "name": name[:80],
        "url": clean_url,
        "interval_seconds": interval,
        "enabled": bool(enabled),
        "created_at": time.time(),
        "last_fetch_at": None,
        "last_status": None,
        "last_error": None,
        "consecutive_failures": 0,
        "etag": None,
        "last_modified": None,
    }
    with _LOCK:
        state = _load(path)
        state["subscriptions"].append(sub)
        _save(state, path)
    _audit("rss.subscription.add", "ok",
           {"subscription_id": sub["id"], "space_id": space})
    return dict(sub)


def list_subscriptions(*, space_id: str,
                       path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    state = _load(path)
    return [dict(s) for s in state["subscriptions"]
            if s.get("space_id") == space]


def _find_sub(state: Dict[str, Any], sub_id: str,
              space_id: Optional[str]) -> Dict[str, Any]:
    for sub in state["subscriptions"]:
        if sub.get("id") == sub_id and (
                space_id is None or sub.get("space_id") == space_id):
            return sub
    raise RssError("订阅源不存在")


def update_subscription(sub_id: str, *, space_id: str,
                        path: Optional[Path] = None,
                        name: Optional[str] = None,
                        url: Optional[str] = None,
                        interval_seconds: Optional[int] = None,
                        enabled: Optional[bool] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    with _LOCK:
        state = _load(path)
        sub = _find_sub(state, sub_id, space)
        if name is not None:
            cleaned = str(name).strip()
            if not cleaned:
                raise RssError("订阅源必须有名称")
            sub["name"] = cleaned[:80]
        if url is not None:
            sub["url"] = validate_feed_url(url)
            sub["etag"] = None
            sub["last_modified"] = None
        if interval_seconds is not None:
            sub["interval_seconds"] = _validate_interval(interval_seconds)
        if enabled is not None:
            sub["enabled"] = bool(enabled)
        _save(state, path)
        return dict(sub)


def delete_subscription(sub_id: str, *, space_id: str,
                        path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    with _LOCK:
        state = _load(path)
        sub = _find_sub(state, sub_id, space)
        state["subscriptions"] = [
            s for s in state["subscriptions"] if s.get("id") != sub_id]
        state["entries"] = [
            e for e in state["entries"]
            if e.get("subscription_id") != sub_id]
        _save(state, path)
    _audit("rss.subscription.delete", "ok",
           {"subscription_id": sub_id, "space_id": space})
    return {"id": sub["id"], "deleted": True}


# ---------------------------------------------------------------------------
# RSS view judgement adapter (dual-engine sixty-seventh A): the
# entries/status judgement lives ONLY in the TS core
# sidecar/src/rss-status.ts; this module keeps the ledger as
# single truth and identity-encodes Space / last_status strings
# to integer codes, so only codes, booleans and conversion
# outcome facts cross IPC -- never a title, url, guid,
# subscription name, Space id or credential. Core unavailable
# fails closed (raises); no view is fabricated and no Python
# fallback judgement runs.
# ---------------------------------------------------------------------------

def _rss_code_of(codes: dict[str, int], value: Any) -> int:
    """Shape conversion: identity code for strings, else -1.

    A non-string can never equal the string Space or a failure
    status, so -1 preserves the old equality outcome.
    """
    if not isinstance(value, str):
        return -1
    if value not in codes:
        codes[value] = len(codes)
    return codes[value]


def _rss_stamp_fact(value: Any, nan_codes: dict[int, int],
                    keepalive: list[float]) -> dict[str, Any]:
    """Shape conversion: float(value or 0) outcome fact.

    A NaN outcome also identity-encodes the converted object:
    the old tuple sort compares first elements with an
    identity-implies-equality shortcut, so two rows sharing
    one NaN object fall through to the second element while
    distinct NaN objects are incomparable. ``keepalive``
    holds the converted floats so ids cannot be reused
    mid-encoding.
    """
    if not value:
        return {"kind": "finite", "value": 0.0, "error": None,
                "nan_code": None}
    try:
        converted = float(value)
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        return {"kind": "finite", "value": None,
                "error": type(exc).__name__, "nan_code": None}
    if converted != converted:
        keepalive.append(converted)
        if id(converted) not in nan_codes:
            nan_codes[id(converted)] = len(nan_codes)
        return {"kind": "nan", "value": None, "error": None,
                "nan_code": nan_codes[id(converted)]}
    if converted in (float("inf"), float("-inf")):
        kind = "inf" if converted > 0 else "-inf"
        number = None
    else:
        kind, number = "finite", converted
    return {"kind": kind, "value": number, "error": None,
            "nan_code": None}


def _rss_entry_facts(entries: Any, codes: dict[str, int]) -> list[dict[str, Any]]:
    nan_codes: dict[int, int] = {}
    keepalive: list[float] = []
    return [{
        "space_code": _rss_code_of(codes, entry.get("space_id")),
        "published": _rss_stamp_fact(entry.get("published_at"),
                                     nan_codes, keepalive),
        "fetched": _rss_stamp_fact(entry.get("fetched_at"),
                                   nan_codes, keepalive),
        "has_title": "title" in entry,
        "published_truthy": bool(entry.get("published_at")),
    } for entry in entries]


def _rss_raise(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error == "KeyError":
        raise KeyError("title")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}.get(
                   error, ValueError)(
                       f"rss view conversion failed: {error}")


def list_entries(*, space_id: str, limit: int = 50,
                 path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    state = _load(path)
    entries = state["entries"]
    codes: Dict[str, int] = {}
    space_code = _rss_code_of(codes, space)
    facts = _rss_entry_facts(entries, codes)
    if limit:
        try:
            limit_fact: dict[str, Any] = {
                "truthy": True, "value": str(int(limit)), "error": None}
        except Exception as exc:  # noqa: BLE001 - error name is the fact
            limit_fact = {"truthy": True, "value": None,
                          "error": type(exc).__name__}
    else:
        limit_fact = {"truthy": False, "value": None, "error": None}
    from src.dual_engine.rss_status import default_client

    verdict = default_client().call("entries", space, {
        "space_code": space_code, "entries": facts, "limit": limit_fact,
    })
    _rss_raise(verdict)
    return [dict(entries[index]) for index in verdict["kept"]]


def status(*, space_id: str,
           path: Optional[Path] = None) -> Dict[str, Any]:
    """计数+最近条目标题（前端单通道消费；必带 space_id 隔离）。"""
    space = _require_space(space_id)
    state = _load(path)
    codes: Dict[str, int] = {}
    space_code = _rss_code_of(codes, space)
    failure_codes = [_rss_code_of(codes, name) for name in FAILURE_STATUSES]
    subs = [{
        "space_code": _rss_code_of(codes, sub.get("space_id")),
        "enabled": bool(sub.get("enabled")),
        "status_code": _rss_code_of(codes, sub.get("last_status")),
    } for sub in state["subscriptions"]]
    # The old judgement reloaded the ledger for the latest pick
    # (list_entries limit=1) while counts came from the first
    # load; keep both reads, in the same order.
    latest_entries = _load(path)["entries"]
    entry_facts = _rss_entry_facts(latest_entries, codes)
    first_codes = [_rss_code_of(codes, entry.get("space_id"))
                   for entry in state["entries"]]
    from src.dual_engine.rss_status import default_client

    verdict = default_client().call("status", space, {
        "space_code": space_code,
        "failure_codes": failure_codes,
        "subs": subs,
        "entries": entry_facts,
        "first_entry_space_codes": first_codes,
    })
    _rss_raise(verdict)
    latest_index = verdict["latest_index"]
    latest = (latest_entries[latest_index]
              if latest_index is not None else None)
    return {
        "subscriptions": verdict["subscriptions"],
        "enabled": verdict["enabled"],
        "entries": verdict["entries"],
        "failing": verdict["failing"],
        "latest_title": latest["title"] if latest is not None else None,
        "latest_at": (latest.get(verdict["latest_at_from"])
                      if latest is not None else None),
    }


# --------------------------------------------------------------------- #
# 拉取：net_guard 守卫 + 条件 GET + feedparser 唯一解析
# --------------------------------------------------------------------- #

def _guard(url: str) -> None:
    from src.ai.net_guard import (
        RuntimeTargetRejected, assert_safe_runtime_target,
        request_uses_proxy)

    try:
        assert_safe_runtime_target(
            url, context="RSS订阅源", proxied=request_uses_proxy(url))
    except RuntimeTargetRejected as exc:
        raise RssBlocked(str(exc)) from exc


class _CheckedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """重定向逐跳复检，防 302 跳私网（同 web_research 口径）。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _guard(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _default_fetcher(url: str, *, etag: Optional[str] = None,
                     modified: Optional[str] = None,
                     timeout: float = _FETCH_TIMEOUT) -> FetchResult:
    _guard(url)
    headers = {"User-Agent": _USER_AGENT,
               "Accept": "application/rss+xml, application/atom+xml, "
                         "application/xml, text/xml, */*"}
    if etag:
        headers["If-None-Match"] = etag
    if modified:
        headers["If-Modified-Since"] = modified
    request = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(_CheckedRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            body = response.read(_MAX_BODY_BYTES + 1)
            return FetchResult(
                status=int(response.status), body=body[:_MAX_BODY_BYTES],
                headers={k: v for k, v in response.headers.items()})
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return FetchResult(status=304, body=b"", headers={})
        return FetchResult(status=int(exc.code), body=b"", headers={})


_TAG_RE = re.compile(r"<[^>]+>")


def _plain_text(value: Any, limit: int = 500) -> str:
    text = html.unescape(_TAG_RE.sub(" ", str(value or "")))
    return " ".join(text.split())[:limit]


def _entry_key(space_id: str, entry: Any) -> str:
    guid = str(getattr(entry, "id", "") or "").strip()
    link = str(getattr(entry, "link", "") or "").strip()
    title = str(getattr(entry, "title", "") or "").strip()
    published = str(getattr(entry, "published", "")
                    or getattr(entry, "updated", "") or "")
    identity = guid or link or f"{title}|{published}"
    return hashlib.sha256(
        f"{space_id}\n{identity}".encode("utf-8")).hexdigest()


def _published_at(entry: Any) -> Optional[float]:
    parsed = getattr(entry, "published_parsed", None) or getattr(
        entry, "updated_parsed", None)
    if parsed:
        try:
            return float(calendar.timegm(parsed))
        except (TypeError, ValueError, OverflowError):
            return None
    return None


def parse_feed(body: bytes) -> List[Dict[str, Any]]:
    """feedparser 唯一解析出口；坏 feed/无条目 fail-closed 抛错。"""
    try:
        import feedparser
    except ImportError as exc:  # 缺库不回落手写解析
        raise RssError("feedparser 未安装，RSS 解析不可用") from exc
    parsed = feedparser.parse(body)
    entries = list(getattr(parsed, "entries", []) or [])
    if not entries:
        raise RssError("feed 无可解析条目（格式错误或空 feed）")
    rows = []
    for entry in entries:
        title = _plain_text(getattr(entry, "title", ""), 200)
        link = str(getattr(entry, "link", "") or "").strip()
        if not title and not link:
            continue
        rows.append({
            "key": None,  # 由调用方按 space 填
            "title": title or link,
            "link": link,
            "summary": _plain_text(
                getattr(entry, "summary", "")
                or getattr(entry, "description", "")),
            "published_at": _published_at(entry),
            "_identity_entry": entry,
        })
    if not rows:
        raise RssError("feed 条目均无标题与链接，已拒绝入账")
    return rows


def fetch_subscription(sub_id: str, *, space_id: Optional[str] = None,
                       path: Optional[Path] = None,
                       fetcher: Optional[Callable[..., FetchResult]] = None,
                       guard: Optional[Callable[[str], None]] = None,
                       now: Optional[float] = None) -> Dict[str, Any]:
    """拉取一个订阅源；结果诚实分档，失败不冒充、成功才入账。"""
    ts = float(now if now is not None else time.time())
    fetch = fetcher or _default_fetcher
    with _LOCK:
        state = _load(path)
        sub = _find_sub(state, sub_id, space_id)
        snapshot = dict(sub)
    result: Dict[str, Any] = {
        "subscription_id": sub_id, "space_id": snapshot["space_id"],
        "status": "ok", "new_entries": 0, "total_entries": 0,
        "http_status": None, "error": None,
    }
    try:
        if guard is not None:
            guard(snapshot["url"])
        # 默认 fetcher 内含 net_guard 全验+重定向复检；注入 fetcher
        # 的测试路径由注入方负责（生产恒走默认 fetcher）。
        fetched = fetch(snapshot["url"], etag=snapshot.get("etag"),
                        modified=snapshot.get("last_modified"),
                        timeout=_FETCH_TIMEOUT)
    except RssBlocked as exc:
        return _record_failure(state, sub_id, path, ts, result,
                               "ssrf_blocked", str(exc))
    except Exception as exc:  # noqa: BLE001 - 网络层失败分档不抛
        return _record_failure(state, sub_id, path, ts, result,
                               "network_error", type(exc).__name__)
    result["http_status"] = fetched.status
    if fetched.status == 304:
        result["status"] = "not_modified"
        with _LOCK:
            state = _load(path)
            sub = _find_sub(state, sub_id, space_id)
            sub["last_fetch_at"] = ts
            sub["last_status"] = "not_modified"
            sub["last_error"] = None
            sub["consecutive_failures"] = 0
            result["total_entries"] = _space_entry_count(
                state, snapshot["space_id"])
            _save(state, path)
        return result
    if fetched.status != 200:
        return _record_failure(
            state, sub_id, path, ts, result, "http_error",
            f"HTTP {fetched.status}")
    try:
        rows = parse_feed(fetched.body)
    except RssError as exc:
        return _record_failure(state, sub_id, path, ts, result,
                               "parse_error", str(exc))
    with _LOCK:
        state = _load(path)
        sub = _find_sub(state, sub_id, space_id)
        known = {e.get("key") for e in state["entries"]
                 if e.get("space_id") == snapshot["space_id"]}
        fresh = []
        for row in rows:
            key = _entry_key(snapshot["space_id"],
                             row.pop("_identity_entry"))
            if key in known:
                continue
            known.add(key)
            fresh.append({
                "id": key[:16], "key": key,
                "space_id": snapshot["space_id"],
                "subscription_id": sub_id,
                "source_name": snapshot["name"],
                "title": row["title"], "link": row["link"],
                "summary": row["summary"],
                "published_at": row["published_at"],
                "fetched_at": ts,
            })
        state["entries"].extend(fresh)
        sub["last_fetch_at"] = ts
        sub["last_status"] = "ok"
        sub["last_error"] = None
        sub["consecutive_failures"] = 0
        headers = {k.lower(): v for k, v in (fetched.headers or {}).items()}
        if headers.get("etag"):
            sub["etag"] = headers["etag"]
        if headers.get("last-modified"):
            sub["last_modified"] = headers["last-modified"]
        result["new_entries"] = len(fresh)
        result["total_entries"] = _space_entry_count(
            state, snapshot["space_id"])
        result["fresh_titles"] = [e["title"] for e in fresh[:5]]
        _save(state, path)
    _audit("rss.fetch", "ok", {
        "subscription_id": sub_id, "space_id": snapshot["space_id"],
        "new_entries": result["new_entries"]})
    return result


def _space_entry_count(state: Dict[str, Any], space_id: str) -> int:
    return sum(1 for e in state["entries"]
               if e.get("space_id") == space_id)


def _record_failure(state: Dict[str, Any], sub_id: str,
                    path: Optional[Path], ts: float,
                    result: Dict[str, Any], status: str,
                    error: str) -> Dict[str, Any]:
    with _LOCK:
        state = _load(path)
        try:
            sub = _find_sub(state, sub_id, None)
        except RssError:
            sub = None
        if sub is not None:
            sub["last_fetch_at"] = ts
            sub["last_status"] = status
            sub["last_error"] = error[:200]
            sub["consecutive_failures"] = int(
                sub.get("consecutive_failures") or 0) + 1
            result["total_entries"] = _space_entry_count(
                state, sub["space_id"])
            _save(state, path)
    result["status"] = status
    result["error"] = error
    _audit("rss.fetch", status, {"subscription_id": sub_id})
    return result


def poll_due(*, path: Optional[Path] = None,
             fetcher: Optional[Callable[..., FetchResult]] = None,
             notifier: Optional[Callable[..., Any]] = None,
             now: Optional[float] = None) -> Dict[str, Any]:
    """巡检链每轮调用：只拉到期且启用的源，新条目经既有通知面呈现。

    不自带调度（挂 jarvis.bot.patrol）；通知 best-effort，失败不
    拖垮拉取；对外发送不在本模块发生，恒走审批面。
    """
    ts = float(now if now is not None else time.time())
    state = _load(path)
    due = []
    for sub in state["subscriptions"]:
        if not sub.get("enabled"):
            continue
        last = sub.get("last_fetch_at")
        if last is None or ts - float(last) >= int(
                sub.get("interval_seconds") or DEFAULT_INTERVAL_SECONDS):
            due.append(sub)
    report = {"polled": 0, "new_entries": 0, "errors": 0, "results": []}
    for sub in due:
        out = fetch_subscription(sub["id"], path=path, fetcher=fetcher,
                                 now=ts)
        report["polled"] += 1
        report["new_entries"] += int(out.get("new_entries") or 0)
        if out.get("status") in FAILURE_STATUSES:
            report["errors"] += 1
        report["results"].append({
            "subscription_id": sub["id"], "status": out.get("status"),
            "new_entries": out.get("new_entries")})
        if out.get("new_entries"):
            _notify(sub, out, notifier)
    return report


def _notify(sub: Dict[str, Any], out: Dict[str, Any],
            notifier: Optional[Callable[..., Any]]) -> None:
    titles = "；".join(out.get("fresh_titles") or [])
    title = f"订阅监测有新条目：{sub.get('name')}"
    body = (f"「{sub.get('name')}」新增 {out['new_entries']} 条"
            + (f"：{titles}" if titles else "")
            + "。已入账，可在订阅监测查看；未代你对外发送任何内容。")
    try:
        if notifier is None:
            from src.tasks.alert_push import emit_patrol_event

            notifier = emit_patrol_event
        notifier(f"rss:{sub['id']}:{int(time.time())}", title, body,
                 account=None)
    except Exception:  # noqa: BLE001 - 通知失败不拖垮拉取
        logger.warning("rss notify failed", exc_info=True)


def _audit(action: str, outcome: str, details: Dict[str, Any]) -> None:
    try:
        from src.common.state_audit import state_change_audit

        state_change_audit(action, "rss_monitor", outcome, details,
                           fallback_principal="rss_monitor",
                           log_label="rss audit failed", logger=logger)
    except Exception:  # noqa: BLE001 - 审计失败不拖垮主流程
        logger.warning("rss audit failed", exc_info=True)


__all__ = [
    "DEFAULT_INTERVAL_SECONDS", "FAILURE_STATUSES", "FetchResult",
    "MAX_INTERVAL_SECONDS", "MIN_INTERVAL_SECONDS", "RssBlocked",
    "RssError", "add_subscription", "delete_subscription",
    "fetch_subscription", "list_entries", "list_subscriptions",
    "parse_feed", "poll_due", "status", "update_subscription",
    "validate_feed_url",
]
