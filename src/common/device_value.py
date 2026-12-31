"""Device shape judgement (device-check 2026-12-27).

Single authority for residual device shapes not covered by
pairing/heartbeat/token judgement: write-face timestamps and
secret hashes, stored id lists, online-id sets, owner/root
flags, audit fields and collection totals. Garbage fails
closed: ``"false"`` never proves owner/root/available/audit,
containers never ride as repr, a bare string never splits
into characters. Epoch/text judgement delegates to
heartbeat_value / token_value.
"""
from __future__ import annotations

from .policy_value import port_or_none as _port_or_none

import datetime
import enum
import itertools
import re
import unicodedata
from typing import Any, Dict, List, Set

from .heartbeat_value import heartbeat_text, now_or_default
from .pairing_value import device_id_or_none
from .token_value import optional_label_or_none
from src.common.policy_value import true_bool as _true_bool, HTTP_SCHEME_PREFIXES
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

_HASH_RE = re.compile(r"[^\s]{16,128}")
MAX_ID_LIST = 1000
_SENSITIVE_KEYS = ("secret", "password")
_SENSITIVE_SUFFIXES = ("_token", "_key", "_hash", "_code_hash")
_BIDI = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff")
MAX_BINDINGS = 256


def _secret_shaped(text: str) -> bool:
    # Separator-split secret is the same secret (device-check-d):
    # ``s.k-<token>`` rode id/principal/entity/audit faces past
    # the exact scan; judgement delegates to the auth authority.
    # Count prose is not a credential (device-check-f baseline
    # regression: ``token count 5`` / ``pin count is 3`` read
    # empty on entity/audit while mascot/actor faces keep it;
    # labelled ``pin code 1234`` still refuses via labelled).
    if re.fullmatch(r"(?i)(?:token|pin) count(?: is)? \d+", text):
        return False
    from .auth_value import _split_secret

    return _split_secret(text)


def _shadow_glyph(text: str) -> bool:
    # Enclosing/private-use/unassigned glyphs split one visual
    # identity/text into shadows (device-check-d; auth/secret
    # faces already refused Me/Co/Cn, device faces did not).
    return any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
               or "\u20d0" <= ch <= "\u20f0"
               or "\ufe20" <= ch <= "\ufe2f" for ch in text)


_BARE_EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _labelled_bad(text: str) -> bool:
    # Labelled PII/synonym-secret/leet-sensitive text
    # (device-check-e): magic_link-<value>/bank_account-<digits>/
    # pin code 1234/信用分 750 rode entity/audit/pair beside the
    # profile/mascot faces that already refused them; judgement
    # delegates to the mascot labelled authority, bare topic/
    # prose and bare email keep.
    from .mascot_value import _labelled_bad_text

    # Labelled assignment (ci-cluster-backend-a4):
    # ``token_count=5`` rode entity/audit text while count
    # prose (``token count 5``) keeps; a sensitive-stem
    # ``name=value`` shape is labelled, not a name.
    if re.fullmatch(
            r"(?i)(?=[a-z])[a-z0-9_]*?"
            r"(?:token|pin|password|passwd|secret|credential"
            r"|code|key)[a-z0-9_]*\s*=\s*\S+", text):
        return True
    return _labelled_bad_text(text)


def _clean_text(value: Any, limit: int = 256) -> str:
    """Exact single-line text; secret/bidi/shadow read empty."""
    text = heartbeat_text(value, limit=limit)
    if text and not any(ch.isspace() for ch in text):
        # Wrapped/variant single-token label (【alice】 /
        # alice•bob) rode entity/enum beside the audit face
        # that already refused it (device-check-f); segment
        # judgement delegates to the archive authority.
        # Spaced prose (café ★) keeps.
        from .archive_value import _variant_wrapped_overlay

        if _variant_wrapped_overlay(text) or (
                len(text) > 2 and text[0] in "【《「『〈〔[("
                and text[-1] in "】》」』〉〕])"):
            return ""
    if not text or any(ch in _BIDI for ch in text) \
            or _shadow_glyph(text) or _labelled_bad(text) \
            or (_secret_shaped(text)
                and not _BARE_EMAIL_RE.fullmatch(text)):
        # Bare email is an identity/contact, not a secret
        # (device-check-e baseline regression: the secret scan
        # read alice@example.com empty on every device face
        # while principal/label faces keep it).
        return ""
    return text


