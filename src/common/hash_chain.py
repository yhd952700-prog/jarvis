"""Explicit hash-algorithm registry for hash-chain integrity (P0-8b).

Every hash chain in JARVIS must (1) *declare* which algorithm was used to
compute each link, and (2) verify by *dispatching* on that declared name with
**fail-closed** semantics — an unknown algorithm must NEVER silently fall back
to a default. This mirrors the already-compliant A5 audit chain
(``kernels/audit``) and the A3 MAC registry (``kernels/identity``).

This module is the single source of truth. The JSON-file chains (HC-02..HC-08)
now persist an explicit ``hash_alg`` envelope field and verify through
``verify_declared_hash``. Legacy on-disk files written before this change carry
no ``hash_alg``; on load they default to ``"sha256"`` (the algorithm that was
previously hard-coded silently), so existing data keeps verifying — this change
is backward compatible and non-breaking.

Canonicalization is intentionally *not* unified here: each chain keeps its own
existing canonical form (some include ``prev_hash`` in the hash input, the main
audit chain excludes it). Unifying canonicalization is a separate, breaking
change that requires a data-migration plan and is deliberately out of scope for
this round.

``canon_version`` (see D21 / HC-09 / HC-10) is a VERSION LABEL / contract
selector carried by an event, NOT a durability claim. It names which canonical
contract produced the chain link; it confers NO authority and NO persistence on
the chain. Durable, authoritative audit is the SQLite ``src.kernels.audit`` store
(HC-01), whose runtime chain-of-custody integrity is currently UNVERIFIED. A
non-empty ``canon_version`` therefore proves nothing about evidence quality.
"""

from __future__ import annotations
from src.common.policy_value import JSON_COMPACT_SEPARATORS

import hashlib
import json
from typing import Callable, Dict, List, Optional, Tuple

from src.common.chain_value import (
    judged_alg, judged_bytes, judged_digest, judged_record_keys,
    judged_version, record_canonical,
)

# Registry: algorithm identifier -> function returning the hex digest of bytes.
# Add new algorithms here; never remove one that may exist in persisted data
# without a migration plan.
HASH_ALGORITHMS: Dict[str, Callable[[bytes], str]] = {
    "sha256": lambda data: hashlib.sha256(data).hexdigest(),
}

DEFAULT_HASH_ALG = "sha256"
_MISSING = object()


def sha256_text(text: str, *, errors: str = "strict") -> str:
    """UTF-8 文本的 sha256 十六进制摘要（唯一权威，backend-five12 B）。

    此前 ai.knowledge.service / automation.confirm /
    desktop.diagnostics / intel.scanner 各写一份逐字相同的
    ``_sha256``。入参必须是 str，bytes 照常抛 AttributeError，
    不擅自兼容两种口径。
    """
    # An evil str subclass encode() hashed different bytes than
    # the declared text (chain-check-e); exact text/errors only.
    if type(text) is not str or type(errors) is not str or errors not in (
            "strict", "replace", "ignore", "backslashreplace",
            "xmlcharrefreplace", "surrogateescape",
            "surrogatepass"):
        # bytes keep the documented AttributeError contract.
        if type(text) is bytes:
            raise AttributeError(
                "'bytes' object has no attribute 'encode' "
                "for sha256_text exact text")
        raise ValueError("sha256_text requires exact text")
    return hashlib.sha256(
        str.encode(text, "utf-8", errors=errors)).hexdigest()


def _judged_canonical(value, default, depth, budget) -> None:
    """Finite exact JSON only: NaN/Infinity wrote invalid JSON,
    int/bool/None keys coerced onto string keys (signature
    collision {1:"a"} == {"1":"a"}), evil containers/strings
    and unbounded DAGs rode canonical bytes (chain-check-e).
    A caller-bound default still converts non-JSON leaves, but
    only to exact bounded text."""
    budget[0] -= 1
    if budget[0] < 0 or depth > 100:
        raise ValueError("canonical value too large")
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if value.bit_length() > 8192:
            raise ValueError("canonical int too large")
        return
    if type(value) is float:
        import math
        if not math.isfinite(value):
            raise ValueError("canonical float not finite")
        return
    if type(value) is str:
        budget[0] -= len(value) // 1024
        if budget[0] < 0:
            raise ValueError("canonical value too large")
        return
    if type(value) in (list, tuple):
        for item in value:
            _judged_canonical(item, default, depth + 1, budget)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise TypeError("canonical keys must be text")
            _judged_canonical(item, default, depth + 1, budget)
        return
    if default is None:
        raise TypeError("canonical value is not JSON")
    # Leaf conversion happens in dumps via the wrapper below.


