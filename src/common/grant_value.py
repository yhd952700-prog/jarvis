"""Grant shape judgement (grant check 2026-12-26).

Single authority for the grant faces not owned elsewhere:
connect-apps L2 Space / L3 tool grants and visible-bot lists,
RBAC role grants, and GDPR consent grants.  Capability /
sovereignty / export grants stay with ``capability_value``,
permission-centre grants with ``permission_value``, host-command
grants with ``shell_value`` -- this module delegates token / enum /
flag judgement to ``capability_value``.

Before this, each face read its own inputs loosely:
``enabled="false"`` enabled a Space grant, a bare-string
visible-bot list ``"alice"`` granted wildcard tool access to the
single-character agents a/l/i/c/e, ``is_root="false"`` bypassed
the account-owner check, stored garbage grant rows (``enabled``
text ``"false"``, bogus access/policy) authorized reads, RBAC
role grants crashed after half-applying, a bare-string role set
substring-matched the required role, and a bare-string consent
scope substring-matched narrower scopes.  Write faces refuse
(None / caller raises); read faces clean garbage to
disabled/denied and never match a real grant.
"""
from __future__ import annotations

import math
import unicodedata
from itertools import islice
from typing import Any, List, Optional, Tuple

from .capability_value import (
    audit_text_or_none, enum_value_or_none, single_line_or_none,
    text_or_none, true_flag)
from .principal_names import (
    RESERVED_PRINCIPAL_PREFIX, UNASSIGNED_PRINCIPAL,
    identity_edge_refused, identity_shape_refused,
    is_reserved_role_principal, normalize_principal,
    shadow_fold_text as _fold_shadow)
from src.common.policy_value import is_noncharacter

MAX_GRANT_ID_CHARS = 256
MAX_GRANT_ITEMS = 1000
MAX_CONSENT_SECONDS = 100 * 365 * 24 * 3600
MAX_CONSENT_MAP_ITEMS = 10000
# Read-face prefix masking (grant-check-g): garbage/false rows
# before the real rows must not hide them, so scanning continues
# past them -- total rows scanned and rows actually judged
# (secret scans) stay bounded separately.
MAX_CONSENT_MAP_SCAN = 200000
MAX_STORED_SCAN = 100000
MAX_STORED_JUDGED = 10000
MAX_GRANT_ID_RAW_CHARS = 4096
MAX_EVIDENCE_CHARS = 8192
DEFAULT_EVIDENCE_CHARS = 1024

__all__ = [
    "MAX_CONSENT_SECONDS", "MAX_GRANT_ITEMS", "actor_or_none",
    "consent_epoch_or_none",
    "consent_evidence_or_none", "consent_flag_or_none",
    "consent_map_or_empty",
    "consent_scope_or_none", "enum_or_none",
    "expires_seconds_or_none", "grant_id_or_none", "grant_ids_or_none",
    "grant_reason_or_none", "lease_grant_id_or_none",
    "stored_consent_on",
    "lease_grant_ttl_or_none", "stored_enabled", "stored_grant_ids",
    "text_or_none", "true_flag",
]


_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


def _shadow_glyph(text: str) -> bool:
    """Private-use / unassigned codepoints are shadow glyphs.

    They render as whatever a local font invents (or nothing),
    so ``alice`` + PUA is a second visual identity beside the
    bare name (consent-check-h 20261228; catalog/plugin/voice
    label authorities already refuse Co/Cn).
    """
    return any(unicodedata.category(ch) in ("Co", "Cn")
               for ch in text)


# Shadow judgement fold delegates to the one authority in
# principal_names (principal-check-h deleted the
# grant-check-g table copy).


def _squashed_shadow(text: str) -> str:
    return "".join(_fold_shadow(text).split())


# ci48: hot judgement paths re-judge the same short benign text
# thousands of times (bounded-store loops, gateway startup); the
# scan below is a large regex/fold battery.  Cache only negative
# results for exact short strings -- secret-shaped text is never
# retained (same rule as session_value's negative cache).
_SPLIT_SECRET_NEGATIVE_CACHE: set = set()


