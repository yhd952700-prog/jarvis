"""CSRF 写请求判定唯一权威（csrf-check 2026-12-28；referer-check 2026-12-28 续批）。

此前 HostGuard 写闸只看 Origin 与 Sec-Fetch-Site 精确
``cross-site``：无 Origin 时哪怕 Referer 明示外站、
Sec-Fetch-Site 明示 same-site、或影子拼写（全角/零宽）
``ｃｒｏｓｓ-site``，写请求照样直达内层——relay 面早已
Origin/Referer/Sec-Fetch 任一说跨站即拒，网关面却从不读
Referer，两面口径分裂。重复 Referer 头也不在冲突名单，
下游先写胜出与前置读法可不一致。

本模块只做写请求跨站判定：Origin 同源/Referer 解析归
origin_value / url_parse 唯一权威，白名单/回环/LAN 放行
由闸门算好 exact bool 传入（受信跨源应用的 cross-site
信号合法，不误杀）。无 Origin 的本机客户端（CLI/令牌）
无跨站信号时放行，与既有口径一致。
"""
from __future__ import annotations

import unicodedata
from typing import Any

from .origin_value import referer_same_origin_as_host

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_FETCH_OK = frozenset({"same-origin", "none"})


def _fold(value: str) -> str:
    """影子折叠：NFKC + 去格式字符（零宽/bidi），小写。"""
    folded = unicodedata.normalize("NFKC", value)
    folded = "".join(
        ch for ch in folded if unicodedata.category(ch) != "Cf")
    return folded.strip().lower()


def sec_fetch_cross_site(value: Any) -> bool:
    """Sec-Fetch-Site 是否明示非同源（cross/same-site/影子/垃圾）。

    缺席/空/same-origin/none 读 False；其余一律 True
    （fail-closed，与 relay 面同口径）。evil 类型读 True。
    """
    if value is None:
        return False
    if type(value) is not str or len(value) > 64:
        return True
    if not value.strip(" \t"):
        return False  # 纯 OWS = 缺席
    folded = _fold(value)
    if not folded:
        # referer-check: NBSP/表意空格/BOM 影子空不是缺席，
        # 此前读 False 与 ZWSP 拒绝口径分裂。
        return True
    return folded not in _FETCH_OK


def csrf_write_rejected(
    method: Any,
    origin: Any,
    referer: Any,
    sec_fetch_site: Any,
    raw_host: Any,
    *,
    origin_allowlisted: Any = False,
    referrer: Any = None,
) -> bool:
    """写请求是否跨站拒绝。安全方法不参与拦截。

    带 Origin：闸门白名单/回环/LAN 放行（exact True）才
    放行，其余拒绝（null/垃圾/跨站同判）。无/空 Origin：
    Sec-Fetch-Site 明示非同源、或 Referer 在场但非同源
    （含垃圾/userinfo 伪装）即拒绝；无信号本机客户端放行。
    exact 类型：evil 子类钩子不造安全方法/同源。
    安全方法只认规范拼写（csrf-check-b）：``" GET"``/
    ``"get"``/NBSP 填充此前 strip/upper 后读安全、带外站
    信号照放行，下游路由却按 exact 方法匹配——非规范
    拼写按写请求判信号，无信号本机客户端不受影响。
    """
    if type(method) is str and method in _SAFE_METHODS:
        return False
    if origin is not None and type(origin) is not str:
        return True
    # referer-check: 影子空 Origin（NBSP 等非 OWS 空白）是
    # 在场信号不是缺席；纯 OWS 才读无 Origin。
    if type(origin) is str and origin.strip(" \t"):
        return origin_allowlisted is not True
    if sec_fetch_cross_site(sec_fetch_site):
        return True
    # referer/referrer 两拼写同判（redirect_guard 早已同剥），
    # 任一在场但非同源即拒；解析归 origin_value 唯一权威。
    for signal in (referer, referrer):
        if signal is None:
            continue
        if type(signal) is not str:
            return True
        if signal.strip(" \t") and not referer_same_origin_as_host(
                signal, raw_host, allow_https=True):
            return True
    return False


__all__ = ["csrf_write_rejected", "sec_fetch_cross_site"]
