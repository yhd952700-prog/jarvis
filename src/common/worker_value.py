"""工人入口形状判定唯一权威（worker-check 2026-12-27）。

runner/scheduler/_support 共用：启用旗标、轮询间隔、审计
action/outcome/details/correlation、执行 id。垃圾一律读
False/None，调用方决定拒绝还是不启动；绝不让 "false" 真值
启动排程器、NaN/Inf 轮询进等待、details 伪造 action。
时长判定委托 supervisor_value，不另立一套。
"""
from __future__ import annotations

import math
import re
from itertools import islice
from typing import Any

from src.common.redaction import contains_secret
from src.common.supervisor_value import clean_seconds, clean_text_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
clean_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_POLL_INTERVAL = 3600.0
MAX_SCAN_REPORT = 20




def clean_poll_interval(value: Any) -> float | None:
    """轮询间隔：有限正数封顶；NaN/Inf/负数/容器读 None。"""
    return clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_POLL_INTERVAL)


def clean_label(value: Any) -> str | None:
    """审计 action/outcome/correlation：单行有界真文本。"""
    if type(value) is not str or value != value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return clean_text_or_none(value)


MAX_DETAIL_KEYS = 64
MAX_DETAIL_ITEMS = 64
MAX_DETAIL_DEPTH = 4
MAX_DETAIL_TEXT = 512
_SENSITIVE_SEGMENTS = {
    "token", "secret", "password", "passwd", "authorization", "credential",
    "credentials", "bearer", "cookie", "session", "auth", "apikey",
}


_BIDI = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff")
MAX_DETAIL_NODES = 1000


def _sensitive_key(key: str) -> bool:
    # 按段判定：bearer/cookie/session/auth/x-api-key 变体同口径脱敏
    # （worker-check-c），camelCase 先拆段（authToken/privateKey，
    # worker-check-d），author 等无辜键不误伤。
    camel = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", key)
    segments = [seg for seg in
                "".join(ch if ch.isalnum() else " " for ch in camel.lower()
                        ).split() if seg]
    affix = ("secret", "password", "passwd", "token", "credential",
             "apikey")
    if any(seg in _SENSITIVE_SEGMENTS or seg.startswith("passwd")
           or any(seg.startswith(a) or seg.endswith(a) for a in affix)
           for seg in segments):
        return True
    return any(a == "api" and b == "key"
               for a, b in zip(segments, segments[1:])) or (
        "private" in segments and "key" in segments)


def _judged_key(key: Any) -> str | None:
    """details 键：exact 文本有界，无控制/bidi/代理/secret 形。"""
    if type(key) is not str or not key or len(key) > 128:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 or ch in _BIDI
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in key):
        return None
    if contains_secret(key):
        return None
    return key


def clean_detail_value(value: Any, _depth: int = 0,
                       _budget: list[int] | None = None) -> Any:
    """审计值清洗：exact 类型有界标量/列表/dict，敏感键与 secret 形
    值脱敏，垃圾读 None。evil 子类钩子永不跑、容器只切片不全量
    物化、共享 DAG 节点预算封顶（worker-check-d）。"""
    if _budget is None:
        _budget = [MAX_DETAIL_NODES]
    if _budget[0] <= 0:
        return None
    _budget[0] -= 1
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if -(10 ** 15) <= value <= 10 ** 15 else None
    if type(value) is float:
        return value if math.isfinite(value) and abs(value) <= 10 ** 15 \
            else None
    if type(value) is str:
        # 控制/bidi/代理字符不进审计；secret 形值脱敏（只扫有界前缀，
        # 输出本身截 MAX_DETAIL_TEXT）。
        text = "".join(ch for ch in value[:MAX_DETAIL_TEXT * 2]
                       if ord(ch) >= 32 and ord(ch) != 127
                       and ch not in _BIDI
                       and not 0xD800 <= ord(ch) <= 0xDFFF)
        text = text[:MAX_DETAIL_TEXT]
        return "[redacted]" if contains_secret(text) else text
    if _depth >= MAX_DETAIL_DEPTH:
        return None
    if type(value) in (list, tuple):
        out_list: list[Any] = []
        for item in value[:MAX_DETAIL_ITEMS]:
            if _budget[0] <= 0:
                break
            out_list.append(clean_detail_value(item, _depth + 1, _budget))
        return out_list
    if type(value) is dict:
        out: dict[str, Any] = {}
        for key, item in islice(dict.items(value), MAX_DETAIL_KEYS):
            if _budget[0] <= 0:
                break
            judged = _judged_key(key)
            if judged is None:
                continue
            out[judged] = ("[redacted]" if _sensitive_key(judged)
                           else clean_detail_value(item, _depth + 1,
                                                   _budget))
        return out
    return None


