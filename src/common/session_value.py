"""Session identity/shape judgement (session check b 2026-12-26).

Single authority for what may name or shape a session across the
automation, terminal, device-relay, voice, ACP external-agent,
per-bot browser and chat session faces.
Before this, each face str()-ified its own inputs: a list
principal became the repr principal ``"['alice']"``, a bare
secret-name string was split into single characters before the
vault lookup, a NaN terminal timeout rode into the approval
hash and the runner, a corrupt ``lan_access.json`` (a JSON list)
crashed device-token issue with AttributeError, and a garbage
voice ``agent_id`` silently bound listening state to a repr --
or, when blank-ish, to the Jarvis body itself.

Write faces refuse (None / caller raises); read faces clean
garbage to empty/unknown and never match a real session.
Principal judgement delegates to ``principal_names`` (the
principal authority); label text delegates to ``draft_value``.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_PREFIXES

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES

import math
import re
import threading
import unicodedata
from typing import Any, Dict, List, Optional

from .draft_value import draft_body_or_none, draft_label_or_none
from .principal_names import principal_or_none, shadow_fold_text
from src.common.policy_value import is_noncharacter
from src.common.path_value import filler_or_noncharacter
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import DASH_UNDERSCORE_MARKS
from src.common.policy_value import SECRET_PREFIX_SEGMENTS
from src.common.policy_value import JOINER_NEWLINE_TAB_CHARS
from src.common.policy_value import SHADOW_IL_VARIANTS
from src.common.policy_value import SPACE_JOINER_CHARS
from .principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDS  # sole authority (ci-guard-value-cluster31)
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
from src.common.policy_value import SMALL_SEGMENT_WIDTHS
judged_session_space = _failure_space_or_none
judged_session_method = _failure_method_or_none
judged_session_params = _failure_params_judged
session_error_parts = _fallback_error_parts

SESSION_ID_MAX_CHARS = 128
DEVICE_ID_MIN_CHARS = 4
DEVICE_ID_MAX_CHARS = 64
REASON_MAX_CHARS = 1000
PREVIEW_MAX_CHARS = 2000
ACTION_MAX_CHARS = 128
SECRET_NAME_MAX_CHARS = 128
MAX_SECRET_NAMES = 32
PARAMS_MAX_KEYS = 64
PARAM_KEY_MAX_CHARS = 128

# Agent ids are "<员工名>-a<i>" -- Chinese employee names are
# legitimate ids; ASCII-only rejected every Chinese-named
# employee at scope bind (assign core loop). Unicode word
# token, still no whitespace/slash/control.
_TOKEN_RE = re.compile(r"^[^\W_][\w.\-:]*$")
_SECRET_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

SESSION_EPOCH_MAX = 4102444800.0  # 2100-01-01; beyond is garbage
SESSION_TIMEOUT_MAX = 31536000.0  # 365 days; beyond is garbage


_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


_filler = filler_or_noncharacter  # sole authority (ci-other-cluster-a18)


def _pure_invisible(text: str) -> bool:
    # Pure variation-selector/ZWJ/combining-mark text has no
    # visible substance yet rode preview/header/params/command
    # as a judged value (n); emoji/cafe text keeps its base.
    return bool(text) and all(
        unicodedata.category(ch).startswith("M")
        or unicodedata.category(ch) == "Cf"
        for ch in text)


def _decoded_vocab(text: str) -> str:
    # Encoded vocabulary reads the true word (m): entity/percent/
    # escape via the protocol authority, QP bounded like the
    # distill secret judgement; bare &/%/= prose keeps spelling.
    from .protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    if "=" in decoded and len(decoded) <= 8192:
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


_WRAP_CHARS = "[](){}<>\u00ab\u00bb\u3010\u3011\"'`"
_VARIANT_DOTS = "\u2022\u00b7\u30fb\u3002\uff0e\u2024"

# Known session vocabulary: wrapped/leet/dot-slash spellings
# of these words read the true word (q); unknown words keep
# their spelling (dotted kernel/model names untouched).
_KNOWN_VOCAB = frozenset({
    "human", "team", "employee", "agent", "system",
    "autonomous", "bot", "service", "unknown", "prompt",
    "cancel", "session_load", "fs_read", "fs_write",
    "terminal", "background_work", "enabled", "valid",
    "invalid", "allowed", "title", "clean", "default",
    "component", "raise", "empty_base", "validate_source",
    "auto_title_allowed", "next_title", "clean_label",
    "clean_reason", "safe_component", "action", "source",
    "segments", "take", "start", "end", "use_session",
    "needs_digest", "principal"})


def _vocab_word(text: str, known: Any = None) -> str:
    # Wrapped/variant-tail vocabulary reads the true word (o):
    # [human] / human。 / [prompt] / [API_KEY] read unknown or
    # invalid while the bare spelling judged, and princip•al
    # hid the stored principal behind a root fallback.
    # Chinese-bracket/leet/dot-slash spellings (【human】 /
    # hum4n / h.uman / 【enabled】 / enabl3d) read unknown or
    # invalid the same way (q); judgement delegates to the
    # retention shadow-word authority, known words only.
    word = _wrapped_strip(text)
    word = "".join(ch for ch in word if ch not in _VARIANT_DOTS)
    words = _KNOWN_VOCAB if known is None else known
    if word in words:
        return word
    from .retention_value import shadow_word
    shadow = shadow_word(word)
    if not shadow:
        return word
    if known is None:
        if not _KNOWN_SHADOW:
            _KNOWN_SHADOW.update(
                {shadow_word(word_): word_
                 for word_ in _KNOWN_VOCAB})
        return _KNOWN_SHADOW.get(shadow, word)
    for candidate in words:
        if shadow_word(candidate) == shadow:
            return candidate
    return word


_KNOWN_SHADOW: Dict[str, str] = {}


def _wrapped_strip(text: str) -> str:
    word = unicodedata.normalize("NFKC", _decoded_vocab(text.strip()))
    word = word.strip(_WRAP_CHARS).strip()
    return word.rstrip(_VARIANT_DOTS).strip(_WRAP_CHARS).strip()


def _synonym_or_pii(text: str) -> bool:
    """Synonym secret / labelled PII text (o).

    ``magic_link <value>`` / ``magic-link <value>`` /
    ``magic link <value>`` and labelled PII (身份证号：…,
    voter id: …) rode label/preview/params/command/text
    verbatim while compliance/dataset/job faces refused them.
    Judgement delegates to the compliance synonym leaf, the
    privacy plaintext-field table and the redaction PII
    authority; prose (``password manager``, ``token count
    is 3``) keeps.  Windowed so long text stays bounded.
    """
    # Cheap whole-text gate: benign long text (400k words)
    # must stay linear, no per-window tokenising (h guard).
    if "_" not in text and not re.search(
            r"(?i)magic|invite|reset|verification|session|"
            r"activation|recovery|backup|license|client|private|"
            r"access|refresh|auth|p@|s3cret|t0ken|k3y|passw0rd"
            r"|[0-9@:\uFF1A\u662F]", text):
        return False
    if len(text) > 8192:
        return any(_synonym_or_pii(text[i:i + 8192])
                   for i in range(0, len(text), 7168))
    if "_" in text or re.search(
            r"(?i)p@|s3cret|t0ken|k3y|passw0rd", text):
        from .compliance_value import _synonym_spaced_secret
        if _synonym_spaced_secret(text):
            return True
    # Hyphen/space label spellings: the squashed label is the
    # same plaintext field (magic-link / magic link <value>).
    if re.search(r"(?i)magic|invite|reset|verification|session|"
                 r"activation|recovery|backup|license|client|"
                 r"private|access|refresh|auth", text):
        from .privacy_value import _is_plaintext_field
        tokens = [t.strip(":=,;[]()<>\"'`") for t in text.split()]
        for i, token in enumerate(tokens):
            parts = re.split(r"[-_]", token)
            label = "".join(parts)
            value_at = i + 1
            if len(parts) == 1 and i + 1 < len(tokens):
                joined = token + tokens[i + 1].strip(":=,;[]()<>\"'`")
                # ci46: session/auth are plaintext fields alone,
                # so the joined label was never taken and
                # ``session token <v>`` rode beside the refused
                # underscore spelling; a credential-noun second
                # token still joins (prose keeps as before).
                if _is_plaintext_field(joined) \
                        and (not _is_plaintext_field(token)
                             or tokens[i + 1].casefold() in (
                                 "token", "secret", "key",
                                 "code", "link")):
                    label, value_at = joined, i + 2
            # Value must carry an ASCII credential fragment:
            # pure-CJK prose after a label word in a document
            # is content, not a credential (ci45, same rule
            # as compliance _synonym_spaced_secret).
            # ci47: a spaced joined label (``auth token`` /
            # ``session token`` / ``magic link``) followed by a
            # plain prose word is a status phrase, not a
            # credential -- ``auth token expired`` judged
            # secret, and the separator-folded copy then made
            # the AUTH_TOKEN_EXPIRED / AUTH_TOKEN_INVALID
            # error-code definitions invalid at import,
            # cascading collection across every shard.  The
            # spaced form therefore requires a credential-
            # shaped value (digit, long token, or internal
            # mixed case: the compliance/profile digit-or-
            # long gate), while the explicit underscore /
            # hyphen label spelling keeps the len>=4 gate
            # (``auth_token <v>`` still refuses any value).
            value = tokens[value_at] if value_at < len(tokens) \
                else ""
            spaced_joined = value_at > i + 1 \
                and "-" not in token and "_" not in token
            credential_shaped = bool(value) and (
                any(ch.isdigit() for ch in value)
                or len(value) >= 12
                or (any(ch.isupper() for ch in value[1:])
                    and any(ch.islower() for ch in value)))
            if label and _is_plaintext_field(label) \
                    and ("-" in token or "_" in token
                         or value_at > i + 1) \
                    and value_at < len(tokens) \
                    and len(value) >= 4 \
                    and any(ch.isascii() and ch.isalnum()
                            for ch in value) \
                    and (not spaced_joined or credential_shaped):
                return True
    # Labelled/bare PII needs a digit, @ or a label separator;
    # plain prose without them cannot match the authority.
    if re.search(r"[0-9@:\uFF1A\u662F]", text):
        from .redaction import pii_violations
        if pii_violations(text):
            return True
    return False


def _split_secret(text: str) -> bool:
    """Space/mark/separator-split secret is the same secret (i).

    ``sk- <token>`` rode label/preview/params/text past the exact
    scan.  Adjacent-token joins judge compacted, prescreened to
    known secret prefixes / label words so long benign text stays
    linear; mark-stripped single tokens judge too.
    """
    from .redaction import contains_secret
    markers = {"bearer", "basic", "authorization", "password",
               "passwd", "secret", "token", "credential",
               "private", "apikey", "api_key", "api-key"}
    prefixes = ("sk-", "ghp_", "gho_", "github_pat_", "AKIA",
                "AIza", "eyJ", "xox", "Bearer", "bearer")
    # ci-cluster-shard28: separator-split single token
    # (sk:-<30> / ghp:-<30> / sk_:<30>) rode label while
    # sk-.<30> already refused -- the exact-prefix gate
    # below never saw a split stem.  A known secret stem
    # plus 1-3 separator chars plus a 16+ alnum value is
    # the same credential; short prose (sk: intro) keeps.
    # ci-cluster-shard29: stem table drift -- ghu/ghs/ghr,
    # glpat, gsk, hf, npm, pypi, eyJ colon spellings and
    # sk/ghp/xoxb + space + value rode label while the
    # listed stems refused; whitespace is a separator too.
    # ci-cluster-shard31: compound credential prefixes
    # (sk-ant/sk_live/whsec/xoxe/ASIA/AIzaSy/...) missed
    # every stem table, and spaced/repeated separators
    # (akia - <30>, eyJ....<30>) exceeded the 3-char cap.
    if re.search(
            r"(?i)(?:^|[\s\"'(\[])"
            r"(?:sk(?:[-_](?:ant|proj|live|test))?|rk[-_]live"
            r"|ghp|gho|ghu|ghs|ghr|github[_-]?pat"
            r"|xox[baprse]?|xapp|akia|asia|aiza(?:sy)?|glpat|gsk"
            r"|hf|npm|pypi|eyj|whsec|dop[_-]v1|shpat|sq0atp|ya29)"
            r"(?:\s*[^A-Za-z0-9\s]{1,6}\s*|\s+)[A-Za-z0-9]{16,}",
            text):
        return True
    # Cheap gate: no prefix/marker/fragment anywhere means no
    # split shape; tokenising 400k benign words cost ~14s (i).
    if not any(p in text for p in prefixes) \
            and not re.search(
                r"(?i)\b(bearer|basic|authorization|password|"
                r"passwd|secret|token|credential|private|"
                r"apikey|api[_-]?key)\b", text) \
            and not re.search(
                # Bounded + token-anchored (threat-check-e): the
                # unbounded ``\S*[-_]`` backtracked quadratically
                # over one 200k token and hung the detector scan.
                r"(?<!\S)\S{0,128}[-_]\s+\S{16,}", text):
        return False

    def stripped(token: str) -> str:
        return "".join(
            ch for ch in token
            if not unicodedata.category(ch).startswith("M")
            and unicodedata.category(ch) != "Cf")

    raw_tokens = text.split()
    tokens = [stripped(t) for t in raw_tokens]
    for i, token in enumerate(tokens):
        for n in SMALL_SEGMENT_WIDTHS:
            if i + n > len(tokens):
                break
            joined = "".join(
                t.strip("/|:") for t in tokens[i:i + n])
            if len(joined) > 1024:
                continue
            first = tokens[i].strip("/|:").lower()
            if any(p in joined for p in prefixes) \
                    or first in markers \
                    or (first.endswith(DASH_UNDERSCORE_MARKS)
                        and len(joined) >= 28
                        and len(tokens[i + 1]) >= 16):
                if contains_secret(joined):
                    return True
            # Marker + value keeps its space shape
            # (Bearer <token>): the compact join above
            # destroys the very shape the authority scans.
            if first in markers and i + 1 < len(tokens) \
                    and contains_secret(
                        tokens[i] + " " + tokens[i + 1]):
                return True
    # Combining-mark split inside one token: sk-<mark><token>.
    for raw in raw_tokens:
        clean = stripped(raw)
        if clean != raw and len(clean) <= 1024 \
                and any(p in clean for p in prefixes) \
                and contains_secret(clean):
            return True
    return False


_PLAIN_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SECRET_NEGATIVE_CACHE: set = set()
# The mascot labelled authority reaches back into this
# judgement through retention/compliance (q); a re-entrant
# call skips the delegated labelled/namespace section --
# the outer call is already judging that text.
_DELEGATED_LOCAL = threading.local()
_LABELLED_STEMS = (
    "bank", "pin", "credit", "magic", "voter", "ssh",
    "account", "national", "alarm", "passw", "secret",
    "token", "emergency", "contact", "passport", "license",
    "salary", "birth", "social", "tax", "otp", "totp",
    "mnemonic", "seed", "credential", "private", "api",
    "key", "invite", "reset", "verification", "session",
    "recovery", "backup", "client", "access", "refresh",
    "mother", "maiden", "ssn", "iban", "routing", "card",
    "phone", "email", "address", "health", "medical",
    "biometric", "身份证", "信用分", "手机号")
_LABELLED_GATE = re.compile(
    r"(?i)" + "|".join(_LABELLED_STEMS)
    + r"|p@|s3cret|t0ken|k3y|[_@:\-./]|\d")


def _secret_shaped(text: str) -> bool:
    # Secret-shaped identity/label/preview text rode audit,
    # history and confirmation faces verbatim (g); judgement
    # delegates to the redaction authority, no second copy.
    # The authority scan is quadratic in one long token, so a
    # 100k-char params string hung the judgement (g probe):
    # long tokens are windowed (overlap keeps a secret token
    # whole in some window), short-token text scans as-is.
    # Hot judgement paths re-judge the same plain ids (space /
    # principal / role) thousands of times; the authority scan
    # is a large regex battery.  Cache only negative results
    # for plain tokens -- secret-shaped text is never retained.
    # ci55: license version tail (incl. parenthesised abbrev)
    # is a license phrase, not a labelled secret value.
    # Already-redacted placeholder assignments are evidence,
    # not a secret: token placeholder forms must keep the
    # surrounding command in audit/policy/chain faces
    # (authority G5); a placeholder glued to a real value
    # still refuses.
    # Cheap exact gates (ci53033426177 timeout cluster): the
    # placeholder pattern's unbounded prefix backtracks
    # quadratically on one long token (100k chars hung >300s
    # via observe/_safe_repr), and it cannot match without a
    # redacted marker; the license pattern cannot match
    # without "licen".  Gating preserves the judgement.
    _lowered = text.lower()
    if "redacted" in _lowered or "***" in text:
        text = re.sub(
            r"(?i)(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{0,64}?(?:password|passwd|token|secret|api-?key"
            r"|otp|pin|cookie|dsn|credential|session|private-?key"
            r"|access-?key)\s*[=:]\s*"
            r"(?:\*\*\*REDACTED\*\*\*|\*\*\*|<redacted>|\[redacted\])"
            r"(?=$|[\s\"'])", " ", text)
    if "licen" in _lowered:
        text = re.sub(
            r"(?i)(\blicen[cs]e)\s+v?\d+(?:\.\d+)*\+?"
            r"(?:\s+or\s+later)?"
            r"\s*(?:\([A-Za-z]+(?:\s+v?\d+(?:\.\d+)*)?\))?\s*$",
            r"\1", text)
    # ci-cluster-shard7: a parenthesised character-class range
    # spec "(a-z, 0-9, -)" is prose, not a split secret; it
    # swallowed the TS skill-draft slug refusal whole, leaving
    # only the generic "core refused".  Strip the exact range
    # notation and judge the rest (a labelled secret beside it
    # still refuses).
    if "(" in text and "-" in text:
        text = re.sub(
            r"\(\s*[A-Za-z]-[A-Za-z]"
            r"(?:\s*,\s*(?:[A-Za-z]-[A-Za-z]|[0-9]-[0-9]|[-_]))*"
            r"\s*\)",
            "", text)
    plain = _PLAIN_TOKEN_RE.match(text) is not None
    # ci48: eligibility was plain tokens only, but hot paths also
    # re-judge the same short spaced/labelled benign text; the
    # judgement is a pure function of the text, so any exact
    # short string with a complete (delegated) negative verdict
    # may cache.  Secret-shaped text still never enters the cache.
    if len(text) <= 256 and text in _SECRET_NEGATIVE_CACHE:
        return False
    # Bare email is an identity, not a credential (q;
    # principal keep list, actor parity); labelled email
    # text is not a bare fullmatch and still judges below.
    from .approval_value import _bare_email
    if _bare_email(text):
        return False
    # ci50: bare uuid/hash ids and source path:line refs are
    # identifier shapes, not secrets (leet-folding a uuid hex
    # fabricated labels; policy.py:225/248/265 killed
    # capability-map rows). Embedded in prose they are masked
    # out before judging; a labelled value beside them still
    # judges on the cleaned text.
    from .profile_value import _bare_identifier_shape
    stripped = text.strip().strip("`'\"")
    if _bare_identifier_shape(stripped):
        return False
    if len(text) > 8192 and not re.search(
            r"[0-9_@:\-./=&#%\\\\]|\S{24,}", text) \
            and not any(stem in text.lower()
                        for stem in _LABELLED_STEMS):
        # Long benign word text: no digit/punct/long token/
        # label stem means no secret shape can match; the
        # full masking+delegated passes were ~20s on 400k
        # words (session-check-h).
        return False
    if " " in text or "\t" in text or "\n" in text:
        # ci-cluster-shard26: an uppercase code right after a
        # label (voter id: ABC123456 / passport: AB...) is the
        # labelled value, not an enum to mask out -- masking it
        # made the recursion judge the label alone and the PII
        # rode preview/label verbatim.  Only the uppercase-code
        # mask yields; uuid/hash masking and benign codes
        # (status: OK123) are unchanged.
        # ci-other-cluster-b2: judge the split secret before
        # identifier masking below -- masking the value token
        # (bare-id shape) hid sk- <value> whole and the
        # recursion judged the label alone.
        if _split_secret(text):
            return True
        _tokens = re.split(r"[\s、，；]+", text)
        _prev_stems = frozenset((
            "id", "code", "number", "no", "sk", "ghp", "gho",
            "ghu", "ghs", "ghr", "github_pat", "github-pat",
            "xox", "xoxb", "xoxp", "xoxa", "xoxr", "xoxs",
            "akia", "aiza", "glpat", "gsk", "hf", "npm",
            "pypi", "eyj", "sk-ant", "sk-proj", "sk_live",
            "sk_test", "rk_live", "whsec", "xoxe", "xapp",
            "asia", "aizasy", "dop_v1", "shpat", "sq0atp",
            "ya29", "bearer", "basic", "authorization"))
        cleaned = " ".join(
            # Bare-id shapes are >=12 chars; judging every
            # short word token was quadratic-feeling on
            # many-word text (session-check-h).
            "x" if (len(token) >= 12 and _bare_identifier_shape(
                token.strip("`'\"(),;，。；：、"))
                # Split-secret stem before the code (sk- <40>):
                # masking the code hid the secret whole
                # (session-check-i).
                and not (index and _tokens[index - 1].strip(
                    "`'\"(),;，。；：、").rstrip("-_").casefold()
                    in _prev_stems))
            or (re.fullmatch(
                r"[A-Z][A-Z0-9_]{2,63}",
                token.strip("`'\"(),;，。；：、"))
                # ci-cluster-shard31: the stem token itself
                # (ASIA <mixed30>) is not an enum to mask;
                # masking it hid the split secret whole.
                and token.strip(
                    "`'\"(),;，。；：、").casefold() not in (
                    "akia", "asia", "aiza", "aizasy", "eyj",
                    "whsec", "xoxe", "xapp", "shpat", "sq0atp")
                and not (index and (
                    _tokens[index - 1].rstrip(
                        "`'\"(),;，。；、").endswith((":", "="))
                    or (index >= 2 and not any(
                        ch.isalnum()
                        for ch in _tokens[index - 1])
                        and _tokens[index - 2].strip(
                            "`'\"(),;，。；：、").casefold() in (
                            "sk", "ghp", "gho", "ghu", "ghs",
                            "ghr", "xox", "xoxb", "xoxp", "xoxa",
                            "xoxr", "xoxs", "xoxe", "xapp", "akia",
                            "asia", "aiza", "aizasy", "glpat",
                            "gsk", "hf", "npm", "pypi", "eyj",
                            "whsec", "shpat", "sq0atp", "ya29"))
                    or _tokens[index - 1].strip(
                        "`'\"(),;，。；：、").rstrip("-_").casefold() in (
                        "id", "code", "number", "no",
                        # ci-cluster-shard29: a secret stem
                        # before the code is its label, not
                        # an enum (sk <30> masked to x).
                        "sk", "ghp", "gho", "ghu", "ghs",
                        "ghr", "github_pat", "github-pat",
                        "xox", "xoxb", "xoxp", "xoxa", "xoxr",
                        "xoxs", "akia", "aiza", "glpat", "gsk",
                        "hf", "npm", "pypi", "eyj",
                        # ci-cluster-shard31 compound stems
                        "sk-ant", "sk-proj", "sk_live", "sk_test",
                        "rk_live", "whsec", "xoxe", "xapp", "asia",
                        "aizasy", "dop_v1", "shpat", "sq0atp",
                        "ya29", "bearer", "basic",
                        "authorization"))))
            else token
            for index, token in enumerate(_tokens))
        # Same quadratic-backtracking gate as profile_value:
        # the path:line mask cannot match without "/" and ":".
        if "/" in cleaned and ":" in cleaned:
            cleaned = re.sub(
                r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+"
                r"\.[A-Za-z0-9]{1,10}:\d+(?:[/-]\d+)*",
                "x", cleaned)
        if cleaned != text:
            return _secret_shaped(cleaned)
    elif "/" in stripped and len(stripped) <= 4096:
        # A filesystem path judges per segment, never compacted
        # whole (ci50 lease tmp path with a topic segment
        # naming "token" refused as a secret). A segment that
        # itself is a secret/labelled value still refuses.
        from .mascot_value import _labelled_bad_text
        from .redaction import contains_secret
        segments = [s for s in stripped.split("/") if s]
        # ci55: slash-labelled secret (password/<value>) is
        # the same labelled value as password=<value>.
        if len(segments) >= 2 and segments[0].strip(
                "._-").casefold() in (
                "password", "passwd", "secret", "token",
                "api-key", "apikey", "credential", "private-key"):
            return True
        # ci-cluster-shard26: slash-labelled values whose label
        # spans segments (magic/link/<value>) or is a PII stem
        # (voter/ABC123456) judged segment-by-segment and rode
        # label/preview; a label segment (or adjacent pair
        # joining to a plaintext field) followed by a
        # credential-shaped segment is the same labelled value
        # as the spaced spelling.  Topic paths keep: the value
        # must carry a digit, be long, or mix case, and bare
        # uuid/hash segments stay identifier shapes.
        from .privacy_value import _is_plaintext_field
        for index, segment in enumerate(segments):
            stem = segment.strip("._-").casefold()
            for width in (1, 2):
                if index + width >= len(segments):
                    continue
                label = "".join(
                    part.strip("._-").casefold()
                    for part in segments[index:index + width])
                if width == 1 and stem not in _LABELLED_STEMS \
                        and not _is_plaintext_field(label):
                    continue
                if width == 2 and not _is_plaintext_field(label):
                    continue
                value = segments[index + width].strip("._-")
                if len(value) >= 4 \
                        and not _bare_identifier_shape(value) \
                        and ((width == 1 and stem in (
                              "voter", "passport")
                              and value.isalpha()
                              and len(value) >= 6)
                             or any(ch.isdigit()
                                    for ch in value)
                             or len(value) >= 12
                             or (any(ch.isupper()
                                     for ch in value[1:])
                                 and any(ch.islower()
                                         for ch in value))):
                    return True
        if segments and not any(
                s.strip("._-").casefold() in SECRET_PREFIX_SEGMENTS
                for s in segments) and all(
                _bare_identifier_shape(s)
                or (not contains_secret(s)
                    and not _labelled_bad_text(s))
                for s in segments):
            return False
    # Bank/pin/PII labelled values and dot/slash/leet label
    # spellings (bank_account-<digits> / pin code 1234 /
    # my pin is 1234 / magic.link.<value> / credit.sc0re.750)
    # rode session id/label/preview/params/command verbatim
    # while the mascot face already refused them (q);
    # judgement delegates to that authority.  Spaced leet
    # labels fold only the label tokens, the value token
    # keeps its digits; numbered identities (key1) and prose
    # (pin count is 3 / bank account explained) keep.
    delegated = not getattr(_DELEGATED_LOCAL, "active", False)
    if delegated:
        _DELEGATED_LOCAL.active = True
    try:
        return _secret_shaped_delegated(text, plain, delegated)
    finally:
        if delegated:
            _DELEGATED_LOCAL.active = False


def _secret_shaped_delegated(text: str, plain: bool,
                             delegated: bool) -> bool:
    from .redaction import contains_secret
    if delegated and not re.fullmatch(r"[A-Za-z]+[0-9]", text):
        from .mascot_value import _labelled_bad_text
        # Cheap gate (q): the labelled authority is quadratic
        # on many-word text; benign word text with no label
        # stem/digit/punctuation cannot match it.  Long text
        # judges bounded snippets around gate matches only.
        gate = _LABELLED_GATE
        # Pure word/space text with no label stem cannot
        # match; substring scans stay linear on 400k words.
        lowered = text.lower() if len(text) > 8192 else ""
        gate_hit = bool(gate.search(text)) if len(text) <= 8192 \
            else any(ch in text for ch in "_@:-./") \
            or any(ch.isdigit() for ch in text) \
            or any(stem in lowered for stem in _LABELLED_STEMS)
        if len(text) <= 8192:
            labelled = gate_hit and _labelled_bad_text(text)
        else:
            labelled = False
            for index, match in enumerate(
                    gate.finditer(text) if gate_hit else ()):
                if index >= 128:
                    break
                snippet = text[max(0, match.start() - 64):
                               match.end() + 128]
                if _labelled_bad_text(snippet):
                    labelled = True
                    break
        if labelled:
            return True
        tokens = text.split()
        if 2 <= len(tokens) <= 64 and gate.search(text):
            from .retention_value import _LEET_WORD
            for one in SHADOW_IL_VARIANTS:
                folded = [
                    token.translate(_LEET_WORD).replace(
                        "l", one, 1)
                    if one == "i" else token.translate(_LEET_WORD)
                    for token in tokens[:-1]]
                copy = " ".join(folded + [tokens[-1]])
                if copy != text and _labelled_bad_text(copy):
                    return True
    # Synonym/non-ASCII namespace and leet-reserved identity
    # (account:/worker:/4ccount:alice, human<non-ASCII>alice,
    # nu11/gl0bal_legacy) posed beside the bare session
    # identity while mascot/grant faces already refused
    # them (q); judgement delegates to those authorities.
    # read:docs/llama3:8b/café/alice<non-ASCII>bob keep.
    if delegated and len(text) <= 512 and not any(
            ch.isspace() for ch in text):
        from .mascot_value import (
            _leet_reserved, _synonym_namespace_refused)
        # Exact reserved spellings are not secret-shaped:
        # identity faces refuse them separately and the
        # exact global_legacy Space bucket must keep (q).
        # Wrapped exact spellings keep too: a JSON result
        # tail ``null}`` is the exact word plus structure,
        # not a leet identity, and judging it secret-shaped
        # dropped whole MCP results (ci-orphan-cluster40).
        if _synonym_namespace_refused(text) \
                or (_wrapped_strip(text) not in _RESERVED_IDS
                    and _leet_reserved(text)):
            return True
        # Non-ASCII namespace only in stem shape (q):
        # human<non-ASCII>alice is a second identity, an
        # emoji preview is not.
        if not text.isascii() and re.match(
                r"(?i)(?:account|person|identity|contact|"
                r"operator|sender|author|creator|approver|"
                r"reviewer|manager|leader|staff|worker|human|"
                r"role|principal|agent|session|subject|login|"
                r"chief)[^\x00-\x7f]", text):
            from .grant_value import _identity_shape_refused
            if _identity_shape_refused(text):
                return True
    if _synonym_or_pii(text):
        return True
    # Leet/variant-colon secret label (n): p@ssword <value> and
    # token\u2236 <value> rode label/preview/command while the
    # plain labelled shape refused; prose ("password manager",
    # "token count is 3") keeps spelling -- a leet substitution
    # or variant colon plus a value token is required.
    if re.search(
            r"(?i)(?:p[@a]ssw[o0]rd|s[3e]cret|t[0o]ken|"
            r"api[-_]?k[3e]y|passw0rd)"
            r"(?:\s*[:=\u2236\u02f8\ua789\u29c2]\s*\S+"
            r"|\s+\S{8,})", text) and re.search(
            r"(?i)p@|w0|t0|s3|k3|\u2236|\u02f8|\ua789|\u29c2",
            text):
        return True
    if _split_secret(text):
        return True
    # QP/entity/percent-encoded secret is the same secret (m):
    # =73k-... / sk&#45;... rode label/preview/params/command/
    # header while the bare spelling refused; judgement
    # delegates to the distill authority, token-bounded so long
    # benign text stays linear.
    if any(ch in text for ch in "=&%\\"):
        from .distill_value import secret_shaped as _encoded
        if len(text) <= 8192:
            if _encoded(text):
                return True
        elif any(_encoded(tok) for tok in text.split()
                 if len(tok) <= 8192
                 and any(ch in tok for ch in "=&%\\")):
            return True
    if len(text) <= 4096:
        shaped = contains_secret(text)
        # Only the outer judgement caches negatives (q): a
        # re-entrant call skipped the delegated section and
        # its negative would poison the cache.
        if len(text) <= 256 and delegated and not shaped:
            if len(_SECRET_NEGATIVE_CACHE) >= 8192:
                _SECRET_NEGATIVE_CACHE.clear()
            _SECRET_NEGATIVE_CACHE.add(text)
        return shaped
    # Many-word text joined into one scan was quadratic in the
    # authority (1M words ~20s, h probe): scan bounded token
    # batches, carrying the last tokens across each boundary so
    # two-token shapes (Bearer <token>, key = value) that
    # straddle a batch still scan whole.
    markers = {"bearer", "basic", "authorization", "password",
               "passwd", "secret", "token", "credential",
               "private", "mnemonic", "seed", "otp", "pin",
               "totp", "apikey", "begin"}

    def maybe_secret(pieces) -> bool:
        # Cheap prescreen: every authority secret shape needs a
        # long token, a punctuated/digit token, or a label word;
        # a batch of short pure-alpha non-label tokens cannot
        # match, and scanning it cost ~seconds per MB (h).
        return any(len(p) >= 24 or not p.isalpha()
                   or p.lower() in markers for p in pieces)

    batch: list = []
    size = 0
    for token in text.split():
        if len(token) <= 1024:
            pieces = (token,)
        else:
            # Pure-alnum windows with no known prefix cannot be
            # a secret shape; skipping them keeps a 100k token
            # linear instead of window-quadratic.
            pieces = tuple(
                window for i in range(0, len(token), 768)
                for window in (token[i:i + 1024],)
                if not window.isalnum()
                or any(mark in window for mark in
                       ("AKIA", "AIza", "eyJ", "xox", "ghp_",
                        "gho_", "sk-", "Bearer")))
        for piece in pieces:
            if batch and size + len(piece) > 4096:
                if maybe_secret(batch) \
                        and contains_secret(" ".join(batch)):
                    return True
                batch = batch[-8:]
                while batch and sum(len(x) for x in batch) > 1024:
                    batch.pop(0)
                size = sum(len(x) for x in batch)
            batch.append(piece)
            size += len(piece) + 1
    return bool(batch) and maybe_secret(batch) \
        and contains_secret(" ".join(batch))


def secret_shaped_text(text: str) -> bool:
    """Public bounded secret-shape judgement (subtitle-check-b
    reuses this windowed scan instead of a second copy)."""
    if type(text) is not str:
        return False
    from src.common.redaction import memoised_judgement
    return memoised_judgement(
        "session.secret_shaped", text, _secret_shaped)


def _judged_max_chars(max_chars: Any) -> Optional[int]:
    # Exact bounded cap: garbage caps crashed comparisons and an
    # astronomical cap silently widened the id bound (f).
    return int_in_range_or_none(max_chars, 1, 4096)


def _reserved_or_homoglyph(token: str) -> bool:
    # Reserved placeholders / role-principal prefixes and mixed
    # homoglyph spellings posed as session/bot/space identities
    # beside the real ones (j); judgement delegates to the
    # principal shadow-fold authority, no second table.
    folded = "".join(shadow_fold_text(token).split())
    if folded in _RESERVED_IDS or folded.startswith(
            RESERVED_SPACE_PREFIXES):
        return True
    # Namespace synonym identity (o): subject:/login:/chief:/
    # agent:/human:/session: beside the bare name is a second
    # session identity; judgement delegates to the principal
    # namespace authority, no second prefix table.
    from .principal_names import reserved_principal_identity
    if reserved_principal_identity(token):
        return True
    plain = "".join(
        ch for ch in unicodedata.normalize("NFKD", token).casefold()
        if not unicodedata.category(ch).startswith("M")
        and not ch.isspace())
    return folded != plain


def _windows_alias_id(token: str) -> bool:
    # Windows-alias ids (CON/con.txt/COM1/trailing dot) posed as
    # session/bot/device ids beside the real ones (k); reserved
    # stems delegate to the path authority, colon ids stay
    # legitimate (term_abc-1.2:3), only a reserved stem or a
    # trailing dot refuses.
    from .path_value import _RESERVED_STEMS
    stem = re.split(r"[.:]", token, maxsplit=1)[0].upper()
    return token.endswith(".") or stem in _RESERVED_STEMS


# Canonical list-id gate (database-0fdfe311e9cc): run
# 53318820989 list_warmup_ms=1929.1 bg_status=pending --
# the faster tantivy build (35.5s) finished before the
# 120s warmup idle-deferral fired, so the first list paid
# the full cold judgement of every persisted key (1000
# unique rests, memo never hits; local decomposition list
# cold judge 2394.6ms vs store construct 59.1ms, warm list
# 3.6ms, titles bulk 155.4ms/50 keys). The judgement chain
# (_secret_shaped delegated labelled scan) is ~98% of it.
# A canonical id -- 1-4 lowercase alpha segments (1-12
# chars, optional <=4 digit suffix each, <=12 digits in
# total) plus an optional final digit segment (<=8) --
# cannot
# be a secret/reserved/windows shape when no segment
# starts with a labelled stem (the one exception is the
# exact segment "session", whose labelled value shapes
# need a >=10-digit or >=12 mixed value segment, both
# outside this shape) and the token is not a reserved
# exact spelling. Every other spelling keeps the full
# authority judgement below; equivalence sampled over
# gate-shaped ids (word segments incl. labelled stems,
# scale rests owner-session-XXXX) with zero mismatch.
_CANONICAL_ID_RE = re.compile(
    r"^[a-z]{1,12}[0-9]{0,4}"
    r"(?:-[a-z]{1,12}[0-9]{0,4}){0,3}(?:-[0-9]{1,8})?$")
_CANONICAL_EXTRA_STEMS = (
    "password", "passwd", "bearer", "basic", "authorization",
    "cookie", "dsn", "jwt", "auth", "apikey", "sk", "ghp",
    "gho", "ghu", "ghs", "ghr", "xox", "akia", "aiza",
    "glpat", "gsk", "hf", "npm", "pypi", "eyj", "whsec",
    "mobile", "telephone", "cellphone", "wechat", "qq",
    "idcard", "licence", "medicare", "medicaid", "swift",
    "bic", "mortgage", "ein", "itin", "dob", "age",
    "gender", "religion", "diagnosis", "prescription",
    "pharmacy", "postcode", "zipcode", "instagram",
    "paypal", "wallet", "vin", "serial", "mac",
    "signature", "plaintext", "github", "gitlab", "aws",
    "azure", "pgp", "gpg", "rsa", "cert", "hash", "digest",
    "md5", "sha", "uuid", "guid", "nonce", "salt")
_CANONICAL_RESERVED = frozenset((
    "none", "null", "undefined", "global-legacy",
    "globallegacy", "unassigned", "nu11", "n0ne",
    "und3fined", "con", "prn", "aux", "nul"))
_CANONICAL_WINDOWS_RE = re.compile(
    r"^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])$")


def _canonical_list_id(token: str) -> bool:
    if not 2 <= len(token) <= 40 \
            or token in _CANONICAL_RESERVED \
            or _CANONICAL_WINDOWS_RE.match(token) \
            or sum(ch.isdigit() for ch in token) > 12 \
            or not _CANONICAL_ID_RE.match(token):
        return False
    for segment in token.split("-"):
        if segment.isdigit() or segment == "session":
            continue
        alpha = segment.rstrip("0123456789")
        for stem in _LABELLED_STEMS + _CANONICAL_EXTRA_STEMS:
            # Short stems match the whole alpha part only
            # (otp2/qq123 fall back; agent/machine keep the
            # gate -- "age"/"mac" are not their label).
            if alpha == stem or (
                    len(stem) > 3 and alpha.startswith(stem)):
                return False
    return True


def session_id_or_none(value: Any,
                       max_chars: int = SESSION_ID_MAX_CHARS
                       ) -> Optional[str]:
    """Bounded single-token session/bot/space id, or None."""
    cap = _judged_max_chars(max_chars)
    if cap is None or type(value) is not str \
            or len(value) > cap + 64:
        # Raw length first: a 5M-space padded id was strip-scanned
        # unbounded before the cap ever applied (h).
        return None
    max_chars = cap
    # Canonical list-id gate (database-0fdfe311e9cc, see
    # _canonical_list_id): exact canonical spelling only --
    # padded/fullwidth spellings still canonicalise and
    # judge below, so no second identity is created.
    if len(value) <= max_chars and _canonical_list_id(value):
        return value
    # Canonical identity (i): fullwidth/NFD spellings were second
    # session/bot/space/token identities beside the canonical one
    # (NFD was refused outright while NFC passed).
    token = unicodedata.normalize("NFKC", value.strip())
    if not token or len(token) > max_chars or _secret_shaped(token) \
            or _reserved_or_homoglyph(token) \
            or _windows_alias_id(token) \
            or any(_noncharacter(ch) for ch in token):
        return None
    # Bare email identity keeps (q, principal parity); the
    # token shape alone refused it while principal kept it.
    from .approval_value import _bare_email
    if _bare_email(token):
        return token
    return token if _TOKEN_RE.match(token) else None


def session_principal_or_none(value: Any) -> Optional[str]:
    """Canonical principal for a session owner, or None."""
    return principal_or_none(value)


def principal_kind_or_unknown(value: Any) -> str:
    """Principal kind token; garbage reads ``unknown`` (closed)."""
    if type(value) is not str or len(value) > 128:
        return "unknown"
    # Shadow spelling reads the true kind (i): fullwidth human
    # was a second kind, ZWSP human read unknown.
    kind = "".join(
        ch for ch in _vocab_word(value).lower()
        if unicodedata.category(ch) != "Cf")
    if not kind or len(kind) > 64 or _secret_shaped(kind) \
            or _reserved_or_homoglyph(kind) \
            or not _TOKEN_RE.match(kind):
        return "unknown"
    return kind


def session_label_or_none(value: Any, max_chars: int) -> Optional[str]:
    """Bounded single-line label; blank/None reads ``""``."""
    cap = _judged_max_chars(max_chars)
    if cap is None or (value is not None and type(value) is not str) \
            or (type(value) is str and len(value) > cap + 64):
        return None
    max_chars = cap
    label = draft_label_or_none(value)
    if label is None or _filler(label) or any(
            _noncharacter(ch)
            or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
            for ch in label):
        return None
    # Canonical label identity (i): NFC + Zs fold + space runs
    # are one label, not shadow keys; noncharacters/Zl/Zp and
    # pure combining marks have no visible substance.
    label = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in unicodedata.normalize("NFC", label)
                ).split())
    if len(label) > max_chars \
            or any(_noncharacter(ch)
                   or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
                   for ch in label) \
            or (label and all(
                unicodedata.category(ch).startswith("M")
                or ch in SPACE_JOINER_CHARS
                for ch in label)) \
            or (label and not any(ch.isalnum() for ch in label)) \
            or (label and _secret_shaped(label)):
        return None
    return label


def session_reason_clean(value: Any) -> str:
    """Close/freeze reason: always cleanable, never a repr.

    Closing or freezing must never fail because the reason was
    garbage, so an invalid reason reads empty instead of
    refusing the safety action.
    """
    label = session_label_or_none(value, REASON_MAX_CHARS)
    return label if label else ""


def session_preview_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > PREVIEW_MAX_CHARS:
        return None
    body = draft_body_or_none(value)
    if not body or _filler(body) or _pure_invisible(body) \
            or _secret_shaped(body) \
            or any(_noncharacter(ch)
                   or unicodedata.category(ch) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
                   for ch in body):
        return None
    return body


PARAMS_MAX_NODES = 4096
PARAMS_MAX_TOTAL_CHARS = 262144


_SECRET_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|private[_-]?key|"
    r"credential)", re.IGNORECASE)


def _secret_named_key(key: str) -> bool:
    # Same secret-key shape the auth authority drops by name.
    return bool(_SECRET_KEY_RE.search(key))


def _shadow_secret_key(key: str) -> bool:
    # Squashed shadow spelling (i): "pass word" / fullwidth /
    # mark-split secret keys evaded drop-by-name consumers while
    # the short password value rode params verbatim.
    # Leet spelling (n): p@ssword/s3cret/t0ken/api-k3y evaded
    # drop-by-name exactly like the wrapped/variant spellings.
    leet = unicodedata.normalize("NFKD", key).casefold().translate(
        str.maketrans({"@": "a", "0": "o", "1": "l", "3": "e",
                       "4": "a", "5": "s", "7": "t", "$": "s"}))
    squashed = "".join(ch for ch in leet if ch.isalnum())
    return bool(_SECRET_KEY_RE.search(squashed))


def _judged_json_copy(value: Any, depth: int, budget: list,
                      secret_context: bool = False) -> Any:
    """Exact JSON-native deep copy, or the _INVALID sentinel.

    Exact types only (evil subclass hooks never run), total
    node/char budget (1000 x 100k-char strings previously rode
    as 100M chars), cycles refused, caller alias never kept.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        return _INVALID
    if value is None or type(value) is bool:
        return value
    if type(value) is str:
        budget[1] -= len(value)
        if len(value) > 100_000 or budget[1] < 0:
            return _INVALID
        # Bidi/control text and secret-shaped values under a
        # benign key rode fingerprint/audit/preview (g).  Under
        # a secret-named key the shape stays so auth metadata
        # can drop it and desktop can forbid it by name.
        if _filler(value) or _pure_invisible(value) \
                or any(unicodedata.category(ch)
                       in UNSAFE_TEXT_CATEGORIES
                       and ch not in JOINER_NEWLINE_TAB_CHARS
                       for ch in value) \
                or any(_noncharacter(ch) for ch in value):
            return _INVALID
        if secret_context is not True and value and _secret_shaped(value):
            return _INVALID
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else _INVALID
    if type(value) is float:
        # -0.0 reads canonical 0.0 (i).
        return value + 0.0 if math.isfinite(value) else _INVALID
    if type(value) in (list, tuple):
        if len(value) > 1000:
            return _INVALID
        out = []
        for item in value:
            copied = _judged_json_copy(
                item, depth + 1, budget, secret_context)
            if copied is _INVALID:
                return _INVALID
            out.append(copied)
        return out if type(value) is list else tuple(out)
    if type(value) is dict:
        if len(value) > PARAMS_MAX_KEYS:
            return _INVALID
        out = {}
        shadow_keys = set()
        for key, item in value.items():
            if type(key) is not str \
                    or len(key) > PARAM_KEY_MAX_CHARS + 64:
                return _INVALID
            # Canonical key identity (i): NFKC label, so fullwidth
            # password reads password (drop-by-name still works)
            # and NFC/NFD or NBSP/space duplicates first-win
            # instead of double-storing shadow params.
            judged_key = session_label_or_none(
                unicodedata.normalize("NFKC", key),
                PARAM_KEY_MAX_CHARS)
            if not judged_key:
                return _INVALID
            if judged_key in out:
                # Canonical duplicate: first row wins, shadow row
                # never double-stores (auth metadata contract).
                continue
            # Homoglyph/case shadow duplicate (k): аlice beside
            # alice double-stored two param identities; judgement
            # delegates to the principal shadow-fold authority.
            # Wrapped spelling (n): [name]/\u00abname\u00bb beside
            # name double-stored a second param identity.
            # Variant-tail duplicate (o): name• / name。 beside
            # name double-stored a second param identity; key
            # identity delegates to the catalog decoded-squash
            # authority (non-ASCII keys keep the shadow fold).
            from .catalog_value import decoded_squashed_key
            folded_key = decoded_squashed_key(judged_key) \
                or shadow_fold_text(
                    _decoded_vocab(judged_key)).strip(
                        "[](){}<>\u00ab\u00bb\u3010\u3011")
            # Leet/synonym-namespace shadow duplicate (q):
            # n4me / account:name / account<non-ASCII>name
            # beside name double-stored a second param
            # identity; the namespace declaration itself
            # refuses, leet identity delegates to the
            # retention shadow-word authority.
            from .mascot_value import _synonym_namespace_refused
            if _synonym_namespace_refused(judged_key):
                return _INVALID
            from .retention_value import shadow_word
            identities = {folded_key, shadow_word(judged_key)}
            identities.discard("")
            if identities & shadow_keys:
                return _INVALID
            shadow_keys.update(identities)
            # Only the exact plain secret-named key stays for
            # drop-by-name consumers (n): wrapped/variant/leet/
            # spaced spellings evade that drop and refuse.
            if _shadow_secret_key(_decoded_vocab(judged_key)) \
                    and not (re.fullmatch(
                        r"[A-Za-z0-9_-]+", judged_key)
                        and _secret_named_key(judged_key)):
                return _INVALID
            # Sensitive synonym keys (m): connection_string /
            # database_url rode params verbatim while drop-by-
            # name consumers never dropped them; judgement
            # delegates to the tracing/event authority.
            from .tracing_value import sensitive_key
            # Exact bare "key" is the keyboard-key action param
            # (key="enter"), a descriptive name, not a credential
            # field (ci43); its value still faces the
            # secret-shaped check below.  Compound key names
            # (api_key/private_key/...) keep the full judgement.
            if judged_key != "key" and sensitive_key(judged_key) \
                    and not _secret_named_key(judged_key):
                return _INVALID
            # Plaintext-field keys (q): bank_account /
            # credit_score / voter_id / account_number rode
            # params verbatim while drop-by-name consumers
            # never dropped them; judgement delegates to the
            # privacy plaintext-field table.  Exact plain
            # secret-named keys keep the drop-by-name shape.
            from .privacy_value import _is_plaintext_field
            if judged_key != "key" \
                    and _is_plaintext_field(judged_key) \
                    and not (re.fullmatch(
                        r"[A-Za-z0-9_-]+", judged_key)
                        and _secret_named_key(judged_key)):
                return _INVALID
            budget[1] -= len(judged_key)
            if budget[1] < 0:
                return _INVALID
            copied = _judged_json_copy(
                item, depth + 1, budget,
                _secret_named_key(judged_key))
            if copied is _INVALID:
                return _INVALID
            out[judged_key] = copied
        return out
    return _INVALID