def _split_secret(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _SPLIT_SECRET_NEGATIVE_CACHE:
            return False
        result = _split_secret_scan(text)
        if not result:
            if len(_SPLIT_SECRET_NEGATIVE_CACHE) >= 8192:
                _SPLIT_SECRET_NEGATIVE_CACHE.clear()
            _SPLIT_SECRET_NEGATIVE_CACHE.add(text)
        return result
    return _split_secret_scan(text)


def _split_secret_scan(text: str) -> bool:
    """Space/combining-mark split secret is the same secret.

    ``sk- <token>`` and ``sk-`` + combining mark + token bypassed
    the exact scan and rode into consent identity/evidence/reason
    (consent-check-f 20261227); adjacent-token joins of the
    mark-stripped spelling judge the same as the compact secret.
    """
    from .redaction import contains_secret

    # Long text: joining every adjacent token pair is
    # quadratic (400k benign words ~20s, session-check-h).
    # A split secret needs a stem; judge bounded windows
    # around stem hits only, benign long text stays linear.
    if len(text) > 8192:
        import re as _re_long

        return any(
            _split_secret_scan(
                text[max(0, m.start() - 64):m.end() + 192])
            for m in _re_long.finditer(
                r"(?i)sk|ghp|gho|ghu|ghs|ghr|github|akia|asia|"
                r"aiza|xox|api|password|secret|token|bearer|"
                r"private|glpat|gsk|hf_|npm|pypi|eyj|whsec|"
                r"shpat|sq0atp|ya29", text))

    # A redaction marker carries no credential (ci-cluster
    # shard38): diagnostics redacts a leaked key to
    # ``sk-***REDACTED***`` and the punctuation-deleting variants
    # below reassembled ``sk-REDACTED`` as a fresh secret, so the
    # whole redacted log was dropped and model_health reported
    # unknown for an invalid_key line.  Strip the marker and
    # judge the rest; a real secret beside it still refuses.
    import re as _re_marker

    _unmarked = _re_marker.sub(
        r"\*{2,}[A-Za-z-]*REDACTED\*{2,}", "", text,
        flags=_re_marker.IGNORECASE)
    if _unmarked != text:
        return _split_secret(_unmarked)

    # Homoglyph / unicode-dash secret is the same secret
    # (grant-check-m 20261228: Cyrillic ``s\u043a-`` and
    # U+2010/U+2011/U+2212 dash spellings rode reason/evidence
    # past the exact scan; the shadow fold already maps the
    # homoglyph to ``sk-``).  Judge the folded/NFKC/dash-
    # normalised copy too; prose (``caf\u00e9``, ``well-known``)
    # folds to a non-secret and keeps.  The copy is a fixed
    # point of fold/NFKC/dash-normalisation, so recursion ends.
    import re as _re_gate

    _dashes = dict.fromkeys(
        map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015"
                 "\u2212\ufe58\ufe63\uff0d"), "-")
    _folded = unicodedata.normalize(
        "NFKC", _fold_shadow(text)).translate(_dashes)
    if _folded != text and (
            contains_secret(_folded)
            or _re_gate.search(
                r"(?i)sk|ghp|gho|github|akia|xox|api|password|"
                r"secret|token|bearer|private", _folded)
            and _split_secret(_folded)):
        return True

    # Encoded split secret is the same secret (grant-check-l
    # 20261228: ``&#115;k-`` / ``%73k-`` / ``\\u0073k-``
    # spellings rode reason/evidence/id past the separator
    # scan; owner/registry faces already judged decoded
    # copies).  Decoded copies are strictly shorter, so the
    # recursion terminates; prose (``100% coverage``,
    # ``rock & roll``) decodes to itself or a non-secret.
    import html
    import re as _re
    from urllib.parse import unquote

    decoded = text
    for _ in range(3):
        nxt = _re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)),
            _re.sub(r"\\x([0-9a-fA-F]{2})",
                    lambda m: chr(int(m.group(1), 16)),
                    unquote(html.unescape(decoded))))
        if nxt == decoded:
            break
        decoded = nxt
        if contains_secret(decoded):
            return True
    if decoded != text and len(decoded) < len(text) \
            and _split_secret(decoded):
        return True

    raw = text.split()
    tokens = ["".join(
        ch for ch in token
        if not unicodedata.category(ch).startswith("M"))
        for token in raw]
    # Callers already exact-scanned the whole text: only joins
    # and mark-stripped spellings are new shapes to judge.
    candidates = [token for token, orig in zip(tokens, raw)
                  if token != orig]

    def _joins(parts):
        # A split secret is ASCII fragments; joining CJK prose
        # tokens fabricated a credential assignment out of
        # "Key：请去掉 api_key 字段" (ci39 vendor refusal).
        return ["".join(parts[i:i + n])
                for i in range(len(parts))
                for n in (2, 3, 4) if i + n <= len(parts)
                and all(part.isascii() for part in parts[i:i + n])]

    candidates += _joins(tokens)
    # Separator-split spellings judge the same (grant-check-g):
    # ``sk-/ <token>`` / ``sk-|<token>`` / ``sk-: <token>`` rode
    # reason/evidence/id past the space-join scan.  Dot/middle-dot
    # and underscore splits are the same secret too
    # (consent-check-h 20261228: ``sk-.``/``s.k-``/``sk_-``/
    # ``ghp/.`` spellings rode identity/reason/evidence): deleting
    # the separators or folding them to ``-``/``_`` all judge.
    soft = "/|:.·"
    hard = soft + "_-"
    variants = [
        ["".join(ch for ch in token if ch not in soft)
         for token in tokens],
        ["".join(ch for ch in token if ch not in hard)
         for token in tokens],
        ["".join("-" if ch in soft else ch for ch in token)
         for token in tokens],
        ["".join("_" if ch in soft else ch for ch in token)
         for token in tokens],
        ["".join("-" if ch in hard else ch for ch in token)
         for token in tokens],
        ["".join("_" if ch in hard else ch for ch in token)
         for token in tokens],
    ]
    # A run of separators is one separator (``ghp/.`` + token
    # folds to the ``ghp_`` spelling, consent-check-h).
    # Every punctuation separator is the same split
    # (grant-check-j 20261228: ``sk-#``/``sk-\\``/``sk-@`` and
    # the rest of ASCII punctuation rode reason/evidence/id
    # past the soft/hard separator table; egress-check-e
    # compact precedent).  Deleting the run or folding it to
    # ``-``/``_`` all judge; prose without a secret shape
    # (``docs/guide: intro``) keeps.
    import re

    # ASCII punctuation only: CJK prose is content, not a
    # separator -- folding it turned "去掉 api_key 字段" into
    # a credential-assignment shape (ci39 vendor refusal).
    # ``-``/``_``/``.``/``/`` stay out: they are secret-internal
    # or soft separators above, and folding the dash turned
    # ``s,k-...`` into ``sk...``/``s-k-...``, neither of which
    # scans as a secret (broker-check-b rebase regression).
    punct = re.compile(r"[!-,:-@\[-`{-~]+")
    variants += [
        [punct.sub(repl, token) for token in tokens]
        for repl in ("", "-", "_")]
    # Deleting every punctuation run also deletes the canonical
    # ``-``/``_`` inside the credential (``s,k-…`` -> ``sk…``,
    # never the ``sk-…`` shape; chain-check-d found delegate-e
    # red after ci39).  Deleting only the non-canonical
    # separators reassembles ``sk-…``/``ghp_…`` exactly.
    punct_other = re.compile(r"[!-,\./:-@\[-^`{-~]+")
    variants.append(
        [punct_other.sub("", token) for token in tokens])
    # Unicode dash/middle-dot separators are the same split
    # (ci40 isolation: ``s\u2013k-`` en-dash rode Space ids past
    # the ASCII punctuation table).  Deleting only these
    # dash-like marks reassembles the canonical spelling;
    # CJK prose punctuation stays content.
    uni_dash = re.compile(
        "[\u00b7\u2010-\u2015\u2027\u2212\u30fb\uff0d]+")
    variants.append(
        [uni_dash.sub("", token) for token in tokens])
    variants.append(
        [punct_other.sub("", uni_dash.sub("", token))
         for token in tokens])
    # Non-ASCII separator runs are the same split
    # (consent-check-l 20261228: ``sk-`` + CJK/emoji/symbol +
    # token rode identity/reason/evidence past the ASCII
    # separator tables).  Deleting/folding the run reassembles
    # the canonical spelling; accented prose folds to a
    # non-secret and keeps.
    nonascii = re.compile(
        r"(?<=[A-Za-z0-9_-])[^\x00-\x7f]+(?=[A-Za-z0-9_-])")
    variants += [
        [nonascii.sub(repl, token) for token in tokens]
        for repl in ("", "-", "_")]

    for chars in (soft, hard):
        pattern = re.compile("[" + re.escape(chars) + "]+")
        variants.append([pattern.sub("-", token)
                         for token in tokens])
        variants.append([pattern.sub("_", token)
                         for token in tokens])
    # Dedupe identical variants/candidates (sample-check-b):
    # prose tokens carry no separators, so every variant list
    # equals the token list and its joins duplicate the base
    # joins; judging each distinct candidate once is the same
    # verdict, while long training text previously burned
    # 11-26s per field re-judging duplicates.
    seen_variants = {tuple(tokens)}
    for variant in variants:
        key = tuple(variant)
        if key in seen_variants:
            continue
        seen_variants.add(key)
        candidates += [token for token, orig in zip(variant, tokens)
                       if token != orig]
        candidates += _joins(variant)
    # Candidate prescreen (ci45): a join/variant with no
    # secret marker fragment and no long credential-shaped
    # run cannot scan as a secret; judging every join of a
    # 12k document through the full battery took minutes
    # and fabricated labelled shapes from prose joins.
    _markers = (
        "sk", "ghp", "gho", "ghu", "ghs", "ghr", "github",
        "akia", "asia", "aiza", "ya29", "xox", "eyj", "bearer",
        "basic", "authorization", "password", "passwd",
        "secret", "token", "credential", "private",
        "cookie", "session", "client", "access", "refresh",
        "magic", "invite", "reset", "verification",
        "activation", "recovery", "backup", "license", "dsn",
        "jwt", "auth", "otp", "totp", "mfa", "pwd", "signing",
        "master", "encryption", "webhook", "database",
        "connection", "approval", "alipay", "wechat", "ssh",
        "begin", "npm", "pypi", "glpat", "gsk", "xai", "hf_",
        "r8_", "tvly", "fc-", "sbp", "dop", "ltai", "akid",
        "sg.", "sq0", "eaac", "api_key", "api-key", "apikey",
        "p@", "s3cret", "t0ken", "k3y", "w0rd", "s.k", "g.h",
        "a.p")

    import re as _re_marker
    _marker_re = _re_marker.compile(
        "|".join(_re_marker.escape(m) for m in _markers),
        _re_marker.I)
    _run_re = _re_marker.compile(r"[A-Za-z0-9+/=_-]{32,}")

    def _candidate_worth_judging(candidate: str) -> bool:
        return bool(_marker_re.search(candidate)
                    or _run_re.search(candidate))

    if any(contains_secret(candidate)
           for candidate in dict.fromkeys(candidates)
           if _candidate_worth_judging(candidate)):
        return True
    # Synonym labels split by a non-ASCII separator judge as
    # the folded label (consent-check-l: ``magic`` + CJK +
    # ``link <token>`` / ``pass`` + CJK + ``word <token>``);
    # judgement delegates to the payload secret-text
    # authority, gated on a secret-ish word so ordinary
    # non-ASCII prose is never scanned as a credential.
    copies = _nonascii_separator_copies(text)
    if copies and any(re.search(
            r"(?i)password|secret|token|magic|invite|reset|"
            r"api|private|credential|bearer|session|client",
            copy) for copy in copies):
        from .payload_value import secret_text

        if len(text) <= 2048:
            return any(secret_text(copy) for copy in copies)
        # Long document: full secret_text on each folded copy
        # recurses into this judgement over the whole text
        # (minutes on a capability map, ci45).  Exact/split
        # shapes already judged above; the folded copies only
        # add the labelled-assignment shape, judged directly
        # by the payload label pattern + synonym leaf.
        from .compliance_value import _synonym_spaced_secret
        from .payload_value import _SECRET_TEXT

        return any(_SECRET_TEXT.search(copy)
                   or _synonym_spaced_secret(copy)
                   for copy in copies)
    return False


