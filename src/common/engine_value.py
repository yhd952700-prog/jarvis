"""Engine shape judgement sole authority (engine-check 2026-12-27;
engine-check-f exact/secret/unbounded; engine-check-g entity/
filler identity, encoded secret, synonym keys, shadow duplicates).

Residual engine surfaces after dual-engine-check (TS sidecar
protocol/client): the Go engine client + file_hash sole exit and
the optional-engine EngineUnavailableError carrier. Probes before
fix: non-dict/garbage Go responses crashed AttributeError/
JSONDecodeError instead of failing closed; response id was never
checked so a stale/cross-talk answer rode as the current one;
error containers were repr-echoed with secret fields; hello
``protocol: true`` passed (True == 1) and container go_version /
bare-string methods rode into status(); container method/params/
space_id were sent verbatim; EngineUnavailableError container
detail/hint rode to the frontend and empty detail was accepted;
sha256_file returned str(container) as a hash.

Shape only: a method/space is bounded single-line text, params a
JSON object with text keys and finite values, a response an object
whose true-int id matches the request, an error bounded text or
nothing, hello protocol a true int with text version/method list,
a sha256 result 64 lowercase hex, an unavailable detail non-empty
bounded text. Garbage never rides into errors or status.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional

from .atomic_value import strict_json_loads
from .redaction import contains_secret
from src.common.path_value import filler_or_noncharacter
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES

MAX_METHOD_LEN = 128
MAX_SPACE_LEN = 256
MAX_MESSAGE_LEN = 500
MAX_DETAIL_LEN = 2000
MAX_METHODS = 512
MAX_LINE_LEN = 1_000_000
MAX_NODES = 10_000
MAX_TEXT_LEN = 100_000
MAX_INT = 9007199254740991  # JS safe integer (sidecar read-back)
_SENSITIVE_KEY = re.compile(
    r"(api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|"
    r"private[_-]?key|password|passwd|secret|credential)", re.IGNORECASE)
_METHOD_RE = re.compile(
    r"^[A-Za-z](?:[A-Za-z0-9_-]*[A-Za-z0-9_])?"
    r"(?:\.[A-Za-z0-9_](?:[A-Za-z0-9_-]*[A-Za-z0-9_])?)*$")
_INJECTION = frozenset(";,|?#<>[](){}")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _bad_chars(value: str, allow_newline: bool = False) -> bool:
    for ch in value:
        if 0xD800 <= ord(ch) <= 0xDFFF:
            return True
        if unicodedata.category(ch) in FORMAT_SURROGATE_CATEGORIES:
            return True
        if ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F:
            if allow_newline is True and ch in "\n\t":
                continue
            return True
    return False


_filler = filler_or_noncharacter  # sole authority (ci-other-cluster-a18)


def _entity_shadow(text: str) -> bool:
    from .grant_value import _named_entity_shadow
    return _named_entity_shadow(text)


def _secret_shaped(text: str) -> bool:
    """Plain, encoded or unicode-hyphen secret (engine-check-g:
    ``%73k-...`` / ``sk&#45;...`` / ``sk\u2010...`` rode params,
    detail and result while the plain spelling was refused;
    decoding delegates to the protocol authority)."""
    if contains_secret(text):
        return True
    from .protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    folded = "".join(
        "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d"
        else ch for ch in decoded)
    return folded != text and contains_secret(folded)


def _sensitive_key(key: str) -> bool:
    if _SENSITIVE_KEY.search(key):
        return True
    # Synonym/numbered spellings (jwt/dsn/token/authorization/...)
    # delegate to the event authority list (engine-check-g).
    from .event_value import _sensitive_key as _event_sensitive
    return _event_sensitive(key)


def _text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str:
        return None
    if not value or value != value.strip() or len(value) > limit:
        return None
    if _bad_chars(value) or _filler(value) \
            or _entity_shadow(value) or _secret_shaped(value):
        return None
    return value


def engine_method(value: Any) -> Optional[str]:
    """Dotted method name text or None."""
    judged = _text(value, MAX_METHOD_LEN)
    if judged is None or not _METHOD_RE.match(judged):
        return None
    return judged


def engine_space_id(value: Any) -> Optional[str]:
    """Space envelope id text or None. Entity/injection/edge
    spellings are a second Space beside the bare name
    (engine-check-g); cafe/dotted names keep."""
    judged = _text(value, MAX_SPACE_LEN)
    if judged is None or any(ch in _INJECTION for ch in judged):
        return None
    from .principal_names import identity_edge_refused
    if identity_edge_refused(judged):
        return None
    return judged


def _judged_json(value: Any, depth: int, budget: list) -> Any:
    """Judged exact-JSON copy or the _BAD sentinel; bounded nodes,
    sensitive keys / secret-shaped text / surrogates rejected."""
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        return _BAD
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= MAX_INT else _BAD
    if type(value) is float:
        return value if math.isfinite(value) else _BAD
    if type(value) is str:
        if len(value) > MAX_TEXT_LEN or _bad_chars(value, True) \
                or _filler(value):
            return _BAD
        if _secret_shaped(value):
            return _BAD
        return value
    if type(value) in (list, tuple):
        if len(value) > MAX_NODES:
            return _BAD
        out = []
        for item in value:
            judged = _judged_json(item, depth + 1, budget)
            if judged is _BAD:
                return _BAD
            out.append(judged)
        return out
    if type(value) is dict:
        if len(value) > MAX_NODES:
            return _BAD
        out = {}
        seen = set()
        for key, item in value.items():
            if type(key) is not str or len(key) > 256 or _bad_chars(key) \
                    or _filler(key):
                return _BAD
            if _secret_shaped(key):
                return _BAD
            # Shadow duplicate keys (Name/name, %61/a, fullwidth)
            # are a second identity for one field (engine-check-g).
            from .protocol_value import decoded_identity_text
            folded = unicodedata.normalize(
                "NFKC", decoded_identity_text(key)).strip().casefold()
            if folded in seen:
                return _BAD
            seen.add(folded)
            if _sensitive_key(key):
                # Vault references only: a *_ref name with bounded
                # non-secret text; plaintext credential fields refuse.
                if not (key.endswith(("_ref", "_reference"))
                        and type(item) is str and 0 < len(item) <= 256
                        and not _bad_chars(item) and not _filler(item)
                        and not _entity_shadow(item)
                        and not _secret_shaped(item)):
                    return _BAD
            # Digest fields carry exact sha256 hex; the secret-shape
            # scan intermittently refuses such digests, failing
            # legitimate file-hash results closed at random.
            if key in ("sha256", "hash", "fingerprint", "digest") \
                    and type(item) is str \
                    and _SHA256_RE.match(item):
                out[key] = item
                continue
            judged = _judged_json(item, depth + 1, budget)
            if judged is _BAD:
                return _BAD
            out[key] = judged
        return out
    return _BAD


_BAD = object()


def engine_params(value: Any) -> Optional[dict]:
    """Judged JSON-object params copy (exact types, bounded, no
    plaintext credential keys/values) or None."""
    if type(value) is not dict:
        return None
    judged = _judged_json(value, 0, [MAX_NODES])
    return judged if type(judged) is dict else None


def engine_response(line: Any, expected_id: int) -> Optional[dict]:
    """Strict-JSON response rebuilt to id/result/error with matching
    true-int id, judged result, or None. Duplicate keys, NaN/Infinity,
    oversize lines and secret-shaped results fail closed."""
    if type(line) is not str or not line.strip() or len(line) > MAX_LINE_LEN:
        return None
    if type(expected_id) is not int:
        return None
    ok, parsed = strict_json_loads(line)
    if not ok or type(parsed) is not dict:
        return None
    resp_id = parsed.get("id")
    if type(resp_id) is not int or resp_id != expected_id:
        return None
    if "result" in parsed and "error" in parsed:
        # Ambiguous frame: a result beside an error (whose raw
        # container rode out) is never a clean answer.
        return None
    out: dict = {"id": resp_id}
    if "result" in parsed:
        judged = _judged_json(parsed["result"], 0, [MAX_NODES])
        if judged is _BAD:
            return None
        out["result"] = judged
    if "error" in parsed:
        out["error"] = parsed["error"]
    return out


def engine_error_text(value: Any) -> Optional[str]:
    """Bounded exact error text; containers/secret/bidi read None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or _bad_chars(text) or _filler(text) \
            or _secret_shaped(text):
        return None
    return text[:MAX_MESSAGE_LEN]


