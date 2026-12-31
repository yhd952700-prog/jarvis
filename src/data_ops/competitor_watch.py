"""竞品监控薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B20）：changedetection.io Apache-2.0
=E 外部服务隔离 POC（抓取频率/robots/ToS/Space 隔离
POC 必测，登录态抓取 H）、Huginn MIT=F。合规口径：
**本模块不抓取**——只登记监视目标并对调用方经已有合规
渠道（rss_monitor/人工录入/批准抓取）取得的文本快照做
哈希+行级 diff；不绕反爬、不自动爬电商（电商域登记即
拒绝 fail-closed，购物比价 G 裁定同口径）、不带登录态。
快照只存哈希与行集摘要，跨 Space 按不存在。

判定唯一权威是 TS 核心
``sidecar/src/competitor-watch-judgement.ts``
（双引擎 272A 真移植，判定形态 Paperclip MIT
validators，IPC ``data.competitor_watch``）：
Space 门、名称门与 120 字符静默截断限、URL 门
旧序（公开 https/无凭据/非本机与 .local/非
非全局 IP/非电商后缀）、每 Space 上限、跨
Space 中性 find、快照大小上限、快照
first/changed 与 added/removed 选取（各截 50、
存行截 2000）、本 Space 列表选取与
has_snapshot。此前 Python 判定已删，本模块只
做旧序分阶段探针适配：探针按旧序执行并在首个
潜在拒绝/探针错误处停探，typed facts 进 IPC
（空/比较布尔、长度、逐行 is-dict/等值布尔、
逐行成员布尔、探针错误源），space/名称/URL/
快照文本/行/哈希与异常原文不进 IPC 本地回填，
字符串强制、urlparse、IP 解析、后缀/成员等值
探针、哈希与 JSON 存储留 Python 数据面。信封
为调用方真 Space；无效 Space 主张与无 Space 的
URL 门走 global_legacy 由 TS 裁定。核心不可用
上抛 fail-closed，绝不本地编造判定。生产调用
方 gateway/data_api 竞品端点。

怪癖保：名称 strip 后静默截 120 不因长拒绝；
URL 返回 strip 后原文；电商按 host 后缀拒绝；
上限只数本 Space dict 行；他 Space 监视读作
不存在；首快照恒 changed；未变快照
added/removed 恒空（成员探针仍按旧序执行）；
diff 各截 50、存行截 2000；列表只留本 Space
dict 行保存储序。收窄登记：evil 钩子留 Python
探针按旧序执行并以捕获异常回抛，不超出探针
复现。
"""
from __future__ import annotations
from src.common.atomic_write import load_json_file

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


def _judge(envelope: str, facts: dict, errors: dict) -> dict:
    from src.dual_engine.competitor_watch_judgement import judge

    verdict = judge("competitor_watch", envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"competitor watch probe {source} failed "
            "without a captured error")
    return verdict


def _probe_gate(envelope: str, phase: str, facts: dict,
                errors: dict) -> dict:
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(envelope, {"phase": phase, **facts}, errors)