def clean_details(value: Any) -> dict[str, Any] | None:
    """审计 details 只认 exact dict；action 剥掉，值清洗脱敏有界，
    secret 形键丢弃不骑行。"""
    if type(value) is not dict:
        return None
    out: dict[str, Any] = {}
    budget = [MAX_DETAIL_NODES]
    for key, item in islice(dict.items(value), MAX_DETAIL_KEYS):
        if type(key) is not str or not key or len(key) > 128:
            return None
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in key):
            return None
        if key == "action" or _judged_key(key) is None:
            continue
        out[key] = ("[redacted]" if _sensitive_key(key)
                    else clean_detail_value(item, 0, budget))
    return out


def clean_checkpoint(value: Any) -> dict[str, Any] | None:
    """checkpoint 渲染清洗：同 details 口径，垃圾读 None。"""
    if type(value) is not dict:
        return None
    return clean_details(value)


def clean_rc(value: Any) -> int:
    """退出码只认 exact int [0,255]；垃圾读 1（失败），不冒充成功。"""
    return int_in_range_or_default(value, 0, 255, 1)


def clean_found(value: Any) -> int:
    """启动扫描计数只认 exact int；垃圾读 -1（扫描失败形状）。"""
    return int_in_range_or_default(value, -1, 10 ** 9, -1)


def clean_audit_path(value: Any) -> str | None:
    """AUDIT_DB_PATH：exact 有界单行文本，控制/bidi/代理字符拒绝。"""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > 4096:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 or ch in _BIDI
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return text


def clean_execution_id(value: Any) -> str | None:
    return clean_label(value)


def error_label(exc: BaseException) -> str:
    """错误只报类型，原文可含密钥绝不进审计/日志。"""
    name = type(exc).__name__
    if type(name) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",
                                          name):
        return name
    return "Exception"


MAX_SCAN_ITEMS = 10000


def clean_scan_ids(raw: Any) -> list[str] | None:
    """启动扫描行判定：exact 容器或真迭代器有界逐行清洗去重，
    坏行跳过不拖垮整表。evil 容器迭代造行读 None 让调用方报
    扫描失败，绝不读成空表假成功（worker-check-c/d）。"""
    if type(raw) in (list, tuple):
        iterator = iter(raw[:MAX_SCAN_ITEMS])
    elif type(raw) in (set, frozenset):
        iterator = islice(iter(raw), MAX_SCAN_ITEMS)
    else:
        try:
            iterator = iter(raw)
        except Exception:  # noqa: BLE001 - 垃圾容器读扫描失败
            return None
        if iterator is not raw:
            return None
    seen: set[str] = set()
    out: list[str] = []
    for _ in range(MAX_SCAN_ITEMS):
        try:
            item = next(iterator)
        except StopIteration:
            break
        except Exception:  # noqa: BLE001 - 坏行不拖垮只读扫描
            continue
        try:
            judged = clean_execution_id(getattr(item, "execution_id", None))
        except Exception:  # noqa: BLE001 - 属性爆炸的存量行跳过
            continue
        if judged is not None and judged not in seen:
            seen.add(judged)
            out.append(judged)
    return out


def clean_verified(result: Any, checkpoint: Any) -> bool:
    """verify 结果判定：真契约返回 checkpoint 本体或抛错。

    False/None/垃圾返回值绝不读 verified（worker-check-c 假验证）。
    """
    return result is True or (checkpoint is not None
                              and result is checkpoint)


def clean_argv(value: Any) -> list[str] | None | bool:
    """main argv 判定：None（sys.argv）或 exact 有界真文本名单；
    secret 形参数拒绝，绝不被 argparse 错误回吐（worker-check-d）。"""
    if value is None:
        return None
    if type(value) not in (list, tuple) or len(value) > 64:
        return False
    out: list[str] = []
    for item in value:
        if type(item) is not str or len(item) > 4096:
            return False
        if any(ord(ch) < 32 or ord(ch) == 127 or ch in _BIDI
               or 0xD800 <= ord(ch) <= 0xDFFF for ch in item):
            return False
        if contains_secret(item):
            return False
        out.append(item)
    return out