def engine_hello(value: Any, protocol: int) -> Optional[dict]:
    """Hello rebuilt to protocol/engine/go_version/methods only;
    extra keys (incl. secret-shaped) never ride to caller/status."""
    if type(value) is not dict or type(protocol) is not int:
        return None
    proto = value.get("protocol")
    if type(proto) is not int or proto != protocol:
        return None
    judged: dict = {"protocol": proto}
    engine = _text(value.get("engine"), 64)
    if engine is not None:
        judged["engine"] = engine
    judged["go_version"] = _text(value.get("go_version"), 128)
    judged["methods"] = engine_methods(value.get("methods"))
    return judged


def engine_methods(value: Any) -> list:
    """Exact text method names only; evil/bare containers read empty."""
    if type(value) not in (list, tuple):
        return []
    out = []
    # Garbage prefix must not hide true methods (engine-check-g):
    # bounded wide scan, collect judged to the cap.
    for item in value[:MAX_METHODS * 20]:
        if len(out) >= MAX_METHODS:
            break
        judged = engine_method(item)
        if judged is not None and judged not in out:
            out.append(judged)
    return out


def engine_status_hello(value: Any) -> tuple[Optional[str], list]:
    """(go_version, methods) judged for the status surface."""
    if type(value) is not dict:
        return None, []
    return _text(value.get("go_version"), 128), engine_methods(
        value.get("methods")
    )


def engine_detail(value: Any) -> Optional[str]:
    """Non-empty bounded exact detail; secret/bidi/subclass None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_DETAIL_LEN:
        return None
    if _bad_chars(text, True) or _filler(text) \
            or _secret_shaped(text):
        return None
    return text


def engine_hint(value: Any) -> Optional[str]:
    """Install hint: exact empty allowed, garbage reads None."""
    if type(value) is str and value == "":
        return ""
    return engine_detail(value)


def engine_sha256(value: Any) -> Optional[str]:
    """64-char lowercase hex digest from an exact result dict."""
    if type(value) is not dict:
        return None
    digest = value.get("sha256")
    if type(digest) is not str or not _SHA256_RE.match(digest):
        return None
    return digest
