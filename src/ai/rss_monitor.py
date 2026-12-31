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
  记、拉取时守卫兜底），字面私网地址登记即拒。模型服务的本地推理
  回环端口豁免不适用于 RSS：localhost/回环字面量任何端口、任何
  重定向跳一律拒（2026-12-24 closeout 收窄）。
* 账本：单一 ``rss-monitor.json``（atomic_write_json 原子落盘，
  整段 read-modify-write 在跨进程文件锁内
  ``json_ledger_write_txn``，多进程并发不丢更新；拉取网络
  IO 恒在锁外，锁内重读重核）；
  账本损坏/形状非法 fail-closed 抛错且原文件保留，绝不吞成空账本
  后被下一次写入覆盖。订阅与条目必带 ``space_id``；条目去重键
  v2 域分离（guid 按订阅源作用域、链接跨源去重、旧键仍识别），
  跨 Space 独立不串；上限淘汰条目留墓碑键防重拉重复提醒。
* 通知：新条目经既有 ``alert_push.emit_patrol_event`` 台账去重
  呈现（不碰 observability/alerts sink 面）；只提醒不代执行，
  对外发送恒走审批，本模块不发送任何对外内容。
* 失败诚实分档：``ok`` / ``not_modified``（304，非失败）/
  ``http_error`` / ``network_error`` / ``parse_error`` /
  ``ssrf_blocked``，逐源落 ``last_status`` 与连续失败计数，
  绝不把失败冒充成功或空 feed。
* 订阅判定：订阅 CRUD 判定唯一权威是 TS 核心
  ``sidecar/src/rss-subscription-judgement.ts``（双引擎 297A
  真移植，判定形态 Paperclip MIT validators，IPC
  ``rss.subscription``）：Space 必填门、add 名称/间隔/enabled
  门与 80 截断、每 Space 200 上限、id 碰撞、list 按 Space
  选取、find 首命中、update 字段门与改 URL 清校验器、delete
  同 Space 同源级联选取。此前 Python 判定已删，本模块只做
  旧序探针适配，typed facts 进 IPC（等值/真值布尔、文本
  长度、钳制间隔值），space/name/url/id 原文不进 IPC 本地
  回填；SSRF 字面地址校验（validate_feed_url）/feedparser
  解析/net_guard/账本 IO/锁/时钟/uuid/审计留 Python。核心
  不可用上抛 fail-closed，绝不本地编造判定。收窄登记：
  网关有界 plain str/int/bool 输入与 JSON 形账本行。怪癖
  保：名称门先于 URL 门先于间隔门、上限只数同 Space 且在
  新行构建后查、改 URL 才清 etag/last_modified、delete 不
  连带他 Space 同 id 行、find 无 Space 时任意 Space 命中。