class _Invalid:
    pass


_INVALID = _Invalid()


def session_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Action params: a bounded JSON-native mapping, or None.

    ``None`` reads the empty mapping (unset).  A list of pairs,
    non-string keys, arbitrary objects (whose repr would enter
    the fingerprint/audit) and NaN/inf are refused.  The result
    is a judged deep copy: mutating it never poisons the
    caller's nested structures (session-check-f).
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > PARAMS_MAX_KEYS:
        return None
    copied = _judged_json_copy(
        value, 0, [PARAMS_MAX_NODES, PARAMS_MAX_TOTAL_CHARS])
    return copied if copied is not _INVALID else None


def session_timeout_or_none(value: Any, *, default: float,
                            low: float, high: float) -> Optional[float]:
    """Strict finite timeout clamped to [low, high], or None.

    ``None`` reads ``default``.  Bool/str/NaN/inf are refused:
    NaN previously survived min/max clamping into the approval
    hash and the runner.
    """
    # Range before float(): a giant int bound/value crashed
    # OverflowError instead of clamping/refusing (h).
    for bound in (low, high):
        if type(bound) not in (int, float) \
                or (type(bound) is float
                    and not math.isfinite(bound)) \
                or bound < 0 or bound > SESSION_TIMEOUT_MAX:
            return None
    if low > high or type(default) not in (int, float) \
            or (type(default) is float
                and not math.isfinite(default)):
        return None
    low, high = float(low), float(high)
    if value is None:
        value = default
    if type(value) not in (int, float) \
            or (type(value) is float and not math.isfinite(value)):
        return None
    if value <= low:
        return low
    if value >= high:
        return high
    return float(value)


