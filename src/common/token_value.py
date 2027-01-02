"""Token shape judgement (token check B 2026-12-26).

Single authority for JWT/bearer/revocation/pairing shapes.
Expiry verdicts stay with ``src.common.expiry`` (TS core);
signature verification stays with PyJWT.  This module only
judges shapes so garbage can neither mint a malformed token,
ride a signed payload into substring authorization checks,
crash revocation, nor pollute the revocation store.

Write faces raise ValueError; stored/signed faces clean
garbage to empty/None fail-closed (a bare-string
``permissions="admin"`` reads ``[]``, never its characters
and never a substring-matchable string).
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import int_in_range_or_raise

import binascii
import json
import math
import unicodedata
from typing import Any, Dict, List, Optional

from src.company_space.roles import parse_space_role
from src.common.policy_value import is_variation_selector
from src.common.policy_value import TV_KEYS
from src.common.policy_value import is_noncharacter
from src.common.policy_value import NEWLINE_TAB_CR_CHARS
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_token_space = _failure_space_or_none
judged_token_method = _failure_method_or_none

MAX_TOKEN_CHARS = 16384
MAX_SUBJECT_CHARS = 256
MAX_CLAIM_ITEMS = 64
MAX_CLAIM_CHARS = 128
MAX_METADATA_BYTES = 8192
MAX_METADATA_KEY_CHARS = 64
MAX_JTI_CHARS = 256
MAX_LEEWAY_SECONDS = 300
TOKEN_ALGORITHMS = ("RS256", "RS512", "HS256", "HS512")
REVOCATION_KINDS = ("access", "refresh")
# A revocation row never needs to outlive the longest token
# by much; cap forged/garbage expiries so the store cannot
# be filled with permanent rows.
MAX_REVOCATION_HORIZON_SECONDS = 366 * 24 * 3600


_SECRET_CACHE: Dict[str, bool] = {}
_SENSITIVE_KEY_CACHE: Dict[str, bool] = {}
_FILLER_CACHE: Any = None


def _secret_shaped(text: str) -> bool:
    # Bounded memo: DAG metadata re-judges the same strings
    # thousands of times (jwt-check-c timing gate).
    if len(text) <= 256 and text in _SECRET_CACHE:
        return _SECRET_CACHE[text]
    result = _secret_shaped_uncached(text)
    if len(text) <= 256:
        if len(_SECRET_CACHE) >= 512:
            _SECRET_CACHE.clear()
        _SECRET_CACHE[text] = result
    return result


def _secret_shaped_uncached(text: str) -> bool:
    from src.common.distill_value import secret_shaped
    from src.common.redaction import contains_secret
    # QP/entity/percent/split spellings are the same secret
    # (token-check-l: "=73k-..." / "sk&#45;..." rode metadata,
    # params and judged JWT payloads); judgement delegates to
    # the distill authority, no second decoder here.
    if secret_shaped(text):
        return True
    # Whitespace/invisible inserts must not split a secret past
    # the exact scan ("sk-<NBSP>..." rode subject/metadata/params,
    # token-check-i; same compact rule as provider/model checks).
    compact = "".join(
        ch for ch in text
        if not ch.isspace() and unicodedata.category(ch) != "Zs"
        and ch != "\u034f" and not _is_variation_selector(ch)
        and not _is_noncharacter(ch)
        and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES)
    return compact != text and contains_secret(compact)


def _pii_shaped(text: str, *, bare_email: bool = False) -> bool:
    # Labelled PII (身份证号:/手机号:/voter id:) rode subject,
    # claims, metadata and params while dataset/job/retention
    # faces already refused it (token-check-m); judgement
    # delegates to the redaction PII authority.
    from src.common.redaction import pii_violations
    violations = pii_violations(text)
    # A bare email is a judged subject identity (token-check-l),
    # not labelled PII riding a label.
    if bare_email is True and violations == ["邮箱"] \
            and " " not in text and "@" in text:
        return False
    return bool(violations)


_is_variation_selector = is_variation_selector  # sole authority (ci-other-cluster-a18)


_is_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


def _invisible(ch: str, *, display: bool = False) -> bool:
    # CGJ / variation selectors / tag chars / noncharacters split
    # the same visual identity into shadow spellings (jwt-check-c,
    # same rule as auth-check-d).  Display text (user_agent) keeps
    # emoji variation selectors; identity faces refuse them.
    if ch in JOINER_CHARS:  # ZWNJ/ZWJ: names, emoji
        return False
    # Filler glyphs (Hangul/Braille blank, object replacement,
    # Khmer filler) are invisible shadow spellings in identity
    # and text alike (token-check-l; principal filler set).
    global _FILLER_CACHE
    if _FILLER_CACHE is None:
        from src.common.principal_names import _INVISIBLE_FILLERS
        _FILLER_CACHE = _INVISIBLE_FILLERS
    if ch in _FILLER_CACHE:
        return True
    if ch == "\u034f" or "\U000e0000" <= ch <= "\U000e007f" \
            or _is_noncharacter(ch):
        return True
    if _is_variation_selector(ch):
        return display is not True
    return unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES


def _canonical_text(value: str) -> str:
    # NFKC + Zs folding: NFD/NFC, NBSP and compatibility
    # (fullwidth/math-bold) spellings are one identity, never a
    # second subject/claim/key beside the judged one
    # (jwt-check-e; principal-check-j rule).
    return unicodedata.normalize("NFKC", "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in value)).strip()


def _shadow_key(text: str) -> str:
    """Judgement spelling of a key/label (principal authority)."""
    from src.common.principal_names import shadow_fold_text
    return shadow_fold_text(text).strip()


def _reserved_identity(text: str) -> bool:
    squashed = "".join(_shadow_key(text).split())
    if squashed in _RESERVED_IDENTITIES or squashed.startswith(
            ("role:", "principal:", "subject:", "login:", "chief:",
             "guest:", "viewer:", "assistant:")):
        return True
    # Leet reserved spelling (nu11 / n0ne / undef1ned /
    # gl0bal_legacy) posed as a subject/jti beside the missing
    # sentinel while auth/credential faces refuse it
    # (auth-check-k); judgement delegates to the retention
    # shadow authority, no second table.
    from src.common.retention_value import shadow_word
    reserved = {shadow_word(word) for word in _RESERVED_IDENTITIES}
    return bool({shadow_word(squashed),
                 shadow_word(squashed.replace("1", "i"))} & reserved)


def _qp_identity(text: str) -> bool:
    """Quoted-printable identity spelling (``alice=20bob``)."""
    import re
    return bool(re.search(r"=[0-9A-Fa-f]{2}", text))


def _single_line(value: Any, cap: int,
                 *, display: bool = False) -> Optional[str]:
    # Exact str only: an evil subclass strip() must not turn a
    # benign label into a secret-shaped subject/claim.
    if type(value) is not str or type(cap) is not int \
            or not 1 <= cap <= 100000 or len(value) > cap + 64:
        return None
    text = _canonical_text(value)
    if not text or len(text) > cap or _secret_shaped(text) \
            or _pii_shaped(text, bare_email=True):
        return None
    if any(_invisible(ch, display=display) for ch in text):
        return None
    # Homoglyph inside an ASCII word ("аdmin") is a shadow
    # identity beside the judged label (jwt-check-e; judgement
    # delegates the path/principal authority, pure-script and
    # café names keep).
    from src.common.path_value import mixed_homoglyph
    if mixed_homoglyph(text):
        return None
    if display is not True:
        # Entity/injection/variant/QP spellings pose beside the
        # bare identity (token-check-l: alice&ampbob / alice;bob /
        # alice。bob / alice=20bob / «null» rode as subjects and
        # claims).  Shape judgement delegates to the principal
        # authority; single-token injection/variant/QP shapes
        # refuse, prose ("Doe, Jane"), URLs and AT&T/café keep.
        from src.common.principal_names import (
            identity_shape_refused, overlay_mark_refused)
        from src.common.catalog_value import _encoded_variant_refused
        if identity_shape_refused(text) or identity_shape_refused(value) \
                or overlay_mark_refused(text) \
                or _encoded_variant_refused(text) \
                or _encoded_variant_refused(value):
            return None
        # Wrapped/trailing-variant spellings ([alice] / «alice» /
        # alice•) and namespace synonyms (subject:/agent:/human•/
        # session:) pose beside the bare identity (token-check-m;
        # auth/session-check-o rule).  read:docs / role:admin /
        # svc.* / * keep.
        if " " not in text and "://" not in text and (
                text[0] in "([{<\u00ab\u300c\u300e\u3010\u3008\u300a"
                or text[-1] in ")]}>\u00bb\u300d\u300f\u3011\u3009\u300b"
                or text[-1] in "\u2022\u2982\u2e31\u0589\u0964\u2237"
                or _shadow_key(text).startswith((
                    "subject:", "login:", "chief:", "guest:",
                    "viewer:", "assistant:", "principal:",
                    "agent:", "human:", "session:",
                    "agent\u2022", "human\u2022", "subject\u2022"))):
            return None
        if " " not in text and "://" not in text and (
                any(ch in text for ch in ";|,?#")
                or any(ch in text for ch in
                       "。｡‐‑‒–—―·・．∶꞉⁄∕⧸⧵╱∖˸ˍ᛫܁‧")
                or _qp_identity(text)):
            return None
    # Pure combining marks / joiners are an invisible identity.
    if not any(unicodedata.category(ch)[0] in "LNP" for ch in text):
        return None
    return text


def subject_or_none(value: Any) -> Optional[str]:
    """Token subject: bounded single line, never str()-ified.

    Reserved placeholders (null/none/role:/principal: in any
    spelling) are never a subject beside the missing-owner
    sentinel (jwt-check-e; principal-check-j rule).

    ``human:<name>`` is the canonical identity id minted by
    the console-token script and login path (payload.sub ==
    ident.id), not a namespace shadow beside the bare name:
    the exact lowercase prefix with a judged remainder keeps
    on this face only.  Claims still refuse it, and shadow
    spellings (human\u2022alice, fullwidth colon, agent:/
    session:) still refuse everywhere (ci45)."""
    if type(value) is str and value.strip().startswith("human:"):
        rest = value.strip()[len("human:"):]
        judged = _single_line(rest, MAX_SUBJECT_CHARS - 6)
        if judged is None or judged != rest or " " in rest \
                or _reserved_identity(judged):
            return None
        return "human:" + judged
    text = _single_line(value, MAX_SUBJECT_CHARS)
    return None if text is None or _reserved_identity(text) else text


def _is_uuid_shape(value: Any) -> bool:
    # Minted jti is uuid4; the secret/PII battery randomly refuses
    # ~0.5% of UUIDs, killing freshly minted tokens (CI AUTH 401s).
    import re

    return type(value) is str and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}"
        r"-[0-9a-f]{12}", value) is not None


def jti_or_none(value: Any) -> Optional[str]:
    if _is_uuid_shape(value):
        return value
    text = _single_line(value, MAX_JTI_CHARS)
    return None if text is None or _reserved_identity(text) else text


def optional_label_or_none(value: Any, cap: int,
                           *, display: bool = False) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return None
    return _single_line(value, cap, display=display)


_BEARER_TOKEN_CHARS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    "0123456789-._~+/")


def _edge_control(value: str) -> bool:
    # strip() must not launder CRLF/NUL edges into a valid token:
    # control/format chars anywhere in the raw value refuse it
    # (plain space/tab OWS around the value stays accepted).
    return any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
               and ch != "\t" for ch in value)


def bearer_token_or_none(value: Any) -> Optional[str]:
    """``Bearer <token>`` header judgement.

    Exactly one RFC 6750 b64token within cap; embedded
    spaces/newlines, commas/quotes/non-ASCII garbage or a
    hundred-kilobyte header read None (the caller then tries
    the next header / 401s).  Garbage like ``Bearer !!!`` in
    the private header previously counted as well-formed and
    shadowed a valid token in the next header (bearer-check-b).
    """
    if type(value) is not str or len(value) > MAX_TOKEN_CHARS + 16 \
            or _edge_control(value):
        return None
    scheme, sep, token = value.strip().partition(" ")
    if not sep or scheme.lower() != "bearer":
        return None
    token = token.strip()
    if not token or len(token) > MAX_TOKEN_CHARS:
        return None
    body = token.rstrip("=")
    # b64 padding is at most two chars; a hundred "=" rode as a
    # well-formed token and shadowed the next header.
    if not body or len(token) - len(body) > 2 \
            or any(ch not in _BEARER_TOKEN_CHARS for ch in body):
        return None
    # Punctuation-only ("..", "-._~") is charset-valid but no
    # credential; it shadowed a valid token in the next header
    # exactly like "!!!" did (bearer-check-d).
    if not any(ch.isalnum() for ch in body):
        return None
    return token


def token_text_or_none(value: Any) -> Optional[str]:
    """A presented JWT: bounded whitespace-free string."""
    if type(value) is not str or len(value) > MAX_TOKEN_CHARS + 16 \
            or _edge_control(value):
        return None
    token = value.strip()
    if not token or len(token) > MAX_TOKEN_CHARS:
        return None
    # CGJ/variation-selector/noncharacter inserts split one
    # presented token into shadow spellings (token-check-i).
    if any(ch.isspace() or _invisible(ch) for ch in token):
        return None
    return token


#: A configured shared secret (metrics scrape token etc.) shorter
#: than this is not a secret at all; bearer-check found a 1-char
#: JARVIS_METRICS_TOKEN authorizing scrapes.
MIN_SHARED_SECRET_CHARS = 16


def shared_secret_or_none(value: Any,
                          min_chars: int = MIN_SHARED_SECRET_CHARS
                          ) -> Optional[str]:
    """Configured/presented shared secret: exact bounded text,
    no whitespace/control, at least ``min_chars``.  Containers
    and evil subclasses read None, never crash or str()-ify."""
    if type(min_chars) is not int:
        return None
    token = token_text_or_none(value)
    if token is None or len(token) < max(
            min_chars, MIN_SHARED_SECRET_CHARS):
        return None
    # Length is not entropy (jwt-check-b HS rule, same authority):
    # "a"*16 / "changeme"*2 met the 16-char floor and authorized
    # metrics scrapes with a guessable secret (bearer-check-b).
    if _placeholder_secret(token):
        return None
    return token


_WEAK_SECRET_WORDS = (
    "changeme", "password", "letmein", "qwerty", "123456",
    "secret", "admin", "default", "placeholder", "replace-me",
    "your-secret", "welcome", "iloveyou", "sunshine", "monkey",
    "dragon", "football", "princess", "superman", "whatever",
    "freedom", "computer", "shadow", "master", "killer",
    "jordan", "michael", "starwars", "hello", "login",
    "guest", "jarvis",
    # Top common passwords padded with digits met the floor
    # ("baseball12345678" / "pokemon123456789" / season+year
    # "summer2024abcdxx" passed, bearer-check-h).
    "baseball", "soccer", "hockey", "charlie", "thomas",
    "jessica", "pepper", "ginger", "marlboro", "diamond",
    "pokemon", "naruto", "summer", "winter", "spring",
    "autumn",
    # Top common passwords met the new-passphrase floor
    # ("trustno1" / "donald123" / "qazwsx123", secret-check-j).
    "trustno", "donald", "qazwsx")


def _placeholder_secret(token: str) -> bool:
    raw = token.encode("utf-8", "ignore")
    # Two exact tilings of any period are a placeholder
    # ("0123456789abcdef" twice met the HS256 floor, jwt-check-c;
    # a 39-char unit twice passed the old period<=32 cap,
    # bearer-check-e); a random secret tiling exactly is
    # negligible.  Smallest period via the doubled-string find
    # keeps this O(n) at the token cap.
    period = (raw + raw).find(raw, 1) if raw else -1
    if len(set(raw)) <= 4 or (0 < period <= len(raw) // 2):
        return True
    # Invisible/whitespace inserts must not break a keyboard run
    # or weak word past the placeholder judgement (HS face).
    # Homoglyph/fullwidth/math-bold spellings are the same weak
    # word ("pаssword..." with a Cyrillic а, fullwidth password
    # + digits passed the floor, bearer-check-g): judge on the
    # principal shadow-fold spelling, no second fold table here.
    lowered = "".join(
        ch for ch in _shadow_key(token)
        if not ch.isspace() and unicodedata.category(ch) != "Zs"
        and ch != "\u034f" and not _is_variation_selector(ch)
        and not _is_noncharacter(ch)
        and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES)
    # Separators must not break a run either ("qwerty-uiop-asdf"
    # passed the floor, bearer-check-e): judge runs and weak
    # words on the separator-free spelling too.
    squashed = "".join(ch for ch in lowered if ch not in "-._~")
    # Shifted digit row is the same keyboard walk ("!QAZ@WSX..."
    # passed, bearer-check-g): unshift for the run judgement.
    run_spelling = squashed.translate(str.maketrans(
        {"!": "1", "@": "2", "#": "3", "$": "4", "%": "5",
         "^": "6", "&": "7", "*": "8", "(": "9", ")": "0"}))
    for seq, window in (("0123456789", 12),
                        ("0123456789abcdef", 12),
                        ("abcdefghijklmnopqrstuvwxyz", 12),
                        ("qwertyuiop", 10), ("asdfghjkl", 9),
                        ("zxcvbnm", 7),
                        ("1qaz2wsx3edc4rfv5tgb6yhn7ujm", 12),
                        ("qazwsxedcrfvtgbyhnujm", 12),
                        # Numpad / diagonal walks and skip-letter
                        # sequences are the same placeholder
                        # ("7418529637418529" / "1qazxsw23edcvfr4"
                        # / "acegikmoqsuwy135" passed,
                        # bearer-check-h).
                        ("741852963", 9), ("147258369", 9),
                        ("789456123", 9), ("123654789", 9),
                        ("1qazxsw23edcvfr45tgb", 12),
                        ("zaq1xsw2cde3vfr4bgt5", 12),
                        ("acegikmoqsuwy", 10),
                        ("bdfhjlnprtvxz", 10)):
        # Reversed runs are the same placeholder
        # ("zyxwvutsrqponmlk" / "9876543210987654" /
        # "poiuytrewq..." passed, bearer-check-g).
        for spelling in (seq, seq[::-1]):
            doubled = spelling * 3
            if len(run_spelling) >= 12 and run_spelling in doubled:
                return True
            # A long keyboard/alphabet run anywhere dominates
            # entropy ("qwertyuiopasdfghjkl..." is not random).
            if any(doubled[i:i + window] in run_spelling
                   for i in range(len(doubled) - window + 1)):
                return True
    # A weak word repeated / padded to length is still the weak
    # word; a random secret merely containing one once is not
    # refused unless the word dominates the value.  Leet +
    # separators hid repeats ("p@ssw0rd-p@ssw0rd-x",
    # bearer-check-e): count on the un-leet squashed spelling.
    unleet = squashed.translate(
        str.maketrans({"@": "a", "0": "o", "1": "i", "3": "e",
                       "$": "s", "5": "s", "7": "t"}))
    words = tuple(word.replace("-", "") for word in _WEAK_SECRET_WORDS)
    # A reversed weak word is the same weak word
    # ("drowssap12345678" passed, bearer-check-g).
    spellings = words + tuple(word[::-1] for word in words)
    if any(unleet.count(word) >= 2
           or (word in unleet
               and len(word) * 2 >= len(unleet))
           for word in spellings):
        return True
    # Weak word framed by junk/digits met the floor
    # ("xxxpassword1234567", "2024password2024x",
    # bearer-check-e): the letters-only core (raw and un-leet)
    # containing a weak word with at most a short frame is
    # still the weak word.
    for core in ("".join(ch for ch in lowered if ch.isalpha()),
                 "".join(ch for ch in unleet if ch.isalpha())):
        if any(word in core and len(core) <= len(word) + 4
               for word in spellings if word.isalpha()):
            return True
    # Weak word + year is the classic padded password even with
    # a junk tail ("summer2024abcdxx" passed, bearer-check-h);
    # a long passphrase merely mentioning a season keeps.
    if len(squashed) <= 24 and any(
            word + year in squashed or year + word in squashed
            for word in spellings if word.isalpha()
            for year in (str(y) for y in range(1970, 2040))):
        return True
    return False


_IDENTITY_NAMESPACES = (
    "subject:", "login:", "chief:", "guest:", "viewer:",
    "assistant:", "principal:", "agent:", "human:", "session:")


def _scope_label(item: Any) -> Optional[str]:
    """Claim label: bounded label, or exact resource:action
    scope (read:docs / role:admin). Identity namespaces
    (subject:alice / agent:alice) are identities, never
    scopes, and refuse on both claim faces
    (token-check-m); the scope fallback previously
    re-admitted every one _single_line had refused."""
    label = _single_line(item, MAX_CLAIM_CHARS)
    if label is None and type(item) is str:
        import re as _re_scope
        if _re_scope.fullmatch(
                r"[a-z][a-z0-9_-]{0,31}:[a-z][a-z0-9_-]{0,31}",
                item):
            # Identity namespace + action verb is a scope
            # (agent:invoke, sec05), not an identity posing as
            # a claim (agent:alice still refuses, token-check-m).
            suffix = item.split(":", 1)[1]
            if not item.startswith(_IDENTITY_NAMESPACES) or suffix in (
                    "invoke", "read", "write", "admin", "manage",
                    "execute", "run", "create", "delete", "update",
                    "list", "view", "use", "call"):
                label = item
    return label


def claim_list_or_raise(value: Any, name: str) -> List[str]:
    """Mint face: scopes/roles/permissions must be a real list
    of bounded labels.  A bare string is refused, never split
    into characters and never substring-matched downstream."""
    if value is None:
        return []
    judged_name = name if type(name) is str and len(name) <= 64 \
        and _single_line(name, 64) == name else "claim"
    name = judged_name
    if type(value) not in (list, tuple):
        raise ValueError(f"{name} must be a list of strings")
    if len(value) > MAX_CLAIM_ITEMS:
        raise ValueError(f"{name} has too many entries")
    out: List[str] = []
    for item in value:
        label = _scope_label(item)
        if label is None:
            raise ValueError(f"{name} entries must be bounded labels")
        if label not in out:
            out.append(label)
    return out


def claim_list_clean(value: Any) -> List[str]:
    """Signed/stored face: only valid list entries survive."""
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    # Garbage prefix must not hide true claims past the raw cap
    # (token-check-l): bounded wide scan, collect judged only.
    for item in value[:100000]:
        if len(out) >= MAX_CLAIM_ITEMS:
            break
        label = _scope_label(item)
        if label and label not in out:
            out.append(label)
    return out


def _metadata_text_ok(value: str) -> bool:
    # Length first: the secret scan is superlinear on a single
    # huge token (20k chars took seconds), so never scan first.
    if len(value) > MAX_METADATA_BYTES:
        return False
    if any(ch not in NEWLINE_TAB_CR_CHARS
           and _invisible(ch, display=True) for ch in value):
        return False
    # Minted access_jti rides metadata (create_token_pair): the
    # secret/PII battery randomly refuses ~0.4% of UUIDs (digit runs
    # read as phone/bank-card), killing refresh minting and dropping
    # access_jti on decode -- same exemption jti_or_none already has.
    # Exact lowercase uuid shape only; a real phone/card cannot
    # spell itself that way.
    if _is_uuid_shape(value):
        return True
    return not _secret_shaped(value) and not _pii_shaped(value)


_SENSITIVE_METADATA_PARTS = (
    "secret", "password", "passwd", "api_key", "apikey",
    "credential", "private_key", "access_token", "refresh_token",
    "authorization", "signing_key", "signingkey", "master_key",
    "masterkey", "encryption_key", "encryptionkey")
# Segment-exact sensitive names (jwt-check-c, auth-check-d rule):
# cookie/bearer/otp/auth/x-api-key rode verbatim; "author" stays.
_SENSITIVE_METADATA_SEGMENTS = frozenset({
    "cookie", "bearer", "otp", "totp", "mfa", "pwd", "auth",
    "session", "private"})


def _sensitive_metadata_key(key: str) -> bool:
    if len(key) <= 128 and key in _SENSITIVE_KEY_CACHE:
        return _SENSITIVE_KEY_CACHE[key]
    result = _sensitive_metadata_key_uncached(key)
    if len(key) <= 128:
        if len(_SENSITIVE_KEY_CACHE) >= 512:
            _SENSITIVE_KEY_CACHE.clear()
        _SENSITIVE_KEY_CACHE[key] = result
    return result


def _sensitive_metadata_key_uncached(key: str) -> bool:
    # Descriptive compound names carry no credential value and
    # stay exempt before any wider delegation (ci31 rule below).
    _segments = [seg for seg in
                 key.replace("-", " ").replace("_", " ").split()
                 if seg]
    _camel = []
    for seg in _segments:
        start = 0
        for i in range(1, len(seg)):
            if seg[i].isupper() and not seg[i - 1].isupper():
                _camel.append(seg[start:i].lower())
                start = i
        _camel.append(seg[start:].lower())
    if _camel in (["auth", "method"], ["auth", "type"],
                  ["auth", "source"], ["auth", "status"],
                  ["auth", "provider"], ["session", "status"]):
        return False
    # Synonym/encoded sensitive names (database_url /
    # connection_string / dsn / jwt / &#97;pi_key / =61pi_key)
    # are the same secret field (token-check-l); judgement
    # delegates to the tracing/event authority, no second table.
    from src.common.tracing_value import sensitive_key
    if sensitive_key(key):
        return True
    # Shadow spellings are the same sensitive name: fullwidth /
    # homoglyph "ｐａｓｓｗｏｒｄ" leaked verbatim (jwt-check-e;
    # credential-check-e rule, fold delegates principal_names).
    key = _shadow_key(key)
    lowered = key.lower().replace("-", "_")
    # Separator shadow spellings ("api key", "signing key") are
    # the same sensitive name (token-check-i).
    compact = lowered.replace("_", "").replace(" ", "")
    if _secret_shaped(key) or any(
            part in lowered or part.replace("_", "") in compact
            for part in _SENSITIVE_METADATA_PARTS):
        return True
    segments = [seg for seg in
                key.replace("-", " ").replace("_", " ").split()
                if seg]
    # CamelCase segments too: "sessionId" / "authToken".
    camel = []
    for seg in segments:
        start = 0
        for i in range(1, len(seg)):
            if seg[i].isupper() and not seg[i - 1].isupper():
                camel.append(seg[start:i].lower())
                start = i
        camel.append(seg[start:].lower())
    # Descriptive compound names carry no credential value:
    # the gateway mints metadata {"auth_method": "password"}
    # on every login, and the bare-segment rule killed all
    # token issuance (ci31).  Only an exact descriptive
    # suffix is exempt; auth_token/session_id stay sensitive.
    if camel in (["auth", "method"], ["auth", "type"],
                 ["auth", "source"], ["auth", "status"],
                 ["auth", "provider"], ["session", "status"]):
        return False
    return any(seg in _SENSITIVE_METADATA_SEGMENTS for seg in camel)


def _canonical_metadata_key(key: Any) -> Optional[str]:
    if type(key) is not str or len(key) > MAX_METADATA_KEY_CHARS + 16:
        return None
    canonical = _canonical_text(key)
    if not canonical or len(canonical) > MAX_METADATA_KEY_CHARS \
            or any(_invisible(ch) for ch in canonical):
        return None
    # Encoded/QP/variant key spellings pose beside the exact key
    # (token-check-l: n&#97;me beside name, =61pi_key); shape
    # judgement delegates to the principal authority.
    from src.common.principal_names import identity_shape_refused
    from src.common.catalog_value import _encoded_variant_refused
    if identity_shape_refused(canonical) \
            or identity_shape_refused(key) or _qp_identity(canonical) \
            or _encoded_variant_refused(canonical) \
            or canonical[0] in "([{<\u00ab\u300c\u300e\u3010" \
            or canonical[-1] in ")]}>\u00bb\u300d\u300f\u3011" \
            or any(ch in canonical for ch in
                   "。｡‐‑‒–—―·・．∶꞉⁄∕⧸⧵╱∖˸ˍ᛫܁‧"
                   "\u2022\u2982\u2e31\u0589\u0964\u2237"):
        return None
    return canonical


def _json_native(value: Any, depth: int = 0,
                 budget: Any = None) -> bool:
    # Shared node budget: a shared DAG previously expanded
    # exponentially before the encoded-size check (jwt-check-c).
    if budget is None:
        budget = [2000, 16384]
    budget[0] -= 1
    if depth > 8 or budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is str:
        if len(value) > MAX_METADATA_BYTES:
            return False
        budget[1] -= len(value)
        return budget[1] >= 0 and _metadata_text_ok(value)
    if type(value) is int:
        return abs(value) <= 10 ** 18
    if type(value) is float:
        return math.isfinite(value)
    if type(value) in (list, tuple):
        return len(value) <= 256 and all(
            _json_native(item, depth + 1, budget) for item in value)
    if type(value) is dict:
        if len(value) > 256:
            return False
        seen = set()
        for key, item in value.items():
            canonical = _canonical_metadata_key(key)
            if canonical is None or _shadow_key(canonical) in seen \
                    or _sensitive_metadata_key(canonical) \
                    or not _json_native(item, depth + 1, budget):
                return False
            seen.add(_shadow_key(canonical))
        return True
    return False


def _metadata_clean_obj(value: Any, depth: int = 0,
                        budget: Any = None) -> Any:
    """Signed/stored metadata: drop secret entries, keep the rest.

    Returning {} for any secret entry would also drop the
    ``kind`` claim refresh relies on; dropping only the secret
    entries keeps the token usable and the secret out.
    Canonical keys, first-wins on normalised duplicates, shared
    node budget against DAG expansion (jwt-check-c).
    """
    if budget is None:
        budget = [2000, 16384]
    budget[0] -= 1
    if depth > 8 or budget[0] < 0:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is str:
        if len(value) > MAX_METADATA_BYTES:
            return None
        budget[1] -= len(value)
        return value if budget[1] >= 0 \
            and _metadata_text_ok(value) else None
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is float:
        # -0.0 is a second zero spelling (jwt-check-e).
        return (0.0 if value == 0 else value) \
            if math.isfinite(value) else None
    if type(value) in (list, tuple):
        if len(value) > 256:
            return None
        return [_metadata_clean_obj(item, depth + 1, budget)
                for item in value]
    if type(value) is dict:
        out: Dict[str, Any] = {}
        seen_shadow = set()
        # Garbage/sensitive prefix must not hide true rows past
        # the raw cap (token-check-l): bounded wide scan,
        # collect judged entries to the cap only.
        for key, item in list(value.items())[:100000]:
            if len(out) >= 256:
                break
            canonical = _canonical_metadata_key(key)
            if canonical is None or _shadow_key(canonical) in seen_shadow \
                    or _sensitive_metadata_key(canonical):
                continue
            seen_shadow.add(_shadow_key(canonical))
            cleaned_item = _metadata_clean_obj(
                item, depth + 1, budget)
            if cleaned_item is None and item is not None:
                continue
            out[canonical] = cleaned_item
        return out
    return None


def metadata_or_raise(value: Any) -> Dict[str, Any]:
    if value is None:
        return {}
    if type(value) is not dict or not _json_native(value):
        raise ValueError("metadata must be a bounded JSON object")
    try:
        encoded = json.dumps(value, ensure_ascii=False,
                             allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("metadata must be JSON serialisable") from exc
    if len(encoded) > MAX_METADATA_BYTES:
        raise ValueError("metadata is too large")
    # Judged snapshot, not a shallow alias: mutating the nested
    # input afterwards must not rewrite the minted metadata.
    cleaned = _metadata_clean_obj(value)
    if not isinstance(cleaned, dict):
        raise ValueError("metadata must be a bounded JSON object")
    return cleaned


def metadata_clean(value: Any) -> Dict[str, Any]:
    if type(value) is not dict:
        return {}
    cleaned = _metadata_clean_obj(value)
    if not isinstance(cleaned, dict):
        return {}
    try:
        encoded = json.dumps(cleaned, ensure_ascii=False,
                             allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        return {}
    return cleaned if len(encoded) <= MAX_METADATA_BYTES else {}


def _decoded_vocab(value: Any) -> Optional[str]:
    """Encoded vocabulary spelling reads the true word
    (token-check-l); padding still refuses, decoding delegates
    to the protocol authority."""
    if type(value) is not str or len(value) > 64 \
            or value != value.strip():
        return None
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(value)
    return decoded if decoded == decoded.strip() else None


def _vocab_or_none(value: Any, vocab: Any) -> Optional[str]:
    """Wrapped/leet vocabulary reads the true word
    (token-check-m: [access] / acc355 / [HS256] / H5256 read
    unknown while auth/session faces fold them); shadow
    spelling delegates to the retention authority, garbage
    still reads None."""
    decoded = _decoded_vocab(value)
    if decoded is None or len(decoded) > 32:
        return None
    for word in vocab:
        if decoded == word or decoded.upper() == word \
                or decoded.lower() == word:
            return word
    from src.common.retention_value import shadow_word
    shadow = shadow_word(decoded)
    for word in vocab:
        if shadow and shadow == shadow_word(word):
            return word
    return None


def algorithm_or_raise(value: Any) -> str:
    if type(value) is not str:
        raise ValueError("token algorithm must be a string")
    algorithm = _vocab_or_none(value, TOKEN_ALGORITHMS)
    if algorithm is None:
        # Never echo the presented value: it may be secret-shaped
        # or a hundred kilobytes into logs/exceptions.
        raise ValueError("unsupported token algorithm")
    return algorithm


def ttl_or_raise(value: Any, name: str) -> int:
    judged_name = name if type(name) is str and len(name) <= 64 \
        and _single_line(name, 64) == name else "ttl"
    if type(value) not in (int, float):
        raise ValueError(f"{judged_name} must be a number of seconds")
    # Range before float(): a giant int overflows float() bare.
    if value < 1 or value > MAX_REVOCATION_HORIZON_SECONDS \
            or (type(value) is float and not math.isfinite(value)):
        raise ValueError(f"{judged_name} out of range")
    return int(value)


def leeway_or_raise(value: Any) -> int:
    if type(value) not in (int, float):
        raise ValueError("leeway must be a number of seconds")
    if value < 0 or value > MAX_LEEWAY_SECONDS \
            or (type(value) is float and not math.isfinite(value)):
        raise ValueError("leeway out of range")
    return int(value)


def issuer_or_raise(value: Any) -> str:
    issuer = _single_line(value, MAX_CLAIM_CHARS)
    if issuer is None or _reserved_identity(issuer):
        raise ValueError("issuer must be a bounded label")
    return issuer


def audience_or_raise(value: Any) -> Any:
    if type(value) in (list, tuple):
        audience = claim_list_or_raise(list(value), "audience")
        if not audience:
            raise ValueError("audience must not be empty")
        return audience
    audience = _single_line(value, MAX_CLAIM_CHARS)
    if audience is None or _reserved_identity(audience):
        raise ValueError("audience must be a bounded label")
    return audience


def revocation_kind_or_raise(value: Any) -> str:
    kind = _vocab_or_none(value, REVOCATION_KINDS)
    if kind is None:
        raise ValueError("revocation kind must be access or refresh")
    return kind


def revocation_expiry(value: Any, *, now: float,
                      fallback_seconds: float = 3600.0) -> float:
    """Revocation row expiry: garbage/NaN/inf never crashes
    and never silently un-revokes; it falls back to a
    conservative horizon, capped so rows cannot be made
    permanent by a forged far-future exp."""
    judged_now = float(now) if type(now) in (int, float) \
        and 0 <= now <= 253402300799 \
        and (type(now) is int or math.isfinite(now)) else 0.0
    judged_fallback = float(fallback_seconds) \
        if type(fallback_seconds) in (int, float) \
        and 0 <= fallback_seconds <= MAX_REVOCATION_HORIZON_SECONDS \
        and (type(fallback_seconds) is int
             or math.isfinite(fallback_seconds)) else 3600.0
    now, fallback_seconds = judged_now, judged_fallback
    horizon = now + MAX_REVOCATION_HORIZON_SECONDS
    if type(value) not in (int, float):
        return min(now + fallback_seconds, horizon)
    try:
        expiry = float(value)
    except (TypeError, ValueError, OverflowError):
        return min(now + fallback_seconds, horizon)
    if not math.isfinite(expiry):
        return min(now + fallback_seconds, horizon)
    return min(expiry, horizon)


def attempts_or_max(value: Any, maximum: int) -> int:
    """Stored pairing attempts: garbage reads as exhausted
    (fail-closed), never crashes the claim path."""
    if type(maximum) is not int or not 0 <= maximum <= 1000000:
        return 1000000
    if type(value) not in (int, float):
        return maximum
    if value < 0 or value > maximum \
            or (type(value) is float and not math.isfinite(value)):
        return maximum if value != value or value < 0 \
            or (type(value) is float
                and not math.isfinite(value)) else maximum
    return min(int(value), maximum)


def hash_hex_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) != 64:
        return None
    text = value.lower()
    if len(text) != 64 or any(ch not in "0123456789abcdef"
                              for ch in text):
        return None
    return text


_INVITE_ROW_FIELDS = ("principal", "role", "created_by", "created_at",
                      "expires_at", "used", "used_at")


def invite_role_or_raise(value: Any) -> str:
    # Invite-check-e: delegate to the Space-role authority.
    # Exact-text judgement refused " Owner "/OWNER/fullwidth
    # spellings every other role surface folds, so the same
    # role was a second, rejected identity only here.
    # parse_space_role keeps exact-str (evil-eq hooks never run).
    role = parse_space_role(value)
    if role is None:
        raise ValueError("invite role must be a known role")
    return role


def invite_ttl_days_or_raise(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("invite ttl_days must be an integer")
    if value < 1 or value > 90:
        raise ValueError("invite ttl_days must be 1..90")
    return value


def invite_row_clean(value: Any) -> Optional[Dict[str, Any]]:
    """Stored invite row: whitelist fields, garbage fails closed.

    Extra fields (token/approval_id/nested) never ride back out;
    a non-bool ``used`` is ambiguous and reads invalid (None),
    never valid.  Principal/role/creator must judge clean.
    """
    if type(value) is not dict:
        return None
    # Invite-check-f: a shadow/encoded duplicate key beside the
    # exact field was silently ignored (a second identity in
    # the same row), and an encoded-only key read invalid
    # instead of the same field.  One identity per field:
    # exact+shadow together refuses, lone shadow reads true.
    from src.common.invite_value import (
        invite_identity_or_none, invite_row_field_or_none)
    fields: Dict[str, Any] = {}
    candidates = 0
    for key, item in value.items():
        if type(key) is not str or len(key) > 64:
            continue
        # Invite-check-i: namespace shadow keys start with the
        # namespace head, not the field initial; colon/non-ASCII
        # keys still fold.  Invite-check-g: folding every garbage key took
        # seconds on a 200k-key row; only keys that could
        # spell a field (field initial, encoding, wrapper or
        # non-ASCII shadow) fold, and candidate floods refuse.
        first = key.strip(" \t")[:1]
        if first and first.isascii() and first.isalpha() \
                and first.lower() not in "prceu" \
                and ":" not in key and key.isascii():
            continue
        candidates += 1
        if candidates > 10000:
            return None
        folded = invite_row_field_or_none(key, _INVITE_ROW_FIELDS)
        if folded is not None:
            if folded in fields:
                return None
            fields[folded] = item
    principal = invite_identity_or_none(
        subject_or_none(fields.get("principal")))
    created_by = invite_identity_or_none(
        subject_or_none(fields.get("created_by")))
    # Shadow/padded role spellings are the same role, stored
    # canonical (invite-check-e; parse_space_role authority).
    role = parse_space_role(fields.get("role"))
    if principal is None or created_by is None or role is None:
        return None
    if type(fields.get("used")) is not bool:
        return None
    # Timestamps must be real producer stamps, mutually
    # consistent: "banana" created/expires and a used_at on an
    # unused row rode back out and read valid (token-check-i).
    # Expiry parsing delegates to the expiry authority.
    from src.common.expiry_value import iso_expiry_or_none
    created = iso_expiry_or_none(fields.get("created_at"), 300.0)
    expires = iso_expiry_or_none(
        fields.get("expires_at"), 90 * 86400.0)
    if created is None or expires is None or expires <= created:
        return None
    # Invite-check-e: create caps ttl_days at 90, so a longer
    # created->expires window was never minted (a forged
    # 160-day row rode valid); 300s skew mirrors the stamps.
    if (expires - created).total_seconds() > 90 * 86400.0 + 300.0:
        return None
    used_at = fields.get("used_at")
    if fields.get("used") is True:
        used_moment = iso_expiry_or_none(used_at, 300.0)
        # Redemption cannot predate creation or postdate expiry.
        if used_moment is None or used_moment < created \
                or used_moment > expires:
            return None
    elif used_at is not None:
        return None
    row: Dict[str, Any] = {}
    for field in _INVITE_ROW_FIELDS:
        row[field] = fields.get(field)
    row["principal"] = principal
    row["created_by"] = created_by
    row["role"] = role
    # Invite-check-f: padded stamps rode verbatim back out;
    # the same stamp stores unpadded (activation-check-e rule).
    for stamp in ("created_at", "expires_at", "used_at"):
        if type(row[stamp]) is str:
            row[stamp] = row[stamp].strip()
    return row


# --- token-check-d 2026-12-27: local-proof tokens + mint size ---
PROOF_SCOPES = ("any", "handoff", "reset")
MAX_PROOF_TOKEN_CHARS = 512
MAX_PROOF_TOKENS = 512
MIN_MINT_BYTES = 16
MAX_MINT_BYTES = 1024


def proof_scope_or_none(value: Any) -> Optional[str]:
    """Local-proof scope: only the three minted scopes exist.

    A garbage scope previously minted a token that validated
    under that same garbage scope name.
    """
    # Encoded/wrapped/leet spellings read the true scope
    # (token-check-l/m), same vocab authority as algorithm /
    # revocation kind; padding still refuses and callers
    # compare the canonical scope, so HANDOFF never
    # validates as handoff (token-check-d).
    decoded = _decoded_vocab(value)
    if decoded is None or any("A" <= ch <= "Z" for ch in decoded):
        return None
    return _vocab_or_none(decoded, PROOF_SCOPES)


def proof_token_or_none(value: Any) -> Optional[str]:
    """A presented local-proof token: bounded whitespace-free text."""
    if type(value) is not str or len(value) > MAX_PROOF_TOKEN_CHARS + 16:
        return None
    token = value.strip()
    if not token or len(token) > MAX_PROOF_TOKEN_CHARS:
        return None
    if any(ch.isspace() or _invisible(ch) for ch in token):
        return None
    return token


def bound_pid_or_raise(value: Any) -> Optional[int]:
    """Optional bound pid: a real positive int, never bool/str."""
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= 2 ** 31 - 1:
        raise ValueError("bound_pid must be a positive int")
    return value


def bound_pid_clean(value: Any) -> Optional[int]:
    """Stored bound pid; garbage reads the sentinel -1 (never alive)."""
    try:
        return bound_pid_or_raise(value)
    except ValueError:
        return -1


def finite_expiry_or_none(value: Any) -> Optional[float]:
    """Stored expiry: a real finite number, never NaN-immortal."""
    if type(value) not in (int, float):
        return None
    # A float 1e308 expiry was immortal; the int face was capped
    # but the float face was not (token-check-i).
    if not 0 < value <= 253402300799 \
            or (type(value) is float and not math.isfinite(value)):
        return None
    return float(value)


def mint_bytes_or_raise(value: Any) -> int:
    """Random-token size: at least 128 bits, bounded above.

    ``token_hex(0)`` minted the empty token and ``token_hex(True)``
    a 1-byte token; huge sizes are a memory lever.
    """
    return int_in_range_or_raise(value, MIN_MINT_BYTES, MAX_MINT_BYTES, "token size out of range")


# --- token-check-e: ops token report contract shapes ---
# Residual face: dual ops-token-report contract envelope/build/
# unwrap/transport/sidecar echoed container reprs (secrets),
# crashed on unhashable method / bare params / non-mapping
# response or sidecar outcome. Delegates failure_value.


_TOKEN_COUNT_KEYS = frozenset({
    "total_tokens", "tokens_in", "tokens_out", "token_count",
    "input_tokens", "output_tokens", "prompt_tokens",
    "completion_tokens", "cached_tokens", "reasoning_tokens",
})
_TOKEN_SECRET_PARTS = ("secret", "password", "passwd", "api_key",
                       "apikey", "credential", "private_key", "auth")


def _judged_extra_keys(value: Any) -> frozenset:
    if type(value) not in (tuple, list, set, frozenset) \
            or len(value) > 256:
        return frozenset()
    return frozenset(
        item for item in value
        if type(item) is str and len(item) <= 128)


def _token_param_clean(value: Any, depth: int = 0,
                       extra_numeric_keys: Any = (),
                       budget: Any = None) -> Any:
    """Bounded JSON-safe copy for ops token report params.

    The generic secret-key cleaner drops every ``*token*`` key,
    which would delete this domain's own ``total_tokens`` facts;
    token-count keys with numeric/None values survive, every
    other secret-named key drops, and secret-shaped *values*
    under benign keys drop too.  Exact types only: evil
    dict/str/int hooks never run and never ride.  Giant ints
    (json/repr crash), bidi/surrogate text, cycles/deep/NaN
    read None.
    """
    if budget is None:
        budget = [2000, 16384]
    budget[0] -= 1
    if depth > 6 or budget[0] < 0:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        # Char budget is real: 300 keys x 10000 chars rode 3M
        # chars of params before (token-check-i).
        if len(value) > 10000:
            return None
        budget[1] -= len(value)
        if budget[1] < 0 or any(
                ch not in NEWLINE_TAB_CR_CHARS
                and _invisible(ch, display=True)
                for ch in value) or _secret_shaped(value) \
                or _pii_shaped(value):
            return None
        return value
    if type(value) in (list, tuple):
        return [_token_param_clean(v, depth + 1, extra_numeric_keys,
                                   budget)
                for v in value[:1000]]
    if type(value) is dict:
        extra = _judged_extra_keys(extra_numeric_keys)
        out: Dict[str, Any] = {}
        seen_shadow = set()
        # Garbage/sensitive prefix must not hide true rows past
        # the raw cap (token-check-l): bounded wide scan,
        # collect judged entries to the cap only.
        for key, item in list(value.items())[:100000]:
            if len(out) >= 1000:
                break
            # Canonical keys, first-wins: CGJ/NBSP/"a " shadow
            # spellings of a sensitive or duplicate key rode
            # verbatim before (token-check-i); encoded/QP/case
            # shadow spellings are the same key (token-check-l:
            # n&#97;me beside name, Name beside name,
            # tot&#97;l_tokens as a count fact).
            if type(key) is not str or len(key) > 144:
                continue
            canonical = _canonical_metadata_key(key)
            if canonical is None or len(canonical) > 128 \
                    or _shadow_key(canonical) in seen_shadow:
                continue
            lowered = canonical.lower()
            if lowered in _TOKEN_COUNT_KEYS or lowered.endswith("_tokens") \
                    or lowered in extra or canonical in extra:
                # Numeric fact, or the adapter's encoded fact dict
                # {"t": "number"|"none"|..., "v": <number>}.
                if item is None or type(item) in (int, float) \
                        or (type(item) is dict and all(
                            type(k) is str and k in TV_KEYS
                            for k in item)
                            and type(item.get("t")) is str):
                    budget[1] -= len(canonical)
                    if budget[1] < 0:
                        continue
                    seen_shadow.add(_shadow_key(canonical))
                    out[canonical] = _token_param_clean(
                        item, depth + 1, extra_numeric_keys, budget)
                continue
            compact = lowered.replace("_", "").replace(" ", "") \
                .replace("-", "")
            if "token" in compact \
                    or _sensitive_metadata_key(canonical) or any(
                        part.replace("_", "") in compact
                        for part in _TOKEN_SECRET_PARTS):
                continue
            cleaned_item = _token_param_clean(
                item, depth + 1, extra_numeric_keys, budget)
            if cleaned_item is None and item is not None:
                continue
            budget[1] -= len(canonical)
            if budget[1] < 0:
                continue
            seen_shadow.add(_shadow_key(canonical))
            out[canonical] = cleaned_item
        return out
    return None


def judged_token_params(value: Any,
                        extra_numeric_keys: Any = ()) -> Optional[Dict[str, Any]]:
    """Exact dict params only; evil/container garbage reads None."""
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    cleaned = _token_param_clean(value, 0, extra_numeric_keys)
    return cleaned if type(cleaned) is dict else None


# --- token-check-f: search-tokens judgement contract shapes ---
# Same residual face as e on the search-tokens contract.  The
# domain ``codes`` fact (per-character class codes) legitimately
# exceeds the generic 1000-item list cap on long text, so it is
# judged separately with its own bound; every other key goes
# through the same cleaner (secret-named keys drop).

_SEARCH_CODES_CAP = 200000


def judged_search_token_params(
        value: Any) -> Optional[Dict[str, Any]]:
    """Search-tokens params: mapping only, codes fact preserved."""
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    # Shadow/encoded codes beside exact codes is a second
    # codes fact; a lone shadow spelling reads the true fact
    # (token-check-l).  Exact-str keys only: comparing an evil
    # str subclass key ran its eq hook (token-check-i).
    from src.common.protocol_value import decoded_identity_text
    codes = None
    codes_seen = False
    rest = {}
    for k, v in value.items():
        if type(k) is not str:
            continue
        if _shadow_key(decoded_identity_text(k)).strip() == "codes":
            if codes_seen:
                return None
            codes_seen = True
            codes = v
        else:
            rest[k] = v
    cleaned = _token_param_clean(rest)
    if not isinstance(cleaned, dict):
        return None
    if codes is not None:
        if type(codes) not in (list, tuple) \
                or len(codes) > _SEARCH_CODES_CAP \
                or any(type(c) is not int or abs(c) > 1000000
                       for c in codes):
            return None
        cleaned["codes"] = list(codes)
    return cleaned


def token_error_parts(error: Any, fallback: str) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        # The fallback itself is judged: a secret/huge fallback
        # rode verbatim into the error parts (token-check-i).
        parts["message"] = _single_line(fallback, 256) \
            or "token core refused"
    return parts


# --- jwt-check 2026-12-27: strict segments, epoch claims, HS key ---
MAX_EPOCH_CLAIM = 4102444800  # 2100-01-01
_JWT_HEADER_FORBIDDEN = ("crit", "jku", "x5u", "x5c", "jwk")
_HS_MIN_KEY_BYTES = {"HS256": 32, "HS384": 48, "HS512": 64}
_JWT_HEADER_ALLOWED = frozenset({"alg", "typ", "kid"})


def hs_secret_or_raise(value: Any, algorithm: str) -> bytes:
    """HS signing secret: exact bytes/str, RFC 7518 minimum length.

    A 1-byte secret minted tokens anyone could brute-force;
    PyJWT only warns.  Exact types keep evil encode() hooks out.
    """
    if type(algorithm) is not str \
            or algorithm not in _HS_MIN_KEY_BYTES:
        raise ValueError("signing algorithm must be HS256/384/512")
    if type(value) is str:
        if len(value) > 65536:
            raise ValueError("signing secret is too large")
        try:
            raw = value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(
                "signing secret must be valid text") from None
    elif type(value) is bytes:
        if len(value) > 65536:
            raise ValueError("signing secret is too large")
        raw = value
    else:
        raise ValueError("signing secret must be str or bytes")
    minimum = _HS_MIN_KEY_BYTES[algorithm]
    if len(raw) < minimum:
        raise ValueError(
            f"{algorithm} signing secret must be at least "
            f"{minimum} bytes")
    # Length is not entropy: "a"*32 / "changeme"*4 met the byte
    # floor and minted tokens anyone could guess (jwt-check-b).
    # Same placeholder judgement as shared secrets (sole
    # authority): repeated periods, weak words and keyboard
    # runs are refused loudly like a short secret (jwt-check-c).
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = ""
    if len(set(raw)) <= 4 or (text and _placeholder_secret(text)):
        raise ValueError(
            "signing secret is a repeated/placeholder value; "
            "use a random secret")
    return raw


def rsa_key_pair_or_raise(private_key: Any,
                          public_key: Any) -> Any:
    """RSA PEM pair: bounded, parseable, >=2048-bit, matching.

    Weak (1024-bit), mismatched, EC-as-RS, garbage and huge PEM
    pairs previously constructed fine and crashed late at mint
    (or minted tokens that could never verify).  Returns the
    judged ``(private_bytes, public_bytes)`` pair.
    """
    judged = []
    for value in (private_key, public_key):
        if type(value) is str:
            if len(value) > 65536:
                raise ValueError("RSA key is too large")
            try:
                value = value.encode("utf-8")
            except UnicodeEncodeError:
                raise ValueError("RSA key must be valid text") from None
        if type(value) is not bytes or not value \
                or len(value) > 65536:
            raise ValueError("RSA keys must be bounded PEM bytes")
        judged.append(value)
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        private = serialization.load_pem_private_key(
            judged[0], password=None)
        public = serialization.load_pem_public_key(judged[1])
    except Exception:
        raise ValueError("RSA key pair is not parseable PEM") from None
    if not isinstance(private, rsa.RSAPrivateKey) \
            or not isinstance(public, rsa.RSAPublicKey):
        raise ValueError("key pair must be RSA keys")
    if private.key_size < 2048 or public.key_size < 2048:
        raise ValueError("RSA keys must be at least 2048 bits")
    if private.public_key().public_numbers() != public.public_numbers():
        raise ValueError("RSA private/public keys do not match")
    return judged[0], judged[1]


def epoch_claim_or_none(value: Any) -> Optional[int]:
    """exp/iat/nbf claim: exact bounded epoch, never str/bool/huge."""
    if type(value) is int:
        epoch = value
    elif type(value) is float and math.isfinite(value) \
            and value.is_integer():
        epoch = int(value)
    else:
        return None
    return epoch if 0 <= epoch <= MAX_EPOCH_CLAIM else None


def audience_clean(value: Any) -> Optional[Any]:
    """Signed aud claim: bounded label or list of labels, else None."""
    if type(value) is str:
        return _single_line(value, MAX_CLAIM_CHARS)
    if type(value) is list and value:
        cleaned = claim_list_clean(value)
        return cleaned if len(cleaned) == len(value) else None
    return None


def _strict_json_object(raw: bytes) -> Optional[Dict[str, Any]]:
    from src.common.json_codec import strict_object_pairs as no_duplicates, finite_parse_float

    def no_constant(name):
        raise ValueError("non-finite constant")

    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=no_duplicates,
            parse_constant=no_constant, parse_float=finite_parse_float)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None


def judged_jwt_payload(token: Any,
                       expected_algorithm: Any) -> Optional[Dict[str, Any]]:
    """Strict JWT segment judgement before any trust is placed.

    PyJWT's json load is last-wins on duplicate keys (a signed
    payload with two ``sub`` values validated as the second) and
    ignores ``jku``/``jwk``/``x5u`` header params that other
    verifiers might follow for key injection.  Header alg must
    match the configured algorithm exactly; payload returns only
    when both segments are strict JSON objects.
    """
    judged = token_text_or_none(token)
    if judged is None or type(expected_algorithm) is not str:
        return None
    parts = judged.split(".")
    if len(parts) != 3 or not parts[2] or any(
            ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                      "abcdefghijklmnopqrstuvwxyz0123456789-_"
            for ch in parts[2]):
        return None
    segments = []
    for part in parts[:2]:
        if not part or any(
                ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                          "abcdefghijklmnopqrstuvwxyz0123456789-_"
                for ch in part):
            return None
        try:
            from src.common.base64_codec import b64_decode_urlsafe
            segments.append(b64_decode_urlsafe(part))
        except (binascii.Error, ValueError):
            return None
    header = _strict_json_object(segments[0])
    payload = _strict_json_object(segments[1])
    if header is None or payload is None:
        return None
    if header.get("alg") != expected_algorithm:
        return None
    typ = header.get("typ")
    if typ is not None and typ != "JWT":
        return None
    if any(name in header for name in _JWT_HEADER_FORBIDDEN):
        return None
    # Unknown header params (zip/cty/...) are never minted here;
    # other verifiers may act on them, so they do not ride.
    if not set(header) <= _JWT_HEADER_ALLOWED:
        return None
    kid = header.get("kid")
    if kid is not None:
        judged_kid = _single_line(kid, MAX_CLAIM_CHARS)
        if judged_kid is None or _reserved_identity(judged_kid):
            return None
    # Shadow reserved spellings ("sub ", NBSP/NFD variants) and
    # normalised duplicate keys must not ride beside the judged
    # claims for another consumer to read differently
    # (jwt-check-c, auth-check-d rule).
    reserved = frozenset({
        "sub", "iss", "aud", "exp", "iat", "nbf", "jti",
        "token_type", "type", "scopes", "roles", "permissions",
        "metadata", "device_id", "session_id", "ip_address",
        "user_agent"})
    seen = set()
    from src.common.protocol_value import decoded_identity_text
    for key, item in payload.items():
        canonical = _canonical_text(key)
        # Shadow judgement spelling: fullwidth/homoglyph reserved
        # keys ("ｓｕｂ"/"ѕub") and shadow duplicate extra keys
        # ("kind"+"kіnd") rode beside the judged claims for
        # another consumer to read differently (jwt-check-e).
        # Encoded spellings decode to the same key too
        # (token-check-l: s&#117;b beside sub).
        folded = _shadow_key(decoded_identity_text(canonical)).strip()
        # Invisible/secret extra keys and secret-shaped top-level
        # values never ride a judged payload (token-check-i);
        # filler text and an entity/injection sub are shadow
        # identities beside the judged claims (token-check-l).
        if not canonical or folded in seen \
                or any(_invisible(ch) for ch in key) \
                or _secret_shaped(key) \
                or (type(item) is str and _secret_shaped(item)
                    and not (key == "jti" and _is_uuid_shape(item))
                    and not _sensitive_metadata_key(canonical)) \
                or (type(item) is str
                    and any(_invisible(ch) for ch in item)) \
                or (key == "sub" and type(item) is str
                    and subject_or_none(item) is None) \
                or (key == "jti" and type(item) is str
                    and not _is_uuid_shape(item)
                    and _single_line(item, MAX_SUBJECT_CHARS) is None) \
                or (folded in reserved and key not in reserved):
            return None
        seen.add(folded)
    return payload


def cleaned_jwt_info(payload: Any) -> Optional[Dict[str, Any]]:
    """Unverified debug info: secret entries never ride back out."""
    if type(payload) is not dict:
        return None
    cleaned = _metadata_clean_obj(payload)
    return cleaned if isinstance(cleaned, dict) else None


def store_path_or_raise(value: Any) -> str:
    """Revocation store path: exact bounded text, no invisibles.

    An int/evil path crashed construction bare and a bidi path
    created a shadow-spelled store file (jwt-check-c).
    """
    if type(value) is not str or not value.strip() \
            or len(value) > 4096 \
            or any(_invisible(ch) for ch in value):
        raise ValueError("revocation store path is malformed")
    # Windows alias segments (CON/ADS/trailing dot-space/NBSP
    # shadow) write a different file than read back; segment
    # judgement delegates to the path authority (token-check-i).
    from src.common.path_value import component_or_none
    segments = value.replace("\\", "/").split("/")
    for index, segment in enumerate(segments):
        if segment in EMPTY_DOT_SEGMENTS:
            continue
        if index == 0 and len(segment) == 2 \
                and segment[1] == ":" and segment[0].isalpha():
            continue  # Windows drive
        # Entity/QP/variant-traversal segments address a
        # different file than spelled (token-check-l:
        # alice&ampbob.db / 。。/evil / ..⁄evil / QP secret).
        from src.common.principal_names import identity_shape_refused
        if segment != unicodedata.normalize("NFC", segment) \
                or any(unicodedata.category(ch) == "Zs"
                       and ch != " " for ch in segment) \
                or identity_shape_refused(segment) \
                or _qp_identity(segment) or _secret_shaped(segment) \
                or any(ch in segment for ch in
                       "。｡‐‑‒–—―·・．∶꞉⁄∕⧸⧵╱∖˸ˍ᛫܁‧") \
                or component_or_none(segment) is None:
            raise ValueError("revocation store path is malformed")
    return value
