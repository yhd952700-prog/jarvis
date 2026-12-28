"""保管箱判定唯一权威（vault-check-b 20261226）。

SecretManager / VaultClient 配置 / vault_posture 同走本模块：
路径段穿越、形状垃圾、假值旗标（"false" 读真）、计数垃圾、
明文 http 非回环地址（token 明文外送）一律判定拒绝/读假。
"""
from __future__ import annotations

import base64
import binascii
import copy
import math
import re
from typing import Any
from urllib.parse import urlparse

__all__ = [
    "vault_segment", "vault_path", "vault_text", "vault_flag",
    "vault_count", "vault_max_age", "vault_addr", "vault_kv_version",
    "vault_dict", "vault_id", "vault_field_name", "vault_lock_locked",
    "vault_owner_space", "vault_priority", "vault_backend_name",
    "vault_kek_entry", "vault_transit_name",
    "vault_transit_key_type", "vault_transit_text",
    "vault_transit_data", "vault_transit_version", "vault_code",
    "vault_claim_ids", "vault_needles", "vault_finalize_result",
    "vault_fields", "vault_rows", "vault_purpose", "vault_actor",
    "vault_effective_space", "vault_keys", "vault_posture_name",
]

_SEG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")
_LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def vault_segment(value: Any) -> str:
    """单路径段：干净文本才收，穿越/斜杠/容器读空。"""
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > 128 or text in {".", ".."} \
            or not _SEG.match(text):
        return ""
    return text


def vault_path(value: Any) -> str:
    """相对保管箱路径：逐段判定，穿越段读空。"""
    if type(value) is not str:
        return ""
    text = value.strip().strip("/")
    if not text or len(text) > 512:
        return ""
    parts = text.split("/")
    if any(not vault_segment(p) for p in parts):
        return ""
    return "/".join(parts)


def vault_text(value: Any, *, cap: int = 4096) -> str:
    if type(value) is not str:
        return ""
    text = value.strip()
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        return ""
    return text if text and len(text) <= cap else ""


def vault_flag(value: Any) -> bool:
    """旗标只有真 True 才真（"false"/1 读假）。"""
    return value is True


def vault_count(value: Any) -> int:
    if type(value) is not int \
            or value < 0 or value > 10 ** 9:
        return 0
    return value


def vault_max_age(value: Any) -> int:
    """轮换天数垃圾读 0（立即需轮换，fail-closed）。"""
    if type(value) is not int \
            or value < 0 or value > 36500:
        return 0
    return value


def vault_addr(value: Any) -> str:
    """Vault 地址：https，或回环 http；明文外送 token 拒绝。"""
    text = vault_text(value, cap=512)
    if not text:
        return ""
    parsed = urlparse(text)
    if parsed.username or parsed.password or not parsed.hostname:
        return ""
    if parsed.scheme == "https":
        return text
    if parsed.scheme == "http" and parsed.hostname in _LOOPBACK:
        return text
    return ""


def vault_kv_version(value: Any) -> int:
    if type(value) is int and value in (1, 2):
        return value
    if type(value) is str and value.strip() in ("1", "2"):
        return int(value.strip())
    return 0


def vault_dict(value: Any) -> dict:
    """dict 深拷贝判定；非 dict 读空 dict。"""
    if type(value) is not dict:
        return {}
    try:
        return copy.deepcopy(value)
    except Exception:
        return {}


_ID = re.compile(r"^[^\s\x00-\x1f\x7f]{1,200}$")
_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_BACKEND_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9 .()\-]{0,63}$")


def vault_id(value: Any, *, cap: int = 200) -> str:
    """条目/归属 id：只认无空白控制符的文本，容器 repr 读空。"""
    if type(value) is not str:
        return ""
    text = value.strip()
    return text if len(text) <= cap and _ID.match(text) else ""


def vault_field_name(value: Any) -> str:
    if type(value) is not str:
        return ""
    text = value.strip()
    return text if _FIELD.match(text) else ""