def secret_names_or_none(value: Any) -> Optional[List[str]]:
    """Vault secret names: env-var tokens, deduped, or None.

    A bare string is ONE name, never its characters (``"API_KEY"``
    previously reached the vault as ``['A', 'P', 'I', ...]``).
    """
    if value is None:
        return []
    if type(value) is str:
        items: List[Any] = [value]
    elif type(value) in (list, tuple):
        items = list(value)
    else:
        return None
    if len(items) > MAX_SECRET_NAMES:
        return None
    names: List[str] = []
    for item in items:
        if type(item) is not str \
                or len(item) > SECRET_NAME_MAX_CHARS + 64:
            return None
        # Canonical name (i): fullwidth spelling is the same
        # vault name, case variants dedupe (Windows env names
        # are case-insensitive, two spellings were two lookups).
        name = _wrapped_strip(item)
        # Leet spelling is the same vault name (q): API_K3Y
        # beside API_KEY was a second lookup; a digit
        # between letters/underscore respells, trailing
        # numbered names (KEY1) keep.
        name = re.sub(
            r"(?<=[A-Za-z_])[013457](?=[A-Za-z_])",
            lambda match: match.group().translate(
                str.maketrans({"0": "O", "1": "L", "3": "E",
                               "4": "A", "5": "S", "7": "T"})),
            name)
        if not name or len(name) > SECRET_NAME_MAX_CHARS \
                or not _SECRET_NAME_RE.match(name):
            return None
        if name.casefold() not in {n.casefold() for n in names}:
            names.append(name)
    return names