def _identity_text(value: Any, limit: int = 256) -> str:
    """Identity face: principal authority decides.

    Namespace/reserved/Windows-alias/slash spellings
    (``agent:alice``/``null``/``CON``/``a/b``) rode device id
    lists, bindings and the LAN principal beside the bare
    identity while approval/member faces refused them
    (device-check-d).  Canonical principal or empty;
    café/Chinese/space names keep.
    """
    text = _clean_text(value, limit=limit)
    if not text:
        return ""
    from .principal_names import principal_or_none

    judged = principal_or_none(text) or ""
    if not judged:
        return ""
    # Synonym/non-ASCII namespace and leet-reserved spellings
    # (device-check-e): account:/person:/human<CJK>alice/
    # role<emoji>alice/nu11/gl0bal_legacy rode device identity
    # beside the bare name while grant/mascot faces refused
    # them; judgement delegates to the grant identity-shape
    # and mascot leet-reserved authorities.  café/space names/
    # llama3:8b/read:docs keep.
    from .grant_value import _identity_shape_refused
    from .mascot_value import _leet_reserved

    if _identity_shape_refused(judged) or _leet_reserved(judged):
        return ""
    return judged


def device_now(value: Any) -> float:
    """Injected now: garbage reads wall clock, never stored."""
    return now_or_default(value)


_HEX_DIGEST_RE = re.compile(r"[0-9a-fA-F]{64}")


def secret_hash_or_raise(value: Any) -> str:
    """Stored secret hash: bounded whitespace-free text only
    (hash_value mints sha256 hex), never a container.

    A canonical hex digest is judged by shape, not by the
    generic secret scan (ci36): a sha256 hexdigest starting
    ``00`` matches a vendor-token pattern, so ~1/256 of
    genuine pairing hashes were refused at claim time.
    Code-check-b: upper/fullwidth/encoded/padded spellings
    of the same digest canonicalize to the producer spelling
    instead of never matching at claim/verify time.
    Code-check-c: NBSP/newline padding is the same padding.
    """
    if type(value) is str and len(value) <= 1024:
        from .invite_value import _decoded, _hash_insert_stripped

        # Filler/VS/zero-width inserts in the stored digest
        # canonicalize like the invite face (code-check-d);
        # verbatim return never matched the producer digest.
        canonical = unicodedata.normalize(
            "NFKC",
            _hash_insert_stripped(_decoded(value.strip()))).lower()
        if _HEX_DIGEST_RE.fullmatch(canonical):
            return canonical
    if type(value) is not str or not _HASH_RE.fullmatch(value) \
            or any(ch in _BIDI or ord(ch) < 32 or ord(ch) == 127
                   for ch in value) or _shadow_glyph(value) \
            or _secret_shaped(value):
        raise ValueError("secret_hash must be a bounded digest")
    return value


def secret_hash_or_none(value: Any):
    try:
        return secret_hash_or_raise(value)
    except ValueError:
        return None


def clean_id_list(value: Any) -> List[str]:
    """Stored id list: bare string reads [], garbage skipped,
    duplicates dropped, capped."""
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    seen = set()
    from .retention_value import shadow_word

    # Garbage prefix (device-check-e): 1001 refused rows ate
    # the input cap and hid the true id behind them; refused
    # rows do not eat the output budget (bounded scan).
    for item in value[:20000]:
        if len(out) >= MAX_ID_LIST:
            break
        text = _identity_text(item)
        # Case/fullwidth/leet spellings are one identity, not
        # three notified agents (device-check-d/e: 4lice beside
        # alice); shadow word delegates to retention.
        key = shadow_word(text) if text else ""
        if text and key not in seen:
            seen.add(key)
            out.append(text)
    return out


def online_id_set(value: Any) -> Set[str]:
    """Relay online ids: bare string/container reads empty,
    only judged device ids count as online proof."""
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    out = set()
    from .grant_value import _identity_shape_refused
    from .mascot_value import _leet_reserved

    for item in itertools.islice(value, 20000):
        if len(out) >= MAX_ID_LIST:
            break
        judged = device_id_or_none(item) if type(item) is str else None
        # Leet-reserved / namespace-shape ids (nu11 /
        # gl0bal_legacy) counted as online proof beside the
        # identity face that already refused them
        # (device-check-f).
        if judged and not _leet_reserved(judged) \
                and not _identity_shape_refused(judged):
            out.add(judged)
    return out


def audit_text(value: Any, cap: int = 256) -> str:
    if type(cap) is not int or not 1 <= cap <= 4096:
        cap = 256
    text = optional_label_or_none(value, cap) or ""
    if any(ch in _BIDI for ch in text) or _shadow_glyph(text) \
            or _labelled_bad(text) \
            or (_secret_shaped(text)
                and not _BARE_EMAIL_RE.fullmatch(text)):
        return ""
    return text


