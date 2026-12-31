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
clean 垃圾 now 读无天花板。续批 d: 填充字形/变体选择符影子
路由、表意句点第二身份、refusal 同形/编码拼写漏判与弯引号/
no-longer 否定误闩、影子重复过期行藏新鲜闩、垃圾前缀扫描
先判过期廉价行且加宽。
"""
from __future__ import annotations

import html
import math
import re
import unicodedata
from itertools import islice
from typing import Any, Dict, Optional
from urllib.parse import unquote
from src.common.policy_value import is_noncharacter
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES
from src.common.policy_value import SMALL_SEGMENT_WIDTHS

ROUTE_KEY_MAX_CHARS = 2048
ROUTE_RAW_MAX_CHARS = ROUTE_KEY_MAX_CHARS + 4096
REFUSAL_MESSAGE_MAX_CHARS = 4096
MAX_LATCHED_ROUTES = 128
# Tampered far-future expiry must not latch forever: a judged expiry
# may exceed "now" by at most this horizon (consumer TTL is 60s).
LATCH_HORIZON_SECONDS = 3600.0
_EXPIRY_ABS_MAX = 10 ** 15
_LATCH_SCAN_MAX = 262144


def _split_secret_shaped(text: str) -> bool:
    """Secret judgement incl. split/encoded spellings.

    Punct-split judgement delegates the grant authority; percent /
    entity encoded copies (decoded twice, bounded by the route cap)
    are scanned too, so an encoded secret prefix never latches.
    """
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret

    # ci49: a route key is a URL + token fingerprint
    # (``.../pending#<12 hex>``); labelled judgement refused
    # every tray latch.  Actual credential values still refuse.
    def secret_shaped_text(copy: str) -> bool:
        return contains_secret(copy)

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
        for width in SMALL_SEGMENT_WIDTHS:
            for i in range(len(tokens) - width + 1):
                if secret_shaped_text("".join(tokens[i:i + width])):
                    return True
    return False


_noncharacter = is_noncharacter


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
    text = text.replace("\u3002", ".")
    text = " ".join(
        "".join(" " if unicodedata.category(c) == "Zs" else c
                for c in text).split())
    if not text or len(text) > ROUTE_KEY_MAX_CHARS:
        return None
    if not any(c.isalnum() for c in text):
        return None
    if unicodedata.category(text[0]).startswith("M"):
        return None
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(text):
        return None
    for c in text:
        category = unicodedata.category(c)
        if category in CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES or _noncharacter(c) \
                or "\ufe00" <= c <= "\ufe0f" \
                or "\U000e0100" <= c <= "\U000e01ef":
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
    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import decoded_identity_text

    # Cf separators (ZWSP between words, scope-b) read as spaces
    # before the shadow fold drops format chars and joins words.
    separated = "".join(
        " " if unicodedata.category(c) == "Cf" else c
        for c in decoded_identity_text(message))
    folded = shadow_fold_text(separated)
    folded = folded.replace("\u2019", "'").replace("\u2018", "'")
    folded = "".join(
        " " if unicodedata.category(c) in ("Zs", "Cf", "Pd") else c
        for c in folded)
    words = re.findall(r"[a-z']+", folded)
    phrase = ["lacks", "the", "admin", "scope"]
    temporal = (["no", "longer"], ["not", "anymore"], ["no", "more"])
    for i in range(len(words) - 3):
        if words[i:i + 4] != phrase:
            continue
        before = words[:i]
        if before and before[-1] in _REFUSAL_NEGATIONS:
            continue
        if any(before[j:j + 2] in temporal
               for j in range(len(before) - 1)):
            continue
        after = words[i + 4:i + 7]
        if any(after[j:j + 2] in temporal
               for j in range(len(after) - 1)):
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
        if len(out) >= MAX_LATCHED_ROUTES and all(
                v > (now or 0) for v in out.values()):
            break
        # Expiry is the cheap judgement: garbage-expiry rows must
        # not pay the route secret scan (70k such rows hung clean
        # for seconds and hid the valid latch behind the scan cap).
        judged = latch_expiry_or_none(expiry, ceiling=ceiling)
        if judged is None:
            continue
        key = route_key_or_none(route)
        if key is None:
            continue
        if key in out:
            # Shadow duplicate: an expired first row must not hide
            # a fresh latch; among fresh rows the first wins.
            if now is not None and out[key] <= now < judged:
                out[key] = judged
            continue
        if len(out) >= MAX_LATCHED_ROUTES:
            continue
        out[key] = judged
    return out