def _nonascii_separator_copies(text: str) -> List[str]:
    """Copies folding a non-ASCII separator run to ASCII.

    A CJK/emoji/symbol char glued between ASCII fragments is
    the same separator as space/underscore/colon:
    ``sk-`` + CJK + token, ``magic`` + CJK + ``link <token>``
    and a Chinese PII label + CJK + digits rode identity /
    reason / evidence past every ASCII-separator scan
    (consent-check-l 20261228).  Only runs flanked by ASCII
    alphanumerics (or the last char of a run before an ASCII
    value, for Chinese labels) fold, so ordinary Chinese
    prose and accented words (café, naïve) keep; judgement of
    each copy delegates to the secret/PII authorities.
    """
    import re

    if text.isascii():
        return []
    copies = []
    interior = re.compile(
        r"(?<=[A-Za-z0-9_-])[^\x00-\x7f]+(?=[A-Za-z0-9_-])")
    if interior.search(text):
        copies += [interior.sub(repl, text)
                   for repl in ("", " ", "_", ":")]
    # Bracket punctuation is grouping, not a label separator:
    # "签名密钥（JWT/SECRET_KEY）" is a finding title naming
    # env vars, not "密钥：<value>" (ci45).
    boundary = re.compile(
        r"(?<=[^\x00-\x7f])"
        r"[^\x00-\x7f\uff08\uff09\u3010\u3011\u300c\u300d"
        r"\u300e\u300f\u300a\u300b\u3008\u3009\u3014\u3015"
        r"\uff0c\u3002\uff1b\uff1a\uff1f\uff01\u3001]"
        r"(?=[A-Za-z0-9])")
    if boundary.search(text):
        copies += [boundary.sub(repl, text)
                   for repl in ("\uff1a", " ")]
    return [copy for copy in dict.fromkeys(copies)
            if copy != text]


def _nonascii_fold_pii(text: str) -> bool:
    """Labelled PII split by a non-ASCII separator (see
    ``_nonascii_separator_copies``); PII judgement delegates
    to the redaction authority on the folded copies."""
    copies = _nonascii_separator_copies(text)
    if not copies:
        return False
    from .redaction import pii_violations

    return any(pii_violations(copy) for copy in copies)


