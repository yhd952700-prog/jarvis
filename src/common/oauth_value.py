"""OAuth shape judgement sole authority (oauth-check 20261226).

The OAuth flow surfaces (custom config, authorization URL,
token endpoint payload, OIDC discovery) read caller/upstream
shapes at the point a wrong reading does harm: a bare scope
string split into single characters, a container state
repr-riding into the authorization URL (CSRF token garbage),
a container ``access_token`` stored as a credential, or a
bare-string discovery declaration silently skipping the
code-flow / PKCE S256 checks. Shapes only, fail-closed;
generic label/token judgement delegates to catalog/hub
authorities, preset/proxy/PKCE judgement is not redone here.
"""
from __future__ import annotations

from src.common.policy_value import http_status_or_none as _http_status_or_none, DOT_SEGMENTS

import math
import re
import unicodedata
from typing import Any, Optional

from src.common.catalog_value import label_or_none
from src.common.hub_value import token_or_none
from src.common.principal_names import shadow_fold_text
from src.common.redaction import contains_secret
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)
from src.common.principal_names import RESERVED_IDENTITY_PREFIXES as _RESERVED_IDENTITY_PREFIXES
from src.common.policy_value import SMALL_SEGMENT_WIDTHS

MAX_NAME = 80
MAX_CLIENT_ID = 512
MAX_SCOPES = 32
MAX_SCOPE = 256
MAX_EXTRA_PARAMS = 32
MAX_EXTRA_KEY = 100
MAX_EXTRA_VALUE = 512
MAX_SECRET_REF = 256
MAX_SECRET_NAME = 512
MAX_CODE = 4096
MAX_STATE = 512
MAX_CHALLENGE = 512
MAX_SCOPE_TEXT = 2000
MAX_TIMEOUT = 600.0
MAX_BUNDLE_RAW = 1024 * 1024
MAX_EXPIRES_AHEAD = 10 * 365 * 86400.0
PENDING_FUTURE_SKEW = 60.0

_SCOPE_RE = re.compile(r"^[\w\-.:/]+$")
_ERROR_CODE_RE = re.compile(r"^[a-z0-9_\-]{1,64}$")

# extra_authorize_params must never override these: state/PKCE
# override kills CSRF + PKCE protection.
RESERVED_AUTHORIZE_PARAMS = frozenset({
    "response_type", "client_id", "redirect_uri", "scope", "state",
    "code_challenge", "code_challenge_method",
})


def _squashed(text: str) -> str:
    return "".join(ch for ch in shadow_fold_text(text)
                   if ch.isascii() and ch.isalnum())


_SQUASHED_RESERVED = frozenset(
    _squashed(name) for name in RESERVED_AUTHORIZE_PARAMS)


def _is_reserved_authorize_key(text: str) -> bool:
    # pkce-check-c: separator spellings (code-challenge,
    # code challenge, code.challenge) are the reserved param
    # in shadow form; squashed comparison refuses them all.
    # oauth-check-i: leet (st@te / code_ch@llenge) and
    # entity/QP encoded spellings are the same reserved
    # param; decoding delegates to the catalog authority,
    # leet folding to the threat authority.
    from src.common.catalog_value import decoded_squashed_key
    from src.common.threat_value import _LEET_MAP
    squashed = decoded_squashed_key(text)
    leet = decoded_squashed_key(text.translate(_LEET_MAP))
    return text.lower() in RESERVED_AUTHORIZE_PARAMS \
        or squashed in _SQUASHED_RESERVED \
        or leet in _SQUASHED_RESERVED


def authorize_url_has_reserved_query(value: Any) -> bool:
    """Pre-existing reserved query in an authorization URL.

    pkce-check-c: ?code_challenge=evil&code_challenge_method=
    plain already in the configured URL duplicated the real
    params appended later; first-value servers read the evil
    pair and PKCE/state protection is void. Percent-encoded,
    case and separator shadow keys count too.
    """
    if type(value) is not str or len(value) > MAX_ENDPOINT:
        return True
    # oauth-check-i: an entity key (st&#97;te) contains the
    # fragment marker; only a bare # starts the fragment.
    query = re.split(r"(?<!&)#", value.partition("?")[2],
                     maxsplit=1)[0]
    if not query:
        return False
    from urllib.parse import unquote_plus
    # pkce-check-d: no pair cap -- a reserved pair after 128
    # filler pairs escaped judgement and duplicated the real
    # code_challenge; the URL length cap bounds the scan.
    # oauth-check-i: an entity key (st&#97;te) contains the
    # pair separator; rejoin entity fragments before judging.
    protected = re.sub(
        r"&#(\d+);",
        lambda m: "\x01#" + m.group(1) + "\x02", query)
    pairs = [pair.replace("\x01", "&").replace("\x02", ";")
             for pair in re.split(r"[&;]", protected)]
    for pair in pairs:
        key = unquote_plus(pair.partition("=")[0])
        if key and _is_reserved_authorize_key(key):
            return True
    return False