def vault_lock_locked(value: Any) -> bool:
    """锁标记：只有缺失/空/"0" 是未锁，其余形状一律锁定。

    损坏/篡改的锁值（"true"/1/容器）绝不读成未锁 fail-open。
    """
    return not (value is None or (type(value) is str and value in ("", "0")))


def vault_owner_space(value: Any) -> Any:
    """归属 Space 判定：""=旧无归属，干净 id=绑定，None=垃圾。

    垃圾归属（False/0/容器/带控制符）绝不冒充旧无归属全局可见。
    """
    if value is None or (type(value) is str and value == ""):
        return ""
    return vault_id(value) or None


def vault_priority(value: Any) -> float:
    """keyring 后端优先级：有限正数才可用，NaN/垃圾读 0。"""
    if type(value) not in (int, float):
        return 0.0
    return float(value) if math.isfinite(value) and value > 0 else 0.0


def vault_backend_name(value: Any, fallback: str = "") -> str:
    """后端名状态面：只认普通词形，密钥形/换行注入读 fallback。"""
    if type(value) is str and _BACKEND_NAME.match(value.strip()):
        from src.common.redaction import contains_secret
        if not contains_secret(value.strip()):
            return value.strip()
    return fallback if _BACKEND_NAME.match(fallback or "") else "keyring"