def _space_gate(space_id: Any):
    """Probe the legacy require-space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.competitor_watch_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict = {}
    space: Any = ""
    empty = True
    try:
        space = str(space_id or "").strip()
        empty = not space
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if not empty and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _probe_gate(envelope, "space",
                          {"empty": empty}, errors)
    if verdict.get("action") == "refuse_space":
        raise WatchError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "competitor-watch.json", env_var="JARVIS_COMPETITOR_WATCH_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    try:
        raw = load_json_file(_store_path(path))
    except Exception:
        return {"watches": []}
    if not isinstance(raw, dict):
        return {"watches": []}
    raw.setdefault("watches", [])
    return raw


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import save_ledger_state

    save_ledger_state(_store_path, state, path)


_URL_REFUSALS = {
    "refuse_https": "监视 URL 须为公开 https 地址",
    "refuse_credentials": "监视 URL 不得带凭据（登录态抓取不做）",
    "refuse_local": "监视 URL 不得指向本机/内网",
    "refuse_private": "监视 URL 不得指向私网/元数据地址",
    "refuse_ecommerce": "电商平台不自动监控（合规口径，人工录入走比价）",
}


def _url_gate(envelope: str, url: Any) -> Any:
    """Probe the legacy URL checks in order,
    stopping at the first potential refusal; the
    TS core decides which refusal fires."""
    errors: dict = {}
    text: Any = ""
    facts = {
        "scheme_https": False, "host_nonempty": False,
        "has_username": False, "has_password": False,
        "host_localhost": False, "host_dot_local": False,
        "ip_parsed": False, "ip_global": False,
        "ecommerce": False,
    }
    try:
        text = str(url or "").strip()
        parsed = urlparse(text)
        # 探针归一（url-sweep）：尾点/localhost 后缀/空 userinfo/
        # 坏端口/反斜杠/控制字符/非规范 IP 此前全绕过事实面——
        # amazon.com. 绕电商、127.1 绕私网、@ 绕凭据。
        host = (parsed.hostname or "").lower().rstrip(".")
        shape_ok = not any(
            ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in text) \
            and "\\" not in text
        try:
            parsed.port
        except ValueError:
            shape_ok = False
        facts["scheme_https"] = bool(parsed.scheme == "https" and shape_ok)
        if facts["scheme_https"]:
            facts["host_nonempty"] = bool(host)
        if facts["scheme_https"] and facts["host_nonempty"]:
            facts["has_username"] = bool(parsed.username) or "@" in parsed.netloc
            if not facts["has_username"]:
                facts["has_password"] = bool(parsed.password)
            if not facts["has_username"] \
                    and not facts["has_password"]:
                facts["host_localhost"] = bool(host == "localhost" or host.endswith(".localhost"))
                if not facts["host_localhost"]:
                    facts["host_dot_local"] = bool(
                        host.endswith(".local"))
                if not facts["host_localhost"] \
                        and not facts["host_dot_local"]:
                    from src.ai.net_guard import literal_ip_address
                    try:
                        addr = literal_ip_address(host)
                    except ValueError:
                        addr = ipaddress.ip_address("0.0.0.0")
                    facts["ip_parsed"] = addr is not None
                    if addr is not None:
                        facts["ip_global"] = bool(addr.is_global)
                    if not facts["ip_parsed"] \
                            or facts["ip_global"]:
                        facts["ecommerce"] = bool(any(
                            host == suffix
                            or host.endswith("." + suffix)
                            for suffix in _ECOMMERCE_SUFFIXES))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["url_probe"] = exc
    verdict = _probe_gate(envelope, "url", facts, errors)
    action = verdict.get("action")
    if action in _URL_REFUSALS:
        raise WatchError(_URL_REFUSALS[action])
    if action != "ok":
        raise TypeError(
            f"competitor watch url verdict unexpected: {action!r}")
    return text


def validate_watch_url(url: Any) -> str:
    """仅公开 https、无凭据、非私网/元数据、非电商域。"""
    from src.dual_engine.competitor_watch_judgement import (
        GLOBAL_SPACE,
    )

    return _url_gate(GLOBAL_SPACE, url)


def _rows_probe(state: Any, space: Any, watch_id: Any,
                mode: str):
    """Probe stored rows in legacy order for the
    cap / find / list gates. Returns (facts,
    collected rows, projected values, errors)."""
    errors: dict = {}
    facts: list = []
    collected: list = []
    projected: list = []
    try:
        for row in state["watches"]:
            collected.append(row)
            is_dict = isinstance(row, dict)
            fact = {"is_dict": is_dict, "space_equal": False}
            if mode == "find":
                fact["id_equal"] = False
                if is_dict:
                    fact["id_equal"] = bool(
                        row.get("id") == watch_id)
                    if fact["id_equal"]:
                        fact["space_equal"] = bool(
                            row.get("space_id") == space)
            elif is_dict:
                fact["space_equal"] = bool(
                    row.get("space_id") == space)
            if mode == "list":
                fact["snapshot_present"] = False
                if is_dict and fact["space_equal"]:
                    projected.append((
                        row["id"], row["space_id"],
                        row["name"], row["url"],
                        row.get("last_checked_at")))
                    fact["snapshot_present"] = \
                        row.get("snapshot_hash") is not None
            facts.append(fact)
            if mode == "find" and is_dict \
                    and fact["id_equal"] \
                    and fact["space_equal"]:
                break
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[f"{mode}_probe"] = exc
    return facts, collected, projected, errors


def _find_gate(envelope: str, state: Any, space: Any,
               watch_id: Any):
    facts, collected, _projected, errors = _rows_probe(
        state, space, watch_id, "find")
    verdict = _probe_gate(envelope, "find",
                          {"rows": facts}, errors)
    if verdict.get("action") == "refuse_find":
        raise WatchError("监视目标不存在")
    return collected[verdict["index"]]


def add_watch(*, space_id: str, name: str, url: str,
              path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    errors: dict = {}
    label: Any = ""
    empty = True
    try:
        label = str(name or "").strip()
        empty = not label
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["name_probe"] = exc
    verdict = _probe_gate(envelope, "name",
                          {"empty": empty}, errors)
    if verdict.get("action") == "refuse_name":
        raise WatchError("监视名称不能为空")
    name_limit = verdict["limit"]
    checked_url = _url_gate(envelope, url)
    with _lock:
        state = _load(path)
        facts, _rows, _projected, cap_errors = _rows_probe(
            state, space, None, "cap")
        verdict = _probe_gate(envelope, "cap",
                              {"rows": facts}, cap_errors)
        if verdict.get("action") == "refuse_cap":
            raise WatchError("本 Space 监视目标已达上限")
        watch = {
            "id": f"cw_{uuid4().hex[:12]}", "space_id": space,
            "name": label[:name_limit], "url": checked_url,
            "snapshot_hash": None, "snapshot_lines": [],
            "created_at": time.time(), "last_checked_at": None,
        }
        state["watches"].append(watch)
        _save(state, path)
    return {k: watch[k] for k in
            ("id", "space_id", "name", "url", "created_at")}


def list_watches(*, space_id: str,
                 path: Path | None = None) -> list[dict[str, Any]]:
    envelope, space = _space_gate(space_id)
    facts, _rows, projected, errors = _rows_probe(
        _load(path), space, None, "list")
    verdict = _probe_gate(envelope, "list",
                          {"rows": facts}, errors)
    out = []
    for position, _index in enumerate(verdict["indices"]):
        row_id, row_space, row_name, row_url, checked = \
            projected[position]
        out.append({
            "id": row_id, "space_id": row_space,
            "name": row_name, "url": row_url,
            "last_checked_at": checked,
            "has_snapshot": verdict["has_snapshot"][position],
        })
    return out


def delete_watch(watch_id: str, *, space_id: str,
                 path: Path | None = None) -> None:
    envelope, space = _space_gate(space_id)
    with _lock:
        state = _load(path)
        row = _find_gate(envelope, state, space, watch_id)
        state["watches"].remove(row)
        _save(state, path)


def record_snapshot(watch_id: str, *, space_id: str, text: str,
                    path: Path | None = None) -> dict[str, Any]:
    """记录调用方合规取得的文本快照并与上一版 diff。

    本模块不发起任何网络请求；text 来源合规性由调用方
    既有渠道（rss/人工/批准抓取）负责。
    """
    envelope, space = _space_gate(space_id)
    errors: dict = {}
    body: Any = ""
    length = 0
    try:
        body = str(text or "")
        length = len(body)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["size_probe"] = exc
    verdict = _probe_gate(envelope, "snapshot_size",
                          {"length": length}, errors)
    if verdict.get("action") == "refuse_size":
        raise WatchError("快照文本超过上限")
    errors = {}
    lines: list = []
    digest = ""
    try:
        lines = [line.strip() for line in body.splitlines()
                 if line.strip()]
        digest = hashlib.sha256(
            "\n".join(lines).encode("utf-8")).hexdigest()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["snapshot_probe"] = exc
    _probe_gate(envelope, "probe", {}, errors)
    with _lock:
        state = _load(path)
        row = _find_gate(envelope, state, space, watch_id)
        errors = {}
        first = False
        hash_not_equal = False
        line_in_old: list = []
        old_in_new: list = []
        old_items: list = []
        old_lines: Any = []
        try:
            first = row.get("snapshot_hash") is None
            if not first:
                hash_not_equal = bool(
                    row.get("snapshot_hash") != digest)
            old_lines = row.get("snapshot_lines") or []
            line_in_old = [bool(line in old_lines)
                           for line in lines]
            for line in old_lines:
                old_items.append(line)
                old_in_new.append(bool(line in lines))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["diff_probe"] = exc
        verdict = _probe_gate(envelope, "snapshot_diff", {
            "first": first,
            "hash_not_equal": hash_not_equal,
            "line_in_old": line_in_old,
            "old_in_new": old_in_new,
        }, errors)
        row["snapshot_hash"] = digest
        row["snapshot_lines"] = lines[:verdict["store_limit"]]
        row["last_checked_at"] = time.time()
        _save(state, path)
    return {
        "watch_id": watch_id, "space_id": space,
        "changed": verdict["changed"], "first": verdict["first"],
        "added_lines": [lines[i]
                        for i in verdict["added_indices"]],
        "removed_lines": [old_items[i]
                          for i in verdict["removed_indices"]],
        "snapshot_hash": digest,
    }
