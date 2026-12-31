"""Plugin migration shape judgement sole authority (migration-check).

Legacy-plugin migration crosses three untrusted shapes: caller
analysis dicts, the TS core verdict, and plugin metadata literals.
A stored ``"false"`` must never read as a network/credential fact,
a container must never str()-ride into a Space identity, an error
message or SKILL.md frontmatter, and a garbage verdict must fail
closed instead of fabricating a migratable conclusion. Judgement
delegates to plugin_value/gate_value; migratability itself stays
with the TS core.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.gate_value import gate_text
from src.common.plugin_value import (
    capabilities_or_empty,
    dict_or_empty,
    label_or_none,
    text_or_empty,
    true_flag,
)
from src.common.policy_value import exact_str_member
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
backup_flag = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)
superior_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

STATUSES = frozenset({
    "migratable", "blocked_network", "blocked_third_party_deps",
    "blocked_file_io", "blocked_stateful",
})
REASON_KINDS = frozenset({
    "migratable", "blocked_network", "blocked_third_party_deps",
    "blocked_subprocess", "blocked_fixed_write", "blocked_stateful",
})
NOTES = frozenset({"network", "optional", "param_write", "soft_state"})


def space_or_none(value: Any) -> Optional[str]:
    """Envelope Space: bounded single-line label, garbage reads None.

    Edge/entity/encoded spellings are a second Space beside the
    bare name (migration-check-d); shape/edge judgement delegates
    to the principal identity authority.
    """
    label = label_or_none(value, 200)
    if label is None:
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)

    if identity_shape_refused(label) or identity_edge_refused(label):
        return None
    return label


def method_or_none(value: Any, methods: Any) -> Optional[str]:
    from src.common.policy_value import exact_str_member
    return value if exact_str_member(value, methods) else None


def params_or_none(value: Any) -> Optional[dict]:
    # Exact dict only: an evil Mapping's hooks crashed dict()
    # (migration-check-d), and a judged copy never rides secret
    # keys/values into the core call.
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    judged = dict_or_empty(value)
    return judged if judged or not value else None


def error_parts(value: Any) -> tuple[str, str, Optional[str]]:
    """(name, message, reason) from a core error; containers never ride."""
    error = dict_or_empty(value)
    name = label_or_none(error.get("name"), 128) or "Error"
    message = gate_text(error.get("message")) or \
        "plugin migration core refused"
    reason = label_or_none(error.get("reason"), 128)
    return name, message, reason


def presence(value: Any) -> bool:
    """Fact presence: real True, or a non-empty real list/tuple/set.

    A bare ``"false"`` string is not presence; containers of garbage
    still count only when they are real sequences of entries.
    """
    if value is True:
        return True
    # Exact containers only: an evil list's __len__ hook crashed
    # the fact judgement (migration-check-d).
    if type(value) in (list, tuple, set, frozenset):
        return len(value) > 0
    return False


def name_list(value: Any) -> list:
    """Stored name list: valid labels only, bare string reads empty."""
    return capabilities_or_empty(value)


def analysis_or_empty(value: Any) -> dict:
    return dict_or_empty(value)


def verdict_or_none(value: Any) -> Optional[dict]:
    """TS verdict shape; garbage reads None (caller fails closed)."""
    if type(value) is not dict:
        return None
    # Judge the raw notes container first: the judged copy
    # would launder an evil list into [] (migration-check-d).
    if type(value.get("notes")) not in (list, tuple):
        return None
    verdict = dict_or_empty(value)
    if verdict.get("status") not in STATUSES:
        return None
    if verdict.get("reason_kind") not in REASON_KINDS:
        return None
    if not isinstance(verdict.get("needs_network"), bool):
        return None
    notes = verdict.get("notes")
    if type(notes) not in (list, tuple) or len(notes) > 100:
        return None
    if any(note not in NOTES for note in notes):
        return None
    return {
        "status": verdict["status"],
        "needs_network": verdict["needs_network"],
        "reason_kind": verdict["reason_kind"],
        "notes": list(notes),
    }


def meta_text(value: Any, high: int = 2000) -> str:
    return text_or_empty(value, high)


def meta_label(value: Any, high: int = 128) -> str:
    """Frontmatter-safe single-line label; garbage reads empty."""
    return label_or_none(value, high) or ""


def flag(value: Any) -> bool:
    return true_flag(value)


# --- migration-check-b: startup migration + p08 stamp shapes ---

OUTCOME_ACTIONS = frozenset({
    "up_to_date", "migrated", "fresh_install",
    "skipped_unsupported", "unversioned_migrated",
})
KNOWN_HASH_ALGS = frozenset({"sha256"})


def revision_or_none(value: Any) -> Optional[str]:
    """Alembic revision: exact ASCII id, never a shadow spelling.

    A padded ``" 008 "`` read as head and a fullwidth ``００８``
    rode as a second identity beside ``008`` (alembic-check);
    ``008;rm``/``(008)`` were accepted ids. Revisions are exact
    ``[A-Za-z0-9][A-Za-z0-9_-]{0,63}`` text only.
    """
    if type(value) is not str or not 1 <= len(value) <= 64:
        return None
    if not value[0].isascii() or not value[0].isalnum():
        return None
    if any(not ch.isascii() or not (ch.isalnum() or ch in "_-")
           for ch in value):
        return None
    return value


def path_or_none(value: Any) -> Optional[str]:
    """Filesystem path text; containers/bytes/garbage read None."""
    import os

    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            return None
    # Exact text, no shadow-blank padding or bidi/control dressing:
    # a NBSP-prefixed path is a different file than the one named
    # and a bidi path misleads every log/report that shows it
    # (migration-check-d).
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if value != value.strip(" \t") or any(
            ord(ch) < 32 or ord(ch) == 127
            or ch in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
                     "\u2066\u2067\u2068\u2069\ufeff"
            or ch.isspace() and ch not in " \t"
            for ch in value):
        return None
    return value


def roots_or_empty(value: Any) -> list:
    """Scan roots: real list/tuple of path texts; bare string empty."""
    if type(value) not in (list, tuple):
        return []
    # Bounded scan collecting judged roots: a garbage prefix must
    # not hide the real root behind it (migration-check-d).
    out = []
    for item in value[:100000]:
        judged = path_or_none(item)
        if judged:
            out.append(judged)
            if len(out) >= 10000:
                break
    return out


def declared_alg_or_none(value: Any) -> Optional[str]:
    """Declared hash_alg only when a known algorithm name."""
    from src.common.chain_value import judged_alg

    return judged_alg(value, KNOWN_HASH_ALGS)


def outcome_action(value: Any) -> str:
    return value if exact_str_member(value, OUTCOME_ACTIONS) \
        else "unknown"


def outcome_checks(value: Any) -> dict:
    """Check map: judged labels, only real True reads True."""
    if type(value) is not dict:
        return {}
    # Bounded scan collecting judged checks (garbage prefix must
    # not hide a real check); shadow duplicate labels keep the
    # first spelling's verdict, never silently overwrite it.
    out = {}
    scanned = 0
    for key, val in value.items():
        scanned += 1
        if scanned > 100000 or len(out) >= 10000:
            break
        label = label_or_none(key, 128)
        if label and label not in out:
            out[label] = val is True
    return out


# --- migration-check-c: shadow principal migration shapes ---


def backend_or_none(value: Any, allowed: Any) -> Optional[str]:
    """Identity backend: exact known name only, never guessed."""
    from src.common.policy_value import exact_str_member
    if exact_str_member(value, allowed):
        return value
    return None


def judged_time(value: Any) -> tuple[bool, Optional[float]]:
    """(ok, epoch): stored None is ok; exact finite numbers only.

    Text/bool/container timestamps are not ok -- the caller must not
    merge/delete rows whose join order it cannot judge.
    """
    import math

    if value is None:
        return True, None
    # Bound before float(): a giant int crashed the conversion
    # and a far-future/past epoch (1e308) is not a join time a
    # merge order can be judged by (migration-check-d).
    if type(value) in (int, float) \
            and -62135596800 <= value <= 253402300799 \
            and math.isfinite(value):
        return True, float(value) + 0.0
    return False, None


def sqlite_ro_uri(path: str) -> str:
    """Read-only sqlite URI with the path quoted as a path.

    An unquoted ``?``/``#`` in a filename was parsed as URI query,
    crashing or opening a different file than the one named.
    """
    from urllib.parse import quote

    # Exact bytes copy: an evil bytes subclass decode hook
    # crashed quote() (guard-value cluster10).
    if isinstance(path, (bytes, bytearray)):
        # memoryview copy: bytes(subclass) would run its __iter__ hook.
        path = memoryview(path).tobytes()
    elif isinstance(path, str):
        path = str.__str__(path)
        if any(0xD800 <= ord(ch) <= 0xDFFF for ch in path):
            return "file:?mode=ro"
    else:
        return "file:?mode=ro"
    return "file:" + quote(path) + "?mode=ro"


def sqlite_url_for_path(value: Any) -> Optional[str]:
    """SQLAlchemy sqlite URL naming exactly this file.

    The unquoted ``sqlite:///<path>`` write URL parsed ``?`` as
    query and ``#`` as fragment, so alembic migrated a different
    file than the one revision-checked when the data path held
    those characters (alembic-check); ``%`` likewise rode into
    config interpolation. The path is percent-quoted as a path.
    """
    from urllib.parse import quote

    path = path_or_none(value)
    if path is None or any(0xD800 <= ord(ch) <= 0xDFFF for ch in path):
        return None
    return "sqlite:///" + quote(path, safe="/:")


def sqlite_url_refused(value: Any) -> bool:
    """True when a DATABASE_URL claims sqlite but is not a plain
    local file URL this migration can judge.

    ``?mode=ro`` was silently discarded and the read-only URL
    would be written; ``sqlite://host/...``/``sqlite:/...`` read
    as unsupported and startup skipped migration wounded
    (alembic-check). A well-formed non-sqlite URL is out of
    scope (False); garbage text is refused (True).
    """
    if type(value) is not str:
        return True
    raw = value.strip(" \t")
    if not raw or raw != value.strip() and any(
            ch.isspace() and ch not in " \t" for ch in value):
        return True
    if any(ord(ch) < 32 or ord(ch) == 127 or ch.isspace()
           for ch in raw):
        return True
    scheme, sep, rest = raw.partition("://")
    if not sep or not scheme or not scheme[0].isalpha() or any(
            not (ch.isalnum() or ch in "+.-") for ch in scheme):
        return True
    if scheme.lower() != "sqlite":
        return False
    # Plain local file only: sqlite:///<path>, no host/query/
    # fragment/percent-encoding/memory database.
    if not rest.startswith("/"):
        return True
    path = rest[1:]
    if not path or path == "/" or path == ":memory:" or any(
            ch in path for ch in "?#%") or any(
            ch.isspace() and ch not in " \t" for ch in path):
        return True
    return False


def database_url_or_none(value: Any) -> Optional[str]:
    """Judged DATABASE_URL text for alembic/env.py.

    Shadow-blank padding, control/bidi dressing and malformed
    sqlite spellings read None (caller fails loudly, never
    silently migrates a different database); a well-formed
    non-sqlite URL passes for the CLI path. The value is never
    echoed by callers.
    """
    if type(value) is not str:
        return None
    raw = value.strip(" \t")
    if not raw or len(raw) > 4096 or any(
            ord(ch) < 32 or ord(ch) == 127
            or ch in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
                     "\u2066\u2067\u2068\u2069\ufeff"
            or ch.isspace() and ch not in " \t"
            for ch in raw):
        return None
    if sqlite_url_refused(raw):
        return None
    return raw