_DISCOVERY_FIELDS = frozenset({
    "issuer", "authorization_endpoint", "token_endpoint",
    "response_types_supported", "code_challenge_methods_supported",
    "scopes_supported",
})
_SQUASHED_DISCOVERY_FIELDS = frozenset(
    _squashed(name) for name in _DISCOVERY_FIELDS)


def discovery_doc_or_none(value: Any) -> Optional[dict]:
    """OIDC discovery document: exact dict, exact str keys.

    pkce-check-c: a shadow spelling of a declaration key
    (ZWSP/fullwidth code_challenge_methods_supported) hid a
    plain-only issuer -- the S256 check was skipped and
    pkce_s256 read unknown; an evil subclass key ran its eq
    hook in lookups. Shadow spellings of known fields refuse
    the whole document; unknown exact fields pass through.
    """
    if type(value) is not dict or len(value) > 512:
        return None
    # oauth-check-i: entity/QP shadow keys (iss&#117;er /
    # issuer=78) hid beside the exact fields; judgement
    # delegates to the catalog shadow-key authority.
    from src.common.catalog_value import (
        shadow_known_key)
    out: dict = {}
    seen: set = set()
    for key, item in value.items():
        if type(key) is not str or len(key) > 256:
            return None
        if shadow_known_key(key, _DISCOVERY_FIELDS) \
                or _leet_shadow_known(key, _DISCOVERY_FIELDS) \
                or (key not in _DISCOVERY_FIELDS
                    and _sensitive_key(key)):
            return None
        # oauth-check-f: an unknown field in exact+shadow
        # duplicate spelling is a second identity beside the
        # true one; canonical duplicates refuse the document.
        # oauth-check-j: leet duplicates (foo/f00) count too.
        folded = _shadow_key_identity(key)
        if folded in seen:
            return None
        seen.add(folded)
        out[key] = item
    return out


def _has_control(text: str) -> bool:
    return any(unicodedata.category(ch).startswith("C") for ch in text)


def _secret_shaped(text: str) -> bool:
    # oauth-check-c: identity/label surfaces never carry a
    # secret-shaped value into URLs, forms, stores or errors.
    # Real access/refresh tokens are judged separately and are
    # the one legitimate secret here.
    # oauth-check-d: a secret split by spaces/marks is the same
    # secret; adjacent-token windows rejoin before judging.
    # oauth-check-i: leet/wrapped/variant-colon secret labels
    # (p@ssword <value> / token∶ <value>) and QP secrets
    # (=73k-...) rode extra params and error messages; label
    # judgement delegates to the session authority.
    # oauth-check-j: a bare email identity is PII, not a
    # credential (principal/label/space parity); labelled
    # email text is not a bare fullmatch and still judges.
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text.strip()):
        return False
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text) or contains_secret(text):
        return True
    # oauth-check-j: hyphen-labelled PII / synonym-secret /
    # leet-sensitive values (身份证号-<number> /
    # magic_link-<value> / credit-score-750 / passw0rd) and
    # space-labelled numeric PII (信用分 750) rode identity,
    # extra-param, endpoint and error faces past the colon
    # scan while tag/department/member faces already refused
    # them; judgement delegates to the approval labelled
    # authority, gated on a digit/long tail so topic
    # compounds (password-manager) and prose keep.
    from src.common.approval_value import _labelled_value
    from src.common.retention_value import shadow_word
    stripped = text.strip()
    tail = re.split(r"[-_:\s\uff1a./]", stripped)[-1]
    # A bare numbered identity (key1/ref1) is not a labelled
    # value; without a separator only a leet sensitive word
    # itself (passw0rd/s3cret/t0ken) judges here.
    if "://" in stripped:
        pieces = [piece for piece in
                  re.split(r"[/?&#\s]+", stripped) if piece]
        if any((any(ch.isdigit() for ch in piece)
                or len(piece) >= 12)
               and _labelled_value(piece) for piece in pieces):
            return True
    elif (re.search(r"[-_:\s\uff1a./]", stripped)
            or shadow_word(stripped) in (
                "password", "secret", "token", "apikey")) \
            and (any(ch.isdigit() for ch in text)
                 or len(tail) >= 12) \
            and (_labelled_value(stripped)
                 or _labelled_value(
                     re.sub(r"[./]", " ", stripped))):
        return True
    if any(secret_shaped_text(token)
           for token in re.split(r"(?==)|[?&#\s]+", text)
           if token.startswith("=")):
        return True
    # oauth-check-h: a secret split by any punctuation
    # (s,k- / ghp,) or percent/entity encoded (%73k- /
    # &#115;k-) is the same secret; split judgement delegates
    # to the grant authority, decoded copies judge too.
    from src.common.grant_value import _split_secret
    if _split_secret(text):
        return True
    import html as _html
    from urllib.parse import unquote as _unquote
    decoded = text
    for _ in range(3):
        nxt = _html.unescape(_unquote(decoded))
        # oauth-check-i: a QP secret riding a query value
        # (?x==73k-...) decodes to the same secret.
        if "=" in nxt:
            import quopri as _quopri
            nxt = _quopri.decodestring(
                nxt.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
        if nxt == decoded:
            break
        decoded = nxt
        if contains_secret(decoded) or _split_secret(decoded):
            return True
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M"))
    if demarked != text and contains_secret(demarked):
        return True
    tokens = text.split()
    for width in SMALL_SEGMENT_WIDTHS:
        for start in range(len(tokens) - width + 1):
            if contains_secret("".join(tokens[start:start + width])):
                return True
    return False


def _canonical_identity(text: str) -> Optional[str]:
    """NFKC identity spelling; homoglyph/filler shadow refused.

    A fullwidth spelling is the same identity (canonicalized),
    a homoglyph or invisible-filler spelling is a shadow second
    identity and reads None.  Accented names keep their marks.
    """
    canonical = unicodedata.normalize("NFKC", text)
    if not any(ch.isalnum() for ch in canonical):
        return None
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", canonical)
        if not unicodedata.category(ch).startswith("M")).casefold()
    if shadow_fold_text(canonical) != demarked:
        return None
    return canonical


