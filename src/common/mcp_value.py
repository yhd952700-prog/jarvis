"""MCP shape judgement sole authority (mcp-check 20261226).

MCP surfaces (server registry store, discovery bridge, protocol
adapter) take shapes from three untrusted directions: owner-edited
config, gateway payloads, and external servers' own tool listings.
A wrong shape reading here is fail-open in the worst places: a
``readOnlyHint="false"`` string read as read-only exposes a write
tool without approval, ``set_enabled(name, "false")`` enables a
disabled server, a bare-string ``args`` splits into single letters
handed to a subprocess, and a plaintext ``--api-key value`` pair
lands in ``servers.json``. This module only judges shapes,
fail-closed, delegating label/URL judgement to ``catalog_value``:
containers are never str()-ified into repr identities, a bare
string is one entry, and only the true boolean ``True`` opens a
gate. Which server/tool is authorized stays with the existing
store/bridge/approval gates; preset catalogue judgement stays
with ``preset_value`` and the TS ``mcp.presets`` core.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES

import math
import re
import unicodedata
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

from .catalog_value import base_url_or_none, label_or_none
from .principal_names import (
    reserved_principal_identity, shadow_fold_text)
from src.common.policy_value import is_noncharacter
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import DASH_UNDERSCORE_MARKS
mcp_flag_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_NAME = 64
MAX_TOOL_NAME = 200
MAX_ARGS = 64
MAX_ARG = 4096
MAX_MAPPING_ENTRIES = 64
MAX_MAPPING_KEY = 128
MAX_MAPPING_VALUE = 8192
MAX_TIMEOUT = 600.0

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$")
_TRANSPORTS = ("stdio", "http")


_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


def _unsafe_text(text: str, *, multiline: bool = False,
                 allow_variation: bool = False) -> bool:
    """Invisible-format / surrogate text (ZWJ/ZWNJ keep name use).

    Private-use / unassigned / enclosing-mark glyphs render as
    nothing portable and split one visual text into a shadow
    spelling (mcp-check-e, same judgement as catalog labels);
    a leading combining mark has no base character.
    """
    stripped = text.lstrip(" \t")
    if stripped and unicodedata.category(stripped[0]).startswith("M"):
        return True
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        if multiline is True and ch in "\n\t\r":
            continue
        if allow_variation is True and ("\ufe00" <= ch <= "\ufe0f"
                                        or "\U000e0100" <= ch <= "\U000e01ef"):
            continue
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES \
                or "\u20d0" <= ch <= "\u20f0" \
                or "\ufe20" <= ch <= "\ufe2f" \
                or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f" \
                or "\U000e0100" <= ch <= "\U000e01ef" \
                or _noncharacter(ch):
            return True
    return False


def mcp_unsafe_text(value: Any, *, multiline: bool = False,
                    allow_variation: bool = False) -> bool:
    """Public unsafe-text judgement for sibling authorities."""
    return type(value) is not str or _unsafe_text(
        value, multiline=multiline, allow_variation=allow_variation)


def _secret(text: str) -> bool:
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    # Split secret (mcp-check-d): a space / combining mark inside
    # the token ("sk- <token>") bypassed the exact shape check
    # into argv / approval records. Compacted spelling judges
    # the same; legitimate accented text keeps its marks in the
    # stored form, only this check folds them.

    def _compact(chunk: str) -> str:
        return "".join(
            ch for ch in unicodedata.normalize("NFKD", chunk)
            if not ch.isspace()
            and not unicodedata.category(ch).startswith("M")
            and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES
            and ch != "\u034f")

    # Separator-split spellings are the same secret
    # (mcp-check-e): ``s.k-<token>`` / ``sk@-`` / ``sk_-`` /
    # ``ghp/.`` rode argv/description/result past the
    # space/mark compaction.  Deleting the separators or
    # folding them to ``-``/``_`` all judge the same.

    def _variants(chunk: str):
        base = _compact(chunk)
        seps = "./|:_@#+=~%"
        yield base
        yield "".join(ch for ch in base if ch not in seps)
        for fold in DASH_UNDERSCORE_MARKS:
            out, prev_sep = [], False
            for ch in base:
                if ch in seps:
                    if not prev_sep:
                        out.append(fold)
                    prev_sep = True
                else:
                    out.append(ch)
                    prev_sep = False
            yield "".join(out)

    if any(secret_shaped_text(v) for v in _variants(text)):
        return True
    # Adjacent-token windows (bridge-check-c): whole-text
    # compaction glued the preceding word onto the token
    # ("leaked sk- <token>" -> "leakedsk-...") and the shape
    # check missed it. Join up to four neighbouring tokens.
    tokens = text.split()[:512]
    for start in range(len(tokens)):
        joined = ""
        for token in tokens[start:start + 4]:
            joined += _compact(token)
            if len(joined) > 512:
                break
            if any(secret_shaped_text(v) for v in _variants(joined)):
                return True
    return False


# Shadow judgement fold is the one authority in principal_names
# (principal-check-h deleted the mcp-check-d table copy).


def mcp_classify_text(value: Any, cap: int = 8192) -> str:
    """Canonical text for read/write classification judgement.

    External name/description/param spellings fold NFKC (fullwidth),
    homoglyphs, combining/invisible marks and Zs variants, so a
    shadow spelling of a write verb / locator / arbitrary-access
    marker classifies as what it visually says (mcp-check-d).
    Judgement only -- stored/display text is never rewritten.
    """
    if type(value) is not str or type(cap) is not int \
            or not 1 <= cap <= 65536:
        return ""
    return shadow_fold_text(value[:cap])


def mcp_secret_text(value: Any) -> bool:
    """Secret-shaped text incl. split spelling (bridge-check-c)."""
    return type(value) is str and _secret(value)


def mcp_result_secret_text(text: str) -> bool:
    """Secret judgement for tool result text (sole authority).

    A vault_ref entry_id is an identifier, not credential material,
    yet its 32-hex shape alone reads secret-shaped and dropped the
    whole flag-off passthrough result (bridge face exempted it,
    approval-flow result face did not: result read ""). Judge a
    copy with that one identifier blanked; any other secret shape
    still refuses. True means secret-shaped (fail-closed refusal).
    """
    if not mcp_secret_text(text):
        return False
    import json

    try:  # nosemgrep: jarvis-swallow-exception-return-success
        payload = json.loads(text)
    except (ValueError, RecursionError):
        return True
    if type(payload) is not dict:
        return True
    ref = payload.get("vault_ref")
    if type(ref) is not dict or type(ref.get("entry_id")) is not str:
        return True
    payload = dict(payload)
    payload["vault_ref"] = dict(ref, entry_id="entry")
    return mcp_secret_text(json.dumps(payload, ensure_ascii=False))


_SECRET_KEY_WORDS = (
    "token", "secret", "password", "passwd", "passphrase",
    "passcode", "apikey", "private", "credential", "auth",
    "cookie",
)


def mcp_secret_key(value: Any) -> bool:
    """Secret-bearing key name, shadow spellings included.

    ``api<ZWSP>key`` / ``api key`` / fullwidth / ``pass-word``
    are the same key an operator means; exact regex on the raw
    spelling let plaintext ride into servers.json unmigrated
    (bridge-check-c). Judgement only, stored key unchanged.
    """
    if type(value) is not str or len(value) > 256:
        return False
    compact = "".join(
        ch for ch in mcp_classify_text(value, 256)
        if ch.isalnum())
    return any(word in compact for word in _SECRET_KEY_WORDS)


def mcp_canonical_key(value: Any) -> Optional[str]:
    """Canonical dict-key spelling for shadow-key detection.

    ``readOnlyHint`` + ZWSP / fullwidth / snake variants fold to
    one key, so a shadow annotation/schema key is recognised
    instead of silently ignored (mcp-check-d).
    """
    if type(value) is not str or len(value) > 256:
        return None
    folded = mcp_classify_text(value, 256)
    return "".join(ch for ch in folded if ch not in " _-") or None


def mcp_name_or_none(value: Any) -> Optional[str]:
    """Server name shape: bounded identifier or None (never repr).

    Reserved placeholders (``null`` / ``global_legacy``) and
    Windows device/alias stems (``CON`` / ``con.txt`` /
    ``progra~1`` / trailing dot) are second identities beside
    a real server name on Windows and in registries that key
    by name (mcp-check-e); judgement delegates to the
    principal/path authorities, no second table.
    """
    if type(value) is not str or len(value) > MAX_NAME + 1024:
        return None
    text = value.strip()
    if not _NAME_RE.match(text) or text.endswith("."):
        return None
    from .path_value import _windows_alias_stem

    from .catalog_value import _leet_reserved_refused
    if reserved_principal_identity(text) or _windows_alias_stem(text) \
            or _leet_reserved_refused(text):
        return None
    return text


def mcp_tool_name_or_none(value: Any) -> Optional[str]:
    """External tool name shape: bounded single-line text or None."""
    return label_or_none(value, MAX_TOOL_NAME)


def mcp_transport_or_none(value: Any) -> Optional[str]:
    """Transport shape: stdio/http (streamable-http aliases fold)."""
    if type(value) is not str or len(value) > 64:
        return None
    text = value.strip().lower()
    if text in ("streamable-http", "streamable_http"):
        text = "http"
    return text if text in _TRANSPORTS else None


def mcp_timeout_or_none(value: Any) -> Optional[float]:
    """Timeout seconds: a true finite number in (0, 600] or None.

    A string ``"30"``/``"nan"``, ``True`` (reads 1s), NaN/inf and
    unbounded values never pass; callers refuse or fall back to
    their documented default, never wait forever.
    """
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 64:
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > MAX_TIMEOUT:
        return None
    return number


def mcp_args_or_none(value: Any) -> Optional[List[str]]:
    """Stdio args: a bounded list of bounded strings or None.

    A bare string is one would-be argument, never split into
    single letters for the subprocess.
    """
    if type(value) not in (list, tuple) or len(value) > MAX_ARGS:
        return None
    out: List[str] = []
    for item in value:
        # A bare secret-shaped arg lands in servers.json / argv;
        # credentials go through env vault refs, never argv.
        if type(item) is not str or len(item) > MAX_ARG \
                or _unsafe_text(item) or _secret(item):
            return None
        out.append(item)
    return out


def mcp_mapping_or_none(value: Any) -> Optional[Dict[str, str]]:
    """Env/headers mapping: bounded str->str entries or None.

    Non-string keys/values (a list value str()-ified into a repr
    credential, an int key crashing the subprocess env) never
    ride into config or execution.
    """
    if type(value) is not dict or len(value) > MAX_MAPPING_ENTRIES:
        return None
    out: Dict[str, str] = {}
    seen_folded: set = set()
    for key, item in dict.items(value):
        clean_key = label_or_none(key, MAX_MAPPING_KEY)
        # Case-shadow duplicate keys (``PATH``/``path``) are one
        # env/header name spelled twice; Windows env and HTTP
        # headers are case-insensitive, so one silently won
        # (mcp-check-e, preset-check-d env judgement).
        if clean_key is not None:
            if clean_key.casefold() in seen_folded:
                return None
            seen_folded.add(clean_key.casefold())
        # Values may be credentials (vault migration / headers);
        # only shape is judged, never secret content.
        if clean_key is None or clean_key in out \
                or type(item) is not str \
                or len(item) > MAX_MAPPING_VALUE \
                or _unsafe_text(item):
            return None
        out[clean_key] = item
    return out


def mcp_url_or_none(value: Any) -> Optional[str]:
    """Http endpoint URL: http(s) with a host, no userinfo, or None.

    Delegates the base shape to ``catalog_value.base_url_or_none``
    and additionally refuses an empty/missing host remnant; secret
    query/fragment screening stays with the store (it owns the
    secret-key vocabulary).
    """
    text = base_url_or_none(value)
    if not text:
        return None
    try:
        parts = urlsplit(text)
        _ = parts.port
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname:
        return None
    return text


MAX_IDENTITY = 200
MAX_ARGUMENTS_BYTES = 262144
MAX_ARGUMENT_DEPTH = 12
MAX_RESULT = 4194304
MAX_REASON = 2000


def mcp_identity_or_none(value: Any) -> Optional[str]:
    """Principal/bot/agent/space/approval id: bounded label or None.

    A container identity str()-ified into ``"['SECRET']"`` must
    never be stored as who submitted/approved/executed a write
    call, nor match a real identity on the callback path.
    """
    from .catalog_value import label_or_none as _label

    judged = _label(value, MAX_IDENTITY)
    if judged is None:
        return None
    # Namespace/reserved/Windows/ADS/percent-encoded spellings
    # are second identities beside the bare id (mcp-check-e):
    # ``agent:alice`` / ``human/alice`` / ``agent.alice`` /
    # ``CON`` / ``alice:ads`` / ``alice%3aads`` rode
    # space/visible-bot/approval identity while sibling faces
    # already refused them.  ``llama3:8b`` model-shaped and
    # bare-% prose keep.
    from .path_value import _windows_alias_stem

    if reserved_principal_identity(judged) \
            or _windows_alias_stem(judged.split(":", 1)[0]) \
            or judged.endswith(".") or "/" in judged \
            or "\\" in judged or ".." in judged \
            or re.search(r"%[0-9A-Fa-f]{2}", judged) \
            or re.search(r":(ads|\$DATA)$", judged, re.IGNORECASE) \
            or judged.count(":") > 1:
        return None
    return judged


def mcp_identity_or_empty(value: Any) -> str:
    """Stored identity read surface: garbage reads empty, no repr."""
    return mcp_identity_or_none(value) or ""


def mcp_optional_identity_or_none(value: Any) -> Optional[str]:
    """Optional identity: unset (None/"") reads "", garbage None."""
    if value is None or (type(value) is str and value == ""):
        return ""
    return mcp_identity_or_none(value)


def _arguments_jsonable(value: Any, depth: int, seen: set,
                        budget: list) -> bool:
    # Shared-DAG visits count every time: depth alone let a
    # 12-deep shared tree expand to hundreds of MB in json.dumps.
    budget[0] -= 1
    if budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 10 ** 18
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        budget[1] -= len(value)
        return len(value) <= 65536 and budget[1] >= 0 and not any(
            unicodedata.category(ch) == "Cs" for ch in value)
    if depth > MAX_ARGUMENT_DEPTH or id(value) in seen:
        return False
    if type(value) in (list, tuple):
        if len(value) > 1000:
            return False
        seen.add(id(value))
        try:
            return all(_arguments_jsonable(v, depth + 1, seen, budget)
                       for v in value)
        finally:
            seen.discard(id(value))
    if type(value) is dict:
        if len(value) > 1000:
            return False
        seen.add(id(value))
        try:
            canonical_keys = set()
            for k, v in dict.items(value):
                if type(k) is not str or len(k) > 256 \
                        or _unsafe_text(k) or _secret(k):
                    return False
                # Canonical duplicate keys (NFD/NFC, NBSP/space)
                # are one argument spelled twice; the owner
                # approves one shape, the executor must not see
                # a shadow second value (mcp-check-d).
                canonical = " ".join(
                    "".join(" " if unicodedata.category(ch) == "Zs"
                            else ch for ch in unicodedata.normalize(
                                "NFC", k)).split())
                if canonical in canonical_keys:
                    return False
                canonical_keys.add(canonical)
                budget[1] -= len(k)
                if budget[1] < 0 or not _arguments_jsonable(
                        v, depth + 1, seen, budget):
                    return False
            return True
        finally:
            seen.discard(id(value))
    return False


def mcp_arguments_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Write-call arguments: a bounded JSON dict copy or None.

    None reads {} (unset). A bare string / list of pairs is never
    dict()-coerced, NaN/cycles/containers never stored, and the
    copy is exact -- the owner approves these arguments, so no
    silent truncation or secret-key dropping rewrites them.
    """
    if value is None:
        return {}
    if type(value) is not dict or not _arguments_jsonable(
            value, 0, set(), [10000, MAX_ARGUMENTS_BYTES]):
        return None
    import json

    try:
        encoded = json.dumps(value)
        if len(encoded) > MAX_ARGUMENTS_BYTES:
            return None
        # JSON round-trip copy: tuples normalise to lists so the
        # stored form and the reusable-match form agree exactly.
        copied = json.loads(encoded)
        stack = [copied]
        while stack:
            node = stack.pop()
            if type(node) is dict:
                for key, item in dict.items(node):
                    if type(item) is float and item == 0:
                        node[key] = 0.0  # -0.0 reads canonical 0.0
                    elif type(item) in (dict, list):
                        stack.append(item)
            elif type(node) is list:
                for index, item in enumerate(node):
                    if type(item) is float and item == 0:
                        node[index] = 0.0
                    elif type(item) in (dict, list):
                        stack.append(item)
        return copied
    except (TypeError, ValueError, RecursionError):
        return None


