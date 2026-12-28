"""作用域形状判定唯一权威（scope-check 2026-12-27，续批 b/c）。

首批: admin-scope 拒绝闩不可哈希/巨型/容器 route、篡改 expiry
崩或 inf 永闩、status 403.0 冒充、恶意 property 崩判定回吐；
terminal require_scope 垃圾 space repr 拼错误。续批 b: route
影子拼写（NBSP/NFD）双闩、ZWSP/非字符/纯标点/secret 及空格/
组合标记拆分 secret 照闩、evil str 子类 strip 崩、兆填充整段
扫描；refusal 短语 NBSP/ZWSP/全角影子漏判；expiry 巨 int 崩
float()、1e308 篡改永闩、-0.0 非规范；闩表前缀垃圾遮蔽其后
有效行、影子重复双行。现 route 委托 catalog 标签权威规范化、
secret 委托 session 权威（含拆分拼回扫描）、expiry 有界且不超
判定天花板、闩表越过廉价垃圾行扫描且规范键首行胜。
runtime Space/agent/principal 判定仍归 session_value/owner_value，
本模块不另立第二套。续批 c: 标签权威收紧（穿越/空段拒绝）误杀
tray 的 URL 形闩路由（审批队列每轮抛错），路由改本模块自有规范化
（闩身份从不作路径打开），编码/标点拆分 secret 委托 grant 拼回+
解码副本扫描；refusal 否定句误闩、大小写/连字符变体漏判；
clean 垃圾 now 读无天花板。
"""
from __future__ import annotations

import html
import math
import re
import unicodedata
from itertools import islice
from typing import Any, Dict, Optional
from urllib.parse import unquote

ROUTE_KEY_MAX_CHARS = 2048
ROUTE_RAW_MAX_CHARS = ROUTE_KEY_MAX_CHARS + 4096
REFUSAL_MESSAGE_MAX_CHARS = 4096
MAX_LATCHED_ROUTES = 128
# Tampered far-future expiry must not latch forever: a judged expiry
# may exceed "now" by at most this horizon (consumer TTL is 60s).
LATCH_HORIZON_SECONDS = 3600.0
_EXPIRY_ABS_MAX = 10 ** 15
_LATCH_SCAN_MAX = 65536


def _split_secret_shaped(text: str) -> bool:
    """Secret judgement incl. split/encoded spellings.

    Punct-split judgement delegates the grant authority; percent /
    entity encoded copies (decoded twice, bounded by the route cap)
    are scanned too, so an encoded secret prefix never latches.
    """
    from src.common.grant_value import _split_secret
    from src.common.session_value import secret_shaped_text

    copies = [text]
    decoded = text
    for _ in range(2):
        nxt = html.unescape(unquote(decoded))
        if nxt == decoded:
            break
        copies.append(nxt)
        decoded = nxt
    for copy in copies:
        if secret_shaped_text(copy) or _split_secret(copy):
            return True
        stripped = "".join(
            c for c in unicodedata.normalize("NFD", copy)
            if unicodedata.category(c) != "Mn")
        if stripped != copy and secret_shaped_text(stripped):
            return True
        tokens = copy.split()
        for width in (2, 3, 4):
            for i in range(len(tokens) - width + 1):
                if secret_shaped_text("".join(tokens[i:i + width])):
                    return True
    return False


def _noncharacter(ch: str) -> bool:
    code = ord(ch)
    return 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE


