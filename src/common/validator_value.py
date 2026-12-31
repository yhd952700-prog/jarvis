"""Validator shape judgement sole authority (validator-check 20261226).

Structured-output plan validation and provider structured-output
parsing read model/caller shapes.  The worst readings were
fail-open: a list task name str()-ified into ``"['evil']"`` and
executed, ``True`` passed an integer field, NaN rode through as a
number, a nested ``inputs.x.space_id`` escaped the cross-Space
check, and a garbage schema crashed the parser.  This module only
judges shapes, fail-closed, delegating label/bounded judgement to
``catalog_value``/``policy_value`` and deep copy to ``crm_value``:
containers are never str()-ified, a bare string is one entry, and
garbage is refused, never repaired into a fake validated result.
Validation policy (what counts as an error) stays with callers.
"""
from __future__ import annotations

import html
import json
import math
from urllib.parse import unquote
import unicodedata
from typing import Any, List, Optional

from .catalog_value import label_or_none, squashed_key
from .crm_value import crm_deep_copy
from .parse_value import parse_exact_text_or_none, parse_result_ok
from .policy_value import bounded_value_ok, int_in_range_or_none, strict_int
from .principal_names import identity_edge_refused, identity_shape_refused

MAX_NAME = 200
MAX_DESCRIPTION = 4000
MAX_DEPENDS = 64
MAX_DEPEND_INDEX = 100000
MAX_TASKS = 1000
MAX_RESPONSE_TEXT = 1000000

_JSON_TYPES = {"string", "integer", "number", "boolean", "object",
               "array", "null"}

# Plan spec / wrapper known keys (validator-check-b): a shadow
# spelling (fullwidth/camel/separator/edge) beside the exact key
# posed a second row the judged output silently dropped, and a
# shadow scope key (``spaceId``) rode inputs downstream as a
# cross-Space claim the exact-field strip never saw.
PLAN_SPEC_KEYS = (
    "name", "title", "description", "capability", "capability_id",
    "inputs", "depends_on", "dependencies", "assign_to", "assignee",
    "assign_reason", "reason", "space_id", "company_id",
    "tenant_id", "workspace_id")
PLAN_WRAPPER_KEYS = ("tasks", "subtasks", "plan", "steps",
                     "space_id", "company_id", "tenant_id",
                     "workspace_id")
_SCOPE_SQUASHED = frozenset(
    squashed_key(name) for name in
    ("space_id", "company_id", "tenant_id", "workspace_id"))

# Secret-named input keys (validator-check-b): the planner regex
# missed bare ``token``/``auth``/``bearer``/``jwt``/``session``,
# ``api_key2`` and ``pass_word``, so credential-named task inputs
# rode downstream.  Squashed judgement, trailing digits folded;
# ordinary identifiers (``author``, ``token_count``) keep.
_SECRET_KEY_NAMES = frozenset({
    "apikey", "accesstoken", "refreshtoken", "authtoken", "token",
    "auth", "bearer", "jwt", "session", "sessionkey", "cookie",
    "csrf", "csrftoken", "password", "passwd", "secret",
    "credential", "credentials", "privatekey", "authorization",
    # validator-check-c: synonyms beside the exact names rode
    # task inputs downstream (pwd/passcode/otp/access_key...).
    "pwd", "passcode", "passphrase", "accesskey", "encryptionkey",
    "otp", "totp", "pin", "signingkey", "masterkey", "hmackey",
    "clientsecret", "xapikey", "privatekeypem", "keypem",
    "authcode", "verificationcode", "recoverycode", "backupcodes",
    "secretkey", "sessiontoken", "refreshtoken",
})
_SECRET_KEY_KEEP = frozenset({
    "author", "tokencount", "keyid", "apikeyid", "monkey",
    "keyboard", "tokenizer", "pinterest",
})


def _secret_shaped(text: str) -> bool:
    """Plain/split/encoded secret, distill authority (no copy)."""
    from .distill_value import secret_shaped
    return secret_shaped(text)


def _decoded_key(key: str) -> str:
    """Entity/percent-decoded spelling, judgement only (c).

    ``space%5fid`` / ``n&#97;me`` / ``pass&#119;ord`` are the
    same key as their decoded spelling downstream; bounded
    double-decode, stored text never rewritten.
    """
    text = key
    for _ in range(2):
        decoded = unquote(html.unescape(text))
        if decoded == text:
            break
        text = decoded
    return text


