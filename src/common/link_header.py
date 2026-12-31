"""RFC 8288 Link 头解析唯一权威单出口（TS 判定 + httpx 探针）。

自研面清查分片 A（2026-12-19）真替换 shopify 适配器手写
``_parse_link_header``：``split(",")`` 切条目 +
``'rel="next"'`` 子串判定 + ``strip("<>")`` 取 URL。
探针实测旧缺陷三式全漏检返 ``None``（分页静默截断）：
URL 查询串含逗号（``page_info=abc,def`` 被切碎）、unquoted
``rel=next``、多值 ``rel="next previous"``。

条目切分/参数解析归 httpx ``Response.links``（BSD-3-Clause，
global29 B16 由 requests.utils.parse_header_links 迁入，删
requests 生产面最后一处 import）；URL 合法性经既有
``src.common.url_parse`` 权威判定。语义差登记：httpx links
以 rel 为键，重复 rel 条目折叠为最后一条（requests 返全表、
取首条）；分页 Link 头重复 rel 属畸形头，折叠不静默猜测
URL 本身。

判定（类型/长度/控制字符/空头门、无条目与条目 URL 拒绝
选取、rel token 选取、查询参数首值选取）唯一权威在 TS 核
``sidecar/src/link-header-judgement.ts``（IPC ``link.header``，
global_legacy 信封——本模块不接触账号/Space，Space 门归
调用方）；本模块只按旧序探针（rel strip/lower、isinstance、
长度、控制扫描、strip、httpx 导入/解析、逐条 URL 校验、
rel token 与查询探针），typed facts（布尔、长度与
token/key 哈希）进 IPC，头值/条目 URL/rel token/查询
键值/异常原文不进 IPC、本地回填，核心不可用 fail-closed
（连空头结果也不本地编造）。

- fail-closed：非 ``str``、超长、含控制字符（头注入形状）、
  条目 URL 非 http/https 绝对 URL（``garbage`` 这类非
  ``<url>`` 形被 httpx 宽容收成 ``{"url": "garbage"}``）
  一律 :class:`LinkHeaderError`，绝不猜测。
- ``rel`` 按 RFC 8288 空白分隔多值、大小写不敏感匹配。
- httpx 缺失直接 ``ImportError``，绝不回落手写切分
  （回落即第二权威）。
"""

from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

import hashlib
from typing import Any, Optional
from urllib.parse import parse_qs

from src.common.url_parse import UrlParseError, parse_absolute_url

__all__ = [
    "LinkHeaderError",
    "link_query_param",
    "link_url_for_rel",
    "parse_link_header",
]

#: 兼容保留与探针序镜像；8192 门唯一权威在 TS 核。
_MAX_HEADER_LENGTH = 8192


class LinkHeaderError(ValueError):
    """Link 头非法（fail-closed）。"""


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import link_header_judgement as contract

    return contract.judge("link_header_judgement", params)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _run(
    phase: str, value: Any, rel: Any = None, param: Any = None
) -> Any:
    facts: dict[str, Any] = {"phase": phase}
    probe_exc: BaseException | None = None
    entry_exc: BaseException | None = None
    entries: list[Any] = []
    urls: list[Any] = []
    values: Any = None
    wanted: Any = None
    selected_url: Any = None

    if phase != "parse":
        try:
            wanted = rel.strip().lower()
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            probe_exc = exc
            facts["wanted_error"] = True
    if probe_exc is None:
        facts["is_str"] = isinstance(value, str)
        if facts["is_str"]:
            _probe_value(
                facts, value, phase, wanted, param,
                locals_out := {},
            )
            probe_exc = locals_out.get("probe_exc")
            entry_exc = locals_out.get("entry_exc")
            entries = locals_out.get("entries", [])
            urls = locals_out.get("urls", [])
            values = locals_out.get("values")
            selected_url = locals_out.get("selected_url")
    verdict = _judge(facts)
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "error_type":
        raise LinkHeaderError(
            f"Link 头须为 str：{type(value).__name__}")
    if action == "error_too_long":
        raise LinkHeaderError("Link 头超长")
    if action == "error_control":
        raise LinkHeaderError("Link 头含控制字符")
    if action == "empty":
        return []
    if action == "none":
        return None
    if action == "error_no_entries":
        raise LinkHeaderError("Link 头无可解析条目")
    if action == "error_entry_url":
        url = urls[verdict["index"]]
        raise LinkHeaderError(
            f"Link 条目 URL 非法：{url!r}") from entry_exc
    if action == "entries":
        return entries
    if action == "url":
        return selected_url
    if action == "query_value":
        return values[0]
    raise LinkHeaderError("Link 头判定核心返回无效结果")