def _identity_or_none(text: str) -> Optional[str]:
    """Canonical identity; reserved placeholders refuse.

    oauth-check-e: null/none/undefined/n/a/global_legacy and
    role:/principal: spellings rode as real client/secret/
    preset identities beside the true ones.  Identity surfaces
    only -- a declared OIDC response_type "none" is not an
    identity and keeps passing declared_list_or_none.
    """
    canonical = _canonical_identity(text)
    if canonical is None:
        return None
    folded = "".join(shadow_fold_text(canonical).split())
    if folded in _RESERVED_IDENTITIES or folded.startswith(
            _RESERVED_IDENTITY_PREFIXES):
        return None
    # oauth-check-f: Windows device aliases (CON/con.txt/COM1),
    # trailing-dot spellings and path-traversal components rode
    # as client/secret identities beside the true ones; stems
    # delegate to the path authority, URN/URL client ids and
    # namespaced secret names keep passing.
    from src.common.path_value import _RESERVED_STEMS
    if canonical.endswith(".") or "\\" in canonical:
        return None
    stem = re.split(r"[.:/]", canonical, maxsplit=1)[0].upper()
    if stem in _RESERVED_STEMS:
        return None
    if any(part in DOT_SEGMENTS
           for part in re.split(r"[/:]", canonical)):
        return None
    # oauth-check-h: percent/entity encoded spellings, ADS
    # (alice:ads.txt), $-devices, empty segments and edge
    # punctuation (.alice/-alice/(alice)/a..b) rode beside the
    # bare identity; shape judgement delegates to the catalog
    # label authority, edge/double-dot judged here.
    from src.common.catalog_value import (
        _encoded_variant_refused, _label_shape_refused)
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            canonical):
        return canonical
    if _label_shape_refused(canonical) \
            or re.search(r"%[0-9A-Fa-f]{2}", canonical) \
            or not canonical[0].isalnum() or ".." in canonical:
        return None
    # oauth-check-i: variant slash/colon/dot/hyphen, QP and
    # injection separators (alice⁄bob / agent∶alice /
    # alice;bob / alice=20bob), namespace synonyms
    # (subject:/login:/chief:) and filler glyphs rode beside
    # the bare identity; judgement delegates to the catalog
    # encoded-variant and principal namespace authorities.
    # URN/URL client ids and oauth: secret names keep.
    from src.common.principal_names import (
        _INVISIBLE_FILLERS, reserved_principal_identity)
    if _encoded_variant_refused(canonical) \
            or reserved_principal_identity(canonical) \
            or any(ch in canonical for ch in ";|,?#") \
            or any(ch in _INVISIBLE_FILLERS for ch in canonical):
        return None
    # oauth-check-j: non-ASCII separator namespace spellings
    # (human<sep>alice), leet reserved placeholders
    # (nu11/gl0bal_legacy) and tail-variant spellings
    # (alice•/alice。) rode beside the bare identity while
    # label/auth/member faces already refused them;
    # separator copies delegate to grant, namespace judgement
    # to approval, leet folding to retention.  alice<sep>bob,
    # café and bare-email identities keep.
    if len(canonical) > 1 and canonical[-1] in "•·。．":
        return None
    from src.common.approval_value import (
        _reserved_identity as _namespace_judge)
    from src.common.grant_value import _nonascii_separator_copies
    if any(_namespace_judge(copy)
           for copy in _nonascii_separator_copies(canonical)):
        return None
    from src.common.retention_value import shadow_word
    squashed_reserved = {
        re.sub(r"[^a-z0-9]", "", item)
        for item in _RESERVED_IDENTITIES}
    leet = {shadow_word(canonical),
            shadow_word(canonical.replace("1", "i"))}
    if leet & squashed_reserved:
        return None
    # oauth-check-k: synonym namespace spellings
    # (account:/person:/worker:/4ccount:alice and the
    # segment form connctr/account:alice) rode beside the
    # bare identity while permission/actor/secret faces
    # already refused them; stem judgement delegates to
    # the mascot authority per slash segment.  oauth:,
    # read:docs, llama3:8b, URN and bare-email keep.
    from src.common.mascot_value import (
        _synonym_namespace_refused)
    if any(_synonym_namespace_refused(segment)
           for segment in canonical.split("/")):
        return None
    return canonical