def route_key_or_none(value: Any) -> Optional[str]:
    """Canonical bounded latch route key, or None.

    A route key is a latch identity (the tray keys it by gateway
    base URL + path + token fingerprint), never opened as a path:
    URL spellings (leading slash, ``//``, ``:port``, ``#frag``)
    keep. Shadow spellings (NBSP/NFD/fullwidth) fold to one latch
    identity; invisible/noncharacter/pure-punctuation and
    secret-shaped (incl. split/encoded) routes never latch.
    """
    if type(value) is not str or len(value) > ROUTE_RAW_MAX_CHARS:
        return None
    if any(unicodedata.category(c) == "Cc" for c in value):
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    text = " ".join(
        "".join(" " if unicodedata.category(c) == "Zs" else c
                for c in text).split())
    if not text or len(text) > ROUTE_KEY_MAX_CHARS:
        return None
    if not any(c.isalnum() for c in text):
        return None
    if unicodedata.category(text[0]).startswith("M"):
        return None
    for c in text:
        category = unicodedata.category(c)
        if category in ("Cc", "Cf", "Cs", "Co") or _noncharacter(c):
            return None
    if _split_secret_shaped(text):
        return None
    return text


_REFUSAL_NEGATIONS = frozenset({
    "no", "not", "never", "longer", "doesn't", "doesnt", "isn't",
    "isnt", "n't"})


def refusal_fields_match(status: Any, message: Any) -> bool:
    """Admin-scope refusal: real int 403 + bounded phrase message.

    Shadow/case/hyphen spellings of the phrase read as themselves;
    a negated mention ("no longer lacks the admin scope") is not a
    refusal and never latches; evil str subclasses never match.
    """
    if type(status) is not int or status != 403:
        return False
    if type(message) is not str or len(message) > REFUSAL_MESSAGE_MAX_CHARS:
        return False
    folded = unicodedata.normalize("NFKC", message).casefold()
    folded = "".join(
        " " if unicodedata.category(c) in ("Zs", "Cf", "Pd") else c
        for c in folded
        if unicodedata.category(c) != "Mn")
    words = re.findall(r"[a-z']+", folded)
    phrase = ["lacks", "the", "admin", "scope"]
    for i in range(len(words) - 3):
        if words[i:i + 4] != phrase:
            continue
        if any(w in _REFUSAL_NEGATIONS
               for w in words[max(0, i - 3):i]):
            continue
        if words[i + 4:i + 6] in (["no", "more"], ["not", "anymore"]):
            continue
        return True
    return False


def latch_expiry_or_none(
        value: Any, ceiling: Optional[float] = None) -> Optional[float]:
    """Stored latch expiry: bounded finite real, never inf/nan/bool.

    Giant ints reject before float() (OverflowError); a judged
    ceiling (now + horizon) rejects tampered far-future latches.
    """
    if type(value) is int:
        if not -_EXPIRY_ABS_MAX <= value <= _EXPIRY_ABS_MAX:
            return None
        expiry = float(value)
    elif type(value) is float:
        if not math.isfinite(value) or abs(value) > _EXPIRY_ABS_MAX:
            return None
        expiry = value
    else:
        return None
    if ceiling is not None:
        if type(ceiling) not in (int, float) \
                or not math.isfinite(float(ceiling)):
            return None
        if expiry > float(ceiling):
            return None
    return expiry + 0.0 if expiry else 0.0


def clean_latch_table(
        raw: Any, now: Optional[float] = None) -> Dict[str, float]:
    """Judged latch entries only; garbage route/expiry dropped.

    Scans past cheap garbage rows (prefix masking must not hide
    later valid latches), canonical duplicate routes keep the
    first row, evil mapping hooks never run.
    """
    if not isinstance(raw, dict):
        return {}
    ceiling = None
    if now is not None:
        # Garbage/nonfinite now must not read as "no ceiling": a
        # tampered far-future latch would survive cleaning whole.
        if type(now) not in (int, float) \
                or not math.isfinite(float(now)):
            return {}
        ceiling = float(now) + LATCH_HORIZON_SECONDS
    out: Dict[str, float] = {}
    for route, expiry in islice(dict.items(raw), _LATCH_SCAN_MAX):
        if len(out) >= MAX_LATCHED_ROUTES:
            break
        key = route_key_or_none(route)
        if key is None or key in out:
            continue
        judged = latch_expiry_or_none(expiry, ceiling=ceiling)
        if judged is None:
            continue
        out[key] = judged
    return out