def canonical_json_text(value, *, ensure_ascii: bool = False,
                        default=None) -> str:
    """规范 JSON 文本唯一权威（backend-five17）：键排序+紧凑分隔。

    ensure_ascii/default 由调用方绑定既有口径（automation 指纹
    default=str、其余中文直写）；kernels.audit.hashutil 的哈希链
    口径（ensure_ascii=True）刻意分离，改之失效旧哈希。
    """
    if type(ensure_ascii) is not bool:
        raise TypeError("ensure_ascii must be a flag")
    _judged_canonical(value, default, 0, [1000000])
    wrapped = None
    if default is not None:
        def _wrapped(obj):
            converted = default(obj)
            if type(converted) is not str or len(converted) > 1048576:
                raise TypeError("canonical default must return text")
            return converted
        wrapped = _wrapped
    return json.dumps(value, ensure_ascii=ensure_ascii, sort_keys=True,
                      separators=JSON_COMPACT_SEPARATORS, default=wrapped,
                      allow_nan=False)


def canonical_bytes(payload, *, ensure_ascii: bool = True) -> bytes:
    """Deterministic canonical JSON encoding (sorted keys, compact separators).

    默认 ensure_ascii=True 为既有哈希链口径；中文直写面经参数绑定。
    """
    return canonical_json_text(
        payload, ensure_ascii=ensure_ascii).encode("utf-8")


def compute_hash(alg: str, data: bytes) -> str:
    """Compute the hash of *data* using the named algorithm.

    Raises ``ValueError`` if the algorithm is not registered. Use this at *write*
    time, where the algorithm is always a known constant.
    """
    judged = judged_alg(alg, HASH_ALGORITHMS)
    data_bytes = judged_bytes(data)
    if judged is None or data_bytes is None:
        # 原始声明值绝不回显进异常/日志（secret 形垃圾骑行，
        # chain-check-b；bool-check-d 日志回显同形）。
        raise ValueError("unknown hash algorithm or non-bytes data")
    return HASH_ALGORITHMS[judged](data_bytes)


def verify_declared_hash(
    declared_alg: str, canonical: bytes, expected: str
) -> Tuple[bool, str]:
    """Verify *expected* equals the hash of *canonical* under *declared_alg*.

    Fail-closed: an unknown declared algorithm returns ``(False, "unknown")`` and
    is NEVER silently recomputed with a default algorithm. A hash that does not
    match returns ``(False, "mismatch")``.
    """
    judged = judged_alg(declared_alg, HASH_ALGORITHMS)
    if judged is None:
        return (False, "unknown")
    data_bytes = judged_bytes(canonical)
    expected_digest = judged_digest(expected)
    if data_bytes is None or expected_digest is None:
        return (False, "mismatch")
    actual = HASH_ALGORITHMS[judged](data_bytes)
    if actual != expected_digest:
        return (False, "mismatch")
    return (True, "ok")


# ---------------------------------------------------------------------------
# D21 — canon-version dispatch (label / contract selector, NOT a durability claim)
# ---------------------------------------------------------------------------
KNOWN_CANON_VERSIONS = frozenset({"HC-FROZEN-v1", "CURRENT", "LEGACY"})


def verify_by_canon_version(
    declared_version: str, canonical_bytes: bytes, expected_hash: str, alg: str
) -> Tuple[bool, str]:
    """Verify *expected_hash* of *canonical_bytes* under *alg*, gated by version.

    ``declared_version`` is a version LABEL / contract selector (e.g. "CURRENT",
    "LEGACY", "HC-FROZEN-v1"). It is NOT a durability claim and confers no
    authority on the chain. If the label is unknown the verification is refused
    with ``(False, "unknown_version")``. Otherwise dispatch to
    ``verify_declared_hash`` (fail-closed: an unknown *alg* returns
    ``(False, "unknown")`` -- there is NO default fallback to sha256).
    """
    if judged_version(declared_version, KNOWN_CANON_VERSIONS) is None:
        return (False, "unknown_version")
    return verify_declared_hash(alg, canonical_bytes, expected_hash)