def _sensitive_key(key: str) -> bool:
    """PII / synonym-secret / leet-sensitive dict key.

    oauth-check-j: voter_id/credit_score/身份证号 and
    magic_link/passw0rd keys rode extra params, known-field
    and discovery dicts into providers/stores while auth/
    credential faces already dropped them; judgement
    delegates to the redaction PII-key and privacy plaintext
    authorities.  author/token_count/prompt/custom keep;
    known identity fields are the caller's exact set and are
    judged by the caller, never here.
    """
    from src.common.mascot_value import (
        _synonym_namespace_refused)
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key
    # oauth-check-k: synonym-namespace shadow keys
    # (account:author / account<sep>author beside author)
    # rode extra/known/discovery dicts and pending custom
    # while drill/approval faces already refused them;
    # stem judgement delegates to the mascot authority.
    return _is_pii_key(key) or _is_plaintext_field(key) \
        or _synonym_namespace_refused(key)


def _leet_shadow_known(key: str, known) -> bool:
    """Leet spelling of a known key (access_t0ken/1ssuer)."""
    if key in known:
        return False
    from src.common.retention_value import shadow_word
    squashed_known = {
        re.sub(r"[^a-z0-9]", "", name.casefold())
        for name in known}
    leet = {shadow_word(key),
            shadow_word(key.replace("1", "i"))}
    return bool(leet & squashed_known)


def _shadow_key_identity(key: str) -> str:
    """Duplicate identity incl. leet shadow (foo/f00)."""
    from src.common.catalog_value import decoded_squashed_key
    from src.common.retention_value import shadow_word
    decoded = decoded_squashed_key(key)
    return shadow_word(decoded) or decoded \
        or shadow_fold_text(key)


def known_fields_or_none(value: Any, known: Any) -> Optional[dict]:
    """Exact dict with exact str keys; shadow known keys refuse.

    oauth-check-e: an evil subclass key crashed token_payload
    lookups, and an exact+shadow duplicate field (fullwidth
    access_token/preset_id/name) was silently ignored beside
    the true field -- two spellings, one read, no signal.
    Shadow spellings of known fields refuse the whole dict;
    unknown exact fields pass through for the caller.
    """
    if type(value) is not dict or len(value) > 512 or type(known) not in (
            tuple, list, set, frozenset, dict):
        return None
    known_set = frozenset(k for k in known if type(k) is str)
    # oauth-check-i: entity/QP shadow keys (access&#95;token /
    # access=5ftoken) and encoded duplicates (foo / f=6fo)
    # rode beside the exact fields; judgement delegates to
    # the catalog shadow-key authority.
    from src.common.catalog_value import (
        shadow_known_key)
    out: dict = {}
    seen: set = set()
    for key, item in value.items():
        if type(key) is not str or len(key) > 256:
            return None
        if shadow_known_key(key, known_set) \
                or _leet_shadow_known(key, known_set) \
                or (key not in known_set
                    and _sensitive_key(key)):
            return None
        # oauth-check-f: unknown exact+shadow duplicates are a
        # second identity; canonical duplicates refuse whole.
        # oauth-check-j: leet duplicates (4uthor/author) too.
        folded = _shadow_key_identity(key)
        if folded in seen:
            return None
        seen.add(folded)
        out[key] = item
    return out


def _exact_text(value: Any, high: int) -> Optional[str]:
    if type(value) is not str or not value or len(value) > high:
        return None
    return value


def oauth_label_or_none(value: Any, high: int, *,
                        allow_reserved: bool = False) -> Optional[str]:
    """Bounded single-line label; containers/control read None."""
    if type(value) is not str:
        return None
    judged = label_or_none(value, high,
                           allow_reserved=allow_reserved)
    if judged is None or _secret_shaped(judged):
        return None
    return judged