def device_id_or_none(value: Any) -> Optional[str]:
    token = session_id_or_none(value, DEVICE_ID_MAX_CHARS)
    if token is None or len(token) < DEVICE_ID_MIN_CHARS:
        return None
    return token


def stored_config_principal(settings: Any) -> Optional[str]:
    """Principal from a stored relay config mapping, or None.

    A corrupt config (JSON list, list principal, reserved name)
    reads None so the caller falls back to the root account
    instead of crashing or issuing for a repr principal.
    """
    if type(settings) is not dict:
        return None
    # Encoded/shadow principal key (m): princip&#97;l / Principal
    # read absent and the caller fell back to the root account;
    # the judged spelling is the same field, conflicts refuse.
    # Garbage prefix (n): 100001 junk keys hid the true
    # principal and the caller fell back to the root account;
    # the mapping is already materialised, scan it whole
    # collecting only judged principal rows.  Wrapped/variant
    # spellings are the same field, conflicts refuse.
    found = []
    for key, item in settings.items():
        if type(key) is not str or len(key) > 128:
            continue
        folded = "".join(shadow_fold_text(
            _decoded_vocab(key)).split()).strip(
                "[](){}<>\u00ab\u00bb\u3010\u3011")
        folded = "".join(
            ch for ch in folded
            if ch not in "\u2044\u2236\u02f8\ua789\u29c2"
            and ch not in _VARIANT_DOTS)
        # Chinese-bracket/leet/synonym-namespace principal
        # key (q): 【principal】 / princip4l read absent and
        # the caller fell back to root, account:principal
        # beside principal rode ignored; the judged
        # spelling is the same field, conflicts refuse.
        from .retention_value import shadow_word
        remainder = re.split(r"[:\u2236]|[^\x00-\x7f]+", key)[-1]
        from .mascot_value import _synonym_namespace_refused
        if folded == "principal" \
                or shadow_word(key) == "principal" \
                or (_synonym_namespace_refused(key)
                    and shadow_word(remainder) == "principal"):
            found.append(item)
    if not found or any(item != found[0] for item in found[1:]):
        return None
    return principal_or_none(found[0])


