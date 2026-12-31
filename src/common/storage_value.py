"""Storage shape judgement sole authority (storage-check 2026-12-27,
storage-check-b 2026-12-28).

First batch: one bad JSON row emptied the whole store, a
non-serializable put poisoned every later save, tags dropped,
container keys crashed, TTL wrapper spoofed, factory echoed garbage,
repository filters ignored, stats rates negative/NaN.

Residual probes before this batch: evil str/int/dict hooks crashed
or rode, key namespace/ADS/percent-encoded/PUA/secret/empty/
unbounded spellings coexisted beside the bare key (a delete for the
bare key never reached them, and a secret-shaped key landed on disk
in plaintext), tags carried case-shadow duplicates and split
secrets unbounded, a giant int timestamp crashed float(), far
future timestamps read fresh forever, NaN/Infinity/deep/secret
values rode to disk, and provider/model identity second spellings
rode beside the bare name.

Shape only, delegated: shadow glyph / split-secret / leading-mark /
colon / encoded judgement is the grant authority, invisible glyphs
the approval authority, secret shape the redaction authority -- no
second copies here. Composite keys (``user:alice:api``), model
colons (``llama3:8b``), endpoint paths and cafe/CJK text keep.
"""
from __future__ import annotations
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import WINDOWS_ADS_SUFFIXES

import math
import time
import unicodedata
from typing import Any, Dict, Optional

MAX_STORAGE_COUNT = 10 ** 12
MAX_STORAGE_KEY_CHARS = 1024
MAX_STORAGE_IDENTITY_CHARS = 256
MAX_STORAGE_TAGS = 256
MAX_STORAGE_TAG_CHARS = 1024
MAX_STORAGE_VALUE_DEPTH = 64
MAX_STORAGE_VALUE_NODES = 100000
MAX_STORAGE_VALUE_CHARS = 1000000
MAX_TIMESTAMP_SKEW_SECONDS = 7 * 24 * 3600

_NAMESPACE_PREFIXES = (
    "agent:", "human:", "bot:", "space:", "owner:", "system:",
    "role:", "principal:", "agent/", "human/", "bot/", "space/",
    "owner/", "system/", "role/", "principal/",
)


def _shadow_or_secret(text: str) -> bool:
    from .approval_value import _invisible
    from .grant_value import (
        _colon_shadow, _encoded_shadow, _leading_mark, _shadow_glyph,
        _split_secret)
    from .redaction import contains_secret

    squashed = "".join(
        ch for ch in unicodedata.normalize("NFKC", text)
        if not unicodedata.category(ch).startswith("M")
    ).casefold()
    return (
        _shadow_glyph(text) or _invisible(text)
        or _leading_mark(text) or _colon_shadow(text)
        or _encoded_shadow(text)
        or squashed.endswith(WINDOWS_ADS_SUFFIXES)
        or contains_secret(text) or _split_secret(text)
        or any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in text)
    )


def storage_key_or_none(value: Any) -> Optional[str]:
    """Bounded exact-text entry key, or None.

    Namespace/ADS/encoded/shadow/secret spellings are second
    entries beside the bare key; an empty key is no identity.
    """
    if type(value) is not str or not value.strip():
        return None
    if len(value) > MAX_STORAGE_KEY_CHARS:
        return None
    squashed = unicodedata.normalize("NFKC", value).casefold()
    if squashed.startswith(_NAMESPACE_PREFIXES):
        return None
    if _shadow_or_secret(value):
        return None
    return value


def storage_key_or_raise(value: Any) -> str:
    key = storage_key_or_none(value)
    if key is None:
        raise ValueError("storage key must be judged text")
    return key