def client_id_or_none(value: Any) -> Optional[str]:
    """client_id: bounded text, no whitespace/control anywhere."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_CLIENT_ID:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text) \
            or _secret_shaped(text):
        return None
    return _identity_or_none(text)


def secret_ref_or_none(value: Any) -> Optional[str]:
    """SecretStore key name: bounded, no whitespace/control."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_REF:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text) \
            or _secret_shaped(text):
        return None
    return _identity_or_none(text)


def secret_name_or_none(value: Any) -> Optional[str]:
    """Token bundle entry name: bounded text, no control."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_NAME or _has_control(text) \
            or _secret_shaped(text):
        return None
    return _identity_or_none(text)


def opaque_or_none(value: Any, high: int) -> Optional[str]:
    """Opaque flow value (code/state/challenge): bounded text,
    no whitespace/control; containers never repr-ride."""
    if type(value) is not str or type(high) is not int:
        return None
    if not value or len(value) > high:
        return None
    if any(ch.isspace() for ch in value) or _has_control(value):
        return None
    # oauth-check-i: a filler-only state/code is invisible
    # CSRF garbage beside a real flow value.
    from src.common.principal_names import _INVISIBLE_FILLERS
    if any(ch in _INVISIBLE_FILLERS for ch in value):
        return None
    return value


def scopes_judged(value: Any) -> Optional[list]:
    """Config scopes: list/tuple of 1-32 scope strings, deduped
    copy. A bare string is refused here (never split into
    characters); the stored-dict path keeps its one-scope rule
    in hub_value.scopes_or_none."""
    if type(value) not in (list, tuple):
        return None
    if not value or len(value) > MAX_SCOPES:
        return None
    out: list = []
    for scope in value:
        # ci49: a scope token (account:read) is vocabulary,
        # not a credential; actual secret values still refuse.
        from src.common.grant_value import _split_secret
        from src.common.mascot_value import _labelled_bad_text
        if type(scope) is not str or len(scope) > MAX_SCOPE \
                or not _SCOPE_RE.match(scope) \
                or contains_secret(scope) or _split_secret(scope) \
                or _labelled_bad_text(scope):
            return None
        canonical = _canonical_identity(scope)
        # oauth-check-h: a//b / a..b empty-segment scopes are a
        # second spelling; URI scopes (https://...) keep.
        if canonical is None or canonical in out \
                or ".." in canonical \
                or re.search(r"(?<!:)//", canonical):
            return None
        out.append(canonical)
    return out


def extra_params_judged(value: Any) -> Optional[dict]:
    """Authorize extra params: dict of bounded text key/value,
    no control, reserved keys refused; returns a copy."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_EXTRA_PARAMS:
        return None
    out: dict = {}
    seen: set = set()
    for key, item in value.items():
        judged_key = oauth_label_or_none(key, MAX_EXTRA_KEY)
        if judged_key is not None:
            judged_key = _canonical_identity(judged_key)
        # oauth-check-j: PII/synonym-secret/leet-sensitive
        # keys (voter_id/magic_link/passw0rd) and leet shadow
        # duplicates (4uthor beside author) rode extra params
        # to the provider; sensitive-key judgement delegates
        # to redaction/privacy, shadow identity to retention.
        if judged_key is None or judged_key in out \
                or _is_reserved_authorize_key(judged_key) \
                or _sensitive_key(judged_key) \
                or _shadow_key_identity(judged_key) in seen:
            return None
        seen.add(_shadow_key_identity(judged_key))
        if type(item) is not str or len(item) > MAX_EXTRA_VALUE \
                or _has_control(item) or _secret_shaped(item):
            return None
        out[judged_key] = item
    return out