"""
from __future__ import annotations

import calendar
import hashlib
import html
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

from src.common.redirect_guard import CredentialSafeRedirectHandler
from src.common.bool_value import parse_bool
from src.common.poll_value import poll_count, poll_enabled, poll_now_or_raise
from src.common.deadline_value import monotonic_deadline, wait_seconds_or_default
from src.common.policy_value import HTTP_SCHEMES

logger = logging.getLogger("jarvis.rss_monitor")

MIN_INTERVAL_SECONDS = 300
MAX_INTERVAL_SECONDS = 7 * 24 * 3600
DEFAULT_INTERVAL_SECONDS = 3600
_MAX_ENTRIES_PER_SPACE = 2000
_MAX_SEEN_KEYS_PER_SPACE = 10000
_MAX_SUBSCRIPTIONS_PER_SPACE = 200
_MAX_ENTRIES_PER_FETCH = 500
_MAX_ITEM_TAGS = 5000
_MAX_BODY_BYTES = 5 * 1024 * 1024
_MAX_URL_LENGTH = 2048
_MAX_LINK_LENGTH = 2048
_MAX_VALIDATOR_LENGTH = 512
_MAX_POLL_PER_ROUND = 50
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
    truncated: bool = False


def _sub_judge(envelope: str, params: dict[str, Any],
               errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.rss_subscription_judgement import judge

    verdict = judge("rss_subscription", envelope, params)
    from src.common.rss_value import (
        rss_subscription_verdict_or_none)

    if rss_subscription_verdict_or_none(verdict, params) is None:
        raise RssError(
            "RSS 订阅判定形状非法，已停止操作（fail-closed）。")
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"rss subscription probe {source} failed "
            "without a captured error")
    return verdict


def _interval_fact(value: Any,
                   errors: dict[str, BaseException]) -> dict[str, Any]:
    """Probe the legacy int() conversion; only the
    clamped value fact crosses IPC (exact in range)."""
    from src.common.rss_value import rss_interval_or_none

    interval = rss_interval_or_none(value)
    if interval is None:
        errors["interval_probe"] = RssError("拉取间隔必须是秒数")
        return {"interval_error": True, "interval_value": 0}
    clamped = max(MIN_INTERVAL_SECONDS - 1,
                  min(interval, MAX_INTERVAL_SECONDS + 1))
    return {"interval_error": False, "interval_value": clamped}


def _url_fact(url: Any,
              errors: dict[str, BaseException]) -> tuple:
    """Run the SSRF literal-address check in legacy
    order (stays Python); capture its refusal for
    the TS gate ordering."""
    try:
        return validate_feed_url(url), False
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["url_probe"] = exc
        return "", True


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "rss-monitor.json", env_var="JARVIS_RSS_STORE"))


def _safe_float(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number and abs(number) != float("inf") \
        else 0.0


def _safe_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _load(path: Optional[Path] = None) -> dict[str, Any]:
    """读账本：文件不存在=空账本；损坏/形状非法 fail-closed。

    旧实现把一切异常吞成空账本，下一次写入即覆盖损坏文件，
    订阅与条目静默全丢。现在抛 RssError 且原文件原样保留，
    待人工恢复；绝不冒充空账本继续运行。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"subscriptions": [], "entries": [], "seen_keys": []}
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise RssError(
            f"RSS 账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    from src.common.rss_value import rss_ledger_or_none

    raw = rss_ledger_or_none(text)
    if raw is None:
        raise RssError(
            "RSS 账本已损坏（JSON/形状非法），已停止操作，"
            "原文件保留待恢复。")
    return raw


def _txn(path: Optional[Path] = None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_LOCK, description="RSS 账本")


def _save(state: dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    # 每 Space 条目封顶，防账本无限膨胀；按 fetched_at（同批以
    # published_at 次序）留最新。被淘汰条目留墓碑键（seen_keys），
    # 否则下轮重拉会被当新条目重复入账+重复提醒（churn）。
    seen: list[dict[str, Any]] = list(state.setdefault("seen_keys", []))
    seen_known = {(str(r.get("space_id")), r.get("key")) for r in seen}
    by_space: dict[str, list[dict[str, Any]]] = {}
    for entry in state["entries"]:
        by_space.setdefault(str(entry.get("space_id")), []).append(entry)
    kept: list[dict[str, Any]] = []
    for space, rows in by_space.items():
        rows.sort(key=lambda e: (_safe_float(e.get("fetched_at")),
                                 _safe_float(e.get("published_at"))))
        evicted = rows[:-_MAX_ENTRIES_PER_SPACE] \
            if len(rows) > _MAX_ENTRIES_PER_SPACE else []
        kept.extend(rows[-_MAX_ENTRIES_PER_SPACE:])
        for entry in evicted:
            key = entry.get("key")
            if not isinstance(key, str) or (space, key) in seen_known:
                continue
            seen_known.add((space, key))
            seen.append({
                "space_id": entry.get("space_id"),
                "subscription_id": entry.get("subscription_id"),
                "key": key,
                "link_key": entry.get("link_key") or _link_key(
                    str(entry.get("space_id")), str(entry.get("link") or "")),
            })
    state["entries"] = kept
    seen_by_space: dict[str, list[dict[str, Any]]] = {}
    for row in seen:
        seen_by_space.setdefault(str(row.get("space_id")), []).append(row)
    state["seen_keys"] = [
        row for rows in seen_by_space.values()
        for row in rows[-_MAX_SEEN_KEYS_PER_SPACE:]]
    atomic_write_json(_store_path(path), state)


def _require_space(space_id: Any) -> str:
    from src.common.rss_value import rss_space_or_none

    errors: dict[str, BaseException] = {}
    judged = rss_space_or_none(space_id)
    if judged is None and space_id not in (None, ""):
        raise RssError("订阅必须带合法 space_id（fail-closed）")
    space = (judged or "").strip()
    from src.dual_engine.rss_subscription_judgement import GLOBAL_SPACE

    verdict = _sub_judge(
        space or GLOBAL_SPACE,
        {"phase": "space", "space_empty": not space,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise RssError("订阅必须带 space_id（Space 隔离，fail-closed）")
    return space


def _literal_address(host: str):
    """字面 IP（含 inet_aton 数字形态）解析；非字面主机名返回 None。

    判定归 net_guard.literal_ip_address 唯一权威（url-sweep 收敛：
    旧本地正则漏 127.0x1 混合形态）。
    """
    from src.ai.net_guard import literal_ip_address

    try:
        return literal_ip_address(host)
    except ValueError:
        raise RssError("订阅源地址主机名不合法，已拒绝。") from None


def validate_feed_url(url: Any) -> str:
    """登记时形状+字面地址校验（不做 DNS；拉取时 net_guard 全验）。

    localhost/回环/私网字面量任何端口一律拒：本地推理端口豁免
    是模型服务的口径，RSS 订阅（含重定向跳）不适用。
    """
    from src.common.rss_value import rss_text_or_none

    judged = rss_text_or_none(url, _MAX_URL_LENGTH)
    if judged is None:
        raise RssError("订阅源 URL 形状非法，已拒绝。")
    value = judged.strip()
    if "\\" in value:
        raise RssError("订阅源地址包含非法字符，已拒绝。")
    if not value:
        raise RssError("订阅源 URL 不能为空")
    if len(value) > _MAX_URL_LENGTH:
        raise RssError("订阅源地址过长，已拒绝。")
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in value):
        raise RssError("订阅源地址包含非法空白/控制字符，已拒绝。")
    parsed = urlparse(value)
    if parsed.scheme not in HTTP_SCHEMES:
        raise RssError("订阅源只支持 http/https 地址，已拒绝。")
    if parsed.username or parsed.password:
        raise RssError("订阅源地址不能包含用户名或密码，已拒绝。")
    # One canonical feed URL (rss authority): case/trailing-dot/
    # default-port/fragment spellings are the same subscription,
    # shadow hosts refuse (feed-check-b).
    from src.common.rss_value import rss_link_or_empty

    canonical = rss_link_or_empty(value)
    if not canonical:
        raise RssError("订阅源 URL 形状非法，已拒绝。")
    value = canonical.split("#", 1)[0]
    parsed = urlparse(value)
    host = parsed.hostname
    if not host:
        raise RssError("订阅源地址缺少合法主机名，已拒绝。")
    try:
        parsed.port
    except ValueError:
        raise RssError("订阅源地址端口不合法，已拒绝。") from None
    normalized = host.lower().rstrip(".")
    if normalized == "localhost" or normalized.endswith(".localhost"):
        raise RssBlocked("订阅源指向本机地址，已按安全策略拒绝。")
    address = _literal_address(host)
    if address is not None:
        from src.ai.net_guard import classify_address

        ip_class, segment = classify_address(address)
        if ip_class != "C":
            raise RssBlocked(
                f"订阅源指向私网/本机地址（{segment}），已按安全策略拒绝。")
    return value


def _validate_interval(value: Any) -> int:
    errors: dict[str, BaseException] = {}
    fact = _interval_fact(value, errors)
    from src.dual_engine.rss_subscription_judgement import GLOBAL_SPACE

    verdict = _sub_judge(
        GLOBAL_SPACE, {"phase": "interval", **fact}, errors)
    if verdict.get("action") == "refuse_interval_range":
        raise RssError(
            f"拉取间隔须在 {MIN_INTERVAL_SECONDS}–"
            f"{MAX_INTERVAL_SECONDS} 秒之间")
    return int(verdict["interval"])


def add_subscription(*, space_id: str, name: str, url: str,
                     interval_seconds: int = DEFAULT_INTERVAL_SECONDS,
                     enabled: bool = True,
                     path: Optional[Path] = None) -> dict[str, Any]:
    space = _require_space(space_id)
    from src.common.rss_value import (
        rss_enabled_or_none, rss_text_or_none)

    enabled = rss_enabled_or_none(enabled)
    if enabled is None:
        raise RssError("订阅启用状态必须是真假值")
    judged_name = rss_text_or_none(name, 4096, whitespace=True)
    if judged_name is None:
        raise RssError("订阅源名称形状非法")
    errors: dict[str, BaseException] = {}
    cleaned_name = " ".join(judged_name.split())
    clean_url, url_error = _url_fact(url, errors)
    fact = _interval_fact(interval_seconds, errors)
    verdict = _sub_judge(space, {
        "phase": "add_gate",
        "name_empty": not cleaned_name,
        "name_length": len(cleaned_name),
        "url_error": url_error,
        **fact,
        "enabled": enabled,
    }, errors)
    if verdict.get("action") == "refuse_name":
        raise RssError("订阅源必须有名称")
    if verdict.get("action") == "refuse_interval_range":
        raise RssError(
            f"拉取间隔须在 {MIN_INTERVAL_SECONDS}–"
            f"{MAX_INTERVAL_SECONDS} 秒之间")
    sub = {
        "id": uuid.uuid4().hex[:16],
        "space_id": space,
        "name": cleaned_name[:int(verdict["name_keep"])],
        "url": clean_url,
        "interval_seconds": int(verdict["interval"]),
        "enabled": bool(verdict["enabled"]),
        "created_at": time.time(),
        "last_fetch_at": None,
        "last_status": None,
        "last_error": None,
        "consecutive_failures": 0,
        "etag": None,
        "last_modified": None,
    }
    with _txn(path):
        state = _load(path)
        existing = state["subscriptions"]
        cap = _sub_judge(space, {
            "phase": "add_cap",
            "space_eq": [bool(s.get("space_id") == space)
                         for s in existing],
            # Cap value travels as a typed fact so this constant is
            # the single source (TS core keeps 200 only as the
            # absent-fact parity default).
            "cap": _MAX_SUBSCRIPTIONS_PER_SPACE,
        }, {})
        if cap.get("action") == "refuse_cap":
            raise RssError(
                f"该 Space 订阅源已达上限 "
                f"{_MAX_SUBSCRIPTIONS_PER_SPACE} 个，请先删除不再需要的源。")
        while _sub_judge(space, {
                "phase": "id_collision",
                "matches": [bool(s.get("id") == sub["id"])
                            for s in existing],
        }, {}).get("collision"):
            sub["id"] = uuid.uuid4().hex[:16]
        existing.append(sub)
        _save(state, path)
    _audit("rss.subscription.add", "ok",
           {"subscription_id": sub["id"], "space_id": space})
    return dict(sub)


def list_subscriptions(*, space_id: str,
                       path: Optional[Path] = None) -> list[dict[str, Any]]:
    space = _require_space(space_id)
    state = _load(path)
    rows = state["subscriptions"]
    verdict = _sub_judge(space, {
        "phase": "list",
        "space_eq": [bool(s.get("space_id") == space) for s in rows],
    }, {})
    return [dict(rows[index]) for index in verdict["indices"]]


def _find_sub(state: dict[str, Any], sub_id: str,
              space_id: Optional[str]) -> dict[str, Any]:
    from src.common.rss_value import rss_text_or_none

    judged_id = rss_text_or_none(sub_id, 256)
    if judged_id is None:
        raise RssError("订阅源不存在")
    sub_id = judged_id
    if space_id is not None:
        space_id = rss_text_or_none(space_id, 256)
    rows = state["subscriptions"]
    from src.dual_engine.rss_subscription_judgement import envelope_space_id

    verdict = _sub_judge(envelope_space_id(space_id), {
        "phase": "find",
        "space_present": space_id is not None,
        "id_eq": [bool(s.get("id") == sub_id) for s in rows],
        "space_eq": [bool(s.get("space_id") == space_id)
                     for s in rows],
    }, {})
    if verdict.get("action") == "refuse_missing":
        raise RssError("订阅源不存在")
    return rows[int(verdict["index"])]


def update_subscription(sub_id: str, *, space_id: str,
                        path: Optional[Path] = None,
                        name: Optional[str] = None,
                        url: Optional[str] = None,
                        interval_seconds: Optional[int] = None,
                        enabled: Optional[bool] = None) -> dict[str, Any]:
    space = _require_space(space_id)
    from src.common.rss_value import (
        rss_enabled_or_none, rss_text_or_none)

    if enabled is not None:
        enabled = rss_enabled_or_none(enabled)
        if enabled is None:
            raise RssError("订阅启用状态必须是真假值")
    judged_name = (
        rss_text_or_none(name, 4096, whitespace=True)
        if name is not None else "")
    if judged_name is None:
        raise RssError("订阅源名称形状非法")
    with _txn(path):
        state = _load(path)
        sub = _find_sub(state, sub_id, space)
        errors: dict[str, BaseException] = {}
        cleaned_name = " ".join(judged_name.split())
        clean_url, url_error = (
            _url_fact(url, errors) if url is not None else ("", False))
        fact = (
            _interval_fact(interval_seconds, errors)
            if interval_seconds is not None
            else {"interval_error": False, "interval_value": 0})
        verdict = _sub_judge(space, {
            "phase": "update_gate",
            "name_present": name is not None,
            "name_empty": not cleaned_name,
            "name_length": len(cleaned_name),
            "url_present": url is not None,
            "url_error": url_error,
            "interval_present": interval_seconds is not None,
            **fact,
            "enabled_present": enabled is not None,
            "enabled": enabled if enabled is not None else False,
        }, errors)
        if verdict.get("action") == "refuse_name":
            raise RssError("订阅源必须有名称")
        if verdict.get("action") == "refuse_interval_range":
            raise RssError(
                f"拉取间隔须在 {MIN_INTERVAL_SECONDS}–"
                f"{MAX_INTERVAL_SECONDS} 秒之间")
        if verdict.get("name_keep") is not None:
            sub["name"] = cleaned_name[:int(verdict["name_keep"])]
        if url is not None:
            sub["url"] = clean_url
            if verdict.get("clear_validators"):
                sub["etag"] = None
                sub["last_modified"] = None
        if verdict.get("interval") is not None:
            sub["interval_seconds"] = int(verdict["interval"])
        if verdict.get("enabled") is not None:
            sub["enabled"] = bool(verdict["enabled"])
        _save(state, path)
        return dict(sub)


def delete_subscription(sub_id: str, *, space_id: str,
                        path: Optional[Path] = None) -> dict[str, Any]:
    space = _require_space(space_id)
    from src.common.rss_value import rss_text_or_none

    judged_id = rss_text_or_none(sub_id, 256)
    if judged_id is None:
        raise RssError("订阅源不存在")
    sub_id = judged_id
    with _txn(path):
        state = _load(path)
        subs = state["subscriptions"]
        entries = state["entries"]
        seen = state.get("seen_keys", [])
        verdict = _sub_judge(space, {
            "phase": "delete",
            "sub_id_eq": [bool(s.get("id") == sub_id) for s in subs],
            "sub_space_eq": [bool(s.get("space_id") == space)
                             for s in subs],
            "entry_id_eq": [
                bool(e.get("subscription_id") == sub_id)
                for e in entries],
            "entry_space_eq": [bool(e.get("space_id") == space)
                               for e in entries],
            "seen_id_eq": [
                bool(r.get("subscription_id") == sub_id)
                for r in seen],
            "seen_space_eq": [bool(r.get("space_id") == space)
                              for r in seen],
        }, {})
        if verdict.get("action") == "refuse_missing":
            raise RssError("订阅源不存在")
        found_id = subs[int(verdict["index"])]["id"]
        # 条目/墓碑只删本 Space 本源的，绝不连带他 Space 同 id 行
        state["subscriptions"] = [
            subs[index] for index in verdict["keep_subscriptions"]]
        state["entries"] = [
            entries[index] for index in verdict["keep_entries"]]
        state["seen_keys"] = [
            seen[index] for index in verdict["keep_seen"]]
        _save(state, path)
    _audit("rss.subscription.delete", "ok",
           {"subscription_id": sub_id, "space_id": space})
    return {"id": found_id, "deleted": True}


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

    params = {
        "space_code": space_code, "entries": facts,
        "limit": limit_fact}
    verdict = default_client().call("entries", space, params)
    from src.common.rss_value import rss_status_verdict_or_none

    if rss_status_verdict_or_none(
            verdict, "entries", params) is None:
        raise RssError(
            "RSS 条目判定形状非法，已停止操作（fail-closed）。")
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
        "enabled": parse_bool(sub.get("enabled")),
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

    params = {
        "space_code": space_code,
        "failure_codes": failure_codes,
        "subs": subs,
        "entries": entry_facts,
        "first_entry_space_codes": first_codes,
    }
    verdict = default_client().call("status", space, params)
    from src.common.rss_value import rss_status_verdict_or_none

    if rss_status_verdict_or_none(
            verdict, "status", params) is None:
        raise RssError(
            "RSS 状态判定形状非法，已停止操作（fail-closed）。")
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
    """拉取/重定向逐跳全验：形状+字面地址（validate_feed_url，
    含 localhost/回环任何端口一律拒，不借本地推理豁免）再走
    net_guard DNS 逐地址分类+解析固定。DNS 解析失败是网络
    故障不是 SSRF，分档 network_error 不冒充 ssrf_blocked。"""
    from src.ai.net_guard import (
        RuntimeTargetRejected, assert_safe_runtime_target,
        request_uses_proxy)

    try:
        validate_feed_url(url)
    except RssBlocked:
        raise
    except RssError as exc:
        raise RssBlocked(str(exc)) from exc
    try:
        assert_safe_runtime_target(
            url, context="RSS订阅源", proxied=request_uses_proxy(url))
    except RuntimeTargetRejected as exc:
        if getattr(exc, "kind", "") == "dns_failed":
            raise ConnectionError(str(exc)) from exc
        raise RssBlocked(str(exc)) from exc


class _CheckedRedirectHandler(CredentialSafeRedirectHandler):
    """重定向逐跳复检，防 302 跳私网（同 web_research 口径）。

    跨源剥凭据头与条件 GET 头、https 跳 http 一律拒，判定归
    redirect_guard 唯一权威；本类只加逐跳 SSRF 复检，拒绝保
    RssBlocked 错误类型。
    """

    def __init__(self):
        super().__init__(refuse_downgrade=True,
                         refusal_error=lambda m: RssBlocked(m))

    def validate_target(self, url):
        _guard(url)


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
    timeout = wait_seconds_or_default(timeout, _FETCH_TIMEOUT, low=0.1, high=300.0)
    deadline = monotonic_deadline(timeout, _FETCH_TIMEOUT, low=0.1, high=300.0)
    try:
        with opener.open(request, timeout=timeout) as response:
            # 分块读+总时限：socket timeout 只管单次 recv，慢滴
            # body 可无限拖住巡检线程；超上限标记 truncated，
            # 绝不静默截断后当完整 feed 入账落校验器。
            chunks: List[bytes] = []
            total = 0
            truncated = False
            while True:
                if time.monotonic() > deadline:
                    raise TimeoutError("RSS 拉取超过总时限")
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX_BODY_BYTES:
                    truncated = True
                    chunks.append(
                        chunk[:_MAX_BODY_BYTES - (total - len(chunk))])
                    break
                chunks.append(chunk)
            return FetchResult(
                status=int(response.status), body=b"".join(chunks),
                headers={k: v for k, v in response.headers.items()},
                truncated=truncated)
    except urllib.error.HTTPError as exc:
        try:
            headers_out = {k: v for k, v in exc.headers.items()} \
                if exc.headers else {}
            if exc.code == 304:
                # 304 可带新校验器，必须回传更新，防校验器陈旧
                return FetchResult(status=304, body=b"",
                                   headers=headers_out)
            return FetchResult(status=int(exc.code), body=b"", headers={})
        finally:
            exc.close()


_TAG_RE = re.compile(r"<[^>]+>")


def _plain_text(value: Any, limit: int = 500) -> str:
    from src.common.rss_value import rss_display_text

    if not isinstance(value, str):
        return ""
    text = html.unescape(_TAG_RE.sub(" ", str.__str__(value)))
    return rss_display_text(text, limit)


def _key_of(parts: List[Any]) -> str:
    return hashlib.sha256(json.dumps(
        parts, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def _link_key(space_id: str, link: str) -> Optional[str]:
    if not link:
        return None
    return _key_of(["rss2", space_id, "link", link])


def _entry_keys(space_id: str, subscription_id: str, entry: Any,
                link: str):
    """去重键 v2（域分离 JSON 元组，防拼接歧义碰撞）。

    返回 (primary, link_key, legacy)：
    * guid 只在所属 feed 内唯一（RSS 规范），故 primary 按
      订阅源作用域——两源同为通用 guid "1" 不再互相吞条目；
    * link_key 跨源：同文转载/换源同链接仍去重；
    * legacy 是旧版键，升级后识别存量条目不重复入账。
    """
    guid = str(getattr(entry, "id", "") or "").strip()
    raw_link = str(getattr(entry, "link", "") or "").strip()
    title = str(getattr(entry, "title", "") or "").strip()
    published = str(getattr(entry, "published", "")
                    or getattr(entry, "updated", "") or "")
    link_key = _link_key(space_id, link)
    if guid:
        primary = _key_of(["rss2", space_id, "guid",
                           subscription_id, guid])
    elif link_key:
        primary = link_key
    else:
        primary = _key_of(["rss2", space_id, "title", title, published])
    legacy_identity = guid or raw_link or f"{title}|{published}"
    legacy = hashlib.sha256(
        f"{space_id}\n{legacy_identity}".encode("utf-8")).hexdigest()
    return primary, link_key, legacy


def _published_at(entry: Any) -> Optional[float]:
    parsed = getattr(entry, "published_parsed", None) or getattr(
        entry, "updated_parsed", None)
    if parsed:
        try:
            stamp = float(calendar.timegm(parsed))
        except (TypeError, ValueError, OverflowError):
            return None
        # Future stamps poison sorting/eviction and the ledger
        # read face drops them; parse agrees (feed-check-b).
        return stamp if 0 < stamp <= time.time() + 300 else None
    return None


_ENTITY_DECL_RE = re.compile(rb"<!ENTITY[^>]*>", re.IGNORECASE | re.DOTALL)
_ENTITY_REF_RE = re.compile(rb"&(?!#)[A-Za-z_][\w.-]*;")
_DOCTYPE_EXTERNAL_RE = re.compile(
    rb"<!DOCTYPE[^>\[]*\b(SYSTEM|PUBLIC)\b", re.IGNORECASE)
_ITEM_TAG_RE = re.compile(rb"<(item|entry)[\s>]", re.IGNORECASE)


def _reject_entity_bomb(body: bytes) -> None:
    """XML 炸弹前置守卫（feedparser 仍是唯一解析权威）。

    expat 自带放大限幅、外部实体不取（实测），但嵌套实体
    feed 会以 bozo 残条目形态被吞入账；外部/参数/嵌套实体
    声明一律 parse_error。简单字面实体（如 &nbsp;）放行。
    """
    if _DOCTYPE_EXTERNAL_RE.search(body):
        raise RssError("feed 含外部 DTD 声明，已按安全策略拒绝解析。")
    for decl in _ENTITY_DECL_RE.findall(body):
        upper = decl.upper()
        if b"SYSTEM" in upper or b"PUBLIC" in upper \
                or decl[8:].lstrip().startswith(b"%") \
                or _ENTITY_REF_RE.search(decl):
            raise RssError(
                "feed 含嵌套/外部实体声明，已按安全策略拒绝解析。")


def _clean_link(raw: Any, base_url: Optional[str]) -> str:
    from src.common.rss_value import rss_link_or_empty

    return rss_link_or_empty(raw, base_url)


def parse_feed(body: bytes,
               base_url: Optional[str] = None) -> List[Dict[str, Any]]:
    """feedparser 唯一解析出口；坏 feed fail-closed 抛错。

    合法空 feed（有版本、无条目、非 bozo）返回 []，由调用方
    按 ok/0 新条目落账，不冒充 parse_error 永久计失败。
    条目预计数封顶防 CPU 放大（2 万条目实测解析约 6 秒）；
    单次入账最多取前 _MAX_ENTRIES_PER_FETCH 条（feed 惯例
    最新在前）。
    """
    if not isinstance(body, (bytes, bytearray)) \
            or len(body) > _MAX_BODY_BYTES:
        raise RssError("feed 内容形状非法或超过大小上限，已拒绝解析。")
    body = bytes(body)
    try:
        import feedparser
    except ImportError as exc:  # 缺库不回落手写解析
        raise RssError("feedparser 未安装，RSS 解析不可用") from exc
    if len(_ITEM_TAG_RE.findall(body)) > _MAX_ITEM_TAGS:
        raise RssError("feed 条目数超过上限，已拒绝解析。")
    _reject_entity_bomb(body)
    parsed = feedparser.parse(body)
    entries = list(getattr(parsed, "entries", []) or [])
    if not entries:
        if getattr(parsed, "version", "") \
                and not getattr(parsed, "bozo", 0):
            return []
        raise RssError("feed 无可解析条目（格式错误或空 feed）")
    rows = []
    for entry in entries:
        if len(rows) >= _MAX_ENTRIES_PER_FETCH:
            break
        title = _plain_text(getattr(entry, "title", ""), 200)
        link = _clean_link(getattr(entry, "link", ""), base_url)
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


def _clean_validator(value: Any) -> Optional[str]:
    from src.common.rss_value import rss_validator_or_none

    return rss_validator_or_none(value)


def _snapshot_space_url(snapshot: Dict[str, Any]):
    space = snapshot.get("space_id")
    url = snapshot.get("url")
    if not isinstance(space, str) or not space \
            or not isinstance(url, str) or not url:
        raise RssError("RSS 账本订阅行损坏（缺 space_id/url），已停止拉取。")
    return space, url


def fetch_subscription(sub_id: str, *, space_id: Optional[str] = None,
                       path: Optional[Path] = None,
                       fetcher: Optional[Callable[..., FetchResult]] = None,
                       guard: Optional[Callable[[str], None]] = None,
                       now: Optional[float] = None) -> Dict[str, Any]:
    """拉取一个订阅源；结果诚实分档，失败不冒充、成功才入账。"""
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    fetch = fetcher or _default_fetcher
    with _LOCK:
        state = _load(path)
        sub = _find_sub(state, sub_id, space_id)
        sub_id = sub["id"]
        snapshot = dict(sub)
    snap_space, snap_url = _snapshot_space_url(snapshot)
    result: Dict[str, Any] = {
        "subscription_id": sub_id, "space_id": snap_space,
        "status": "ok", "new_entries": 0, "total_entries": 0,
        "http_status": None, "error": None,
    }
    try:
        if guard is not None:
            guard(snap_url)
        # 默认 fetcher 内含 net_guard 全验+重定向复检；注入 fetcher
        # 的测试路径由注入方负责（生产恒走默认 fetcher）。
        fetched = fetch(snap_url,
                        etag=_clean_validator(snapshot.get("etag")),
                        modified=_clean_validator(
                            snapshot.get("last_modified")),
                        timeout=_FETCH_TIMEOUT)
    except RssBlocked as exc:
        return _record_failure(state, sub_id, path, ts, result,
                               "ssrf_blocked", str(exc), snapshot)
    except Exception as exc:  # noqa: BLE001 - 网络层失败分档不抛
        return _record_failure(state, sub_id, path, ts, result,
                               "network_error", type(exc).__name__,
                               snapshot)
    from src.common.rss_value import rss_fetch_shape_or_none

    shape = rss_fetch_shape_or_none(fetched)
    if shape is None:
        return _record_failure(state, sub_id, path, ts, result,
                               "network_error", "拉取结果形状非法",
                               snapshot)
    result["http_status"] = shape["status"]
    headers = shape["headers"]
    if shape["status"] == 304:
        result["status"] = "not_modified"
        with _txn(path):
            state = _load(path)
            sub = _find_sub(state, sub_id, snap_space)
            if sub.get("url") != snap_url:
                result["error"] = "订阅地址已变更，本次拉取结果已丢弃"
                result["total_entries"] = _space_entry_count(
                    state, snap_space)
                return result
            sub["last_fetch_at"] = ts
            sub["last_status"] = "not_modified"
            sub["last_error"] = None
            sub["consecutive_failures"] = 0
            if headers.get("etag"):
                sub["etag"] = _clean_validator(headers["etag"])
            if headers.get("last-modified"):
                sub["last_modified"] = _clean_validator(
                    headers["last-modified"])
            result["total_entries"] = _space_entry_count(state, snap_space)
            _save(state, path)
        return result
    if shape["status"] != 200:
        return _record_failure(
            state, sub_id, path, ts, result, "http_error",
            f"HTTP {shape['status']}", snapshot)
    if shape["truncated"] or len(shape["body"]) > _MAX_BODY_BYTES:
        return _record_failure(
            state, sub_id, path, ts, result, "parse_error",
            "feed 超过大小上限，已拒绝入账（不截断冒充完整）", snapshot)
    try:
        rows = parse_feed(shape["body"], base_url=snap_url)
    except RssError as exc:
        return _record_failure(state, sub_id, path, ts, result,
                               "parse_error", str(exc), snapshot)
    with _txn(path):
        state = _load(path)
        sub = _find_sub(state, sub_id, snap_space)
        if sub.get("url") != snap_url:
            # 拉取期间地址被改：旧源结果（条目/校验器/状态）绝不
            # 写到新源名下，整批丢弃并明示。
            result["error"] = "订阅地址已变更，本次拉取结果已丢弃"
            result["total_entries"] = _space_entry_count(state, snap_space)
            return result
        known = set()
        for entry in state["entries"]:
            if entry.get("space_id") != snap_space:
                continue
            known.add(entry.get("key"))
            known.add(entry.get("link_key") or _link_key(
                snap_space, str(entry.get("link") or "")))
        for row_seen in state.get("seen_keys", []):
            if row_seen.get("space_id") == snap_space:
                known.add(row_seen.get("key"))
                known.add(row_seen.get("link_key"))
        known.discard(None)
        fresh = []
        for row in rows:
            key, link_key, legacy = _entry_keys(
                snap_space, sub_id, row.pop("_identity_entry"),
                row["link"])
            if key in known or legacy in known \
                    or (link_key and link_key in known):
                continue
            known.update(k for k in (key, link_key, legacy) if k)
            fresh.append({
                "id": key[:16], "key": key, "link_key": link_key,
                "space_id": snap_space,
                "subscription_id": sub_id,
                "source_name": snapshot.get("name"),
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
        # 200 校验器整体替换：服务端不再发就清除旧的，防陈旧
        # ETag 让后续条件 GET 永久 304 漏掉更新。
        sub["etag"] = _clean_validator(headers.get("etag"))
        sub["last_modified"] = _clean_validator(
            headers.get("last-modified"))
        result["new_entries"] = len(fresh)
        result["fresh_titles"] = [e["title"] for e in fresh[:5]]
        _save(state, path)
        # 上限淘汰后总数以落盘账本为准，不报淘汰前数字
        result["total_entries"] = _space_entry_count(
            _load(path), snap_space)
    _audit("rss.fetch", "ok", {
        "subscription_id": sub_id, "space_id": snap_space,
        "new_entries": result["new_entries"]})
    return result


def _space_entry_count(state: Dict[str, Any], space_id: str) -> int:
    return sum(1 for e in state["entries"]
               if e.get("space_id") == space_id)


def _record_failure(state: Dict[str, Any], sub_id: str,
                    path: Optional[Path], ts: float,
                    result: Dict[str, Any], status: str,
                    error: str,
                    snapshot: Optional[Dict[str, Any]] = None,
                    ) -> Dict[str, Any]:
    with _txn(path):
        state = _load(path)
        snap_space = (snapshot or {}).get("space_id")
        try:
            sub = _find_sub(state, sub_id, snap_space)
        except RssError:
            sub = None
        if sub is not None and snapshot is not None \
                and sub.get("url") != snapshot.get("url"):
            sub = None  # 地址已变更：旧源失败不记到新源名下
        if sub is not None:
            sub["last_fetch_at"] = ts
            sub["last_status"] = status
            sub["last_error"] = error[:200]
            sub["consecutive_failures"] = max(
                _safe_int(sub.get("consecutive_failures")) or 0, 0) + 1
            result["total_entries"] = _space_entry_count(
                state, str(sub.get("space_id")))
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

    不自带调度（挂 jarvis.bot.patrol）；单源故障隔离不拖垮整轮；
    连续失败指数退避（上限 7 天）不锤坏源；每轮最多拉
    _MAX_POLL_PER_ROUND 个到期源，其余 deferred 下轮（最久未
    拉优先）。对外发送不在本模块发生，恒走审批面。
    """
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    state = _load(path)
    report: Dict[str, Any] = {"polled": 0, "new_entries": 0,
                              "errors": 0, "deferred": 0, "results": []}
    due = []
    for sub in state["subscriptions"]:
        if not poll_enabled(sub.get("enabled")):  # "false" string polled
            continue
        interval = _safe_int(sub.get("interval_seconds"))
        if interval is None or not (
                MIN_INTERVAL_SECONDS <= interval <= MAX_INTERVAL_SECONDS):
            report["errors"] += 1
            report["results"].append({
                "subscription_id": sub.get("id"),
                "status": "ledger_error", "new_entries": 0})
            continue
        failures = max(_safe_int(sub.get("consecutive_failures")) or 0, 0)
        effective = min(interval * (2 ** min(failures, 5)),
                        MAX_INTERVAL_SECONDS)
        last = sub.get("last_fetch_at")
        last_ts = _safe_float(last) if last is not None else None
        if last_ts is None or last_ts > ts \
                or ts - last_ts >= effective:
            due.append((0.0 if last_ts is None or last_ts > ts
                        else last_ts, sub))
    due.sort(key=lambda item: item[0])
    report["deferred"] = max(len(due) - _MAX_POLL_PER_ROUND, 0)
    for _last_ts, sub in due[:_MAX_POLL_PER_ROUND]:
        report["polled"] += 1
        try:
            out = fetch_subscription(sub["id"], path=path,
                                     fetcher=fetcher, now=ts)
        except Exception:  # noqa: BLE001 - 单源隔离，不拖垮整轮巡检
            logger.warning("rss poll subscription failed", exc_info=True)
            report["errors"] += 1
            report["results"].append({
                "subscription_id": sub.get("id"), "status": "error",
                "new_entries": 0})
            continue
        report["new_entries"] += poll_count(out.get("new_entries"))
        if out.get("status") in FAILURE_STATUSES:
            report["errors"] += 1
        report["results"].append({
            "subscription_id": sub["id"],
            "status": out.get("status") if isinstance(
                out.get("status"), str) else "error",
            "new_entries": poll_count(out.get("new_entries"))})
        if out.get("new_entries"):
            _notify(sub, out, notifier)
    return report


def _notify(sub: Dict[str, Any], out: Dict[str, Any],
            notifier: Optional[Callable[..., Any]]) -> None:
    from src.common.rss_value import rss_display_text

    raw_titles = out.get("fresh_titles")
    titles = "；".join(
        rss_display_text(t, 200) for t in raw_titles
        if isinstance(t, str)) if isinstance(raw_titles, list) else ""
    name = rss_display_text(sub.get("name"), 80)
    title = f"订阅监测有新条目：{name}"
    body = (f"「{name}」新增 {poll_count(out.get('new_entries'))} 条"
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