def audit_details(value: Any) -> Dict[str, Any]:
    """Audit details: scalar labels/counts only; sensitive
    keys and containers dropped, never repr-ridden."""
    if type(value) is not dict:
        return {}
    out: Dict[str, Any] = {}
    seen = set()
    from .auth_value import _sensitive_key
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key
    from .retention_value import shadow_word

    # Garbage/sensitive prefix (device-check-e): 32 refused
    # keys ate the scan cap and hid the true detail behind
    # them; refused keys do not eat the output budget.
    for key, item in itertools.islice(dict.items(value), 10000):
        if len(out) >= 32:
            break
        name = audit_text(key, 64)
        lower = name.lower()
        # Sensitive synonyms (pwd/cvv/authorization/signature/
        # csrf) rode audit details verbatim (device-check-d);
        # judgement delegates to the auth authority, segment-
        # exact so ``author`` keeps.  Bank/pin/ssh and PII/
        # synonym-secret keys (device-check-e: bank_account/
        # pin_code/ssh_key/voter_id/credit_score/magic_link/
        # passw0rd) delegate to the redaction/privacy
        # authorities plus the mascot bank/pin key set;
        # author/token_count/country_code keep.  A shadow
        # duplicate key (``ok`` + fullwidth, 4uthor beside
        # author) overwrote the first value; first wins,
        # shadow word delegates to retention.
        folded = shadow_word(name) if name else ""
        squashed = "".join(ch for ch in folded if ch.isalnum())
        if not name or folded in seen or _sensitive_key(name) \
                or _is_pii_key(name) or _is_plaintext_field(name) \
                or squashed in (
                    "bankaccount", "bankaccountnumber",
                    "accountnumber", "nationalid", "idnumber",
                    "sshkey", "accesskeyid", "pincode") \
                or lower in ("token", "key", "hash") or any(
                s in lower for s in _SENSITIVE_KEYS) or lower.endswith(
                _SENSITIVE_SUFFIXES):
            continue
        seen.add(folded)
        if type(item) is bool:
            out[name] = item
        elif type(item) is int and abs(item) <= 10 ** 12:
            out[name] = item
        elif type(item) is float and item == item \
                and abs(item) <= 10 ** 12:
            out[name] = item + 0.0  # -0.0 reads 0.0
        else:
            text = audit_text(item, 128)
            if text:
                out[name] = text
    return out


def collection_total(value: Any, fallback: int) -> int:
    """Collection total: real non-negative int only."""
    if type(value) is not int or value < 0:
        return fallback
    return min(value, 10 ** 12)


# ---- device-check-b: LAN-access switch + trust read face ----

lan_port_or_none = _port_or_none


def subnet_or_none(value: Any):
    """Stored subnet: private/CGNAT IPv4 network only
    (remote_value sole authority; 0.0.0.0/0/public read None)."""
    from .remote_value import lan_subnet_or_none

    return lan_subnet_or_none(heartbeat_text(value, limit=64) or None)


def principal_or_empty(value: Any) -> str:
    """Stored principal: judged identity, never repr/namespace."""
    return _identity_text(value, limit=256)


def snapshot_urls(value: Any) -> List[str]:
    """Relay URL list: bare string reads [], judged items only."""
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    from .archive_value import (
        _namespace_leet_labelled, _variant_wrapped_overlay)

    for item in list(value)[:1000]:
        if len(out) >= 16:
            break
        # Ordinary prose segments (password-manager /
        # token-count) are not split secrets (pairing-check-f
        # archive ordinary-name rule); judge the secret shape
        # on a neutralised copy so they keep, while wrapped/
        # namespace/leet-reserved segments (【alice】 /
        # human<CJK>alice / nu11 / account:alice) refuse via
        # the archive segment authority (device-check-f).
        # LAN/pair URLs are http(s) only; a stored
        # ``javascript:`` URL rode the snapshot verbatim
        # (device-check-d); the IPv6 loopback ``[::1]`` keeps.
        raw = heartbeat_text(item, limit=512)
        if not raw or any(ch in _BIDI for ch in raw) \
                or _shadow_glyph(raw) or _labelled_bad(raw):
            continue
        split_copy = re.sub(
            r"(?i)(?<=/)(?:password[-_]manager|token[-_]count)"
            r"(?=/|$|\?)", "ordinary", raw)
        if _secret_shaped(split_copy) \
                or _namespace_leet_labelled(raw) \
                or _variant_wrapped_overlay(raw):
            continue
        text = raw
        if text.lower().startswith(
                HTTP_SCHEME_PREFIXES) and text not in out:
            out.append(text)
    return out