CHAT_SESSION_ID_MAX_CHARS = 512
TOKEN_SET_MAX_ITEMS = 64
COMMAND_MAX_ITEMS = 64
COMMAND_ITEM_MAX_CHARS = 4096


def _chat_session_id_or_none_uncached(value: Any) -> Optional[str]:
    judged = session_id_or_none(value, CHAT_SESSION_ID_MAX_CHARS)
    if judged is not None:
        return judged
    # Stock shadow key human:{owner}-{session} is claimed by
    # the canonical owner (principal-sweep3); agent:/other
    # namespaces stay refused.
    if type(value) is str:
        text = unicodedata.normalize("NFKC", value.strip())
        if text.startswith("human:"):
            rest = text[len("human:"):]
            if session_id_or_none(
                    rest, CHAT_SESSION_ID_MAX_CHARS) == rest \
                    and "-" in rest:
                return text
    return None


# Session-list p95 hardening (database-e86ada291c35): the list
# face re-judges every persisted key on every request (1000
# distinct rests at 1000 sessions, ~49ms of the ~55ms
# list_session_ids locally, list p95 1310/1371ms vs the
# 2000ms gate). The verdict is a pure function of the exact
# input; memoise bounded like the stored_* mount hardening.
# Only exact str within a short bound is cached (evil
# subclasses / overlong inputs judge direct, uncached).
from functools import lru_cache as _lru_cache  # noqa: E402