def _secret_key_name(key: Any) -> bool:
    if type(key) is not str:
        return False
    squashed = squashed_key(_decoded_key(key)).rstrip("0123456789")
    if squashed in _SECRET_KEY_KEEP:
        return False
    return squashed in _SECRET_KEY_NAMES or squashed.endswith(
        ("token", "secret", "password", "apikey", "privatekey"))


def identity_text_or_none(value: Any,
                          cap: int = MAX_NAME) -> Optional[str]:
    """Required identity text (capability / assignee).

    Edge/injection spellings (``.alice`` / ``(alice)`` /
    ``alice;rm``) pose beside the bare identity; judgement
    delegates to the principal authority.  Display task names
    keep the plain label face.
    """
    text = label_or_none(value, cap)
    if text is None or identity_edge_refused(text) \
            or identity_shape_refused(text) \
            or any(ch in text for ch in ";|<>?#,/\\"):
        return None
    return text


def _shadow_or_encoded_key(key: Any, known) -> bool:
    """Non-exact spelling of a known key, encoded included.

    ``n&#97;me`` decodes to the exact known key, so the plain
    shadow check read it exact and the second row was silently
    dropped (validator-check-c).
    """
    if type(key) is not str or key in known:
        return False
    return squashed_key(_decoded_key(key)) in {
        squashed_key(name) for name in known}


def plan_spec_keys_ok(value: Any) -> bool:
    """Spec dict carries no shadow spelling of a known key."""
    if type(value) is not dict:
        return True  # non-dict shapes judged by the model itself
    return not any(
        _shadow_or_encoded_key(key, PLAN_SPEC_KEYS)
        for key in value)


def required_text_or_none(value: Any, cap: int = MAX_NAME) -> Optional[str]:
    """Required single-line text; containers/numbers never repr."""
    return label_or_none(value, cap)


def optional_text_or_none(value: Any, cap: int = MAX_DESCRIPTION,
                          *, multiline: bool = False) -> Optional[str]:
    """Optional text: None/blank read "", garbage reads None.

    Exact str only (an evil subclass ``strip()`` fabricated
    ``"admin"``), judged cap/multiline (a garbage cap crashed
    the comparison, a truthy string read multiline), and
    plain/split/encoded secret text never rides a description
    or assign reason (validator-check-b).
    """
    if value is None:
        return ""
    if type(value) is not str or type(cap) is not int \
            or not 1 <= cap <= 200_000 \
            or type(multiline) is not bool:
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if len(text) > cap:
        return None
    for ch in text:
        if unicodedata.category(ch).startswith("C") and not (
                multiline is True and ch in "\n\t"):
            return None
    if text and _secret_shaped(text):
        return None
    return text


def depends_or_none(value: Any) -> Optional[List[Any]]:
    """Dependency list: bare str/int is one entry, deduped, judged."""
    if value is None:
        return []
    if type(value) in (str, int):
        value = [value]
    if type(value) is not list or len(value) > MAX_DEPENDS:
        return None
    out: List[Any] = []
    seen = set()
    for item in value:
        if type(item) is str:
            label = label_or_none(item, MAX_NAME)
            if label is None:
                return None
            # One dependency, one identity: case variants and a
            # numeric string beside its int double-counted the
            # same dependency (validator-check-b).  A numeric
            # spelling is the index itself (``007`` beside 7
            # posed a second row downstream, c); signed/grouped
            # spellings (``+1`` / ``1_000``) are not canonical.
            if label[0] in "+-" and label[1:].isascii() \
                    and label[1:].isdigit():
                return None
            if "_" in label and label.replace("_", "").isascii() \
                    and label.replace("_", "").isdigit():
                return None
            if label.isascii() and label.isdigit() \
                    and len(label) <= 18:
                entry = int(label)
                if entry > MAX_DEPEND_INDEX:
                    return None
                key: Any = ("n", entry)
            else:
                entry = label
                key = ("s", label.casefold())
        else:
            index = strict_int(item)
            if index is None or not 0 <= index <= MAX_DEPEND_INDEX:
                return None
            entry = index
            key = ("n", index)
        if key not in seen:
            seen.add(key)
            out.append(entry)
    return out


def _invisible_text(text: str) -> bool:
    """Private-use/unassigned/enclosing glyphs (validator-c).

    A PUA suffix split one visual input key/value into a shadow
    identity; ordinary prose/emoji keep.
    """
    return any(unicodedata.category(ch) in ("Co", "Cn", "Cs", "Me")
               for ch in text)