def mcp_claim_executed(value: Any) -> bool:
    """Stored claim read: only a real claim record reads executed.

    ``"false"``/containers/numbers are tampered shapes and read
    not-executed (the store CAS still blocks a second claim).
    """
    return value is True or (type(value) is dict and dict.__len__(value) > 0)


def mcp_result_text_or_empty(value: Any) -> str:
    """Executor result: bounded text or empty (never repr)."""
    if type(value) is not str or len(value) > MAX_RESULT \
            or _unsafe_text(value, multiline=True) \
            or mcp_result_secret_text(value):
        return ""
    return value


def mcp_reason_or_none(value: Any) -> Optional[str]:
    """Decision comment: bounded text (unset reads "") or None."""
    if value is None or (type(value) is str and value == ""):
        return ""
    if type(value) is not str or len(value) > MAX_REASON \
            or _unsafe_text(value, multiline=True) or _secret(value):
        return None
    return value


MAX_DESCRIPTION = 4000


def mcp_description_or_empty(value: Any) -> str:
    """External tool description: bounded plain text or empty.

    A discovered description rides into the skill manifest and
    chat tool surface; secret-shaped / invisible / giant text
    from an external server reads empty, never verbatim.
    """
    if type(value) is not str or len(value) > MAX_DESCRIPTION \
            or _unsafe_text(value, multiline=True) or _secret(value):
        return ""
    return value