def _labelled_bad(text: str) -> bool:
    """Hyphen-labelled PII/synonym-secret/leet text (m).

    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``passw0rd`` rode grant identity, reason and evidence
    beside the tag/department/profile faces that already
    refused them; judgement delegates to the profile
    labelled-text authority, prose/bare email keep.
    """
    # Count/prose mentions are not labelled values
    # (consent-check-l guard: "token count is 3" reason
    # keeps); a value tail after count still refuses via
    # the delegate when it is long/digit-bearing beyond a
    # plain count.
    import re as _re_count

    if _re_count.fullmatch(
            r"(?i)(?:token|password|secret|api key|magic link|pin)"
            r" (?:count|total|usage)(?: is)? \d{1,9}", text):
        return False
    # Spaced prose without a value tail keeps ("password
    # manager review", consent-check-l guard); hyphen/
    # underscore labelled values and digit/long tails
    # still refuse via the delegate.
    # ci49: an id field mention (api_key_id: abc123) names
    # an identifier, not the credential value itself.
    if _re_count.fullmatch(
            r"(?i)[a-z0-9_]*_id\s*[:=]\s*[A-Za-z0-9._-]{1,64}",
            text):
        return False
    words = text.split()
    if len(words) > 1 and all(
            word.isalpha() and len(word) <= 10
            for word in words):
        return False
    # Delegate to the mascot labelled wrapper (grant-check-q
    # 20261228: bank_account-/account_number-/national_id-
    # values and ``my pin is <digits>`` rode grant identity/
    # reason/evidence beside the mascot face that already
    # refused them; the wrapper delegates to the profile
    # authority, no second table here).
    from .mascot_value import _labelled_bad_text

    return _labelled_bad_text(text)


def _overlay(text: str) -> bool:
    """Overlay/strike marks split one visual name in audit
    text too (grant-check-p); delegate to principal authority."""
    from .principal_names import overlay_mark_refused

    return overlay_mark_refused(text)


def _leading_mark(text: str) -> bool:
    """A leading combining mark has no base letter to attach to.

    It renders on a dotted circle / space, so mark+alice is a
    second visual identity beside alice -- approval authority
    already refused it while grant identity/reason/evidence
    accepted it (consent-check-i 20261228).  Composed accents
    (café) keep.
    """
    return bool(text) and unicodedata.category(text[0]).startswith("M")


def _colon_shadow(text: str) -> bool:
    """ADS / device / edge / double colon is a shadow identity.

    ``CON:ads`` addresses the CON device stream, ``alice::$DATA``
    the default data stream, and edge/double/space-adjacent
    colons are label shadows beside the bare name -- approval
    component identity refused every colon while grant faces
    accepted these (consent-check-i 20261228).  A single inner
    colon between name parts (``llama3:8b`` model scope) keeps.
    """
    from .path_value import _windows_alias_stem

    if "::" in text or text.startswith(":") or text.endswith(":") \
            or ": " in text or " :" in text:
        return True
    head = text.split(":", 1)[0]
    return ":" in text and _windows_alias_stem(head)


def _encoded_shadow(text: str) -> bool:
    """Percent-encoded separator/control/namespace is a shadow.

    ``alice%3aads`` / ``%2e%2e%2falice`` / ``human%3aalice`` /
    ``alice%00bob`` (and double-encoded spellings) rode grant
    identity beside the bare name, so a withdrawal for alice
    never reached them (consent-check-i 20261228; space
    authority already refused encoded traversal).  A bare
    percent in prose (``100% coverage``) keeps.
    """
    import re
    from urllib.parse import unquote

    encoded = [chr(int(pair, 16)) for pair in
               re.findall(r"%([0-9A-Fa-f]{2})", text)]
    if not encoded:
        return False
    # An encoded colon/slash/backslash/control is itself the
    # shadow separator, whatever the decoded shape reads as.
    if any(ch in ":/\\" or ord(ch) < 0x20 or ord(ch) == 0x7f
           for ch in encoded):
        return True
    # Percent-encoded word characters are a second spelling
    # of the same token (grant-check-k: ``pay%5finvoice``
    # beside ``pay_invoice``, ``alice%2ealice``; permission
    # identity already refused them).  A bare percent in
    # prose (no hex pair) keeps.
    if any(ch.isalnum() or ch in "_-." for ch in encoded):
        return True
    decoded = text
    for _ in range(3):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    if decoded == text:
        return False
    from .approval_value import _reserved_identity
    from .path_value import _windows_alias_stem

    return any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in decoded) \
        or "/" in decoded or "\\" in decoded \
        or _reserved_identity(decoded) \
        or _colon_shadow(decoded) \
        or _windows_alias_stem(decoded.split(":", 1)[0]) \
        and ":" in decoded


def _named_entity_shadow(text: str) -> bool:
    """Named HTML entity is a second spelling of the identity.

    The principal shape authority lists a handful of entities
    (``&amp;``/``&copy;``/...), but the full HTML5 set decodes
    beside the bare name too: ``alice&sol;bob`` /
    ``alice&colon;ads`` / ``alice&Tab;bob`` / ``caf&eacute;``
    and legacy no-semicolon ``alice&copybob`` rode consent
    identity/scope/map while a withdrawal for the bare name
    never reached them (consent-check-k 20261228).  A bare
    ampersand in prose (``fish & chips``, ``AT&T``) and an
    unknown name (``&unknownbob`` decodes to itself) keep.
    """
    import re
    from html.entities import html5

    for match in re.finditer(r"&([A-Za-z][A-Za-z0-9]*)(;?)", text):
        name, semi = match.groups()
        if semi and name + ";" in html5:
            return True
        # Legacy entities decode without the semicolon, even
        # glued to following letters (``&copybob`` -> ©bob).
        if any(name[:cut] in html5
               for cut in range(2, len(name) + 1)):
            return True
    return False


def _c1_control(text: str) -> bool:
    """C1 controls (U+0080-U+009F) are log/terminal injection.

    Audit/evidence judgement refused C0/DEL/bidi but let the
    whole C1 band ride consent reason/evidence, including
    NEL (U+0085, a line break) and CSI (U+009B, terminal
    escape) (consent-check-k 20261228; candidate/excerpt/
    subtitle authorities already refuse C1).
    """
    return any(0x80 <= ord(ch) <= 0x9f for ch in text)


