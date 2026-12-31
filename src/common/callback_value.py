"""回呼判定唯一权威（callback-check，2026-12-26；dual337 A）。

平台 epoch / HTTP 状态码 / 送达判定归 TS 核心 ``callback.value``
（sidecar/src/callback-value-judgement.ts），本模块只留探针
（kind + float() repr / 整数字符串；id/标签/正文/审批 id/
Telegram Secret/webhook URL 不跨 IPC，文本与密钥塑形留本地）。
核心不可用 fail-closed：epoch 读 0、状态读 None、不算送达。

入站 webhook（Telegram/Twilio 归一化与验签）与出站 webhook
投递（be_suggest_c WebhookDeliveryStore）此前各写一套形状判定：
嵌套字段非 dict 直接 AttributeError 崩 500、非字符串正文被
``str()`` 化成 repr 消息、inf 日期原样落、空白 Secret 能验过、
出站 enqueue 任意 URL（含回环/元数据/file/userinfo）原样落盘
待投递、302/bool 状态码被读成投递成功、已投递可重放重复发送。

本模块是全仓唯一的「回呼字段怎么判」出口：

- 容器形状先判（dict_or_empty），坏形状读空不崩。
- id/标签/正文只认字符串（id 另认 int），有界单行，拒绝不截断、
  不 repr；正文超界读 None（截断可能拼出假审批指令）。
- 审批 id 单 token 有界；epoch 有限有界、bool 拒绝。
- Telegram Secret 按官方字符集判定，空白/带空格的配置读未配
  （fail-closed），不让 ``" "`` 成为可猜的密钥。
- 出站 URL 只收 http/https、无 userinfo/fragment、≤2048；
  字面 IP 必须是公网地址（回环/私网/链路本地/保留一律拒绝，
  与 RSS 本机源拒绝口径一致）。域名 DNS/重定向逐跳复检仍归
  net_guard/redirect_guard 既有权威，投递真实发送前执行。
- 投递 payload 必须是 dict、JSON 可序列化、≤256KiB；
  状态码只认 int（bool 拒绝），只有 2xx 算投递成功。
"""

from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import finite_number_or_none

import ipaddress
import json
import re
import unicodedata
from typing import Any, Dict, Optional
from src.common.policy_value import exact_dict_copy
from src.common.policy_value import int_in_range_or_default

__all__ = [
    "MAX_CALLBACK_LISTENERS",
    "MAX_CALLBACK_TEXT",
    "MAX_WEBHOOK_PAYLOAD_BYTES",
    "MAX_WEBHOOK_URL",
    "approval_id_or_none",
    "attempts_cap_or_default",
    "backoff_or_default",
    "callback_id_or_empty",
    "callback_timeout_or_default",
    "callback_label_or_empty",
    "callback_text_or_none",
    "delivery_counts_or_empty",
    "delivery_error_label",
    "delivery_id_or_none",
    "delivery_secret_or_none",
    "dict_or_empty",
    "epoch_or_zero",
    "form_params_or_none",
    "copy_for_hook",
    "hook_name_or_none",
    "hook_or_none",
    "hook_or_raise",
    "judged_callbacks",
    "http_status_or_none",
    "register_callback",
    "unregister_callback",
    "is_delivered_status",
    "retry_after_or_none",
    "telegram_secret_or_none",
    "webhook_json_or_none",
    "webhook_payload_text_or_none",
    "webhook_url_or_none",
]

MAX_CALLBACK_TEXT = 10000
MAX_WEBHOOK_URL = 2048
MAX_WEBHOOK_PAYLOAD_BYTES = 256 * 1024
_MAX_ID = 128
_MAX_LABEL = 128
_MAX_DELIVERY_SECRET = 4096
_MAX_WEBHOOK_BODY_BYTES = 1024 * 1024
_MAX_FORM_FIELDS = 100
_MAX_FORM_KEY = 128
_MAX_FORM_VALUE = 10000
_DELIVERY_STATUSES = ("pending", "delivering", "delivered", "dead")
_TELEGRAM_SECRET_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_TOKEN_RE = re.compile(r"^\S{1,128}$")