def _probe_value(facts, value, phase, wanted, param, out) -> None:
    try:
        length = len(value)
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["probe_error"] = "len"
        return
    facts["length"] = length
    if length > _MAX_HEADER_LENGTH:
        return
    try:
        has_control = any(
            ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["probe_error"] = "control"
        return
    facts["has_control"] = has_control
    if has_control:
        return
    try:
        strip_empty = not value.strip()
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["probe_error"] = "strip"
        return
    facts["strip_empty"] = strip_empty
    if strip_empty:
        return
    try:
        import httpx

        entries = list(
            httpx.Response(200, headers={"Link": value}).links.values()
        )
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["httpx_error"] = True
        return
    out["entries"] = entries
    facts["entries_count"] = len(entries)
    statuses: list[str] = []
    urls: list[Any] = []
    out["urls"] = urls
    for entry in entries:
        try:
            url = entry.get("url", "")
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            out["probe_exc"] = exc
            statuses.append("probe_error")
            break
        urls.append(url)
        try:
            parse_absolute_url(url, allowed_schemes=HTTP_SCHEMES)
        except UrlParseError as exc:
            out["entry_exc"] = exc
            statuses.append("invalid")
            break
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            out["probe_exc"] = exc
            statuses.append("probe_error")
            break
        statuses.append("valid")
    facts["entry_status"] = statuses
    if phase == "parse" or len(statuses) != len(entries) \
            or "valid" not in statuses and entries \
            or any(status != "valid" for status in statuses):
        return
    _probe_rel(facts, entries, urls, phase, wanted, param, out)


def _probe_rel(facts, entries, urls, phase, wanted, param, out) -> None:
    hashes: list[list[str]] = []
    fallback: list[bool] = []
    facts["rel_token_hashes"] = hashes
    facts["rel_match_fallback"] = fallback
    if isinstance(wanted, str):
        facts["wanted_hash"] = _hash(str.__getitem__(
            wanted, slice(None)))
    selected = None
    for index, entry in enumerate(entries):
        try:
            tokens = entry.get("rel", "").lower().split()
            if isinstance(wanted, str) and type(tokens) is list \
                    and all(type(token) is str for token in tokens):
                token_hashes = [_hash(token) for token in tokens]
                matched = facts["wanted_hash"] in token_hashes
                hashes.append(token_hashes)
                fallback.append(False)
            else:
                # evil wanted/tokens membership hook 留本地
                # 旧序探针，只有布尔进 IPC（收窄登记）。
                matched = wanted in tokens
                hashes.append([])
                fallback.append(bool(matched))
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            out["probe_exc"] = exc
            facts["rel_probe_error_index"] = index
            return
        if matched:
            selected = index
            break
    if selected is None:
        return
    try:
        selected_url = entries[selected]["url"]
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["selected_url_error"] = True
        return
    out["selected_url"] = selected_url
    if phase != "query":
        return
    if selected_url is None:
        facts["selected_url_none"] = True
        return
    try:
        parsed = parse_absolute_url(
            selected_url, allowed_schemes=HTTP_SCHEMES)
        query = parse_qs(parsed.query_string)
        values = query.get(param)
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        out["probe_exc"] = exc
        facts["query_probe_error"] = True
        return
    out["values"] = values
    if type(query) is dict and all(
            type(item) is list for item in query.values()):
        facts["query_keys"] = [
            {"hash": _hash(key), "count": len(item)}
            for key, item in query.items()
            if type(key) is str
        ]
        if isinstance(param, str):
            facts["param_hash"] = _hash(str.__getitem__(
                param, slice(None)))
    else:
        # evil parse_qs 返回形留本地旧序探针，只有布尔进 IPC。
        try:
            facts["query_has_value"] = bool(values)
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            out["probe_exc"] = exc
            facts["query_probe_error"] = True


def parse_link_header(value: str) -> list[dict[str, str]]:
    """解析 Link 头为条目表（每条含 ``url`` 与参数）；空头返 ``[]``。"""
    return _run("parse", value)


def link_url_for_rel(value: str, rel: str) -> Optional[str]:
    """取 ``rel`` 关系条目的 URL；无此关系返 ``None``。"""
    return _run("rel", value, rel)


def link_query_param(value: str, rel: str, param: str) -> Optional[str]:
    """取 ``rel`` 条目 URL 查询串中 ``param`` 首值；缺失返 ``None``。"""
    return _run("query", value, rel, param)