def _canonical_identity(value: Any) -> Optional[str]:
    """Canonical spelling of a grant identity, or None.

    Shape/secret refusal lives in ``_identity_shape_refused``
    / ``_split_secret``; this is only the folding every face
    shares (strip, NFKC, principal, Zs, ``human:`` prefix).

    ``human:`` spellings and NFC/NFD fold to the one principal
    (``principal_names`` authority) and reserved spellings
    (``role:`` / ``principal:`` / ``__unassigned__``) never become
    a grant identity (grant-check-f 20261227: a visible-bot /
    authorized-user list could carry the Casbin role subject or
    a shadow spelling of the owner).  Zs variants and whitespace
    runs are one identity too (consent-check-f: a withdrawal for
    ``marketing emails`` left the NBSP-spelled grant alive),
    noncharacters / pure-mark / pure-punctuation names have no
    visible substance, and reserved/human spellings split by
    spaces judge as the reserved/human spelling itself.
    """
    if type(value) is not str or len(value) > MAX_GRANT_ID_RAW_CHARS:
        return None
    # Padding is not identity: a legit name padded with 1000
    # spaces was refused by raw length (grant-check-g); the raw
    # scan stays bounded, the canonical cap still applies.
    judged = single_line_or_none(value.strip(), MAX_GRANT_ID_CHARS)
    if judged is None:
        # A bare email is an identity, not a credential
        # (consent-check-m: single_line secret shape refused
        # alice@example.com while f/h/i/k guards and the
        # principal/label faces keep it); exact shape only,
        # labelled email still refuses downstream.
        import re as _re_email

        stripped = value.strip()
        if len(stripped) <= MAX_GRANT_ID_CHARS and _re_email.fullmatch(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                stripped):
            judged = stripped
        else:
            return None
    # Fullwidth spelling is the same identity, never a second
    # one beside it (consent-check-g 20261228: a withdrawal for
    # alice/marketing never reached the fullwidth grant, and
    # stored lists/maps carried both spellings as two grants).
    judged = unicodedata.normalize("NFKC", judged)
    canonical = normalize_principal(judged)
    canonical = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in canonical).split())
    while _squashed_shadow(canonical).startswith("human:"):
        # Split on the first colon spelling (ascii or fullwidth);
        # a shadow human: prefix is the human: prefix itself.
        cut = min((i for i, ch in enumerate(canonical)
                   if ch in ":\uff1a"), default=-1)
        if cut < 0:
            return None
        canonical = normalize_principal(canonical[cut + 1:].strip())
        canonical = " ".join(
            "".join(" " if unicodedata.category(ch) == "Zs" else ch
                    for ch in canonical).split())
        if not canonical:
            return None
    # Compatibility expansion must not widen the cap
    # (grant-check-m 20261228: 200 ligature chars judged
    # under the raw cap, then NFKC expanded to a 400-char
    # canonical identity).
    if len(canonical) > MAX_GRANT_ID_CHARS:
        return None
    return canonical


def _identity_shape_refused(canonical: str) -> bool:
    """Every non-secret refusal ``grant_id_or_none`` applies.

    Shared with the stored-row cheap pre-filter so garbage
    rows are recognised without the secret scan and never eat
    the judged-row cap (grant-check-n 20261228).
    """
    squashed = _squashed_shadow(canonical)
    # Mixed-script homoglyph spelling (Cyrillic а in alice) is
    # a shadow identity; pure non-Latin names keep.  Reserved
    # placeholder spellings never become a grant identity
    # (consent-check-g 20261228).
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", canonical)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    homoglyph = any(ch.isascii() and ch.isalpha()
                    for ch in canonical) \
        and _fold_shadow(canonical) != demarked
    # Namespace prefixes are second identities beside the bare
    # name (agent:/bot:/space:/owner:/system:/... and separator
    # spellings human/alice), and enclosing marks are shadow
    # suffixes -- approval authority already refused both while
    # grant faces accepted them (grant-check-i2 20261228).
    from .approval_value import _invisible, _reserved_identity
    from .path_value import _windows_alias_stem
    from .principal_names import overlay_mark_refused

    # Windows device stems / trailing-dot / slash-path spellings
    # are second identities beside the bare name -- a withdrawal
    # for alice never reached the ``alice.`` grant and ``CON``
    # rode scope/map/stored lists as a principal
    # (consent-check-h 20261228; approval/budget/voice/member
    # faces already refuse them).  Version dots (``1.0``), model
    # colons (``llama3:8b``) and spaced purposes keep.
    # ADS stream suffix on any head is the bare identity on
    # Windows, never a second grant (grant-check-k:
    # ``alice:ads`` / ``alice:$DATA``; owner/permission
    # already refused them).
    if squashed.endswith((":ads", ":$data")):
        return True
    # Entity/wrapped/edge second identity (grant-check-l
    # 20261228: ``&#97;lice`` / ``(alice)`` / ``.alice`` /
    # ``alice,`` / ``alice:ads.txt`` / ``a..b`` rode grant
    # identity beside ``alice`` while principal/owner/
    # registry already refused them).  Judgement delegates
    # to the principal_names shape/edge authority, no second
    # table; the ``*`` wildcard and spaced purposes keep.
    if canonical != "*" and (identity_shape_refused(canonical)
                             or identity_edge_refused(canonical)):
        return True
    # QP/variant-punctuation second identity (grant-check-o
    # 20261228: ``alice=20bob`` / ``role=3aadmin`` /
    # ``alice。bob`` / ``alice‐bob`` / ``agent∶alice`` rode
    # grant identity beside the bare name while catalog/label
    # faces already refused them).  Judgement delegates to
    # the catalog encoded-variant authority; spaced purposes
    # and mary-ann/alice.bob/model colons keep.
    from .catalog_value import _encoded_variant_refused

    if _encoded_variant_refused(canonical):
        return True
    # Namespace prefix split by a non-ASCII separator is the
    # same second identity (consent-check-l 20261228:
    # ``role``/``human``/``subject`` + CJK + name rode beside
    # the bare name while colon/variant spellings refused);
    # ordinary non-ASCII names keep.
    import re as _re_ns

    if _re_ns.match(
            r"(?i)(?:role|principal|subject|login|chief|human|"
            r"agent|bot|space|owner|system|session|guest|"
            r"viewer|assistant|account|person|identity|contact|"
            r"operator|sender|author|creator|approver|reviewer|"
            r"manager|leader|staff|worker)"
            r"[^\x00-\x7f]+[A-Za-z0-9]",
            canonical):
        return True
    # Synonym namespace prefixes are the same second identity
    # (grant-check-q 20261228: account:/person:/identity:/
    # contact:/operator:/sender:/author:/creator:/approver:/
    # reviewer:/manager:/leader:/staff:/worker:alice rode
    # grant identity beside the bare name while mascot/owner
    # already refused them); read:docs/llama3:8b keep.
    if _re_ns.match(
            r"(?i)(?:account|person|identity|contact|operator|"
            r"sender|author|creator|approver|reviewer|manager|"
            r"leader|staff|worker):",
            canonical):
        return True
    # Injection separators split one identity into two in
    # downstream lists/logs: ``alice;bob`` / ``alice|bob`` /
    # ``alice,bob`` / ``alice#bob`` rode consent identity
    # while assignment/protocol authorities already refused
    # the same set (consent-check-k 20261228).  Email/model
    # colon/apostrophe/spaced purpose keep.
    # Combining overlay/strike marks split one visual name
    # (grant-check-p 20261228: a+U+0336+lice rode grant
    # identity beside alice while principal/actor/approval
    # already refused them); judgement delegates to the
    # principal overlay authority, composing accents keep.
    if homoglyph or _reserved_identity(canonical) \
            or overlay_mark_refused(canonical) \
            or _invisible(canonical) or _shadow_glyph(canonical) \
            or _leading_mark(canonical) or _colon_shadow(canonical) \
            or _encoded_shadow(canonical) \
            or _named_entity_shadow(canonical) \
            or any(ch in ";|<>?#," for ch in canonical) \
            or _windows_alias_stem(canonical) \
            or canonical.endswith(".") \
            or "/" in canonical or "\\" in canonical \
            or any(ch in "\u2044\u2215\u29f8\u29f5\u2571"
                   for ch in canonical):
        return True
    if not canonical or any(_noncharacter(ch) for ch in canonical) \
            or not (canonical == "*"
                    or any(ch.isalnum() for ch in canonical)) \
            or is_reserved_role_principal(canonical) \
            or squashed == UNASSIGNED_PRINCIPAL \
            or squashed.startswith(
                (RESERVED_PRINCIPAL_PREFIX, "role:")):
        return True
    return False