def _shadow_duplicate(seen: dict, raw_key: str, norm: str) -> bool:
    """Shadow duplicate key (callback-check-f): leet/wrapped
    respellings (``author`` beside ``4uthor``/``【author】``)
    split the signature surface from the receiver, exactly as
    the NFKC duplicates already refused. Exact repeats and
    case-distinct keys stay legitimate (callback-check-d).
    Judgement delegates to the retention shadow-word authority.
    """
    from src.common.retention_value import shadow_word

    shadow = shadow_word(norm)
    if not shadow:
        return False
    prior = seen.get(shadow)
    if prior is None:
        seen[shadow] = (raw_key, norm)
        return False
    return prior[0] != raw_key and prior[1].lower() != norm.lower()


dict_or_empty = exact_dict_copy


def _single_line(value: Any, limit: int) -> Optional[str]:
    # Identity judgement delegates to usage_label authority:
    # NFKC/Zs one identity, homoglyph/filler/secret refuse,
    # exact str only (evil strip hooks forged identity).
    # Bare phone / canonical WhatsApp sender ids keep
    # (webhook-check-c contract); upstream usage tightening
    # read them as labelled PII and the platform identity
    # itself went blank.
    if type(value) is str and re.fullmatch(
            r"\+?\d{5,15}|whatsapp:\+\d{5,15}", value.strip()):
        return value.strip()
    from src.common.usage_value import usage_label_or_none

    label = usage_label_or_none(value, limit)
    if not label:
        return None
    # webhook-check-f: wrapped (``【alice】``), variant-
    # separator (``alice•bob``) and space-token
    # (``teacher account:alice`` / ``team nu11``) spellings
    # rode id/label/approval beside the bare identity while
    # the metrics/presentation faces already refused them.
    # Judgement delegates to the metrics authority; Alice
    # Smith/cafe/bare phone keep.
    from src.common.metrics_value import _second_identity_or_labelled

    if _second_identity_or_labelled(label):
        return None
    return label


def _sensitive_key(key: str) -> bool:
    """Sensitive field name (webhook-check-f): bank_account/
    pin_code/magic_link/credit_score/ssh_key keys rode the
    delivery payload and URL query into the store beside the
    params faces that already dropped them.  Judgement
    delegates to the privacy plaintext-field authority;
    author/token_count/country_code keep."""
    from src.common.privacy_value import _is_plaintext_field

    return _is_plaintext_field(key)


def _bad_value_text(text: str) -> bool:
    """Labelled/space-token/secret value (webhook-check-f):
    ``my pin is 1234`` / ``teacher account:alice`` /
    secret-shaped values rode payload/query into the store.
    Judgement delegates to the mascot authority; prose
    (``token count 5``) and bare email keep."""
    from src.common.mascot_value import (
        _labelled_bad_text, _secret_shaped,
        _space_token_identity_refused)

    return (_labelled_bad_text(text)
            or _space_token_identity_refused(text)
            or _secret_shaped(text))


def _namespace_tail(text: str) -> Optional[str]:
    """Synonym-namespace tail (webhook-check-f):
    ``account:on_start`` / ``tenant:delivered`` read unknown
    and the hook silently never fired / counts silently
    dropped, while wrapped/leet spellings already read the
    true word.  Stems delegate to the mascot authority."""
    from src.common.mascot_value import _SYNONYM_NAMESPACE_STEMS
    from src.common.retention_value import _LEET_WORD

    match = re.match(r"([^:/.]+)[:/.](.+)$", text.strip())
    if not match:
        return None
    head = match.group(1).strip().casefold()
    folded = head.translate(_LEET_WORD)
    if head in _SYNONYM_NAMESPACE_STEMS \
            or folded in _SYNONYM_NAMESPACE_STEMS:
        return match.group(2).strip()
    return None


def callback_id_or_empty(value: Any) -> str:
    """平台 id（chat/from/message）：str/int 单 token 有界，坏读空。"""
    if type(value) is int:
        value = str(value)
    text = _single_line(value, _MAX_ID)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    return text


def callback_label_or_empty(value: Any) -> str:
    """发送者标签：字符串单行有界，坏读空（调用方回退 id）。"""
    return _single_line(value, _MAX_LABEL) or ""