# --- github-mcp-server audit 20261229: toolset exposure ---
# GitHub's official MCP server (MIT; design learned, no code
# copied) groups tools into toolsets, ships write tools in the
# default set, and makes read-only mode win over an explicitly
# listed write tool; lockdown hides untrusted public content.
# Jarvis sole authority here: a tool exposes only from an
# enabled toolset, read-only refuses writes even when named,
# writes need approval, untrusted content reads lockdown.
# Garbage reads None and never exposes.


def judged_mcp_tool_exposure(
        toolset: Any, toolset_enabled: Any, read_only_tool: Any,
        read_only_mode: Any, write_approved: Any,
        untrusted_content: Any) -> Optional[str]:
    if type(toolset) is not str or not toolset.strip():
        return None
    for flag in (toolset_enabled, read_only_tool, read_only_mode,
                 write_approved, untrusted_content):
        if type(flag) is not bool:
            return None
    if not toolset_enabled:
        return "refuse_toolset_disabled"
    if read_only_mode and not read_only_tool:
        return "refuse_read_only_write"
    if not read_only_tool and not write_approved:
        return "refuse_write_no_approval"
    if not read_only_tool:
        return "expose_write_approved"
    if untrusted_content:
        return "expose_read_lockdown"
    return "expose_read"


def mcp_tool_may_expose(*args: Any, **kwargs: Any) -> bool:
    return judged_mcp_tool_exposure(*args, **kwargs) in (
        "expose_read", "expose_read_lockdown",
        "expose_write_approved")