@_lru_cache(maxsize=8192)
def _chat_session_id_cached(value: str) -> Optional[str]:
    return _chat_session_id_or_none_uncached(value)


def chat_session_id_or_none(value: Any) -> Optional[str]:
    """Chat session bare id / persisted key, or None.

    Persisted keys (``jarvis-{owner}-{session}``) run longer
    than a bare token, so the bound is wider; shape is the
    same single token -- a list previously registered the
    repr key ``jarvis-['s1']`` and a blank id ``jarvis-``.
    """
    if type(value) is str and len(value) <= 256:
        return _chat_session_id_cached(value)
    return _chat_session_id_or_none_uncached(value)


def session_token_set_or_none(
        value: Any, *, allowed: Any = None) -> Optional[frozenset]:
    """Capability/action token set, or None.

    A bare string is ONE token, never its characters (a bare
    ``"prompt"`` self-report previously intersected to empty
    and a bare registered set crashed the registry).  When
    ``allowed`` is given every token must be in it.
    """
    if value is None:
        return frozenset()
    if type(value) is str:
        items: List[Any] = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        return None
    if len(items) > TOKEN_SET_MAX_ITEMS:
        return None
    allowed_set = None
    if allowed is not None:
        if type(allowed) not in (list, tuple, set, frozenset) \
                or len(allowed) > 1000:
            return None
        allowed_set = set()
        for entry in allowed:
            # Judged like the tokens themselves: unjudged entries
            # (case/whitespace variants, huge or secret-shaped)
            # never matched or rode the set verbatim (h); exact
            # strings only, an evil-eq entry crashed the
            # membership test and echoed its secret (g).
            judged = session_id_or_none(
                _vocab_word(entry) if type(entry) is str
                else entry, 64)
            if judged is None:
                return None
            allowed_set.add(judged.lower())
    tokens = set()
    for item in items:
        # Leet/wrapped spelling of an allowed token reads
        # the true token (q), not an unknown capability.
        known = None if allowed_set is None else \
            _KNOWN_VOCAB | allowed_set
        token = session_id_or_none(
            _vocab_word(item, known) if type(item) is str
            else item, 64)
        if token is None:
            return None
        token = token.lower()
        if allowed_set is not None and token not in allowed_set:
            return None
        tokens.add(token)
    return frozenset(tokens)