def callback_text_or_none(value: Any) -> Optional[str]:
    """入站正文：字符串、去空白非空、≤10000；超界/非字符串读 None。"""
    if type(value) is not str or len(value) > MAX_CALLBACK_TEXT * 2:
        return None
    # Bidi/format controls never ride into displayed text;
    # newline/tab/ZWNJ/ZWJ are legitimate message shaping.
    text = "".join(
        ch for ch in value
        if ch in "\n\t\u200c\u200d"
        or unicodedata.category(ch) not in UNSAFE_TEXT_CATEGORIES
    ).strip()
    if not text or len(text) > MAX_CALLBACK_TEXT:
        return None
    return text


def approval_id_or_none(value: Any) -> Optional[str]:
    """审批 id：单 token ≤128、无空白控制字符，坏读 None。"""
    text = _single_line(value, _MAX_ID)
    if text is None or not _TOKEN_RE.match(text):
        return None
    return text


def _judge(method: str, params: dict):
    from src.dual_engine.callback_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if isinstance(verdict, dict) else None


def _num_fact(value: Any) -> dict:
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if type(value) is bool:
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if type(value) is str:
        return {"kind": "str", "value": None}
    if type(value) not in (int, float):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _int_fact(value: Any) -> dict:
    """Probe: true-int kind + integer string; verdict in TS."""
    if type(value) is not int:
        return {"kind": "other", "value": None}
    return {"kind": "int", "value": str(value)}


def _verdict_number(method: str, fact: dict) -> Optional[str]:
    verdict = _judge(method, {"value": fact})
    raw = verdict.get("value") if verdict else None
    return raw if isinstance(raw, str) else None


def epoch_or_zero(value: Any) -> float:
    """平台时间 epoch 秒：有限有界数字，bool/inf/负/巨值读 0。"""
    raw = _verdict_number("epoch", _num_fact(value))
    if raw is None:
        return 0.0
    try:
        return float(raw)
    except ValueError:
        return 0.0


def telegram_secret_or_none(value: Any) -> Optional[str]:
    """Telegram Secret Token：官方字符集 [A-Za-z0-9_-]{1,256}。

    配置带首尾空白先去空白再判；空白/含空格/超长读未配
    （fail-closed），绝不让可猜的空白成为密钥。
    """
    if type(value) is not str:
        return None
    text = value.strip()
    return text if _TELEGRAM_SECRET_RE.match(text) else None


