"""Auth shape judgement: sole authority for JwtManager / auth events /
password-authenticator residual surfaces (auth check 2026-12-27).

Delegates principal/params/epoch judgement to session_value /
principal_names; never str()-ifies containers (repr, secrets) into
tokens, audit events or results.
"""
from __future__ import annotations

import json
import math
import re
import time
import unicodedata
from typing import Any, Dict, List, Optional

from src.common.session_value import (
    secret_shaped_text, session_epoch_or_none, session_label_or_none,
    session_params_or_none, session_principal_or_none, session_text_clean)
from src.common.policy_value import JOINER_CHARS, is_variation_selector
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import is_noncharacter
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import DASH_UNDERSCORE_MARKS
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)

ALGORITHMS = frozenset({
    "HS256", "HS384", "HS512", "RS256", "RS384", "RS512",
    "ES256", "ES384", "ES512", "PS256", "PS384", "PS512", "EdDSA"})
RESERVED_CLAIMS = frozenset({
    "sub", "iat", "exp", "nbf", "jti", "iss", "aud", "type", "scopes"})
TOKEN_TYPES = frozenset({"access", "refresh", "api_key", "reset",
                         "verification"})
_SECRET_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|private[_-]?key|"
    r"credential)", re.IGNORECASE)
_EVENT_TYPE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-]*$")
# Sensitive metadata key segments (auth-check-d): cookie/session/
# bearer/otp/auth keys rode verbatim; segment-exact so "author"
# stays legitimate.
_SENSITIVE_SEGMENTS = frozenset({
    "password", "passwd", "secret", "token", "credential",
    "credentials", "cookie", "cookies", "session", "sessions",
    "sessionid", "bearer", "otp", "otpcode", "totp", "mfa",
    "2fa", "auth", "passphrase", "passcode", "pin", "jwt",
    "seed", "mnemonic", "private", "apikey", "authkey",
    "sessionkey", "passw0rd", "pwd", "cvv", "authorization",
    "signature", "csrf", "xsrf", "recovery", "key", "dsn",
    "backupcode", "recoverycode", "databaseurl",
    "connectionstring", "clientassertion"})
# Reserved placeholder / namespace-prefix identities (auth-check-f):
# "null"/"global_legacy"/"role:admin" rode as scope/issuer/aud/jti/
# hash beside the real identities principal judgement refuses.
# Cyrillic/Greek lookalikes folded for judgement only (auth-check-e):
# a mixed-script "аdmin"/"pаssword" was a second identity / rode as
# an innocent metadata key.  Pure non-Latin names stay legitimate.
_CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y",
    "х": "x", "і": "i", "ј": "j", "ѕ": "s", "һ": "h", "ԁ": "d",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H",
    "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X", "І": "I",
    "Ј": "J", "Ѕ": "S", "α": "a", "ο": "o", "ρ": "p", "τ": "t",
    "χ": "x", "ι": "i", "κ": "k", "ν": "v", "υ": "u", "Α": "A", "Β": "B",
    "Ε": "E", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N",
    "Ο": "O", "Ρ": "P", "Τ": "T", "Χ": "X", "Ζ": "Z"})


def _fold_shadow(text: str) -> str:
    """NFKD + confusable fold + strip marks/invisibles (judge only)."""
    folded = unicodedata.normalize("NFKD", text).translate(_CONFUSABLES)
    return "".join(ch for ch in folded
                   if unicodedata.category(ch) != "Mn"
                   and not _invisible(ch, identity=True))


def _mixed_confusable(text: str) -> bool:
    has_latin = any("a" <= ch.lower() <= "z" and ch.isascii()
                    for ch in text)
    if not has_latin:
        return False
    if any(ord(ch) in _CONFUSABLES for ch in text):
        return True
    # Small-caps/regional/Cherokee/Lisu lookalikes mixed into an
    # ASCII identity are the same second identity (auth-check-h);
    # the table is the principal authority's, not a copy.
    from src.common.principal_names import _HOMOGLYPHS
    return any(ch in _HOMOGLYPHS for ch in text)