def timeout_or_none(value: Any) -> Optional[float]:
    """Request timeout: finite seconds within (0, MAX_TIMEOUT]."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 < value <= MAX_TIMEOUT:
        return None
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= MAX_TIMEOUT:
        return None
    return seconds


status_or_none = _http_status_or_none


def error_code_or_default(value: Any) -> str:
    if type(value) is str and _ERROR_CODE_RE.match(value):
        return value
    return "oauth_error"


def error_message_or_default(value: Any) -> str:
    if type(value) is str and value.strip() \
            and len(value) <= 2000 and not _has_control(value) \
            and not _secret_shaped(value):
        return value
    return "OAuth 流程失败。"


def token_payload_judged(payload: Any) -> Optional[dict]:
    """Token endpoint payload whitelist: judged access/refresh/
    type/scope only. Container access_token reads None (never
    stored as a credential); garbage optional fields fall back
    to None for the caller default, never ride through."""
    payload = known_fields_or_none(payload, {
        "access_token", "refresh_token", "token_type", "scope",
        "expires_in", "error", "id_token"})
    if payload is None:
        return None
    access_raw = payload.get("access_token")
    access = token_or_none(access_raw) if type(access_raw) is str else None
    if access is None:
        return None
    scope_raw = payload.get("scope")
    scope = None
    if type(scope_raw) is str and scope_raw.strip() \
            and len(scope_raw) <= MAX_SCOPE_TEXT \
            and not _has_control(scope_raw) \
            and not _secret_shaped(scope_raw):
        judged_scopes = []
        for part in scope_raw.split():
            # oauth-check-i: injection/encoded scope spellings
            # (read;write / re&#97;d) rode the judged scope
            # string; scope shape is the scopes_judged shape,
            # garbage reads no scope, never a second spelling.
            if not _SCOPE_RE.match(part):
                judged_scopes = []
                break
            canonical = _canonical_identity(part)
            if canonical is None:
                judged_scopes = []
                break
            if canonical not in judged_scopes:
                judged_scopes.append(canonical)
        scope = " ".join(judged_scopes) or None
    refresh_raw = payload.get("refresh_token")
    type_raw = payload.get("token_type")
    token_type = None
    if type(type_raw) is str:
        judged_type = label_or_none(type_raw, 64)
        if judged_type is not None:
            judged_type = _canonical_identity(judged_type)
        if judged_type is not None and (
                judged_type.lower() == "bearer"
                or not _secret_shaped(judged_type)):
            token_type = judged_type
    return {
        "access_token": access,
        "refresh_token": token_or_none(refresh_raw)
        if type(refresh_raw) is str else None,
        "token_type": token_type,
        "scope": scope,
    }


def declared_list_or_none(value: Any) -> Optional[list]:
    """Discovery declaration: list of bounded strings or None.
    A bare string is a malformed declaration, not a match."""
    if type(value) is not list or len(value) > 128:
        return None
    out = []
    for item in value:
        # Declaration, not identity: response_type "none" is a
        # legitimate OIDC value (oauth-check-e).
        judged = oauth_label_or_none(item, MAX_SCOPE,
                                     allow_reserved=True)
        if judged is not None:
            # oauth-check-i: encoded vocabulary (c&#111;de /
            # S&#50;56) read as a phantom declaration beside
            # code/S256; encoded-variant judgement delegates
            # to the catalog authority.
            from src.common.catalog_value import (
                _encoded_variant_refused)
            if _encoded_variant_refused(judged):
                return None
            # oauth-check-j: wrapped/tail/leet declaration
            # vocabulary ([code]/code•/c0de/[S256]) read as a
            # phantom declaration beside code/S256 while
            # definition/auth enum faces already refused it;
            # leet folding delegates to retention.  code/none/
            # plain/S256/id_token keep.
            from src.common.retention_value import shadow_word
            squashed = re.sub(
                r"[^a-z0-9]", "", judged.casefold())
            known_vocab = {
                "code", "token", "idtoken", "none", "plain",
                "s256", "formpost", "query", "fragment"}
            # oauth-check-k: chinese-bracket wrapped and
            # dot/slash declaration vocabulary (【code】 /
            # c.ode / co/de / 【S256】 / form.post /
            # id.token) read as a phantom declaration beside
            # code/S256 while approval enum faces already
            # read the wrapped/dot forms as the true word.
            if (len(judged) > 2
                    and judged[0] in "[«(「『【\"'"
                    and judged[-1] in "]»)」』】\"'") \
                    or (len(judged) > 1
                        and judged[-1] in "•·。．") \
                    or (squashed in known_vocab
                        and re.search(r"[./]", judged)) \
                    or (squashed not in known_vocab
                        and shadow_word(judged) in known_vocab):
                return None
            judged = _canonical_identity(judged)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return out


def discovery_scopes_cleaned(value: Any) -> list:
    """scopes_supported read surface: judged scopes only,
    deduped, capped; garbage entries dropped, never repr."""
    if type(value) is not list:
        return []
    out: list = []
    for item in value[:512]:
        if type(item) is str and len(item) <= MAX_SCOPE \
                and _SCOPE_RE.match(item) and not _secret_shaped(item):
            canonical = _canonical_identity(item)
            if canonical is not None and canonical not in out:
                out.append(canonical)
        if len(out) >= 64:
            break
    return out


def bundle_raw_or_none(value: Any) -> Optional[Any]:
    """Stored token bundle raw: bounded str/bytes only.

    A tampered store returning a container/int must read as no
    bundle, never crash json.loads or repr-ride; an unbounded
    raw must never be parsed whole.
    """
    if type(value) is str:
        return value if 0 < len(value) <= MAX_BUNDLE_RAW else None
    if type(value) in (bytes, bytearray):
        return bytes(value) if 0 < len(value) <= MAX_BUNDLE_RAW else None
    return None


def pending_created_or_none(value: Any, now: float) -> Optional[float]:
    """Pending-flow created_at: finite epoch not in the future.

    Tampered records (container/inf/future) read None so the
    caller drops them; a future stamp must never extend the
    pending TTL, garbage must never crash pruning for everyone.
    """
    if type(value) not in (int, float) or type(now) not in (int, float):
        return None
    if type(value) is int and not 0 < value <= 253402300799:
        return None
    if type(now) is int and not 0 < now <= 253402300799:
        return None
    # oauth-check-e: a NaN/inf clock made every future/TTL
    # comparison False, so tampered future stamps passed.
    if type(now) is float and (
            not math.isfinite(now) or not 0 < now <= 253402300799):
        return None
    created = float(value)
    if not math.isfinite(created) or created <= 0:
        return None
    if created > now + PENDING_FUTURE_SKEW:
        return None
    return created


MAX_ENDPOINT = 2000


def endpoint_text_or_none(value: Any) -> Optional[str]:
    """Endpoint/redirect URL text: exact bounded, no control,
    no secret-shaped query/fragment riding into logs or forms."""
    text = _exact_text(value, MAX_ENDPOINT)
    # ci49: ``http://127.0.0.1:9000/token`` is an endpoint,
    # not a labelled credential; only an actual secret value
    # in the URL refuses on this face.
    from src.common.grant_value import _split_secret
    if text is None or text != text.strip() or _has_control(text) \
            or any(ch.isspace() for ch in text) \
            or contains_secret(text) or _split_secret(text) \
            or _secret_shaped(text.partition("?")[2]) \
            or _secret_shaped(text.partition("#")[2]):
        return None
    # oauth-check-f: a backslash endpoint is read as a slash by
    # browser/WHATWG parsers (https:\\evil, host\@evil) -- a
    # second endpoint identity; refuse, never rewrite.
    if "\\" in text:
        return None
    # oauth-check-d: a fullwidth/shadow spelling is a second
    # endpoint identity, and a percent-encoded secret is the
    # same secret; both read None, never silently rewritten
    # (redirect matching is exact at the provider).
    if unicodedata.normalize("NFKC", text) != text:
        return None
    from urllib.parse import unquote
    decoded = unquote(text)
    if decoded != text and (contains_secret(decoded)
                            or _split_secret(decoded)):
        return None
    # oauth-check-h: encoded dot segments (%2e%2e, ..%2f,
    # double-encoded) address a different path than spelled;
    # refuse, never rewrite (catalog-check-h base_url parity).
    path = text.partition("?")[0].partition("#")[0]
    authority = path.split("://", 1)[-1]
    host = authority.split("/", 1)[0].rsplit("@", 1)[-1]
    # oauth-check-i: a variant-dot/hyphen host
    # (vault。example.com) is a second endpoint identity
    # beside the spelled host; refuse, never rewrite.
    if any(ch in host for ch in "。｡‐‑‒–—−【】"):
        return None
    # oauth-check-j: a bracket-wrapped non-IP host
    # ([alice].example.com) and wrapped path segments are a
    # second endpoint identity beside the spelled endpoint.
    if "[" in host or "]" in host:
        import ipaddress
        closing = host.find("]")
        if not host.startswith("[") or closing < 0:
            return None
        try:
            ipaddress.ip_address(host[1:closing])
        except ValueError:
            return None
    path = authority[authority.find("/"):] if "/" in authority else ""
    for segment in path.split("/"):
        # oauth-check-k: chinese-bracket wrapped segments
        # (【alice】) and labelled segments
        # (bank_account-<digits> / pin-code-1234, whose
        # whole-URL labelled gate the URL shape hid) rode
        # the endpoint beside the spelled path; segment
        # judgement is the same secret-shape authority,
        # password-manager segments keep.
        if len(segment) > 2 and segment[0] in "[«(【「『" \
                and segment[-1] in "]»)】」』" \
                or (len(segment) > 1
                    and segment[-1] in "•·。．") \
                or (segment and _secret_shaped(segment)):
            return None
        judged = segment
        for _ in range(3):
            nxt = unquote(judged)
            if nxt == judged:
                break
            judged = nxt
        if judged in DOT_SEGMENTS and segment not in DOT_SEGMENTS \
                or "/" in judged and "/" not in segment \
                and any(part in DOT_SEGMENTS
                        for part in judged.split("/")):
            return None
        # oauth-check-i: variant traversal segments
        # (。。 / ..; / ..⁄ / %2e%2e%5c) address a different
        # path than spelled under downstream parsers.
        folded = judged.translate({
            ord("。"): ".", ord("｡"): ".",
            ord("⁄"): "/", ord("∕"): "/",
            ord("⧸"): "/", ord("╱"): "/",
            ord("\\"): "/"})
        if any(part.split(";", 1)[0] in DOT_SEGMENTS
               for part in folded.split("/")) \
                and segment not in DOT_SEGMENTS:
            return None
    return text


def _plain_copy_or_none(value: Any, budget: list,
                        _allow_keys: Any = ()) -> Optional[Any]:
    """Bounded plain deep copy; secret/invisible text refused.

    Pending custom/ownership must never alias the caller's dict
    (post-hoc mutation rewrites the judged record) and never
    carry a secret-shaped string into provider creation.
    """
    budget[0] -= 1
    if budget[0] < 0:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        if not math.isfinite(value) or abs(value) > 1e15:
            return None
        return value + 0.0 if value == 0 else value
    if type(value) is str:
        if len(value) > 4096 or _has_control(value) \
                or _secret_shaped(value):
            return None
        return value
    if type(value) is list:
        if len(value) > 256:
            return None
        out_list = []
        for item in value:
            judged = _plain_copy_or_none(item, budget)
            if judged is None and item is not None:
                return None
            out_list.append(judged)
        return out_list
    if type(value) is dict:
        if len(value) > 256:
            return None
        out_dict: dict = {}
        seen_keys: set = set()
        for key, item in value.items():
            if type(key) is not str or len(key) > 256 \
                    or _has_control(key) or _secret_shaped(key):
                return None
            # oauth-check-k: sensitive keys (bank_account /
            # pin_code, nested too), synonym-namespace keys
            # and leet shadow duplicates (4uthor beside
            # author) rode pending custom/ownership into
            # provider creation while extra/known dicts
            # already refused them; key judgement delegates
            # to the same sensitive/shadow authorities.
            # author/token_count keep.
            # ci51: pending custom/ownership are server-built
            # records with exact known keys; ``name`` is the
            # custom-config label field, not PII riding in --
            # judging it sensitive made every callback
            # invalid_state.  Only the caller's exact known
            # top-level keys skip the sensitive-key scan;
            # nested/unknown keys still refuse.
            if (key not in _allow_keys and _sensitive_key(key)) \
                    or _shadow_key_identity(key) in seen_keys:
                return None
            seen_keys.add(_shadow_key_identity(key))
            # oauth-check-e: punctuation keys canonicalize too,
            # so !!! and its fullwidth spelling are one key.
            canonical = _canonical_identity(key) \
                if any(ch.isalnum() for ch in key) \
                else unicodedata.normalize("NFKC", key)
            if canonical is None or canonical in out_dict:
                return None
            judged = _plain_copy_or_none(item, budget)
            if judged is None and item is not None:
                return None
            out_dict[canonical] = judged
        return out_dict
    return None


def pending_record_or_none(value: Any, now: float) -> Optional[dict]:
    """Gateway pending-flow record: exact dict, judged fields.

    A tampered record (missing keys, container/secret fields)
    reads None so callback/prune fail closed instead of crashing
    on KeyError or riding containers into provider creation.
    """
    # exact-str keys only: an evil subclass key must never run
    # its eq hook in a lookup, a shadow duplicate of a known
    # field refuses instead of silently riding beside it (e).
    fields = known_fields_or_none(value, {
        "verifier", "created_at", "preset_id", "client_id",
        "redirect_uri", "display_name", "base_url", "protocol",
        "custom", "ownership"})
    if fields is None:
        return None
    created = pending_created_or_none(fields.get("created_at"), now)
    # pkce-check-c: verifier charset delegates to the pkce
    # sole authority -- length/space alone let a tampered
    # pending verifier pass here and fail only at exchange.
    from src.common.pkce_value import verifier_or_none
    verifier = verifier_or_none(fields.get("verifier"))
    if created is None or verifier is None:
        return None
    out: dict = {"verifier": verifier, "created_at": created}
    for key, high in (("preset_id", 100), ("client_id", MAX_CLIENT_ID),
                      ("redirect_uri", MAX_ENDPOINT),
                      ("display_name", 200), ("base_url", MAX_ENDPOINT),
                      ("protocol", 100)):
        raw = fields.get(key)
        if raw is None:
            out[key] = None
            continue
        if type(raw) is not str or len(raw) > high \
                or _has_control(raw) or _secret_shaped(raw):
            return None
        if key in ("redirect_uri", "base_url"):
            judged = endpoint_text_or_none(raw)
        elif key == "display_name":
            judged = oauth_label_or_none(raw, high)
        elif key == "client_id":
            judged = client_id_or_none(raw)
        else:
            judged = _identity_or_none(raw.strip())
        if judged is None:
            return None
        out[key] = judged
    for key, allow in (
            ("custom", {"name", "authorization_url", "token_url",
                        "client_id", "redirect_uri", "scopes",
                        "client_secret_ref",
                        "extra_authorize_params"}),
            ("ownership", {"space_id", "company_id", "agent_id"})):
        raw = fields.get(key)
        if raw is None:
            out[key] = None
            continue
        if type(raw) is not dict:
            return None
        judged_copy = _plain_copy_or_none(raw, [4096], allow)
        if judged_copy is None:
            return None
        out[key] = judged_copy
    return out