def storage_tags(value: Any) -> Dict[str, str]:
    """Bounded text->text tags; shadow/secret never rides.

    Case-shadow duplicates keep the first spelling only, so a
    filter for one spelling never reads a second tag set.
    """
    if type(value) is not dict:
        return {}
    judged: Dict[str, str] = {}
    seen = set()
    for key, item in list(value.items())[:MAX_STORAGE_TAGS * 4]:
        if len(judged) >= MAX_STORAGE_TAGS:
            break
        if type(key) is not str or type(item) is not str:
            continue
        if not key or len(key) > MAX_STORAGE_TAG_CHARS \
                or len(item) > MAX_STORAGE_TAG_CHARS:
            continue
        folded = unicodedata.normalize("NFKC", key).casefold()
        if folded in seen:
            continue
        if _shadow_or_secret(key) or _shadow_or_secret(item):
            continue
        seen.add(folded)
        judged[key] = item
    return judged


def storage_count(value: Any) -> int:
    """True non-negative bounded count; garbage reads zero."""
    return int_in_range_or_default(value, 0, MAX_STORAGE_COUNT, 0)


def storage_timestamp(value: Any) -> float:
    """Finite epoch seconds not far-future; garbage reads now.

    A giant int crashed float() and a far-future stamp read fresh
    forever (an entry that never expires); both read now.
    """
    now = time.time()
    if type(value) not in (int, float):
        return now
    if type(value) is int and not 0 <= value <= now + MAX_TIMESTAMP_SKEW_SECONDS:
        return now
    parsed = float(value)
    if not math.isfinite(parsed) or parsed < 0 \
            or parsed > now + MAX_TIMESTAMP_SKEW_SECONDS:
        return now
    return parsed + 0.0  # -0.0 reads canonical 0.0


def storage_json_value(value: Any) -> Any:
    """Value proven safe JSON before it enters the store.

    Exact types only (evil hooks never run), finite numbers only
    (NaN/Infinity are not JSON and rode to disk), bounded depth /
    nodes / text, and no secret-shaped string anywhere inside --
    the store file is plaintext, secrets belong in the vault.
    """
    budget = [MAX_STORAGE_VALUE_NODES, MAX_STORAGE_VALUE_CHARS]

    def walk(node: Any, depth: int) -> None:
        if depth > MAX_STORAGE_VALUE_DEPTH:
            raise ValueError("storage value must be bounded JSON")
        budget[0] -= 1
        if budget[0] < 0:
            raise ValueError("storage value must be bounded JSON")
        kind = type(node)
        if node is None or kind is bool:
            return
        if kind is int:
            if node.bit_length() > 256:
                raise ValueError("storage value must be bounded JSON")
            return
        if kind is float:
            if not math.isfinite(node):
                raise ValueError("storage value must be bounded JSON")
            return
        if kind is str:
            budget[1] -= len(node)
            if budget[1] < 0 or _shadow_or_secret(node):
                raise ValueError("storage value must be bounded JSON")
            return
        if kind is list:
            for item in node:
                walk(item, depth + 1)
            return
        if kind is dict:
            for key, item in node.items():
                if type(key) is not str:
                    raise ValueError(
                        "storage value must be bounded JSON")
                budget[1] -= len(key)
                if budget[1] < 0 or _shadow_or_secret(key):
                    raise ValueError(
                        "storage value must be bounded JSON")
                walk(item, depth + 1)
            return
        raise ValueError("storage value must be bounded JSON")

    walk(value, 0)
    return value


def storage_identity_or_none(value: Any) -> Optional[str]:
    """Bounded provider/model/plugin identity, canonical, or None.

    Padding is not identity; namespace/Windows/encoded/shadow/
    secret spellings are second identities beside the bare name.
    Model slashes/colons and spaced provider names keep.
    """
    if type(value) is not str:
        return None
    judged = value.strip()
    if not judged or len(judged) > MAX_STORAGE_IDENTITY_CHARS:
        return None
    squashed = unicodedata.normalize("NFKC", judged).casefold()
    if squashed.startswith(_NAMESPACE_PREFIXES):
        return None
    from .path_value import _windows_alias_stem

    if _windows_alias_stem(judged) or judged.endswith("."):
        return None
    if _shadow_or_secret(judged):
        return None
    return judged