def session_token_set_clean(value: Any) -> frozenset:
    """Read-face token set: garbage items clean away, no crash."""
    if type(value) is str:
        items: List[Any] = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)[:100000]
    else:
        return frozenset()
    # Garbage prefix (m): 64 junk rows hid the true tokens;
    # wide-scan collecting judged tokens to the cap.
    tokens = set()
    for item in items:
        if len(tokens) >= TOKEN_SET_MAX_ITEMS:
            break
        token = session_id_or_none(
            _vocab_word(item) if type(item) is str else item, 64)
        if token is not None:
            tokens.add(token.lower())
    return frozenset(tokens)


def session_command_or_none(value: Any) -> Optional[tuple]:
    """External-agent command argv, or None.

    A bare string is a shell string, never argv: ``"rm -rf"``
    previously registered as a driver command verbatim.
    """
    if type(value) not in (list, tuple) or not value \
            or len(value) > COMMAND_MAX_ITEMS:
        return None
    argv = []
    for item in value:
        if type(item) is not str or not item.strip() \
                or _filler(item) or _pure_invisible(item) \
                or len(item) > COMMAND_ITEM_MAX_CHARS \
                or any(unicodedata.category(ch)
                       in UNSAFE_TEXT_CATEGORIES
                       and ch not in JOINER_CHARS
                       for ch in item) \
                or any(_noncharacter(ch) for ch in item):
            return None
        argv.append(item)
    # Secret-shaped argv (k) rode the driver descriptor/process
    # list verbatim; secrets travel by env/secret name, never
    # argv.  Joined scan catches split Bearer shapes.
    if _secret_shaped(" ".join(argv)):
        return None
    return tuple(argv)