def _decoded_spelling(text: str) -> str:
    """Entity/percent/escape/QP decoding for judgement only."""
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    if re.search(r"=[0-9A-Fa-f]{2}", decoded):
        import quopri
        try:
            qp = quopri.decodestring(
                decoded.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
        except Exception:
            qp = ""
        if qp:
            decoded = qp
    return decoded


# Injection separators and Unicode dot/hyphen/middot spellings
# split one identity into a second ledger beside the bare name
# (auth-check-h); slash/colon stay (issuer URLs, read:docs).
_SHADOW_IDENTITY_CHARS = frozenset(
    ";|,#?\\\u3002\uff0e\u2010\u2011\u2012\u2013\u2014\u2015"
    "\u2212\u00b7\u30fb\u2044\u2236\u02f8\ua789\u29c2"
    "\u2022\u2982\u2e31\u0589\u0964\u2237\u29f5")


_WRAP_PAIRS = {"[": "]", "(": ")", "{": "}", "<": ">",
               "\u00ab": "\u00bb", '"': '"', "'": "'"}


def _wrapped(text: str) -> bool:
    return len(text) >= 3 and text[0] in _WRAP_PAIRS \
        and _WRAP_PAIRS[text[0]] == text[-1]


def _shadow_identity(canonical: str) -> bool:
    # Variant slash/colon/backslash and parenthesized-letter
    # spellings are a second identity beside the bare name
    # (auth-check-i); real "/" and ":" stay (issuer URLs,
    # read:docs).
    # Variant punctuation (alice\u2022bob), wrapped spellings
    # ([alice]) and combining-overlay names (a\u0336lice) are the
    # same second identity (auth-check-j); variant judgement
    # delegates to the catalog authority, overlay to principal.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused
    # Non-ASCII separator namespace spellings (human<sep>alice)
    # are the reserved namespace identity beside the bare name
    # (auth-check-k); separator copies delegate to grant, the
    # namespace judgement to approval.  alice<sep>bob keeps.
    from src.common.approval_value import _reserved_identity as judge
    from src.common.grant_value import _nonascii_separator_copies
    return any(ch in _SHADOW_IDENTITY_CHARS for ch in canonical) \
        or any("\u249c" <= ch <= "\u24b5" for ch in canonical) \
        or _decoded_spelling(canonical) != canonical \
        or _wrapped(canonical) \
        or overlay_mark_refused(canonical) \
        or _encoded_variant_refused(canonical) \
        or any(judge(copy)
               for copy in _nonascii_separator_copies(canonical))


_is_variation_selector = is_variation_selector  # sole authority (ci-other-cluster-a18)


_is_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


def _invisible(ch: str, *, identity: bool = False) -> bool:
    if ch in JOINER_CHARS:  # ZWNJ/ZWJ: names, emoji
        return identity
    if ch == "\u034f" or _is_variation_selector(ch) \
            or "\U000e0000" <= ch <= "\U000e007f" \
            or "\u20d0" <= ch <= "\u20f0" \
            or "\ufe20" <= ch <= "\ufe2f" \
            or _is_noncharacter(ch):
        return True
    # Enclosing marks (Me), private-use (Co) and unassigned (Cn)
    # suffixes split one visual identity/text into shadows that
    # rode issuer/text/metadata verbatim (auth-check-g).
    # Invisible fillers (Hangul/Braille blank, object
    # replacement, Khmer) have visible categories yet split
    # identities/text and satisfied credential length
    # (auth-check-h); set delegates to principal authority.
    from src.common.principal_names import _INVISIBLE_FILLERS
    if ch in _INVISIBLE_FILLERS:
        return True
    return unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES


def _reserved_identity(canonical: str) -> bool:
    # Namespace prefixes (agent:/bot:/space:/human/alice/...) are
    # second identities beside the bare name on every approval/
    # budget face, yet rode scope/issuer/aud/jti/hash/event/id
    # here (auth-check-g); judgement delegates to the approval
    # authority, no second table.
    from src.common.approval_value import _reserved_identity as judge
    folded = "".join(canonical.split()).casefold()
    # Wrapped spellings (\u00abnull\u00bb/[null]/(none)) are the
    # reserved identity, not a display name (auth-check-i).
    unwrapped = folded.strip("\u00ab\u00bb[](){}<>\"\'")
    # Leet reserved spellings (nu11/n0ne/undef1ned/
    # gl0bal_legacy) are the reserved identity, not a name
    # (auth-check-k); shadow-word judgement delegates to
    # retention, with the 1->i second candidate.
    from src.common.retention_value import shadow_word
    squashed_reserved = {re.sub(r"[^a-z0-9]", "", item)
                         for item in _RESERVED_IDENTITIES}
    leet = {shadow_word(unwrapped),
            shadow_word(unwrapped.replace("1", "i"))}
    return folded in _RESERVED_IDENTITIES \
        or unwrapped in _RESERVED_IDENTITIES \
        or bool(leet & squashed_reserved) \
        or judge(canonical) or judge(unwrapped)


def _alias_identity(canonical: str) -> bool:
    """Windows device/alias identity (auth-check-g).

    CON/con.txt/nul/COM1 and trailing-dot spellings rode scope/
    issuer/aud/jti/hash/event/id beside the bare identity while
    space/member/oauth already refused them; device-stem
    judgement delegates to the path authority.  Slash/colon
    shapes stay (issuer URLs, read:docs scopes).
    """
    from src.common.path_value import _windows_alias_stem
    return canonical.endswith(".") or _windows_alias_stem(
        canonical.split(":", 1)[0])


def _split_secret(text: str) -> bool:
    """Separator-split secret is the same secret (auth-check-g).

    ``s.k-<token>``/``ghp/.<token>`` rode metadata/claims/text
    past the exact secret scan; compact and separator-folded
    spellings judge by the session secret authority.
    """
    if secret_shaped_text(text):
        return True
    # QP/entity/percent-encoded secrets are the same secret
    # (auth-check-h); judgement delegates to distill authority.
    from src.common.distill_value import secret_shaped
    if secret_shaped(text):
        return True
    # Synonym-labelled secrets (magic_link/invite_code/
    # reset_code/verification_code <value>) and PII-labelled
    # values rode text/metadata/claims verbatim (auth-check-j);
    # judgement delegates to compliance / redaction authorities.
    from src.common.compliance_value import _contains_secret_joined
    # The synonym fold only changes magic/invite/reset/
    # verification spellings; re-judging the identical text
    # reran the whole compliance ring (critique long text).
    folded = re.sub(r"(?i)\b(magic|invite|reset|verification)"
                    r"[- ](link|code)\b", r"\1_\2", text)
    if _contains_secret_joined(text) or (
            folded != text and _contains_secret_joined(folded)):
        return True
    from src.common.redaction import _is_pii_key, pii_violations
    if pii_violations(text):
        return True
    # Labelled PII with a numeric tail (pickup-code / credit
    # score / alarm code <digits>) rode text verbatim while
    # the key face already judged the label (auth-check-k);
    # label judgement delegates to redaction, prose without a
    # numeric tail (credit score explained) keeps.
    words = [word for word in re.split(r"[\s\-_:=]+", text.strip())
             if word]
    for count in (1, 2, 3):
        if len(words) > count and _is_pii_key(
                "_".join(words[:count])) and any(
                    ch.isdigit() for ch in " ".join(words[count:])):
            return True
    compact = "".join(
        ch for ch in text
        if ch not in "./|:_ \t"
        and not unicodedata.category(ch).startswith("M"))
    if secret_shaped_text(compact):
        return True
    for repl in DASH_UNDERSCORE_MARKS:
        folded = re.sub(r"[./|: \t]+", repl, text)
        folded = re.sub(r"[-_]{2,}", repl, folded)
        if secret_shaped_text(folded):
            return True
    return False


def _canonical_label(value: Any, cap: int,
                     *, identity: bool = True,
                     allow_wildcard: bool = False) -> Optional[str]:
    """NFC/Zs-canonical single-line label, or None.

    NFD/NFC and NBSP spellings were shadow identities for scopes/
    issuer/jti/aud, and CGJ/variation-selector/noncharacter
    suffixes split the same visual name (auth-check-d).
    """
    # ci34: exact wildcard scope "*" (fullwidth spelling folds to
    # it) is a legitimate scope identity; session_label_or_none
    # refuses pure punctuation generally, so admit it here only.
    if allow_wildcard is True and type(value) is str \
            and unicodedata.normalize("NFKC", value).strip() == "*":
        return "*"
    # A bare email is a legitimate identity (principal keep
    # list), yet read no issuer/scope/aud/hash here because
    # the session label refuses it and the secret scan reads
    # the email shape as PII (auth-check-k).  Admit the exact
    # shape only; a secret-shaped local part still refuses.
    if identity is True and type(value) is str:
        email = unicodedata.normalize("NFKC", value).strip()
        if len(email) <= cap and re.fullmatch(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                email) and not secret_shaped_text(
                    email.split("@", 1)[0]) \
                and not _shadow_identity(email) \
                and not _reserved_identity(email):
            return email
    label = session_label_or_none(value, cap)
    if not label:
        return None
    # Parenthesized letters NFKC-expand to "(a)" before the
    # shadow check, so judge the original spelling too.
    if any("\u249c" <= ch <= "\u24b5" for ch in label):
        return None
    # NFKC: fullwidth spellings are the same identity (auth-check-e);
    # joiner suffixes and mixed-script homoglyphs split it, and
    # pure punctuation ("!!!") is not an identity ("*" wildcard
    # scope stays).
    canonical = unicodedata.normalize("NFKC", "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in label)).strip()
    if not canonical or len(canonical) > cap \
            or any(_invisible(ch, identity=True) for ch in canonical) \
            or _mixed_confusable(canonical) \
            or not (canonical == "*"
                    or any(unicodedata.category(ch)[0] in "LN"
                           for ch in canonical)) \
            or _shadow_identity(canonical) \
            or (identity is not False and (_reserved_identity(canonical)
                                           or _alias_identity(canonical))) \
            or _split_secret(canonical):
        return None
    return canonical


def _sensitive_folded(folded: str) -> bool:
    # Judge the shadow-folded spelling: fullwidth/homoglyph/
    # separated ("pass word", "api key") sensitive keys rode as
    # innocent metadata keys (auth-check-e).  Segment-exact after
    # folding, so "author" stays legitimate.
    if _SECRET_KEY_RE.search(folded):
        return True
    # database_url/connection_string synonyms judge by the
    # event authority too (auth-check-h).
    from src.common.event_value import _sensitive_key as event_sensitive
    if event_sensitive(folded):
        return True
    segments = [seg.lower().rstrip("0123456789") for seg in re.split(
        r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])", folded) if seg]
    if any(seg in _SENSITIVE_SEGMENTS for seg in segments):
        return True
    squashed = re.sub(r"[^a-z0-9]", "", folded.lower())
    return squashed in _SENSITIVE_SEGMENTS


def _sensitive_key(key: str) -> bool:
    folded = _fold_shadow(_decoded_spelling(key))
    if _sensitive_folded(folded):
        return True
    # PII-labelled keys (id-card/voter/credit-score/alarm-code)
    # rode metadata/claims/api-key metadata verbatim while the
    # value face already refused the labelled value
    # (auth-check-k); judgement delegates to redaction.
    # author/token_count keep.
    from src.common.redaction import _is_pii_key
    leet_pii = folded.translate(str.maketrans({
        "@": "a", "0": "o", "1": "l", "3": "e", "4": "a",
        "5": "s", "7": "t", "$": "s"}))
    # "name" is the established innocent metadata key on this
    # face (auth-check-g/j guards), never dropped as PII.
    if any(_is_pii_key(candidate)
           and re.sub(r"[^a-z0-9]", "", candidate.lower()) != "name"
           for candidate in (folded, key, leet_pii)):
        return True
    # Leet spellings (p@ssword/s3cret/t0ken/api-k3y) are the
    # sensitive key, not an innocent metadata key
    # (auth-check-i); segment judgement stays exact after
    # folding, so author/sha256 stay legitimate.
    leet = folded.translate(str.maketrans({
        "@": "a", "0": "o", "1": "l", "3": "e", "4": "a",
        "5": "s", "7": "t", "$": "s"}))
    return leet != folded and _sensitive_folded(leet)


def _canonical_key(key: str) -> str:
    return unicodedata.normalize("NFKC", "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in key)).strip()


def _reserved_key(key: str) -> bool:
    # Encoded reserved spellings (s&#117;b) are the reserved
    # claim, never an extra beside it (auth-check-h).
    # Wrapped spellings ([sub]/\u00absub\u00bb) are the reserved
    # claim beside the real one (auth-check-i).
    return _fold_shadow(
        _decoded_spelling(key)).strip().lower().strip(
            "\u00ab\u00bb[](){}<>\"\'") in RESERVED_CLAIMS


def auth_principal_or_none(value: Any) -> Optional[str]:
    return session_principal_or_none(value)


def _visible_substance(value: str) -> bool:
    # Invisible-only secrets/passwords (ZWSP padding) read as
    # length-satisfying credentials (auth-check-d).
    return any(not ch.isspace() and ch not in JOINER_CHARS
               and not _invisible(ch)
               and unicodedata.category(ch) != "Mn"
               for ch in value)


def auth_secret_or_none(value: Any) -> Optional[str]:
    # Exact str only: a subclass strip()/__len__ hook previously
    # read a blank/oversized secret as judged (auth-check-c).
    if type(value) is not str or len(value) > 8192 \
            or not _visible_substance(value) \
            or any(_invisible(ch) and not _is_variation_selector(ch)
                   for ch in value):
        return None
    return value


HS_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})


def auth_hs_secret_or_none(value: Any,
                           algorithm: Any) -> Optional[bytes]:
    """JwtManager secret: HS-only, judged by token_value.

    RS/ES/EdDSA algorithms with a plain string secret previously
    constructed fine and crashed at mint; short/repeated secrets
    minted guessable tokens (jwt-check-b).
    """
    if type(algorithm) is not str or algorithm not in HS_ALGORITHMS:
        return None
    from src.common.token_value import hs_secret_or_raise
    try:
        return hs_secret_or_raise(value, algorithm)
    except ValueError:
        return None


def auth_algorithm_or_none(value: Any) -> Optional[str]:
    # Exact str only: an evil-eq "none" previously matched the
    # allowlist by __eq__/__hash__ and rode as the algorithm.
    return value if type(value) is str and value in ALGORITHMS else None


def _judged_cap(cap: Any) -> Optional[int]:
    return int_in_range_or_none(cap, 0, 366 * 86400)


def auth_ttl_or_none(value: Any, cap: int) -> Optional[float]:
    """Bounded ttl; small negative stays (already-expired tokens)."""
    judged_cap = _judged_cap(cap)
    if judged_cap is None or type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    if value < -86400 or value > judged_cap:
        return None
    return float(value) + 0.0  # -0.0 normalises to 0.0


def auth_issuer_or_none(value: Any) -> Optional[str]:
    return _canonical_label(value, 128)


def auth_scopes_or_none(value: Any) -> Optional[List[str]]:
    if value is None:
        return []
    # Exact container only: an evil list __iter__ fabricated an
    # "admin" scope from an empty list (auth-check-c).
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out = []
    seen = set()
    for item in value:
        label = _canonical_label(item, 128, allow_wildcard=True)
        if not label or any(ch.isspace() for ch in label):
            return None
        # Case spellings are one scope identity (auth-check-f):
        # "admin"/"Admin" rode as two scopes.  Leet spellings
        # are the same identity too (auth-check-j): "admin"/
        # "4dmin" rode as two scopes.
        identity = label.casefold().translate(str.maketrans({
            "@": "a", "0": "o", "1": "l", "3": "e", "4": "a",
            "5": "s", "7": "t", "$": "s"}))
        if identity not in seen:
            seen.add(identity)
            out.append(label)
    return out


def _shadow_key_identity(key: str) -> str:
    # Leet shadow spellings (4uthor/n4me) are the bare key's
    # identity, not a second key beside it (auth-check-k);
    # shadow-word judgement delegates to retention.
    from src.common.retention_value import shadow_word
    return shadow_word(key) or key.casefold()


def _drop_secret_keys(value: Any) -> Any:
    # Nested secret-named keys rode verbatim when only the top
    # level was filtered (session-check-f).
    if type(value) is dict:
        out = {}
        seen = set()
        for k, v in value.items():
            canonical = _canonical_key(k)
            # Normalised duplicates ("a "/"a") first-wins; the
            # second spelling previously rode alongside (d).
            # Leet shadow duplicates (4uthor beside author) are
            # one identity first-wins too (auth-check-k).
            identity = _shadow_key_identity(canonical)
            if not canonical or canonical in out \
                    or identity in seen \
                    or _sensitive_key(canonical):
                continue
            seen.add(identity)
            out[canonical] = _drop_secret_keys(v)
        return out
    if type(value) is list:
        return [_drop_secret_keys(v) for v in value]
    if type(value) is tuple:
        return tuple(_drop_secret_keys(v) for v in value)
    return value


def auth_metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Bounded JSON-native metadata, secret-named keys dropped
    at any depth."""
    # Sensitive keys drop, never fatal: session params judgement
    # now refuses them whole, which broke the auth metadata
    # drop semantics (auth-check-i regression repair).

    def _strip_sensitive(item: Any, depth: int = 0) -> Any:
        if depth > 16:
            return item
        if type(item) is dict:
            return {k: _strip_sensitive(v, depth + 1)
                    for k, v in item.items()
                    if not (type(k) is str and _sensitive_key(k))}
        if type(item) is list:
            return [_strip_sensitive(v, depth + 1) for v in item]
        if type(item) is tuple:
            return tuple(_strip_sensitive(v, depth + 1) for v in item)
        return item
    # Shadow duplicate keys (author/4uthor) are one identity
    # first-wins (auth-check-k); fold before session params
    # judgement refuses the pair whole.

    def _fold_dupes(item: Any, depth: int = 0) -> Any:
        if depth > 16:
            return item
        if type(item) is dict:
            out, seen = {}, set()
            for k, v in item.items():
                if type(k) is str and k.isascii() and all(
                        ch.isalnum() or ch == "_" for ch in k):
                    # Only leet/case shadow keys fold; variant
                    # punctuation keys refuse whole below
                    # (auth-check-i), never silently dropped.
                    identity = _shadow_key_identity(
                        _canonical_key(k))
                    if identity in seen:
                        continue
                    seen.add(identity)
                out[k] = _fold_dupes(v, depth + 1)
            return out
        if type(item) is list:
            return [_fold_dupes(v, depth + 1) for v in item]
        if type(item) is tuple:
            return tuple(_fold_dupes(v, depth + 1) for v in item)
        return item
    params = session_params_or_none(
        _fold_dupes(_strip_sensitive(value)))
    if params is None:
        return None
    # Variant slash/colon/backslash metadata keys are a second
    # identity beside the bare key (auth-check-i); values keep
    # prose spellings.  Variant-punctuation/wrapped/overlay
    # keys (name\u2022/name\u3002/[name]) are the same shadow key
    # beside the bare key (auth-check-j).
    from src.common.principal_names import overlay_mark_refused
    from src.common.approval_value import _reserved_identity as judge
    from src.common.grant_value import _nonascii_separator_copies
    key_stack = [params]
    while key_stack:
        item = key_stack.pop()
        if type(item) is dict:
            for k, v in item.items():
                if type(k) is str:
                    canonical_key = _canonical_key(k)
                    if any(
                            ch in "\u2044\u2236\u02f8\ua789\u29c2\\"
                            "\u2022\u2982\u2e31\u0589\u0964\u2237"
                            "\u29f5\u3002"
                            or "\u249c" <= ch <= "\u24b5"
                            for ch in canonical_key) \
                            or _wrapped(canonical_key) \
                            or overlay_mark_refused(canonical_key) \
                            or any(judge(copy) for copy in
                                   _nonascii_separator_copies(
                                       canonical_key)):
                        return None
                key_stack.append(v)
        elif type(item) in (list, tuple):
            key_stack.extend(item)
    cleaned = _drop_secret_keys(params)
    # Separator-split secret / shadow text values rode claims
    # and metadata under innocent keys (auth-check-g); the
    # api-key metadata face already refused them.
    stack = [cleaned]
    while stack:
        item = stack.pop()
        if type(item) is str:
            if (item.strip() and not _visible_substance(item)) \
                    or _split_secret(item) or any(
                    _invisible(ch) and not _is_variation_selector(ch)
                    for ch in item):
                return None
        elif type(item) is dict:
            stack.extend(item.keys())
            stack.extend(item.values())
        elif type(item) in (list, tuple):
            stack.extend(item)
    return cleaned


def auth_claims_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Extra claims: reserved/secret keys dropped, size bounded."""
    if value is None:
        return {}
    if type(value) is dict:
        # Reserved/sensitive spellings drop before metadata
        # judgement: shadow duplicates ("sub "/"SUB") otherwise
        # read fatal instead of dropped (auth-check-f).
        value = {k: v for k, v in value.items()
                 if not (type(k) is str and (_reserved_key(k)
                                             or _sensitive_key(k)))}
    claims = auth_metadata_or_none(value)
    if claims is None:
        return None
    claims = {k: v for k, v in claims.items()
              if not _reserved_key(k)}
    try:
        if len(json.dumps(claims)) > 8192:
            return None
    except (TypeError, ValueError, RecursionError):
        return None
    return claims


def auth_token_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value or len(value) > 16384:
        return None
    return value if all(33 <= ord(c) <= 126 for c in value) else None


def judged_payload_or_none(payload: Any) -> Optional[Dict[str, Any]]:
    """Verified-token payload shape; garbage reads invalid.

    Exact dict/str only (an evil dict get() fabricated a payload
    and then crashed on the missing key; an evil-eq type rode as
    refresh).  Extra claims are cleaned like minted claims, so
    secret-named/secret-shaped extras never ride out of verify.
    """
    if type(payload) is not dict or len(payload) > 64:
        return None
    # Exact-str keys first: an evil str-subclass key ran its eq
    # hook on the "sub" lookup (auth-check-e).
    if any(type(k) is not str for k in dict.keys(payload)):
        return None
    sub = auth_principal_or_none(dict.get(payload, "sub"))
    if sub is None:
        return None
    token_type = dict.get(payload, "type")
    # Encoded token-type spellings read the true word, never a
    # phantom type (auth-check-h).  Wrapped/variant-tail/leet
    # spellings ([access]/access\u3002/acc355) are the same true
    # word (auth-check-j); garbage still reads invalid.
    if type(token_type) is str:
        token_type = _decoded_spelling(token_type).strip()
        while _wrapped(token_type):
            token_type = token_type[1:-1].strip()
        token_type = token_type.rstrip(
            "\u3002\uff0e\u2022\u00b7\u30fb")
        if token_type not in TOKEN_TYPES:
            leet = token_type.translate(str.maketrans({
                "@": "a", "0": "o", "1": "l", "3": "e",
                "4": "a", "5": "s", "7": "t", "$": "s"}))
            if leet in TOKEN_TYPES:
                token_type = leet
    if type(token_type) is not str or token_type not in TOKEN_TYPES:
        return None
    out: Dict[str, Any] = {"sub": sub, "type": token_type}
    jti = dict.get(payload, "jti")
    if jti is not None:
        # Minted jti is uuid4; the secret/PII battery randomly
        # refuses ~0.2% of UUIDs via _split_secret, killing
        # freshly minted tokens at verify (CI 53247282911
        # shard16). Exact uuid shape is canonical, delegating
        # to the token_value authority (ci97609464 twin face);
        # every other jti keeps the canonical-label judgement.
        from src.common.token_value import _is_uuid_shape
        if type(jti) is not str or (
                not _is_uuid_shape(jti)
                and _canonical_label(jti, 256) != jti):
            return None
        out["jti"] = jti
    if "scopes" in payload:
        scopes = auth_scopes_or_none(payload["scopes"])
        if scopes is None:
            return None
        out["scopes"] = scopes
    for name in ("exp", "iat", "nbf"):
        if name in payload:
            epoch = session_epoch_or_none(payload[name])
            if epoch is None:
                return None
            out[name] = epoch
    # Time consistency (auth-check-d): exp before iat, nbf at/after
    # exp, and far-future iat/nbf rode as judged payloads.
    now = time.time()
    if out.get("iat", 0) > now + 300:
        return None
    if "exp" in out and "iat" in out and out["exp"] <= out["iat"]:
        return None
    if "exp" in out and "nbf" in out and out["nbf"] >= out["exp"]:
        return None
    if "iss" in payload:
        iss = auth_issuer_or_none(payload["iss"])
        if not iss:
            return None
        out["iss"] = iss
    if "aud" in payload:
        aud = payload["aud"]
        if type(aud) is str:
            label = _canonical_label(aud, 256)
            if not label:
                return None
            out["aud"] = label
        elif type(aud) in (list, tuple) and 0 < len(aud) <= 32:
            labels = []
            seen_aud = set()
            for item in aud:
                label = _canonical_label(item, 256)
                if not label:
                    return None
                # Leet aud spellings are one identity too
                # (auth-check-k): admin/4dmin rode as two
                # audiences while scopes already deduped.
                identity = _shadow_key_identity(label)
                if identity not in seen_aud:
                    seen_aud.add(identity)
                    labels.append(label)
            out["aud"] = labels
        else:
            return None
    extras = {}
    for k, v in payload.items():
        if type(k) is not str:
            return None
        if k.lower() in RESERVED_CLAIMS:
            continue
        # Padded/NFD/fullwidth/homoglyph reserved spellings
        # canonicalised in metadata and overwrote sub/type (d/e).
        if _reserved_key(k):
            return None
        extras[k] = v
    cleaned = auth_metadata_or_none(extras)
    if cleaned is None or any(k in out for k in cleaned):
        return None
    out.update(cleaned)
    return out


def auth_event_type_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 128:
        return None
    if _split_secret(value) or _reserved_identity(value) \
            or _alias_identity(value):
        return None
    return value if _EVENT_TYPE_RE.match(value) else None


def auth_count_or_none(value: Any, cap: int,
                       minimum: int = 0) -> Optional[int]:
    if type(value) is not int or type(cap) is not int \
            or type(minimum) is not int:
        return None
    if not 0 <= minimum <= cap <= 10 ** 9:
        return None
    return value if minimum <= value <= cap else None


def auth_window_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    if value < 0 or value > 366 * 86400:
        return None
    return float(value) + 0.0  # -0.0 normalises to 0.0


def auth_password_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value or len(value) > 1024 \
            or not _visible_substance(value) \
            or any(_invisible(ch) and not _is_variation_selector(ch)
                   for ch in value):
        return None
    return value


def auth_text_or_none(value: Any, cap: int) -> Optional[str]:
    if value is None:
        return None
    text = session_text_clean(value, cap)
    if not text or not _visible_substance(text) \
            or _split_secret(text) or any(
            _invisible(ch) and not _is_variation_selector(ch)
            for ch in text):
        return None
    return text


def api_key_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token API-key id, or None."""
    if type(value) is not str or len(value) > 512:
        return None
    token = value.strip()
    # ci49: dated key identifier is an id, not a credential.
    if re.fullmatch(r"key-\d{4}-\d{2}", token):
        return token
    # Minted key id shape (lhao_ + token_urlsafe(16)): judged
    # by shape, not secret scan -- random ids trip vendor
    # patterns and refuse freshly minted keys (CI 53284121021).
    if re.fullmatch(r"lhao_[A-Za-z0-9_-]{22}", token):
        return token
    if not token or len(token) > 256 or _split_secret(token) \
            or _alias_identity(token) or _reserved_identity(
                unicodedata.normalize("NFKC", token)):
        return None
    return token if _EVENT_TYPE_RE.match(token) else None


def api_key_hash_or_none(value: Any) -> Optional[str]:
    # Canonical hex digest judged by shape, not secret scan
    # (ci36): sha256 hex starting ``00`` trips a vendor-token
    # pattern, refusing ~1/256 of freshly minted keys at save.
    if type(value) is str and re.fullmatch(r"[0-9a-fA-F]{64}", value):
        return value
    # Canonical identity label: pure-punctuation / joiner-shadow
    # spellings are not a hash (auth-check-e).
    return _canonical_label(value, 256)


def _clean_metadata_value(value: Any, depth: int,
                          budget: Any = None) -> Any:
    """Deep-clean JSON-native metadata; secret keys dropped any depth.

    Returns the cleaned copy, or the _METADATA_BAD sentinel.
    Node/character budget first: a shared DAG expanded unbounded
    before the final size check (auth-check-e).
    """
    if budget is None:
        budget = [8192, 16384]
    budget[0] -= 1
    if depth > 8 or budget[0] < 0:
        return _METADATA_BAD
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else _METADATA_BAD
    if type(value) is float:
        if not math.isfinite(value) or abs(value) > 10 ** 15:
            return _METADATA_BAD
        return value + 0.0  # -0.0 normalises to 0.0
    if type(value) is str:
        budget[1] -= len(value)
        if budget[1] < 0:
            return _METADATA_BAD
        # Secret-shaped values under innocent keys and invisible/
        # noncharacter text rode into stored metadata (d).
        if len(value) > 4096 \
                or (value.strip() and not _visible_substance(value)) \
                or _split_secret(value) \
                or any(_invisible(ch)
                       and not _is_variation_selector(ch)
                       for ch in value):
            return _METADATA_BAD
        return value
    if type(value) in (list, tuple):
        if len(value) > 256:
            return _METADATA_BAD
        out = []
        for item in value:
            cleaned = _clean_metadata_value(item, depth + 1, budget)
            if cleaned is _METADATA_BAD:
                return _METADATA_BAD
            out.append(cleaned)
        return out
    if type(value) is dict:
        if len(value) > 64:
            return _METADATA_BAD
        out = {}
        seen = set()
        for k, v in value.items():
            if type(k) is not str:
                return _METADATA_BAD
            # Sensitive shadow spellings drop before label judgement
            # (a homoglyph password key is dropped, not fatal).
            if _sensitive_key(k):
                continue
            canonical = _canonical_label(k, 128, identity=False)
            if not canonical:
                return _METADATA_BAD
            # Leet shadow duplicates one identity (auth-check-k).
            identity = _shadow_key_identity(canonical)
            if canonical in out or identity in seen:
                continue
            seen.add(identity)
            cleaned = _clean_metadata_value(v, depth + 1, budget)
            if cleaned is _METADATA_BAD:
                return _METADATA_BAD
            out[canonical] = cleaned
        return out
    return _METADATA_BAD


class _MetadataBad:
    pass


_METADATA_BAD = _MetadataBad()


def api_key_metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Plain-dict metadata: bounded deep copy, secret keys dropped.

    Dict subclasses (evil hooks) and oversized/non-JSON values read
    None; the caller refuses neutrally, never echoing the input.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    cleaned = _clean_metadata_value(value, 0)
    if cleaned is _METADATA_BAD:
        return None
    try:
        if len(json.dumps(cleaned)) > 8192:
            return None
    except (TypeError, ValueError, RecursionError):
        return None
    return cleaned


def api_key_scopes_or_none(value: Any, allowed: Any,
                           *, stored: bool = False) -> Optional[List[str]]:
    """Canonical scope names, deduped; garbage reads None.

    A bare string is ONE scope on the write face; the stored face
    must be a list.  Exact enum members are judged by the caller
    (their ``value`` is passed in as a plain string).
    """
    if value is None:
        return [] if stored is True else None
    # Exact allowed set only: an evil __contains__ granted any
    # scope name (auth-check-c).
    if type(allowed) not in (set, frozenset, list, tuple) \
            or len(allowed) > 256 or any(
                _canonical_label(item, 128, allow_wildcard=True) is None
                or any(ch.isspace() for ch in item)
                for item in allowed):
        return None
    allowed_names = frozenset(
        _canonical_label(item, 128, allow_wildcard=True).lower()
        for item in allowed)
    if type(value) is str and stored is not True:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > 32:
        return None
    out: List[str] = []
    for item in value:
        label = _canonical_label(item, 128, allow_wildcard=True)
        if label is None:
            return None
        name = label.lower()
        if name not in allowed_names:
            return None
        if name not in out:
            out.append(name)
    return out


# Keycloak audit (20261229, Apache-2.0, design learned, no code
# taken): authentication flows carry an assurance level; sensitive
# applications demand step-up authentication (fresh strong factor:
# OTP / WebAuthn / passkey) instead of trusting an old session, a
# realm binds a session to one tenant, and revocation / single
# logout kills the session everywhere.  Jarvis has no owner login
# wall (localhost + approval gates), so the judgement is narrower:
# routine work rides the local session, sensitive actions need a
# fresh strong factor, critical ones (keys, spending, permission
# open-all) need a fresher one plus explicit owner confirmation.
# A password alone never satisfies step-up, a session never crosses
# Space, and garbage never proceeds.
STEP_UP_SENSITIVITIES = frozenset({"routine", "sensitive", "critical"})
STEP_UP_METHODS = frozenset({
    "local_session", "password", "otp", "webauthn", "passkey",
    "hardware_key", "recovery_code"})
STEP_UP_STRONG_METHODS = frozenset({
    "otp", "webauthn", "passkey", "hardware_key"})
STEP_UP_MAX_AGE_SECONDS = {"sensitive": 300, "critical": 120}


def judged_step_up(*, sensitivity, auth_methods, auth_age_seconds,
                   space_id, session_space_id, revoked,
                   owner_confirmed):
    if type(sensitivity) is not str \
            or sensitivity not in STEP_UP_SENSITIVITIES:
        return None
    if type(auth_methods) is not list or not 1 <= len(auth_methods) <= 8 \
            or any(type(m) is not str or m not in STEP_UP_METHODS
                   for m in auth_methods):
        return None
    if type(auth_age_seconds) not in (int, float) \
            or isinstance(auth_age_seconds, bool) \
            or not math.isfinite(auth_age_seconds) \
            or auth_age_seconds < 0:
        return None
    if type(space_id) is not str or not space_id.strip() \
            or type(session_space_id) is not str \
            or not session_space_id.strip():
        return None
    if type(revoked) is not bool or type(owner_confirmed) is not bool:
        return None
    if revoked:
        return "refuse_revoked"
    if session_space_id != space_id:
        return "refuse_cross_space"
    if sensitivity == "routine":
        return "proceed"
    strong = bool(STEP_UP_STRONG_METHODS.intersection(auth_methods))
    if not strong or auth_age_seconds > STEP_UP_MAX_AGE_SECONDS[sensitivity]:
        return "step_up_required"
    if sensitivity == "critical" and not owner_confirmed:
        return "refuse_no_owner_confirm"
    return "proceed"


def step_up_may_proceed(outcome) -> bool:
    return type(outcome) is str and outcome == "proceed"


# authentik audit (20261229, MIT core design learned, enterprise/
# directory not taken, no code copied): login is a flow of stages
# (identification, password, MFA, consent, prompt) and policies
# bound to a stage are evaluated right before it is presented; a
# policy may skip the stage (e.g. no MFA on the office network).
# Jarvis has no owner login wall, so the judgement guards the
# analogous approval/verification stages: a bound, evaluated,
# enforcing policy may skip a non-critical stage only with an
# audit record, and a critical stage (password / MFA / consent)
# additionally needs explicit owner approval -- a policy alone,
# however trusted, never silently drops a critical check, and a
# dry-run policy never skips anything.  Garbage never skips.
FLOW_STAGE_KINDS = frozenset({
    "identification", "password", "mfa", "consent", "prompt",
    "captcha", "terms"})
FLOW_STAGE_CRITICAL = frozenset({"password", "mfa", "consent"})
FLOW_POLICY_RESULTS = frozenset({"skip", "run"})
FLOW_POLICY_MODES = frozenset({"enforce", "dry_run"})


def judged_flow_stage(*, stage_kind, policy_bound, policy_evaluated,
                      policy_result, policy_mode, owner_approved,
                      audit_recorded):
    if type(stage_kind) is not str or stage_kind not in FLOW_STAGE_KINDS:
        return None
    if type(policy_bound) is not bool \
            or type(policy_evaluated) is not bool \
            or type(owner_approved) is not bool \
            or type(audit_recorded) is not bool:
        return None
    if type(policy_result) is not str \
            or policy_result not in FLOW_POLICY_RESULTS:
        return None
    if type(policy_mode) is not str \
            or policy_mode not in FLOW_POLICY_MODES:
        return None
    if not policy_bound or not policy_evaluated \
            or policy_result != "skip":
        return "run_stage"
    if policy_mode == "dry_run":
        return "run_stage_dry_run"
    if stage_kind in FLOW_STAGE_CRITICAL and not owner_approved:
        return "refuse_no_owner_approval"
    if not audit_recorded:
        return "refuse_no_audit"
    return "skip_stage"


def flow_stage_may_skip(outcome) -> bool:
    return type(outcome) is str and outcome == "skip_stage"