def inputs_or_none(value: Any) -> Optional[dict]:
    """Task inputs: bounded JSON object, deep-copied, no aliasing.

    NaN/Inf/bytes/sets/cycles are refused, never silently cleaned
    into a different plan than the model wrote.
    """
    if value is None:
        return {}
    if type(value) is not dict or not bounded_value_ok(value):
        return None
    if not _inputs_shape_ok(value):
        return None
    copied = crm_deep_copy(value)
    return copied if type(copied) is dict else None


def _inputs_shape_ok(node: Any, _depth: int = 0) -> bool:
    """JSON shapes only; secret names/values refused whole.

    Tuple/set/frozenset values silently became ``None`` in the
    deep copy -- a different plan than the model wrote, and a
    scope claim inside a tuple was erased instead of judged.
    Split/encoded secret values and bare credential-named keys
    (``token``/``auth``/``api_key2``) rode downstream
    (validator-check-b).  Bounded judgement already ran, so
    depth/node counts are sane here.
    """
    if _depth > 20:
        return False
    if type(node) is dict:
        seen = set()
        for key, item in node.items():
            if type(key) is not str or _secret_key_name(key) \
                    or _secret_shaped(key) or _invisible_text(key) \
                    or not _inputs_shape_ok(item, _depth + 1):
                return False
            # Shadow/encoded duplicate keys are one identity:
            # the deep copy silently dropped the second row, or
            # both rode downstream (validator-check-c).
            identity = squashed_key(_decoded_key(key))
            if identity and identity in seen:
                return False
            seen.add(identity)
        return True
    if type(node) is list:
        return all(_inputs_shape_ok(item, _depth + 1)
                   for item in node)
    if type(node) is str:
        return not _secret_shaped(node) and not _invisible_text(node)
    return node is None or type(node) in (bool, int, float)


def max_tasks_or_none(value: Any) -> Optional[int]:
    """Plan size cap: a true int in range, never bool/float/str."""
    return int_in_range_or_none(value, 1, MAX_TASKS)


def expected_space_or_none(value: Any) -> Optional[str]:
    """Expected Space id: blank/None read "", garbage reads None."""
    if value is None:
        return ""
    if type(value) is str and not value.strip():
        return ""
    # Exact identity only: an evil subclass strip() read a
    # garbage expected Space as blank, and an edge spelling
    # (``.mine``) posed beside the bare Space (validator-c).
    return identity_text_or_none(value, MAX_NAME)


def strip_scope_fields(node: Any, scope_fields, expected: str,
                       _depth: int = 0) -> Optional[str]:
    """Walk inputs at any depth for scope fields.

    Returns the offending ``field=value`` label on a mismatch
    (fail-closed), else strips matching fields in place and
    returns None.  A nested ``inputs.x.space_id`` is the same
    cross-Space claim as a top-level one.
    """
    if _depth > 20:
        return "inputs.<too-deep>"
    if type(scope_fields) not in (list, tuple) \
            or not scope_fields \
            or any(type(field) is not str for field in scope_fields) \
            or type(expected) is not str:
        return "inputs.<scope>"
    if type(node) is dict:
        for field in list(node):
            # Shadow scope spellings (spaceId / space-id /
            # .space_id) are the same cross-Space claim as the
            # exact field (validator-check-b).
            if type(field) is str and (
                    field in scope_fields
                    or squashed_key(_decoded_key(field))
                    in _SCOPE_SQUASHED):
                raw = node[field]
                text = raw.strip() if type(raw) is str else None
                if text is None or (text and text != expected):
                    return f"inputs.{field}"
                del node[field]
            else:
                bad = strip_scope_fields(node[field], scope_fields,
                                         expected, _depth + 1)
                if bad:
                    return bad
    elif type(node) is list:
        for item in node:
            bad = strip_scope_fields(item, scope_fields, expected,
                                     _depth + 1)
            if bad:
                return bad
    return None


def _reject_constant(name: str):
    raise ValueError(f"non-JSON constant {name}")