def grant_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line grant identity, canonical, or None."""
    canonical = _canonical_identity(value)
    if canonical is None or _identity_shape_refused(canonical) \
            or _split_secret(canonical) or _labelled_bad(canonical):
        return None
    # Labelled PII split by a non-ASCII separator is the same
    # labelled value (consent-check-l: Chinese ID label + CJK
    # + digits rode as an identity while colon/space forms
    # refused); judgement delegates to the redaction PII
    # authority on the folded copies.
    copies = _nonascii_separator_copies(canonical)
    if copies:
        from .redaction import pii_violations

        if any(pii_violations(copy) for copy in copies):
            return None
    return canonical


def _shadow_dup(ident: str, seen_plain: set,
                seen_shadow: set) -> bool:
    """Collection identity: case/leet spellings are one grant.

    ``4lice`` beside ``alice`` rode one list/map as two grants
    and a withdrawal for one spelling never reached the other
    (grant-check-q 20261228); shadow judgement delegates to
    the retention ``shadow_word`` authority (1 folds l/i).
    Separator spellings without leet (mary-ann/maryann) stay
    distinct grants; first spelling wins.
    """
    plain = ident.casefold()
    if plain in seen_plain or plain in seen_shadow:
        return True
    if any(ch in "013457@$" for ch in ident):
        from .retention_value import shadow_word

        candidates = {shadow_word(ident),
                      shadow_word(ident.replace("1", "i"))}
        if candidates & seen_plain \
                or candidates & seen_shadow:
            return True
        seen_shadow |= candidates
    seen_plain.add(plain)
    return False


def actor_or_none(value: Any) -> Optional[str]:
    """Grant actor: empty allowed, garbage refused (never repr)."""
    if value is None or (type(value) is str and value == ""):
        return ""
    return grant_id_or_none(value)


def grant_ids_or_none(value: Any) -> Optional[List[str]]:
    """Granted identities: bare string is ONE id, garbage None.

    ``None`` reads as the empty list (no visible bots); duplicates
    collapse, order is sorted for a stable stored form.
    """
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) in (set, frozenset):
        if len(value) > MAX_GRANT_ITEMS:
            return None
        value = list(value)
    if type(value) not in (list, tuple) \
            or len(value) > MAX_GRANT_ITEMS:
        return None
    judged = []
    seen_plain: set = set()
    seen_shadow: set = set()
    for item in value:
        ident = grant_id_or_none(item)
        if ident is None:
            return None
        # Case/leet spellings are one grant in a collection
        # (grant-check-p/q); a single identity keeps its
        # case, first spelling in the list wins.
        if not _shadow_dup(ident, seen_plain, seen_shadow):
            judged.append(ident)
    return sorted(judged)


def consent_flag_or_none(value: Any) -> Optional[bool]:
    """Consent decision: only a true bool decides, else None.

    ``"false"`` / ``1`` / a container must never record a grant
    (grant-check-c 20261227: desktop auto-login consent).
    """
    return value if type(value) is bool else None


def stored_consent_on(value: Any) -> bool:
    """Stored consent/opt-out flag: only exactly True is on.

    Stored ``"false"`` / ``1`` / a container never reads as a
    consent decision (consent-check 20261227: a3m absorption
    opt-out).
    """
    return consent_flag_or_none(value) is True


def consent_epoch_or_none(value: Any) -> Optional[float]:
    """Stored consent timestamp: exact finite epoch, else None.

    A numeric string / bool / container / evil-number subclass
    expiry must never resurrect or extend a consent grant
    (consent-check-c 20261227); ``None`` (unset) is the caller's
    to distinguish from garbage.
    """
    # 2100-01-01 cap, the house epoch band (approval/budget/
    # action authorities): a stored expiry in year 9999 read as
    # never-expire and bypassed the 100-year consent lifetime
    # cap (consent-check-h 20261228); garbage expiry reads
    # expired at the caller, never active.
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= 4102444800:
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0 \
            or number > 4102444800:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0 (check f)


def _cheap_grant_candidate(value: Any) -> bool:
    """Cheap shape pre-filter for stored-row scans.

    Rows ``grant_id_or_none`` refuses on sight (non-string,
    empty, injection separators, slash paths, no alphanumeric
    substance) must not eat the judged-row cap and mask real
    grants after a garbage prefix (grant-check-m 20261228:
    10001 ``;bad`` rows hid alice in stored lists and consent
    maps, 10001 duplicate alice rows hid bob).  The wildcard
    keeps; every legit identity passes.
    """
    # Mirror the shape refusal on the canonical spelling
    # (grant-check-n 20261228: distinct filler/entity/
    # encoded/PUA/trailing-dot/ADS/homoglyph/reserved rows
    # passed the old separator pre-filter, ate the judged cap
    # and hid the real grant after them).  Canonical folding
    # keeps legit human:/fullwidth spellings candidates; the
    # exact secret shape is cheap to recognise too.  Split
    # secrets still reach the judged scan.
    if type(value) is not str or len(value) > MAX_GRANT_ID_RAW_CHARS:
        return False
    # Fast raw rejects (each is a shape refusal canonical
    # folding never rescues) keep a garbage-prefix scan cheap;
    # survivors still face the full canonical shape check.
    from .path_value import filler_or_noncharacter

    stripped = value.strip()
    squashed_raw = _squashed_shadow(stripped)
    if not stripped or filler_or_noncharacter(stripped) \
            or _shadow_glyph(stripped) \
            or _named_entity_shadow(stripped) \
            or _encoded_shadow(stripped) \
            or stripped.endswith(".") \
            or squashed_raw.endswith((":ads", ":$data")) \
            or squashed_raw.startswith(("role:", "(", "[", "{")):
        return False
    import re as _re_fast

    if _re_fast.search(
            r"(?i)(?:s(?:[\s._|/-]|[^\x00-\x7f])*k"
            r"|g(?:[\s._|/-]|[^\x00-\x7f])*h"
            r"(?:[\s._|/-]|[^\x00-\x7f])*[poprs])"
            r"(?:[\s._|/-]|[^\x00-\x7f])*[-_][A-Za-z0-9]{8,}",
            stripped):
        return False
    canonical = _canonical_identity(value)
    if canonical is None or _identity_shape_refused(canonical):
        return False
    from .redaction import contains_secret

    if contains_secret(canonical):
        return False
    # Split-secret garbage rows are recognised cheaply too
    # (grant-check-o 20261228: 10001 distinct ``s k-...`` /
    # ``sk_-...`` rows passed the exact scan, ate the judged
    # cap and hid the real grant).  A secret prefix split by
    # space/punctuation is never a legit identity -- the full
    # split scan in grant_id_or_none refuses it -- so the
    # cheap prefix shape only skips the judged scan.
    import re

    # Non-ASCII separators split the prefix the same way
    # (consent-check-l: 10001 ``sk-`` + CJK + token rows hid
    # alice); synonym/PII rows split by a non-ASCII separator
    # are recognised by the same folded judgement, gated so
    # ordinary non-ASCII identities stay cheap candidates.
    if re.search(
            r"(?i)(?:s(?:[\s._|/-]|[^\x00-\x7f])*k"
            r"|g(?:[\s._|/-]|[^\x00-\x7f])*h"
            r"(?:[\s._|/-]|[^\x00-\x7f])*[poprs]"
            r"|github(?:[\s._|/-]|[^\x00-\x7f])*pat"
            r"|akia|xox[baprs])"
            r"(?:[\s._|/-]|[^\x00-\x7f])*[-_][A-Za-z0-9]{8,}",
            canonical):
        return False
    if _labelled_bad(canonical):
        return False
    if not canonical.isascii() and re.search(
            r"(?i)password|secret|token|magic|invite|reset|"
            r"api|private|credential|bearer|session|client|\d",
            canonical) and (_split_secret(canonical)
                            or _nonascii_fold_pii(canonical)):
        return False
    return True


def consent_map_or_empty(value: Any) -> dict:
    """Stored per-principal consent map, cleaned copy.

    A tampered bare string / number map must never crash the
    consent check that reads it; garbage keys (secret-shaped /
    unbounded) and non-True values never ride a rewrite of the
    stored state, and the returned map never aliases the stored
    one (grant-check-e 20261227).  Only an exact True opts out.
    """
    if type(value) is not dict:
        return {}
    out = {}
    # Bounded scan: a tampered 200k-entry map was judged whole
    # (~9s of secret scans) on every read (grant-check-f), but
    # stopping at the first cap-many rows let garbage/false
    # prefix rows mask every real opt-out after them
    # (grant-check-g).  Scan past cheap non-True rows; rows
    # actually judged and rows returned stay capped.
    judged_rows = 0
    cache: dict = {}
    seen_plain: set = set()
    seen_shadow: set = set()
    for key, flag in islice(value.items(), MAX_CONSENT_MAP_SCAN):
        if flag is not True or not _cheap_grant_candidate(key):
            continue
        if len(out) >= MAX_CONSENT_MAP_ITEMS:
            break
        if key in cache:
            judged = cache[key]
        else:
            if judged_rows >= MAX_CONSENT_MAP_ITEMS:
                break
            judged_rows += 1
            judged = grant_id_or_none(key)
            cache[key] = judged
        # Case/leet spellings are one consent key
        # (grant-check-p/q); first spelling wins, never two
        # opt-outs for one name.
        if judged is not None and not _shadow_dup(
                judged, seen_plain, seen_shadow):
            out[judged] = True
    return out


def stored_grant_ids(value: Any) -> List[str]:
    """Stored authorized identities, cleaned for read faces.

    A bare string is ONE identity (never substring-matched
    against a longer name); garbage entries drop, duplicates
    collapse, the list is capped.
    """
    if type(value) is str:
        value = [value]
    if type(value) in (set, frozenset):
        # Never materialise a huge stored set whole to cap it.
        value = islice(iter(value), MAX_STORED_SCAN)
    elif type(value) in (list, tuple):
        value = islice(iter(value), MAX_STORED_SCAN)
    else:
        return []
    # Garbage/duplicate prefix rows must not mask real identities
    # after them (grant-check-g); judged rows and output capped.
    judged = []
    seen_plain: set = set()
    seen_shadow: set = set()
    judged_rows = 0
    cache: dict = {}
    for item in value:
        if len(judged) >= MAX_GRANT_ITEMS:
            break
        if not _cheap_grant_candidate(item):
            continue
        if item in cache:
            ident = cache[item]
        else:
            if judged_rows >= MAX_STORED_JUDGED:
                break
            judged_rows += 1
            ident = grant_id_or_none(item)
            cache[item] = ident
        # Case/leet spellings are one stored grant
        # (grant-check-p/q).
        if ident is not None and not _shadow_dup(
                ident, seen_plain, seen_shadow):
            judged.append(ident)
    return judged


def consent_scope_or_none(value: Any) -> Optional[List[str]]:
    """Consent scope names: bare string is ONE scope, garbage None."""
    if value is None:
        return []
    return grant_ids_or_none(value)


def enum_or_none(value: Any,
                 allowed: Tuple[str, ...]) -> Optional[str]:
    return enum_value_or_none(value, allowed)


def stored_enabled(value: Any) -> bool:
    """Stored grant flag: only canonical 1/True is enabled.

    Legacy text ``"false"`` / ``2`` / garbage read disabled --
    ``bool("false")`` must never resurrect a revoked grant.
    """
    return value is True or (type(value) is int and value == 1)


def expires_seconds_or_none(value: Any) -> Optional[float]:
    """Consent lifetime seconds: finite number in (0, max], else None.

    ``None`` (no expiry) is handled by the caller; bool/string/
    negative/NaN lifetimes are garbage, never a silent no-expiry.
    """
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 < value <= MAX_CONSENT_SECONDS:
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 \
            or number > MAX_CONSENT_SECONDS:
        return None
    return number


def grant_reason_or_none(value: Any) -> Optional[str]:
    """Grant/revoke reason: empty allowed, garbage refused.

    A container reason must never ride the audit record of a
    grant that still took effect (grant-check-b 20261227);
    neither may a secret-shaped / bidi reason (check e).
    """
    if value is None or (type(value) is str and value == ""):
        return ""
    # Sole audit-text authority (capability_value): the local
    # Cf-only check let Zl/Zp/CGJ and ESC/BEL controls ride the
    # audit record (grant-check-f 20261227).  A space-split secret
    # or a noncharacter still rode it (consent-check-f).
    judged = audit_text_or_none(value, 2000)
    from .path_value import filler_or_noncharacter

    # Filler glyphs are invisible shadow text in the audit
    # record (grant-check-n 20261228), same refusal as the
    # label authorities; café/prose keep.
    # Sensitive-synonym assignments are secret text too
    # (grant-check-o 20261228: connection_string /
    # database_url / jwt / reset_code assignments rode the
    # audit record beside judged token/password labels);
    # judgement delegates to the payload secret-text
    # authority, prose without an assignment keeps.
    from .payload_value import secret_text

    if judged is None or any(_noncharacter(ch) for ch in judged) \
            or _leading_mark(judged) or _c1_control(judged) \
            or _shadow_glyph(judged) or _split_secret(judged) \
            or filler_or_noncharacter(judged) or _overlay(judged) \
            or secret_text(judged) or _nonascii_fold_pii(judged) \
            or _labelled_bad(judged):
        return None
    return judged


def consent_evidence_or_none(value: Any, max_chars: int, *,
                             allow_empty: bool = False
                             ) -> Optional[str]:
    """Consent evidence text (IP / user agent), or None.

    Bounded free text that is secret-shaped or carries bidi /
    format controls is garbage evidence, never stored or read
    back into consent history (grant-check-e 20261227).
    """
    # A garbage cap must not refuse all evidence, and a huge cap
    # must not widen the bound (grant-check-g).
    cap = min(max_chars, MAX_EVIDENCE_CHARS) \
        if type(max_chars) is int and max_chars > 0 \
        else DEFAULT_EVIDENCE_CHARS
    judged = audit_text_or_none(value, cap,
                                allow_empty=allow_empty)
    if judged is None:
        return None
    # Evidence is single-line: newline/tab forge log lines and a
    # variation selector is garbage in an IP / user agent
    # (grant-check-f 20261227).
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f
           or "\ufe00" <= ch <= "\ufe0f"
           or "\U000e0100" <= ch <= "\U000e01ef" for ch in judged):
        return None
    # A space-split secret / noncharacter is garbage evidence too
    # (consent-check-f 20261227).
    from .path_value import filler_or_noncharacter

    from .payload_value import secret_text

    if any(_noncharacter(ch) for ch in judged) \
            or _leading_mark(judged) or _c1_control(judged) \
            or _shadow_glyph(judged) or _split_secret(judged) \
            or filler_or_noncharacter(judged) or _overlay(judged) \
            or secret_text(judged) or _nonascii_fold_pii(judged) \
            or _labelled_bad(judged):
        return None
    return judged


def lease_grant_ttl_or_none(value: Any) -> Optional[int]:
    """etcd lease-grant TTL whole seconds in [1, 1y], else None.

    Delegates the finite/positive judgement to ``expiry_value``;
    bool/string/negative/NaN TTLs refuse instead of coercing
    into a live lease (``max(1, int(-5))`` granted 1s before).
    """
    from .expiry_value import positive_ttl_or_none

    judged = positive_ttl_or_none(value)
    if judged is None:
        return None
    return max(1, math.ceil(judged))


def lease_grant_id_or_none(value: Any) -> Optional[int]:
    """etcd lease-grant ID: positive int (or digit string), else None.

    Negative/zero/float/bool/container IDs from a garbage or
    hostile gateway response never become a tracked lease.
    """
    if type(value) is int:
        return value if 0 < value <= 2 ** 63 - 1 else None
    # Leading zeros are a second spelling of the same lease
    # (grant-check-m 20261228: ``007`` tracked as lease 7
    # beside the canonical ``7``).
    if type(value) is str and len(value) <= 19 and value \
            and not (len(value) > 1 and value.startswith("0")) \
            and all("0" <= ch <= "9" for ch in value):
        number = int(value)
        return number if 0 < number <= 2 ** 63 - 1 else None
    return None