def webhook_url_or_none(value: Any) -> Optional[str]:
    """出站 webhook URL 形状+字面地址判定（不做 DNS）。

    只收 http/https、无 userinfo/fragment、≤2048；字面 IP
    必须是公网地址。域名解析与重定向复检在真实发送前走
    net_guard/redirect_guard 既有权威。
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_WEBHOOK_URL:
        return None
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(text, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        return None
    if parsed.has_userinfo or parsed.has_fragment or not parsed.host_ascii:
        return None
    if parsed.is_ip:
        try:
            address = ipaddress.ip_address(parsed.host_ascii)
        except ValueError:
            return None
        if not address.is_global:
            return None
        # callback-check-d: NAT64/SIIT/mapped forms embedding a
        # non-global IPv4 (metadata/loopback) read global at the
        # outer address; embedded judgement delegates to the
        # admin/egress authority, never a second copy here.
        from src.common.admin_value import embedded_ipv4_addresses

        if any(not embedded.is_global
               for embedded in embedded_ipv4_addresses(address)):
            return None
    else:
        # callback-check-d: literal private IPs were refused but
        # internal hostname spellings (localhost/*.localhost,
        # single-label, .local/.internal/.home.arpa/.onion ...)
        # rode into the delivery store; the channel wrapper
        # already refused a subset. One judgement at the base
        # authority, delegated to the egress hostname authority.
        from src.common.admin_value import internal_hostname_shape

        if internal_hostname_shape(parsed.host_ascii):
            return None
    # Canonical scheme/host one identity; path case preserved.
    rest = text.split("://", 1)[1]
    cuts = [i for i in (rest.find("/"), rest.find("?")) if i >= 0]
    tail = rest[min(cuts):] if cuts else ""
    if _url_tail_shadow(tail):
        return None
    return f"{parsed.origin}{tail}"


def _url_tail_shadow(tail: str) -> bool:
    """Path/query shadow shapes: glyphs, dot segments, shadow keys.

    callback-check-d: ZWSP/PUA/unassigned/tag glyphs (raw or
    percent-encoded) rode path/query as a second identity the
    receiver/log presents differently; dot segments (raw or
    encoded) normalize differently downstream; query keys that
    only collide after NFKC/percent decoding (``a`` vs fullwidth
    or ``%61``) split the signature surface from the receiver.
    Exact repeated params, case-distinct keys, cafe/CJK/ZWJ
    emoji paths stay legitimate.
    """
    from urllib.parse import unquote_to_bytes

    decoded = unquote_to_bytes(tail).decode("utf-8", "replace")
    for ch in decoded:
        if ch in JOINER_CHARS:
            continue
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES:
            return True
    path, _, query = tail.partition("?")
    for segment in path.split("/"):
        plain = unquote_to_bytes(segment).decode("utf-8", "replace")
        if plain in DOT_SEGMENTS:
            return True
    # callback-check-f: wrapped/namespace/space-token/glued-label
    # path segments (``【alice】.txt`` / ``account:alice`` /
    # ``team nu11.txt`` / ``magiclink<value>``) rode beside the
    # bare path; segment judgement delegates to the archive
    # authority (device/store path parity), never a second copy.
    decoded_path = unquote_to_bytes(path).decode("utf-8", "replace")
    if decoded_path.strip("/"):
        from src.common.archive_value import archive_relpath_or_none

        if archive_relpath_or_none(decoded_path.lstrip("/")) is None:
            return True
    seen: Dict[str, str] = {}
    shadow_seen: dict = {}
    for pair in query.split("&") if query else ():
        raw_key = pair.split("=", 1)[0]
        key = unquote_to_bytes(
            raw_key.replace("+", " ")).decode("utf-8", "replace")
        norm = unicodedata.normalize("NFKC", key).strip()
        if norm in seen and seen[norm] != raw_key:
            return True
        seen[norm] = raw_key
        if _shadow_duplicate(shadow_seen, raw_key, norm):
            return True
        # webhook-check-f: sensitive query keys and labelled/
        # space-token/secret query values rode the stored
        # delivery URL; judgement delegates to privacy/mascot.
        if _sensitive_key(norm):
            return True
        raw_value = pair.split("=", 1)[1] if "=" in pair else ""
        value = unquote_to_bytes(
            raw_value.replace("+", " ")).decode("utf-8", "replace")
        if value and _bad_value_text(value):
            return True
    return False


def webhook_payload_text_or_none(value: Any) -> Optional[str]:
    """投递 payload：dict、JSON 可序列化、≤256KiB，坏读 None。"""
    if type(value) is not dict or len(value) > 1000:
        return None

    def clean(node: Any, depth: int) -> Any:
        if depth > 32:
            raise ValueError
        if type(node) is dict:
            if len(node) > 1000:
                raise ValueError
            out: Dict[str, Any] = {}
            shadow_seen: dict = {}
            for key, item in node.items():
                if type(key) is not str or len(key) > 256:
                    raise ValueError
                if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
                       for ch in key):
                    raise ValueError
                norm = unicodedata.normalize("NFKC", key)
                if norm in out:
                    raise ValueError
                if _shadow_duplicate(shadow_seen, key, norm):
                    raise ValueError
                # webhook-check-f: sensitive keys (nested
                # ssh_key too) rode the delivery store; the
                # payload contract refuses whole, never
                # silently rewrites the sender's payload.
                if _sensitive_key(norm):
                    raise ValueError
                out[norm] = clean(item, depth + 1)
            return out
        if type(node) in (list, tuple):
            if len(node) > 1000:
                raise ValueError
            return [clean(item, depth + 1) for item in node]
        if type(node) not in (str, int, float, bool, type(None)):
            raise ValueError
        if type(node) is str and _bad_value_text(node):
            raise ValueError
        if type(node) is float and node == 0.0:
            return 0.0
        return node

    try:
        value = clean(value, 0)
    except ValueError:
        return None
    try:
        # allow_nan=False：NaN/Infinity 不是合法 JSON，接收方解析
        # 必失败，不许冒充可投递 payload 落盘。
        text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    except Exception:
        return None
    if len(text.encode("utf-8")) > MAX_WEBHOOK_PAYLOAD_BYTES:
        return None
    return text


def http_status_or_none(value: Any) -> Optional[int]:
    """响应状态码：只认 int 100..599，bool/字符串/垃圾读 None。"""
    raw = _verdict_number("status", _int_fact(value))
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def is_delivered_status(value: Any) -> bool:
    """只有 2xx 算投递成功；3xx 不跟随、不冒充已送达。"""
    return _verdict_number("delivered", _int_fact(value)) is not None


# ── webhook-check-b 残留面（2026-12-27）────────────────────────────
# 出站投递 id/secret/重试参数/错误呈现/计数与入站 body 严格解析
# 此前各写一套或没判：deliver(True) 投递 id=1、已 delivered 再
# deliver 重复发送、容器 id 崩 sqlite、空白 secret 照签名、sender
# 异常原文（含签名）进 last_error、counts 篡改 status 键骑行前端、
# Telegram body 重复键 last-wins 翻转消息、Twilio 表单重复字段
# 静默取后者。判定全归本权威，调用方只执行。

def delivery_id_or_none(value: Any) -> Optional[int]:
    """投递 id：exact int 1..2^63-1；bool/str/float/容器读 None。"""
    return int_in_range_or_default(value, 1, 2 ** 63 - 1, None)


def delivery_secret_or_none(value: Any) -> Optional[str]:
    """出站签名 secret：空串读空（无签名）；空白/控制/超长读 None。

    空白 secret 与 Telegram 空白 Secret 同理是可猜密钥，绝不签名；
    合法 secret 原样返回（首尾空格可能是密钥本体，不裁剪）。
    """
    if type(value) is not str:
        return None
    if (type(value) is str and value == ""):
        return ""
    if not value.strip() or len(value) > _MAX_DELIVERY_SECRET:
        return None
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           for ch in value):
        return None
    return value


def attempts_cap_or_default(value: Any, default: int = 3) -> int:
    """重试上限：exact int 封顶 1..10；bool/str/垃圾读默认。"""
    if type(default) is not int:
        default = 3
    default = max(1, min(10, default))
    if type(value) is not int:
        return default
    return max(1, min(10, value))


def backoff_or_default(value: Any, default: float = 0.5) -> float:
    """退避基数秒：exact 有限数字封顶 0..60；bool/str/垃圾读默认。"""
    judged_default = finite_number_or_none(default)
    default = min(max(judged_default, 0.0), 60.0) \
        if judged_default is not None else 0.5
    number = finite_number_or_none(value)
    if number is None:
        return default
    return min(max(number, 0.0), 60.0)


def retry_after_or_none(value: Any) -> Optional[float]:
    """Retry-After：数字或数字串，有限正数封顶 60；垃圾读 None。"""
    if type(value) is str:
        text = value.strip()
        if not text or len(text) > 32:
            return None
        try:
            value = float(text)
        except ValueError:
            return None
    number = finite_number_or_none(value)
    if number is None or number <= 0:
        return None
    return min(number, 60.0)


def delivery_error_label(exc: Any = None, status: Any = None) -> str:
    """投递错误呈现：只留异常类型名/判定后状态码，绝不回吐原文。

    sender 异常原文可能含签名头/令牌 URL，evil status repr 同理；
    last_error 与返回 error 只认本标签。
    """
    if status is not None:
        judged = http_status_or_none(status)
        return f"HTTP {judged}" if judged is not None else "HTTP invalid"
    name = type(exc).__name__ if exc is not None else "Error"
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", name):
        name = "Error"
    return f"send failed: {name}"


def delivery_counts_or_empty(rows: Any) -> Dict[str, int]:
    """计数行清洗：只认已知 status 与 exact 非负计数，余者丢弃。

    存量篡改 status（如 secret 文本）绝不作键骑行到前端状态面。
    """
    out = {status: 0 for status in _DELIVERY_STATUSES}
    if type(rows) not in (list, tuple):
        return out
    # callback-check-f: wrapped/leet status spellings read
    # dropped (counts silently lost) and a garbage prefix ate
    # the 64-row scan budget hiding true counts. Shadow
    # judgement delegates to retention; cheap junk rows do
    # not eat the budget.
    from src.common.retention_value import shadow_word

    by_shadow = {shadow_word(status): status
                 for status in _DELIVERY_STATUSES}
    for row in rows[:100000]:
        if type(row) not in (list, tuple) or len(row) != 2:
            continue
        status, count = row
        if type(status) is str:
            status = unicodedata.normalize("NFKC", status).strip()
            # webhook-check-f: namespace status spellings
            # (``tenant:delivered``) read dropped.
            status = _namespace_tail(status) or status
            status = by_shadow.get(shadow_word(status), status)
        if status not in out or type(count) is not int or count < 0:
            continue
        out[status] = min(out[status] + count, 10 ** 12)
    return out


def webhook_json_or_none(body: Any) -> Optional[Dict[str, Any]]:
    """入站 webhook JSON body：exact bytes、≤1MiB、严格解析只认 dict。

    重复键/NaN/Infinity 拒绝（委托 atomic_value 严格 JSON 权威），
    不让 last-wins 翻转平台消息；网关 body 上限之外的第二道闸。
    """
    if type(body) is not bytes or len(body) > _MAX_WEBHOOK_BODY_BYTES:
        return None
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return None
    from src.common.atomic_value import strict_json_loads

    ok, value = strict_json_loads(text)
    if not ok or type(value) is not dict:
        return None
    # callback-check-f: shadow duplicate keys (``author``
    # beside ``4uthor``/wrapped) rode the strict parser --
    # exact duplicates already refused, respellings split
    # the signature surface from the receiver.

    def shadow_dup(node: Any, depth: int) -> bool:
        if depth > 32:
            return True
        if type(node) is dict:
            shadow_seen: dict = {}
            for key, item in node.items():
                norm = unicodedata.normalize("NFKC", key)
                if _shadow_duplicate(shadow_seen, key, norm):
                    return True
                if shadow_dup(item, depth + 1):
                    return True
        elif type(node) is list:
            return any(shadow_dup(item, depth + 1) for item in node)
        return False

    if shadow_dup(value, 0):
        return None
    return value


def form_params_or_none(pairs: Any) -> Optional[Dict[str, str]]:
    """入站表单参数：(str,str) 对、键不重复、字段/键/值全有界。

    重复字段静默取后者会让签名面与归一化面看到不同消息；文件
    字段（非 str）str() 化是 repr 骑行。一律拒绝，调用方 400。
    """
    if type(pairs) not in (list, tuple) or len(pairs) > _MAX_FORM_FIELDS:
        return None
    out: Dict[str, str] = {}
    shadow_seen: dict = {}
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            return None
        key, value = pair
        if type(key) is not str or type(value) is not str:
            return None
        if not key or len(key) > _MAX_FORM_KEY or len(value) > _MAX_FORM_VALUE:
            return None
        if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
               for ch in key):
            return None
        raw_key = key
        key = unicodedata.normalize("NFKC", key)
        if key in out:
            return None
        if _shadow_duplicate(shadow_seen, raw_key, key):
            return None
        out[key] = "".join(
            ch for ch in value
            if ch in "\n\t\u200c\u200d"
            or unicodedata.category(ch) not in
            UNSAFE_TEXT_CATEGORIES)
    return out


# --- listener/hook registration (callback-check-b) -----------------------
# 合规/限流 add_listener 此前非 callable 照收、无界重复、篡改
# _listeners 崩 add/check、通知期注册放大、合规监听器可改写
# 活动日志条目注 secret；管线 hooks 空格名 KeyError 裸崩、
# evil-eq unregister 删错、无界重复。判定收本权威一处。

MAX_CALLBACK_LISTENERS = 256


def judged_callbacks(value: Any) -> list:
    """监听器表清洗快照：exact list、callable、身份去重、封顶。

    篡改表（str/None/evil 子类）读空，通知方拿快照迭代，
    通知期注册不放大本轮通知。
    """
    if type(value) is not list:
        return []
    out: list = []
    # callback-check-f: a garbage prefix ate the scan budget
    # and hid true listeners; cheap non-callables do not eat
    # the budget (cap still bounds judged listeners).
    for item in value:
        if not callable(item):
            continue
        if any(existing is item for existing in out):
            continue
        out.append(item)
        if len(out) >= MAX_CALLBACK_LISTENERS:
            break
    return out


def register_callback(listeners: Any, callback: Any) -> list:
    """注册判定：非 callable/超封顶 ValueError，重复身份 no-op。

    返回判定后的新表，调用方整体替换自有表（篡改表先清洗）。
    """
    if not callable(callback):
        raise ValueError("callback must be callable")
    judged = judged_callbacks(listeners)
    if any(existing is callback for existing in judged):
        return judged
    if len(judged) >= MAX_CALLBACK_LISTENERS:
        raise ValueError("too many callbacks")
    judged.append(callback)
    return judged


def unregister_callback(listeners: Any, callback: Any) -> tuple:
    """注销判定：只认身份，evil-eq 绝不删错他人。返回 (新表, 是否删)。"""
    judged = judged_callbacks(listeners)
    kept = [existing for existing in judged if existing is not callback]
    return kept, len(kept) != len(judged)


def hook_or_none(value: Any) -> Any:
    """单 hook 判定：callable 原样（falsy callable 照认），余者 None。

    篡改的 hook 属性读未接线，绝不把垃圾当 hook 调用崩业务；
    真值判定（``if hook:``）会漏掉 falsy callable，调用方须
    用本判定后 ``is not None``。
    """
    return value if callable(value) else None


def hook_or_raise(value: Any, name: str = "hook") -> Any:
    """注册判定：None（未接线）或 callable，垃圾 ValueError。

    注册期拒绝，绝不收下垃圾等触发时才崩/静默不触发；
    错误文案只留 hook 名，不回吐垃圾 repr。
    """
    if value is None or callable(value):
        return value
    raise ValueError(f"{name} must be callable or None")


def copy_for_hook(value: Any) -> Any:
    """给 hook 的载荷副本：深拷贝，hook 改写不回污染本体。

    深拷贝失败（不可拷贝对象）退浅拷贝 dict/list，余者原样；
    绝不因拷贝失败崩触发方。
    """
    import copy as _copy

    try:
        return _copy.deepcopy(value)
    except Exception:  # noqa: BLE001 - copy must not crash firing
        if type(value) is dict:
            return dict(value)
        if type(value) is list:
            return list(value)
        return value


def hook_name_or_none(value: Any, valid: Any) -> Optional[str]:
    """hook 名判定：字符串去空白后须在合法集，余者 None。"""
    if type(value) is not str or type(valid) not in (list, tuple):
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    # webhook-check-f: namespace hook spellings
    # (``account:on_start``) read unknown, hook never fired.
    text = _namespace_tail(text) or text
    for name in valid[:1000]:
        if type(name) is str and \
                unicodedata.normalize("NFKC", name).strip() == text:
            return unicodedata.normalize("NFKC", name).strip()
    # callback-check-f: wrapped/leet/case respellings of a
    # valid hook name read unknown and the hook silently
    # never fired; shadow judgement delegates to retention.
    from src.common.retention_value import shadow_word

    shadow = shadow_word(text)
    if shadow:
        for name in valid[:1000]:
            if type(name) is str and shadow_word(name) == shadow:
                return unicodedata.normalize("NFKC", name).strip()
    return None


def callback_timeout_or_default(value: Any, default: float = 10.0,
                                cap: float = 10.0) -> float:
    """回叫探活超时：exact 有限正数封顶，垃圾/bool/inf 读默认。"""
    judged_default = finite_number_or_none(default)
    default = judged_default if judged_default is not None \
        and judged_default > 0 else 10.0
    judged_cap = finite_number_or_none(cap)
    cap = judged_cap if judged_cap is not None \
        and judged_cap > 0 else 10.0
    number = finite_number_or_none(value)
    if number is None or number <= 0:
        return min(default, cap)
    return min(number, cap)