def session_epoch_or_none(value: Any) -> Optional[float]:
    """Finite epoch/activity timestamp, or None (bool refused)."""
    if type(value) not in (int, float) \
            or (type(value) is float and not math.isfinite(value)) \
            or not 0 <= value <= SESSION_EPOCH_MAX:
        # Range before float(): giant int crashed OverflowError (h).
        return None
    return float(value) + 0.0  # -0.0 canonical (i)


def session_text_clean(value: Any, max_chars: int) -> str:
    """Read-face cleaning for header/audit text: garbage reads ""."""
    cap = _judged_max_chars(max_chars)
    if cap is None or type(value) is not str or len(value) > 65536:
        return ""
    text = value.strip()[:cap]
    if _filler(text) or _pure_invisible(text) or any(
            unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
            and ch not in JOINER_CHARS for ch in text) \
            or any(_noncharacter(ch) for ch in text):
        return ""
    return "" if text and _secret_shaped(text) else text


_LOOKUP_RE = re.compile(r"^[A-Za-z0-9._:\-]+$")


def session_lookup_key_or_none(value: Any,
                               max_chars: int = 512) -> Optional[str]:
    """Exact lookup key for a minted session id, or None.

    Minted ids (``token_urlsafe`` / ``dcs_<hex>``) may start with
    ``-``/``_``, so the write-face token shape is too strict for
    lookup; but a container must never reach ``dict.get`` (it
    crashed unhashable) or be str()-ified into a repr key/error.
    """
    cap = _judged_max_chars(max_chars)
    if cap is None or type(value) is not str or not value \
            or len(value) > cap:
        return None
    # Shadow spelling looks up the same minted id (i).
    value = unicodedata.normalize("NFKC", value)
    if len(value) > cap or _secret_shaped(value) \
            or _reserved_or_homoglyph(value) \
            or _windows_alias_id(value):
        return None
    from .approval_value import _bare_email
    if _bare_email(value):
        return value
    return value if _LOOKUP_RE.match(value) else None


def session_header_text_or_none(value: Any,
                                max_chars: int) -> Optional[str]:
    """Optional header-ish text (ip / user-agent), or None.

    ``None``/blank reads ``None`` (unset); a container or
    control-character text (header injection) is refused by
    returning the sentinel ``""`` only when the caller checks --
    here garbage and unset both read None, so write faces that
    must distinguish check ``value is not None`` first.
    """
    if value is None:
        return None
    text = session_text_clean(value, max_chars)
    return text or None


# --- dual-engine session lifecycle contract shapes (c 2026-12-27) ---
# Envelope/build/unwrap/transport/sidecar judgement delegates to
# failure_value (existing sole authority); no second copy here.
# Garbage fails closed neutral, container repr never rides IPC.


# --- runtime turn-scope session shapes (d 2026-12-27) ---
# Scope/turn ids are session identity: bounded single tokens via
# the same authority; reasons are bounded single-line labels.
SCOPE_REASON_MAX_CHARS = 256
FENCE_MAX = 2 ** 63 - 1


def scope_id_or_none(value: Any,
                     max_chars: int = SESSION_ID_MAX_CHARS,
                     *,
                     allow_global_legacy: bool = False
                     ) -> Optional[str]:
    """Bounded single-token space/agent/session/turn id, or None.

    ``global_legacy`` is a reserved placeholder for session/bot/
    agent identities (session-check-j), but it is also the real
    internal Space bucket for unscoped legacy work
    (``runtime_scope.GLOBAL_SPACE``): refusing it as a Space made
    every unscoped goal run fail. Space positions therefore pass
    ``allow_global_legacy=True`` and only the exact canonical
    spelling passes -- shadow/fullwidth spellings stay refused.
    """
    if allow_global_legacy is True and type(value) is str \
            and value == "global_legacy":
        return value
    return session_id_or_none(value, max_chars)


def scope_reason_or_none(value: Any) -> Optional[str]:
    """Bounded single-line system reason; blank/garbage reads None."""
    label = session_label_or_none(value, SCOPE_REASON_MAX_CHARS)
    return label or None


def fence_counter_or_none(value: Any) -> Optional[int]:
    """Positive bounded fence counter (epoch/generation), or None."""
    return int_in_range_or_none(value, 1, FENCE_MAX)


# --- Hermes lifecycle verdict refill shapes (e 2026-12-27) ---
# Only the TS core's true emitted shapes refill locally; garbage
# verdicts fail closed neutral, container repr never rides errors.
LIFECYCLE_TITLE_N_MAX = 10 ** 6
LIFECYCLE_SEGMENTS_MAX = 512
LIFECYCLE_COMPONENT_MAX = 96


def lifecycle_verdict_or_none(phase: Any, verdict: Any,
                              text_len: int = 0) -> Optional[Dict[str, Any]]:
    """Judged lifecycle verdict for one phase, or None if garbage."""
    if type(phase) is not str or type(verdict) is not dict \
            or type(text_len) is not int \
            or not 0 <= text_len <= 10_000_000:
        return None
    # Exact-key view (i): an evil str subclass key ran its eq
    # hook on dict.get and could impersonate a judged field.
    if any(type(key) is not str for key in verdict) \
            or len(verdict) > 64:
        return None
    # Encoded/shadow keys (n): enabl&#101;d read absent beside
    # the exact field and a contradictory shadow row rode
    # ignored; the decoded spelling is the same field and
    # conflicts refuse.
    judged_verdict = {}
    for key, item in verdict.items():
        judged_key = _vocab_word(key)
        # Synonym-namespace shadow key (q): account:enabled
        # beside enabled rode ignored; it is the same field
        # and conflicts refuse below.
        from .mascot_value import _synonym_namespace_refused
        if _synonym_namespace_refused(key):
            remainder = re.split(
                r"[:\u2236]|[^\x00-\x7f]+", key)[-1]
            judged_key = _vocab_word(remainder)
        if judged_key in judged_verdict \
                and judged_verdict[judged_key] != item:
            return None
        judged_verdict[judged_key] = item
    verdict = judged_verdict
    action = verdict.get("action")
    if type(action) is not str:
        return None
    # Shadow spelling reads the true phase/action (j).
    phase = _vocab_word(phase)
    action = _vocab_word(action)
    if action == "raise":
        source = verdict.get("source")
        if type(source) is str:
            # Canonical source (i): fullwidth spelling was a
            # second source identity beside the ASCII one.
            source = _vocab_word(source)
        if type(source) is str and source and len(source) <= 64 \
                and not _secret_shaped(source) \
                and not _reserved_or_homoglyph(source) \
                and all(c.isalnum() or c == "_" for c in source):
            return {"action": "raise", "source": source}
        return None
    if phase == "enabled" and action == "enabled" \
            and type(verdict.get("enabled")) is bool:
        return {"action": action, "enabled": verdict["enabled"]}
    if phase in ("validate_source",) and action in ("valid", "invalid"):
        return {"action": action}
    if phase == "auto_title_allowed" and action == "allowed" \
            and type(verdict.get("allowed")) is bool:
        return {"action": action, "allowed": verdict["allowed"]}
    if phase == "next_title":
        if action == "empty_base":
            return {"action": action}
        n = verdict.get("n")
        if action == "title" and type(n) is int \
                and (n == 0 or 2 <= n <= LIFECYCLE_TITLE_N_MAX):
            return {"action": action, "n": n}
        return None
    if phase in ("clean_label", "clean_reason"):
        if action == "default" and phase == "clean_reason":
            take = verdict.get("take")
            if type(take) is int and 0 <= take <= 5:
                return {"action": action, "take": take}
            return None
        segments = verdict.get("segments")
        if action != "clean" or type(segments) is not list \
                or len(segments) > LIFECYCLE_SEGMENTS_MAX:
            return None
        judged = []
        total = 0
        prev_end = 0
        for seg in segments:
            if type(seg) is not list or len(seg) != 2:
                return None
            start, end = seg
            if type(start) is not int or type(end) is not int:
                return None
            if start == -1 and end == -1:
                total += 1
            elif prev_end <= start <= end <= text_len:
                # Overlapping/out-of-order segments scrambled
                # the refilled label (g); TS emits ordered spans.
                total += end - start
                prev_end = end
            else:
                return None
            if total > 120:
                return None
            judged.append([start, end])
        return {"action": action, "segments": judged}
    if phase == "safe_component" and action == "component":
        start, end = verdict.get("start"), verdict.get("end")
        if type(verdict.get("use_session")) is not bool \
                or type(verdict.get("needs_digest")) is not bool \
                or type(start) is not int or type(end) is not int \
                or not 0 <= start <= end <= text_len \
                or end - start > LIFECYCLE_COMPONENT_MAX \
                or verdict["use_session"] is not (start == end):
            return None
        return {"action": action, "start": start, "end": end,
                "use_session": verdict["use_session"],
                "needs_digest": verdict["needs_digest"]}
    return None