def _reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def parse_json_object(text: Any) -> Optional[dict]:
    """Strict JSON object from model text (fences tolerated).

    NaN/Infinity constants, non-object payloads and garbage text
    shapes read None -- never a half-parsed fake result.
    """
    exact = parse_exact_text_or_none(text, MAX_RESPONSE_TEXT)
    if exact is None:
        return None
    cleaned = exact.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        start = 1 if lines[0].strip() == "```" else 0
        end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
        cleaned = "\n".join(lines[start:end]).strip()
    brace = cleaned.find("{")
    if brace < 0:
        return None
    cleaned = cleaned[brace:]
    last = cleaned.rfind("}")
    if last < 0:
        return None
    from src.common.json_codec import finite_parse_float

    try:
        parsed = json.loads(
            cleaned[:last + 1],
            parse_constant=_reject_constant,
            parse_float=finite_parse_float,
            object_pairs_hook=_reject_duplicates)
    except (json.JSONDecodeError, ValueError, RecursionError):
        return None
    # Nested/extra secret never rides a validated result
    # (validator-check-b): parse_result_ok judged the top
    # shape, a secret under ``o.api_key`` or in an array rode.
    if not parse_result_ok(parsed) or not _inputs_shape_ok(parsed):
        return None
    return parsed


def raw_response_or_empty(text: Any) -> str:
    """Error-face raw echo: secret text never rides back.

    The documented ``raw_response`` returned the provider text
    verbatim, secret included (validator-check-b); a
    secret-shaped response reads empty, ordinary text keeps
    bounded.
    """
    if type(text) is not str:
        return ""
    bounded = text[:MAX_RESPONSE_TEXT]
    return "" if _secret_shaped(bounded) else bounded


_SCHEMA_KEYS = ("properties", "required", "additionalProperties",
                "type", "items", "enum", "description", "title")
_SCHEMA_SPEC_KEYS = ("type", "items", "enum", "description",
                     "title", "properties", "required",
                     "additionalProperties", "format", "default")


def schema_judged_or_none(schema: Any):
    """Judged schema: (properties, additional_allowed) or None.

    A shadow-spelled ``properties`` key silently dropped the
    whole schema and the unvalidated payload rode as validated;
    a shadow ``type`` beside the exact one posed a second spec,
    an evil-str type rode the judged copy, and
    ``additionalProperties: false`` was ignored while extra
    fields rode (validator-check-c).
    """
    if schema is None:
        return {}, True
    if type(schema) is not dict:
        return None
    for key in schema:
        if type(key) is not str or _shadow_or_encoded_key(key, _SCHEMA_KEYS):
            return None
    additional = schema.get("additionalProperties", True)
    if additional not in (True, False):
        return None
    properties = schema.get("properties", {})
    if type(properties) is not dict or len(properties) > 256:
        return None
    judged: dict = {}
    seen = set()
    for name, spec in properties.items():
        # Canonical name only: a padded/fullwidth/edge spelling
        # judged as a label but never matched the payload key,
        # and shadow duplicates posed a second property
        # (validator-check-b).  Return a judged copy carrying
        # only the type -- extra spec keys (a secret enum)
        # never ride the authority's return.
        if label_or_none(name, MAX_NAME) != name \
                or type(spec) is not dict \
                or squashed_key(_decoded_key(name)) in seen:
            return None
        seen.add(squashed_key(_decoded_key(name)))
        for key in spec:
            if type(key) is not str or _shadow_or_encoded_key(key, _SCHEMA_SPEC_KEYS):
                return None
        type_name = spec.get("type")
        if type_name is not None and (
                type(type_name) is not str
                or type_name not in _JSON_TYPES):
            return None
        judged[name] = {"type": type_name} if type_name else {}
    return judged, additional


def schema_properties_or_none(schema: Any) -> Optional[dict]:
    """JSON-schema ``properties`` judged: dict of dicts, known types."""
    judged = schema_judged_or_none(schema)
    return None if judged is None else judged[0]


def value_matches_json_type(value: Any, type_name: Optional[str]) -> bool:
    """Strict JSON type match: bool is never integer/number."""
    if type_name is None:
        return True
    if type(type_name) is not str:
        return False
    if type_name == "string":
        return type(value) is str
    if type_name == "integer":
        return strict_int(value) is not None
    if type_name == "number":
        if type(value) not in (int, float):
            return False
        return math.isfinite(value) if type(value) is float \
            else abs(value) <= 10 ** 18
    if type_name == "boolean":
        return type(value) is bool
    if type_name == "object":
        return type(value) is dict
    if type_name == "array":
        return type(value) is list
    if type_name == "null":
        return value is None
    return False