def vault_kek_entry(value: Any) -> Any:
    """OS 钥匙串 KEK 条目：只认规范 base64 的 32 字节，余读 None。

    store 侧只写规范 44 字符形；内部空白/缺 padding/非规范尾/
    巨值条目是损坏或篡改，绝不宽松解码冒充可用（巨值先封顶
    再解码，防损坏条目把读面拖进大内存解码）。外围空白容忍。
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if len(text) != 44:
        return None
    try:
        from src.common.base64_codec import b64_decode

        kek = b64_decode(text)
    except (binascii.Error, ValueError):
        return None
    if len(kek) != 32 or base64.b64encode(kek).decode("ascii") != text:
        return None
    return kek


_TRANSIT_KEY_TYPES = {"hmac", "rsa-2048", "rsa-3072", "rsa-4096",
                      "ecdsa-p256", "ecdsa-p384", "ecdsa-p521",
                      "aes128-gcm96", "aes256-gcm96", "chacha20-poly1305",
                      "ed25519", "rsa", "aes256"}


def vault_transit_name(value: Any) -> str:
    """Transit 钥名：单路径段口径，穿越/容器读空。"""
    return vault_segment(value)


def vault_transit_key_type(value: Any) -> str:
    if type(value) is str and value.strip() in _TRANSIT_KEY_TYPES:
        return value.strip()
    return ""


def vault_transit_text(value: Any, *, cap: int = 8192) -> str:
    """Transit 入/出文本：只认有界非空文本，容器 repr 读空。"""
    if type(value) is not str:
        return ""
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        return ""
    return value if value and len(value) <= cap else ""


def vault_transit_data(result: Any) -> dict:
    """Transit 回包 data 段：非 dict 形状读空 dict。"""
    if type(result) is not dict:
        return {}
    data = result.get("data")
    return data if type(data) is dict else {}


def vault_transit_version(value: Any) -> int:
    if type(value) is not int \
            or value < 1 or value > 10 ** 6:
        return 1
    return value


_CODE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def vault_code(value: Any, fallback: str = "vault_unavailable") -> str:
    """错误/结果 code：只认小写蛇形词，容器 repr 读 fallback。"""
    if type(value) is str and _CODE.match(value.strip()):
        return value.strip()
    return fallback if fallback == "" or _CODE.match(fallback or "") else "vault_unavailable"


def vault_claim_ids(value: Any) -> list:
    """claim id 集：裸串是一个 id 绝不逐字拆，垃圾条目丢弃去重封顶。"""
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = list(value)[:64]
    else:
        return []
    out = []
    for item in items:
        judged = vault_id(item)
        if judged and judged not in out:
            out.append(judged)
    return out


def vault_needles(value: Any) -> list:
    """脱敏针集：裸串是一根针绝不逐字拆，垃圾针丢弃。"""
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = list(value)[:64]
    else:
        return []
    return [s for s in items if type(s) is str and s
            and len(s) <= 100000]


def vault_finalize_result(value: Any) -> dict:
    """finalize 详细结果判定：ok 只认真 True，outcome/states 清洗。

    ok 假值串/缺失/非 dict 一律 fail-closed unavailable，绝不假
    成功；states 只留 id->code 词形，容器骑行丢弃。
    """
    if type(value) is not dict:
        return {"ok": False, "outcome": "unavailable", "states": {}}
    outcome = vault_code(value.get("outcome"), "unavailable")
    states = {}
    raw_states = value.get("states")
    if type(raw_states) is dict:
        for key, state in list(raw_states.items())[:64]:
            judged_key = vault_id(key)
            judged_state = vault_code(state, "")
            if judged_key and judged_state:
                states[judged_key] = judged_state
    if value.get("ok") is True and outcome != "unavailable":
        return {"ok": True, "outcome": outcome, "states": states}
    return {"ok": False,
            "outcome": outcome if outcome != "finalized" else "unavailable",
            "states": states}


def vault_fields(value: Any) -> Any:
    """取用字段集：裸串是一个字段绝不逐字拆，垃圾读 None。

    None/空集读 []（不指定字段）；list/tuple 只收判定字段名
    去重封顶，任一垃圾条目整集读 None（fail-closed）。
    """
    if value is None:
        return []
    if type(value) is str:
        judged = vault_field_name(value)
        return [judged] if judged else None
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out = []
    for item in value:
        judged = vault_field_name(item)
        if not judged:
            return None
        if judged not in out:
            out.append(judged)
    return out


def vault_rows(value: Any) -> list:
    """审批行集：只认 plain dict 行，垃圾行跳过封顶不崩整面。"""
    if type(value) not in (list, tuple):
        return []
    return [r for r in list(value)[:256] if type(r) is dict]


def vault_purpose(value: Any) -> str:
    """用途文本：只认有界文本（HTTP 口径 500），容器读空、超长截断。"""
    if type(value) is not str:
        return ""
    return value.strip()[:500]


def vault_actor(value: Any, fallback: str) -> str:
    """审计操作者：只认无控制符有界文本，容器 repr 读 fallback。"""
    if type(value) is str:
        text = value.strip()
        if text and len(text) <= 200 and all(ord(c) >= 32 for c in text):
            return text
    return fallback


def vault_effective_space(value: Any) -> Any:
    """调用方自报 Space：""=无 Space，干净 id=绑定，垃圾=None 拒绝。

    容器/控制符绝不 str() 成 repr Space 进审批绑定与审计。
    """
    if type(value) is str and value == "":
        return ""
    return vault_id(value) or None


def vault_keys(value: Any) -> list:
    """KV LIST 键集：plain list 封顶，逐键路径判定（文件夹尾斜杠保留）。

    穿越/容器/超长键丢弃去重，绝不把 ../evil 或 secret 形长键
    原样回吐给调用方当合法键名。
    """
    if type(value) is not list:
        return []
    out = []
    for item in value[:1000]:
        if type(item) is not str:
            continue
        folder = item.endswith("/")
        judged = vault_path(item.rstrip("/"))
        if not judged:
            continue
        key = judged + "/" if folder else judged
        if key not in out:
            out.append(key)
    return out


def vault_posture_name(value: Any) -> str:
    """姿态报表条目名：有界无控制符文本，容器/换行注入读空。"""
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > 200 or any(ord(c) < 32 or ord(c) == 127
                                          or 0xD800 <= ord(c) <= 0xDFFF
                                          for c in text):
        return ""
    return text