class HashChainStoreMixin:
    """JSON 文件哈希链 store 唯一权威（backend-five19 分片 B）。

    audit / observability / plugins.sandbox /
    storage.JSONFileBackend 四处（plugins.dependencies 已由 vclose C 删死面）此前逐字复制 ``_build_hash_chain`` 与
    ``verify_integrity``（仅记录字典属性名不同）。子类以
    ``_hash_chain_records_attr`` 绑定记录字典，并提供 ``_save()``；
    规范形（to_dict + prev_hash 入哈希、紧凑 JSON）与 P0-8c
    fail-closed 口径只此一处：无声明算法拒绝建链、空库 valid、
    无算法/无链/长度不符/任一环不符一律 False，绝不回落 sha256。
    observability 的 ``persist=False``（写事务内重建不递归 save）
    经参数绑定保留；audit 的 observe 装饰保留薄覆写。
    """

    _hash_chain_records_attr: str = ""
    _hash_chain: Optional[List[str]]
    _hash_alg: Optional[str]

    def _chain_records(self):
        # Tampered attr name / missing records crashed verify
        # instead of failing closed (chain-check-e).
        attr = self.__dict__.get(
            "_hash_chain_records_attr",
            type(self)._hash_chain_records_attr)
        if type(attr) is not str or not attr:
            return None
        try:
            return getattr(self, attr)
        except Exception:
            return None

    def _chain_attr(self, name):
        try:
            return getattr(self, name)
        except Exception:
            return _MISSING

    def _build_hash_chain(self, *, persist: bool = True) -> None:
        # P0-8c: refuse to (re)build a chain without a declared algorithm.
        # Defaulting to sha256 is exactly what the containment forbids;
        # the operator must stamp legacy data via the migration script.
        alg = judged_alg(self._chain_attr("_hash_alg"),
                         HASH_ALGORITHMS)
        if alg is None:
            raise ValueError(
                "cannot build a hash chain without a declared hash_alg; "
                "run scripts/migrate_p08_hash_alg.py to stamp legacy data"
            )
        records = self._chain_records()
        if not judged_record_keys(records):
            raise ValueError("hash chain records must be a dict")
        chain: List[str] = []
        prev_hash = "genesis"
        for record_id in sorted(records.keys()):
            record = records[record_id]
            try:
                to_dict = getattr(record, "to_dict", None)
                raw = to_dict() if callable(to_dict) else None
            except Exception:
                raise ValueError(
                    "hash chain record shape invalid") from None
            record_data = record_canonical(raw, prev_hash)
            if record_data is None:
                raise ValueError("hash chain record shape invalid")
            record_hash = compute_hash(alg, record_data)
            chain.append(record_hash)
            prev_hash = record_hash
        previous = self._chain_attr("_hash_chain")
        self._hash_chain = chain
        if persist is True:
            try:
                self._save()  # type: ignore[attr-defined]
            except Exception:
                if previous is _MISSING:
                    self.__dict__.pop("_hash_chain", None)
                else:
                    self._hash_chain = previous
                raise

    def verify_integrity(self) -> bool:
        """Verify the hash chain integrity (fail-closed, P0-8c)."""
        records = self._chain_records()
        if not judged_record_keys(records):
            return False
        chain = self._chain_attr("_hash_chain")
        if chain is _MISSING:
            return False
        if not records:
            # Empty/not loaded is valid only with an empty chain;
            # records deleted beside a surviving chain is tamper,
            # never valid (chain-check-d).
            return chain is None or (
                type(chain) in (list, tuple) and len(chain) == 0)
        alg = judged_alg(self._chain_attr("_hash_alg"),
                         HASH_ALGORITHMS)
        if alg is None or type(chain) not in (list, tuple):
            return False
        if len(chain) != len(records):
            return False
        prev_hash = "genesis"
        for i, record_id in enumerate(sorted(records.keys())):
            record = records[record_id]
            try:
                to_dict = getattr(record, "to_dict", None)
                raw = to_dict() if callable(to_dict) else None
            except Exception:
                return False
            record_data = record_canonical(raw, prev_hash)
            if record_data is None:
                return False
            ok, _reason = verify_declared_hash(alg, record_data, chain[i])
            if not ok:
                return False
            prev_hash = chain[i]
        return True