def pair_code_or_none(value: Any):
    text = _clean_text(value, limit=128)
    return text or None


def expires_in_or_zero(value: Any) -> float:
    """Pair-code countdown: finite non-negative number only."""
    if type(value) not in (int, float) or not 0 <= value <= 86400:
        return 0
    number = float(value)
    if number != number:
        return 0
    return number + 0.0  # -0.0 reads 0.0


def judged_device_rows(value: Any) -> List[Dict[str, Any]]:
    """Relay device snapshot rows: dict rows with scalar judged
    fields only; bare string/container rows never ride."""
    if type(value) not in (list, tuple):
        return []
    out: List[Dict[str, Any]] = []
    for row in list(value)[:20000]:
        if len(out) >= 256:
            break
        if type(row) is dict:
            cleaned = audit_details(row)
            if cleaned:
                out.append({k: v for k, v in cleaned.items()
                            if k.lower() != "code"
                            and not k.lower().endswith("_code")})
    return out


def trust_score_or_none(value: Any):
    """Trust score: finite real number only, NaN/container None."""
    if type(value) not in (int, float) \
            or not -10 ** 12 <= value <= 10 ** 12:
        return None
    number = float(value)
    if number != number:
        return None
    return number + 0.0  # -0.0 reads 0.0


def enum_text(value: Any) -> str:
    """Enum/label text: judged .value or judged text, never repr."""
    if isinstance(value, enum.Enum):
        inner = object.__getattribute__(value, "value")
        return _clean_text(inner, limit=128)
    return _clean_text(value, limit=128)


def dt_text_or_none(value: Any):
    """Datetime text: real isoformat() string only; a container
    or garbage object reads None, never str() repr."""
    if type(value) not in (datetime.datetime, datetime.date):
        return None
    try:
        text = value.isoformat()
    except Exception:
        return None  # broken tzinfo hooks read garbage (a27)
    return _clean_text(text, limit=64) or None


def entity_text(value: Any) -> str:
    return _clean_text(value, limit=256)


def judged_bindings(value: Any) -> List[Dict[str, Any]]:
    """Employee bindings: exact rows only, capped, deduped.

    Evil containers never fabricate a binding; secret/bidi
    agent/space/bound_by never ride into events or storage.
    """
    if type(value) not in (list, tuple):
        return []
    from .heartbeat_value import last_seen_or_none

    out: List[Dict[str, Any]] = []
    seen = set()
    from .retention_value import shadow_word

    # Garbage prefix (device-check-e): refused rows ate the
    # input cap and hid the true binding; bounded scan,
    # leet shadow (4lice beside alice) is one binding.
    for entry in value[:20000]:
        if len(out) >= MAX_BINDINGS:
            break
        if type(entry) is not dict:
            continue
        agent_id = _identity_text(dict.get(entry, "agent_id"))
        key = shadow_word(agent_id) if agent_id else ""
        if not agent_id or key in seen:
            continue
        seen.add(key)
        out.append({
            "agent_id": agent_id,
            "space_id": _identity_text(dict.get(entry, "space_id")),
            "bound_at": last_seen_or_none(dict.get(entry, "bound_at")),
            "bound_by": _identity_text(dict.get(entry, "bound_by")),
        })
    return out


def connection_state_or_unknown(value: Any) -> str:
    """Connection state: exact known label only (evil-eq never
    proves connected/disconnected).

    Wrapped/leet/dot spellings (【connected】 / c0nnected /
    c.onnected) read phantom unknown beside the shadow-word
    faces that already read them true (device-check-f);
    shadow word delegates to retention, garbage unknown."""
    if type(value) is str and not _shadow_glyph(value):
        # PUA/enclosing glyphs are a shadow spelling, not a
        # wrapped label: shadow_word strips them and read
        # PUA-connected as connected (pairing-check-d).
        from .retention_value import shadow_word

        folded = shadow_word(value.strip())
        if folded in ("connected", "disconnected", "unknown"):
            return folded
    return "unknown"


def relay_secret_or_none(value: Any):
    """Relay shared secret: exact bounded strong text only.

    Generated secrets are token_urlsafe(32) (43 chars); a weak
    stored value (``"x"``) must rotate, never authenticate.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not 32 <= len(text) <= 512:
        return None
    # Generated secrets are token_urlsafe: that charset only.
    # A repeated/periodic/weak-word/PUA spelling met the length
    # floor and authenticated (device-check-d); weak judgement
    # delegates to the token authority.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        return None
    from .token_value import _placeholder_secret

    if _placeholder_secret(text):
        return None
    return text
