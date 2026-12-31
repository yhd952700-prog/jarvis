"""Policy shape judgement sole authority (policy-check 20261226).

Policy surfaces read stored/caller shapes: a stored ``"false"`` must
never bool()-read as enabled, a bare string is one entry (never its
characters), dict keys are not claims, and non-string identities are
never str()-ified into repr principals. Judgement of *whether* a
policy allows something stays with each surface's existing authority
(TS cores, broker pipeline); this module only judges shapes.
"""
from __future__ import annotations

from typing import Any, Optional

import math as _math
import unicodedata as _unicodedata
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_policy_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_policy_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_policy_params = _failure_params_judged

_MAX_ENTRIES = 1000
_MAX_SCAN = 100000
_MAX_TEXT = 4096
_JS_SAFE = 9007199254740991


def exact_str_items(allowed: Any) -> tuple:
    """Exact-str entries of an exact container, else empty.

    Sole authority (ci-guard-value-cluster19): a caller-supplied
    allowed/known container may carry evil subclass elements whose
    eq/hash/iter hooks crash judgement; only exact strings are
    ever members, so garbage entries drop before any comparison.
    """
    # dict_keys of an exact dict is the same membership surface
    # as the dict itself (ci-orphan-cluster38: image_format passed
    # FORMAT_MEDIA_TYPES.keys(), every format read unknown and
    # probe_image raised on valid PNG/JPEG/... in CI).
    if type(allowed) not in (tuple, list, set, frozenset, dict) \
            and type(allowed) is not type({}.keys()):
        return ()
    # Bounded scan (ci-other-cluster-b12): a huge caller
    # container must not turn membership into unbounded work;
    # entries past the cap simply never judge as members.
    from itertools import islice
    return tuple(m for m in islice(allowed, _MAX_SCAN)
                 if type(m) is str)


def exact_str_member(value: Any, allowed: Any) -> bool:
    """Exact-str membership in an exact container, hooks never run."""
    return type(value) is str and any(
        m == value for m in exact_str_items(allowed))


def safe_attr(obj: Any, name: str) -> Any:
    """Attribute read that never lets a property hook crash judgement.

    Sole authority (ci-other-cluster-a13): explosive/tampered
    properties and missing attributes read as None, never raise and
    never ride exception text out.  threat_value keeps its stronger
    object.__getattribute__ variant on purpose.
    """
    try:
        return getattr(obj, name, None)
    except Exception:  # noqa: BLE001 - fail-closed judgement
        return None


def probe_gate(judge: Any, method: Any, envelope: Any, phase: Any,
               facts: Any, errors: Any) -> Any:
    """Probe ``_gate`` sole authority (ci-other-cluster-a14).

    Five slices (office esign, life trips/shopping/household,
    calendar store) each copied the same gate: on probe errors
    stamp outcome/error_stage (first error wins) and replay
    through the slice's own TS ``_judge`` with the phase fact.
    Any copy drifting makes the same probe failure judge
    differently per slice.  Callers pass their own ``_judge``
    (looked up at call time) and keep a one-line delegate.
    """
    if type(errors) in (dict, list, tuple) and errors \
            and type(facts) is dict:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return judge(method, envelope, {"phase": phase, **facts}, errors)


#: Unicode general categories that make text unsafe to carry
#: verbatim (control/format/surrogate/line+paragraph separators).
#: Single authority: slices alias this instead of copying the set
#: (guard-value cluster32; seven copies stood beside it).
UNSAFE_TEXT_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
# Control/format/surrogate subset (no line/paragraph separators):
# copied as a tuple literal in 24 judgement modules (cluster47).
CONTROL_FORMAT_SURROGATE_CATEGORIES = ("Cc", "Cf", "Cs")
# Unsafe set plus unassigned (Cn) and private-use (Co): copied as
# a tuple/set literal in 12 judgement modules (cluster48); the
# mark variant adds enclosing marks (Me), copied in 11 more.
UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES = (
    "Cc", "Cf", "Cs", "Zl", "Zp", "Co", "Cn")
UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES = (
    "Cc", "Cf", "Cs", "Zl", "Zp", "Co", "Cn", "Me")
# Line/paragraph separator pair: copied as a tuple literal in
# 11 judgement modules (16 sites, cluster49); the format variant
# adds format characters (Cf), copied in 10 more (14 sites).
# Faces reference these directly; membership unchanged. The
# unsafe five/seven/eight-category sets above are different
# judgements and stay separate.
LINE_PARAGRAPH_SEPARATOR_CATEGORIES = ("Zl", "Zp")
FORMAT_SEPARATOR_CATEGORIES = ("Cf", "Zl", "Zp")
# Remaining category pair/triple/quad subsets: copied as tuple
# literals across 64 judgement modules (82 sites, cluster50).
# Faces reference these directly; membership unchanged. The
# unsafe/control-format-surrogate/separator sets above are
# different judgements and stay separate.
NONSPACING_ENCLOSING_MARK_CATEGORIES = ("Mn", "Me")
CONTROL_FORMAT_CATEGORIES = ("Cc", "Cf")
UNASSIGNED_PRIVATE_CATEGORIES = ("Co", "Cn")
FORMAT_SURROGATE_SEPARATOR_CATEGORIES = ("Cf", "Cs", "Zl", "Zp")
CONTROL_SURROGATE_CATEGORIES = ("Cc", "Cs")
UNASSIGNED_PRIVATE_MARK_CATEGORIES = ("Co", "Cn", "Me")
FORMAT_SURROGATE_CATEGORIES = ("Cf", "Cs")
CONTROL_FORMAT_SEPARATOR_CATEGORIES = ("Cc", "Cf", "Zl", "Zp")
JOINER_CHARS = ("\u200c", "\u200d")  # ZWNJ/ZWJ: names, emoji

# Shared literal vocabularies (ci-guard-value-cluster33): each set
# below was copied as a named literal in 3-5 judgement modules
# beside this leaf; one drifted copy would judge the same word
# differently per slice, so the words live here once and every
# surface aliases or derives from them.
RISK_LEVEL_NAMES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
# Lowercase severity/priority words, ascending (cluster35): five
# named copies plus an "unknown" superset lived beside this leaf;
# descending faces derive tuple(reversed(...)).
SEVERITY_WORDS = ("low", "medium", "high", "critical")
SPACE_FAILURE_REASONS = ("space_missing", "space_mismatch",
                         "unknown_method")
# Truthy/off env words (cluster44): cluster33 aliased the
# judgement faces, but thirty-two literal copies in thirty
# faces outside src/common kept spelling them inline (gateway,
# kernels, dual_engine, upgrade, tasks); faces reference these
# directly, membership semantics unchanged. The hermes
# arg_coercion port stays stdlib-only by design (registered
# exception in the cluster44 guard).
TRUTHY_WORDS = frozenset({"1", "true", "yes", "on"})
OFF_WORDS = ("0", "false", "no", "off", "disabled")
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
TREND_WORDS = frozenset({"increasing", "decreasing", "stable"})

# Empty/dot path segments (ci-guard-value-cluster37/43): thirty
# judgement faces spelled ("", ".", "..") inline beside this leaf;
# one authority so a segment judged traversal in one slice cannot
# read as a plain name in the next. Faces reference it directly.
EMPTY_DOT_SEGMENTS = ("", ".", "..")

# Dot path segments (ci-guard-value-cluster40/43): forty-eight
# judgement faces spelled (".", "..") inline beside this leaf;
# one authority so a segment judged traversal in one slice
# cannot read as a plain name in the next. Faces reference it
# directly; membership semantics unchanged.
DOT_SEGMENTS = (".", "..")

# Empty-or-current-dir path segments (ci-guard-value-cluster46):
# fifteen judgement faces spelled the empty/current-dir pair
# inline beside this leaf (attachment three times); one
# authority so a segment judged empty/current-dir in one slice
# cannot drift (empty lost, parent creeping in) and read as a
# plain name in the next. Faces reference it directly;
# membership semantics unchanged. The empty/dot/parent triple
# and dot/parent pair above are different judgements and stay
# separate.
EMPTY_OR_DOT_SEGMENTS = ("", ".")

# Concrete pathlib type names (ci-guard-value-cluster41):
# twenty-five judgement faces spelled ("PosixPath", "WindowsPath")
# inline beside this leaf to accept exact concrete paths while
# refusing Path subclasses/fakes; one authority so a face cannot
# drift (PurePosixPath creeping in, WindowsPath dropped) and judge
# the same path object differently per slice. Faces reference it
# directly; membership semantics unchanged. The ("Path", ...)
# triple is a different judgement and stays separate.
CONCRETE_PATH_TYPE_NAMES = ("PosixPath", "WindowsPath")

# HTTP(S) URL schemes (ci-guard-value-cluster38/42): forty-five
# judgement faces inside src/common and twenty-two copies in
# nineteen faces outside it spelled ("http", "https") inline
# (three reversed/list forms); one authority so a scheme judged
# web-safe in one slice cannot drift (ws/ftp creeping in,
# https dropped) in the next. Faces reference it directly;
# membership semantics unchanged.
HTTP_SCHEMES = ("http", "https")

# HTTP(S) URL scheme prefixes (ci-guard-value-cluster45): fifteen
# faces spelled ("http://", "https://") inline for startswith
# checks (four reversed) beside HTTP_SCHEMES; one authority so a
# prefix judged web-safe in one slice cannot drift (ws:// creeping
# in, https:// dropped) in the next. Faces reference it directly;
# startswith semantics unchanged. Superset tuples carrying extra
# schemes (//, data:, mailto:) are different judgements.
HTTP_SCHEME_PREFIXES = ("http://", "https://")

# Shared suffix/path/serialisation pairs (ci-guard-value-cluster51):
# six literal tuples copied across 43 judgement faces beside this
# leaf -- Windows ADS suffixes (14 sites), empty-or-root URL paths
# (9), path-separator startswith/endswith prefixes (6), UTC Z
# suffixes (7), JSON compact separators (7), non-finite class
# names (7, two orders). One authority each so a face cannot drift
# ($data dropped, root path creeping in, separator widened) and
# judge the same shape differently per slice. Faces reference
# these directly; membership/startswith semantics unchanged.
# Replace-argument separator pairs, the non-finite quad carrying
# "finite", and separator membership scans are different
# judgements and stay separate.
WINDOWS_ADS_SUFFIXES = (":ads", ":$data")
EMPTY_OR_ROOT_URL_PATHS = ("", "/")
PATH_SEPARATOR_PREFIXES = ("/", "\\")
UTC_Z_SUFFIXES = ("Z", "z")
JSON_COMPACT_SEPARATORS = (",", ":")
NONFINITE_CLASS_NAMES = ("nan", "inf", "-inf")

# Shared judgement pairs/sets (ci-guard-value-cluster52): seven
# literal tuples copied across 36 judgement faces beside this leaf
# -- control/format/surrogate/private/unassigned categories (5
# sites, incl. this leaf's own clean_text), shadow i/l variants
# (11), trailing dot-or-space endswith pair (10), dash/underscore
# fold marks (8), newline/tab chars (7), newline/tab/CR chars (6),
# joiner+newline/tab chars (6). One authority each so a face cannot
# drift (a category dropped, the i/l swap narrowed, CR creeping
# into the newline/tab set) and judge the same shape differently
# per slice. Faces reference these directly; membership, loop and
# endswith semantics unchanged. String-form membership scans
# ("\n\t\u200c\u200d") and the reserved_boundary copy are
# different surfaces and stay separate.
CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES = (
    "Cc", "Cf", "Cs", "Co", "Cn")
SHADOW_IL_VARIANTS = ("l", "i")
TRAILING_DOT_OR_SPACE = (".", " ")
DASH_UNDERSCORE_MARKS = ("-", "_")
NEWLINE_TAB_CHARS = ("\n", "\t")
NEWLINE_TAB_CR_CHARS = ("\n", "\t", "\r")
JOINER_NEWLINE_TAB_CHARS = ("\n", "\t", "\u200c", "\u200d")

# Shared verdict/kind/null/type-name/category sets
# (ci-guard-value-cluster53): eleven literal tuples/sets copied
# across 43 judgement faces beside this leaf -- raise-verdict keys
# (12 sites), kind/value fact keys (6), numeric kind names (6),
# null words (4), numpy bool type names (4), path type names (4),
# format/private/unassigned categories (4), control/line/paragraph
# separator categories (4), format/surrogate/enclosing-mark
# categories (4), space+joiner chars (4), whitespace+joiner chars
# (5). One authority each so a face cannot drift (a key dropped
# from the raise shape, "undefined" creeping out of the null set,
# a category swapped) and judge the same shape differently per
# slice. Faces reference these directly; membership and exact-key
# semantics unchanged. Wrap bracket pairs, local/cloud control
# paths, priced/unknown_price and secret/token pairs, and null
# tuples carrying extra reserved ids are different judgements and
# stay separate.
RAISE_VERDICT_KEYS = frozenset({"action", "source"})
KIND_VALUE_KEYS = frozenset({"kind", "value"})
NUMERIC_KIND_NAMES = ("int", "float")
NULL_WORDS = ("null", "none", "undefined", "n/a")
NUMPY_BOOL_TYPE_NAMES = ("bool_", "bool8")
PATH_TYPE_NAMES = ("Path", "PosixPath", "WindowsPath")
FORMAT_PRIVATE_UNASSIGNED_CATEGORIES = ("Cf", "Co", "Cn")
CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES = ("Cc", "Zl", "Zp")
FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES = ("Cf", "Cs", "Me")
SPACE_JOINER_CHARS = (" ", "\u200c", "\u200d")
WHITESPACE_JOINER_CHARS = ("\n", "\r", "\t", "\u200c", "\u200d")

# Remaining category subsets, joiner codepoints and the
# empty-or-wildcard id pair (ci-guard-value-cluster54): nine
# literal tuples copied across 21 judgement faces beside this
# leaf -- seven Unicode category subsets the cluster48-53
# enumeration missed (22 sites), the ZWNJ/ZWJ codepoint pair
# (3 sites; JOINER_CHARS is the char form, ord() faces copied
# the ints), and ("", "*") unnamed-space ids (9 sites). One
# authority each so a face cannot drift (a category swapped,
# "*" creeping out of the unnamed set) and judge the same
# shape differently per slice. Faces reference these directly;
# membership semantics unchanged. Wrap bracket pairs,
# local/cloud control paths, priced/unknown_price and
# secret/token pairs are different judgements and stay separate.
FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES = (
    "Cf", "Cs", "Co", "Cn", "Me", "Zl", "Zp")
FORMAT_MARK_CATEGORIES = ("Mn", "Me", "Cf")
CONTROL_SURROGATE_SEPARATOR_CATEGORIES = ("Cc", "Cs", "Zl", "Zp")
CONTROL_FORMAT_SURROGATE_PRIVATE_SEPARATOR_CATEGORIES = (
    "Cc", "Cf", "Cs", "Co", "Zl", "Zp")
CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES = ("Cc", "Cf", "Cs", "Co")
CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES = (
    "Cc", "Cf", "Cs", "Me", "Co", "Cn")
SEPARATOR_ENCLOSING_MARK_CATEGORIES = ("Zl", "Zp", "Me")
JOINER_CODEPOINTS = (0x200C, 0x200D)
EMPTY_OR_WILDCARD_IDS = ("", "*")

# Envelope/area/role key tables (ci-guard-value-cluster55): eleven
# literal tuples/sets copied across 23 judgement faces beside this
# leaf -- ok/result, ok/error and ok/result/error envelope keys,
# error-part fields, absolute-path prefixes, ok/success flags,
# private/shared areas, secret-prefix segments, float class names,
# user/assistant roles and t/v fact keys, three sites each. One
# drifted copy (a key dropped, a prefix swapped) would judge the
# same shape differently per slice. One authority each; faces
# reference these directly, membership/iteration semantics
# unchanged. Wrap bracket pairs, local/cloud control paths,
# priced/unknown_price and secret/token pairs are different
# judgements and stay separate.
OK_RESULT_KEYS = frozenset({"ok", "result"})
OK_ERROR_KEYS = frozenset({"ok", "error"})
OK_RESULT_ERROR_KEYS = ("ok", "result", "error")
ERROR_PART_FIELDS = ("name", "message", "reason", "params")
ABSOLUTE_PATH_PREFIXES = ("/", "~")
OK_SUCCESS_FLAGS = ("ok", "success")
PRIVATE_SHARED_AREAS = frozenset({"private", "shared"})
SECRET_PREFIX_SEGMENTS = ("sk", "ghp", "gho", "akia", "aiza", "xox")
FLOAT_CLASS_NAMES = ("nan", "inf", "-inf", "finite")
USER_ASSISTANT_ROLES = ("user", "assistant")
TV_KEYS = ("t", "v")

# Binary flag values, small segment widths, wrap bracket pairs and
# the magic/link segment pair (ci-guard-value-cluster56): ten
# literal tuples stayed copied across 24 judgement faces beside
# this leaf -- (0, 1) ten sites, (2, 3, 4) and the parenthesis
# pair six each, square/guillemet/corner pairs five each, the
# white corner pair four, black lenticular/curly pairs and
# ("magic", "link") three each. One drifted copy would judge the
# same shape differently per slice. One authority each; faces
# reference these directly, membership/iteration semantics
# unchanged. Each face's wrap-pair set stays its own judgement;
# only the shared pair spellings live here. (1, 0) return pairs,
# local/cloud control paths and priced/unknown_price pairs are
# different judgements and stay separate.
BINARY_FLAG_VALUES = (0, 1)
SMALL_SEGMENT_WIDTHS = (2, 3, 4)
PARENTHESIS_PAIR = ("(", ")")
SQUARE_BRACKET_PAIR = ("[", "]")
GUILLEMET_PAIR = ("«", "»")
CORNER_BRACKET_PAIR = ("「", "」")
WHITE_CORNER_BRACKET_PAIR = ("『", "』")
BLACK_LENTICULAR_BRACKET_PAIR = ("【", "】")
CURLY_BRACKET_PAIR = ("{", "}")
MAGIC_LINK_PAIR = ("magic", "link")

# Windows reserved device stems (ci-guard-value-cluster36): fifteen
# judgement faces copied this table beside this leaf and drifted --
# some lacked CONIN$/CONOUT$/CLOCK$, some COM0/LPT0 -- so the same
# device name judged reserved in one slice and a plain file in the
# next. One authority, upper and lower spellings; faces alias it.
WINDOWS_RESERVED_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", "CLOCK$"}
    | {f"{kind}{n}" for kind in ("COM", "LPT") for n in range(10)})
WINDOWS_RESERVED_STEMS_LOWER = frozenset(
    stem.lower() for stem in WINDOWS_RESERVED_STEMS)


def _unsafe_text(text: str) -> bool:
    return any(_unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
               for ch in text)


def _secret_shaped(text: str) -> bool:
    """Secret shape incl. encoded/Unicode-hyphen spellings.

    ``%73k-...`` / ``sk&#45;...`` / ``sk<U+2010>...`` rode text,
    exact, single-line and bounded surfaces verbatim beside the
    bare secret (policy-check-j); decoding delegates the protocol
    authority, hyphen folding is judgement only.  Bare ``&``/``%``
    prose (``fish & chips``, ``100% coverage``) keeps."""
    from .session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # Synonym/leet/QP secret (policy-check-k): ``magic_link <v>``
    # / ``reset_code <v>`` / ``verification_code 123456`` rode
    # text/exact/single/bounded verbatim while compliance and
    # payload faces already refused them; judgement delegates
    # the compliance joined-secret authority, no local copy.
    # ``password manager`` / ``token count is 3`` keep.
    from .compliance_value import _contains_secret_joined
    if _contains_secret_joined(text):
        return True
    folded = "".join(
        "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
        else ch for ch in text)
    if folded != text and secret_shaped_text(folded):
        return True
    if len(text) <= 65536 and any(ch in text for ch in "&%\\"):
        from .protocol_value import decoded_identity_text
        decoded = decoded_identity_text(folded)
        if decoded != folded and secret_shaped_text(decoded):
            return True
    return False


def _filler(text: str) -> bool:
    from .path_value import filler_or_noncharacter
    return filler_or_noncharacter(text)


def _identity_refused(text: str) -> bool:
    """Entity/injection/edge claim-scope identity (policy-check-j).

    ``alice&ampbob`` / ``alice;bob`` / ``.admin`` rode claim and
    scope sets as a second ledger beside the bare name.  Named
    entities delegate the grant authority; ``AT&T``/café and
    ``read:write``/``svc.*``/``*`` keep."""
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _named_entity_shadow
    from .path_value import mixed_homoglyph
    from .principal_names import overlay_mark_refused
    stripped = text.strip()
    # Variant/QP/homoglyph second ledger (policy-check-k):
    # ``alice\u2022bob`` / ``agent\u2236alice`` / ``alice=20bob``
    # / homoglyph-mixed spellings rode claim and scope sets
    # beside the bare name while catalog/principal faces
    # already refused them; judgement delegates those
    # authorities.  Wrapped/edge variant punctuation
    # (``\u00abalice\u00bb`` / ``alice\u3002``) poses the same
    # second identity beside ``alice``.  ``read:write`` /
    # ``svc.*`` / ``*`` / ``AT&T`` / café keep.
    edge = ("\u00ab\u00bb\u2039\u203a\u300c\u300d\u300e\u300f"
            "\u3008\u3009\u300a\u300b\u3010\u3011\u3014\u3015"
            "\u3016\u3017\u3018\u3019\u301a\u301b"
            "\u3002\uff61\u00b7\u30fb\u2022\u2236\ua789")
    return _named_entity_shadow(text) or _filler(text) \
        or _encoded_variant_refused(stripped) \
        or mixed_homoglyph(stripped) \
        or overlay_mark_refused(stripped) \
        or any(ch in stripped for ch in ";|?#,<>[]()") \
        or stripped.startswith(".") or stripped.endswith(".") \
        or ".." in stripped \
        or (stripped and (stripped[0] in edge
                          or stripped[-1] in edge))


def _judged_cap(cap: Any, maximum: int = 1000000):
    if type(cap) is not int or type(maximum) is not int \
            or not 1 <= cap <= maximum:
        return None
    return cap


judged_cap_or_none = _judged_cap  # public sole authority (ci-other-cluster-a20)


def true_bool(value: Any) -> bool:
    """Only the real JSON/Python True is on."""
    return value is True


def strict_bool(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, absent (None) takes default, garbage is None."""
    if value is None:
        return default if type(default) is bool else None
    if type(value) is bool:
        return value
    return None


def port_or_none(value: Any) -> Optional[int]:
    """TCP/UDP port: real int in 1..65535 only; bool, string,
    container and astronomical ports read None (sole authority,
    ci-other-cluster-a16)."""
    return int_in_range_or_none(value, 1, 65535)


def http_status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int in 100..599 only; garbage reads None
    and never repr-rides (sole authority, ci-other-cluster-a16)."""
    return int_in_range_or_none(value, 100, 599)


def plain_text_or_none(value: Any) -> Optional[str]:
    """Underlying str storage copy; subclass hooks never run."""
    if not isinstance(value, str):
        return None
    return str.__getitem__(value, slice(None))


def finite_number_or_none(value: Any) -> Optional[float]:
    """Exact int/float only; astronomical int reads garbage."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if _math.isfinite(number) else None


def finite_in_range_or_none(value: Any, lo: float,
                            hi: float) -> Optional[float]:
    """Finite exact number inside lo..hi only (sole authority,
    ci-guard-value-cluster30)."""
    number = finite_number_or_none(value)
    if number is None or finite_number_or_none(lo) is None \
            or finite_number_or_none(hi) is None \
            or not lo <= number <= hi:
        return None
    return number


def exact_text_within_cap(value: Any, cap: int) -> Optional[str]:
    """Exact str within raw cap only; subclass hooks never run
    and length is judged before any copy/regex (sole
    authority, ci-other-cluster-a20)."""
    if type(value) is not str or type(cap) is not int \
            or len(value) > cap:
        return None
    return value


def bounded_plain_text_or_none(value: Any, limit: int, *,
                               allow_empty: bool = False
                               ) -> Optional[str]:
    """Exact str within limit, no C0/DEL controls; evil str
    subclass len/iteration hooks never run (sole authority,
    ci-other-cluster-a20)."""
    if type(value) is not str or type(limit) is not int \
            or len(value) > limit:
        return None
    if allow_empty is not True and not value:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def finite_nonnegative_or_none(value: Any) -> Optional[float]:
    """Exact int/float, finite and >= 0; astronomical int reads
    None instead of OverflowError (sole authority,
    ci-other-cluster-a20)."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not _math.isfinite(number) or number < 0:
        return None
    return number


def exact_str_keys(value: dict, expected: frozenset) -> bool:
    """Exact str keys first; evil key hash/eq hooks never run."""
    keys = list(dict.keys(value))
    return all(type(k) is str for k in keys) and set(keys) == expected


def canonical_text(text: str) -> str:
    """NFC + space-separator fold: shadow spellings are one identity."""
    if type(text) is not str:
        return ""
    folded = "".join(
        " " if _unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    return _unicodedata.normalize("NFC", folded)


def strict_int(value: Any) -> Optional[int]:
    """Real ints only; bool/float/str are garbage, not numbers."""
    if type(value) is not int:
        return None
    return value


def exact_bool_or_none(value: Any) -> Optional[bool]:
    """Exact bool only; 1/"true"/evil subclass read None
    (sole authority, ci-other-cluster-a18)."""
    return value if type(value) is bool else None


def stored_flag_or_none(value: Any) -> Optional[bool]:
    """Canonical stored flag: real bool or int 0/1, else None
    (sole authority, ci-other-cluster-b13). ``"false"``/``2``/
    ``1.0`` are not canonical; callers fail closed instead of
    ``bool()`` turning a stored "off" into on."""
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    return None


def stored_flag_is_on(value: Any) -> bool:
    """Stored switch on: exact True or legacy integer 1 only
    (sole authority, ci-other-cluster-a21). ``"true"``/``1.0``/``2``
    never read on."""
    return value is True or (type(value) is int and value == 1)


def flag_unless_exact_false(value: Any) -> bool:
    """Danger flag: only exact False clears it (sole authority,
    ci-other-cluster-a21); ``"false"``/``0``/absent never do."""
    return value is not False


def exact_dict_or_none(value: Any) -> Optional[dict]:
    """Plain dict only; subclass ``get`` hooks never run
    (sole authority, ci-other-cluster-a21)."""
    return value if type(value) is dict else None


def nonnegative_count_or_zero(value: Any) -> int:
    """Exact nonnegative int capped at 10**12; garbage/evil
    subclass reads 0 (sole authority, ci-other-cluster-b13)."""
    if type(value) is not int or value < 0:
        return 0
    return min(value, 10 ** 12)


def bounded_positive_int_or_none(value: Any) -> Optional[int]:
    """Exact int in 1..100000 only (sole authority,
    ci-other-cluster-b13)."""
    return int_in_range_or_none(value, 1, 100_000)


def clamped_int(value: Any, default: int, low: int, high: int) -> int:
    """Exact int clamped to [low, high]; non-exact value reads
    default, non-exact bounds/default fail closed to 0/default
    so evil int subclass comparison hooks never run (sole
    authority, ci-other-cluster-b13)."""
    if type(default) is not int:
        default = 0
    if type(value) is not int:
        return default
    if type(low) is not int or type(high) is not int:
        return default
    return max(low, min(value, high))


def is_exact_int(value: Any) -> bool:
    """Exact int type only; bool is not int here either."""
    return type(value) is int


def exact_str_or_none(value: Any) -> Optional[str]:
    """Exact str only, returned as-is; subclass hooks never run."""
    return value if type(value) is str else None


def has_substance(text: str) -> bool:
    """Real letter/number/symbol present; filler-only reads False."""
    return any(_unicodedata.category(ch)[0] in "LN"
               or _unicodedata.category(ch) == "So" for ch in text)


def is_variation_selector(ch: str) -> bool:
    return "\ufe00" <= ch <= "\ufe0f" or "\U000e0100" <= ch <= "\U000e01ef"


def is_noncharacter(ch: str) -> bool:
    return "\ufdd0" <= ch <= "\ufdef" or ord(ch) & 0xFFFE == 0xFFFE


def has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def has_control(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def clean_text_or_none(value: Any, limit: int,
                       multiline: bool = False) -> Optional[str]:
    """Bounded stripped real text; control/format/secret reads None."""
    if type(value) is not str or type(limit) is not int:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    if any(_unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    from .distill_value import secret_shaped
    if secret_shaped(text):
        return None
    return text


def mapping_verdict_or_none(value: Any) -> Optional[dict]:
    """Real mapping verdict only; garbage reads None."""
    from collections.abc import Mapping
    if not isinstance(value, Mapping):
        return None
    return dict(value)


def wire_int(value: Any) -> Optional[int]:
    """Int or ASCII decimal-digit string from a wire verdict; else None.

    Exact types only (a str subclass strip hook, a superscript or
    Arabic-Indic digit, or a 5000-digit string must never crash or
    impersonate a wire int); magnitude caps at 10**18."""
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is str and len(value) <= 32:
        text = value.strip()
        digits = text[1:] if text.startswith("-") else text
        if digits and len(digits) <= 19 and digits.isascii() \
                and digits.isdigit():
            number = int(text)
            return number if abs(number) <= 10 ** 18 else None
    return None


def text_or_empty(value: Any) -> str:
    """Strings only; a list/dict identity reads empty, never repr."""
    if type(value) is not str or len(value) > _MAX_TEXT \
            or _unsafe_text(value) or _filler(value) \
            or _secret_shaped(value):
        return ""
    return value


def str_entries(value: Any) -> list:
    """A bare string is one entry; sequences keep string entries only.

    Exact containers/entries only (a list subclass ``__iter__`` must
    never fabricate entries), capped at 1000.  Secret-shaped entries
    are kept: scrub callers pass the very values to redact.  Dicts
    contribute nothing (keys are not entries/claims).
    """
    if type(value) is str:
        return [value] if len(value) <= 65536 else []
    if type(value) in (list, tuple, set, frozenset):
        # Garbage prefix must not hide true entries: scan bounded
        # raw rows, collect judged entries to the cap.
        out = []
        for item in list(value)[:_MAX_SCAN]:
            if type(item) is str and len(item) <= 65536:
                out.append(item)
                if len(out) >= _MAX_ENTRIES:
                    break
        return out
    return []


def claim_set(value: Any) -> set:
    """Lowercased claim names from a real sequence of strings only.

    Secret-shaped/unsafe entries are not claims and never ride."""
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    out = set()
    for item in list(value)[:_MAX_SCAN]:
        if type(item) is str and len(item) <= 256 and item.strip() \
                and not _unsafe_text(item) and not _secret_shaped(item) \
                and not _identity_refused(item):
            # Fullwidth spelling is the same claim, not a
            # second ledger entry (policy-check-k).
            out.add(_unicodedata.normalize(
                "NFKC", item.strip()).casefold())
            if len(out) >= _MAX_ENTRIES:
                break
    return out


def single_line_text(value: Any, cap: int) -> str:
    """Bounded single-line text for audit/log surfaces.

    Exact strings only; secret-shaped text reads empty (never rides
    an audit/log line); control characters -- including newlines
    that would forge a second audit/log line -- become spaces;
    work is bounded to a window around the cap, result capped.
    """
    judged = _judged_cap(cap)
    if type(value) is not str or judged is None:
        return ""
    window = value[:judged + 4096]
    if _secret_shaped(window) or _filler(window):
        return ""
    cleaned = "".join(ch if ch.isprintable() else " " for ch in window)
    return cleaned.strip()[:judged]


def bounded_value_ok(value: Any, _depth: int = 0, _budget=None,
                     max_string: int = 4096) -> bool:
    """JSON-like condition/metadata value within sane bounds.

    Exact types only (evil container/dict hooks never run),
    secret-shaped keys/values never register; strings cap at
    max_string, containers at 1000 entries, depth at 6, and the
    whole tree at 4096 nodes.
    """
    cap = _judged_cap(max_string)
    if cap is None or type(_depth) is not int or _depth > 6:
        return False
    if _budget is None:
        _budget = [4096]
    if type(_budget) is not list or len(_budget) != 1 \
            or type(_budget[0]) is not int:
        return False
    _budget[0] -= 1
    if _budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        # JS sidecar reads >2**53-1 back as another number.
        return abs(value) <= _JS_SAFE
    if type(value) is float:
        return value == value and abs(value) != float("inf")
    if type(value) is str:
        return len(value) <= cap and not _unsafe_text(value) \
            and not _filler(value) and not _secret_shaped(value)
    if type(value) in (list, tuple, set, frozenset):
        return len(value) <= 1000 and all(
            bounded_value_ok(v, _depth + 1, _budget, cap)
            for v in list(value))
    if type(value) is dict:
        if len(value) > 256:
            return False
        # Shadow/encoded duplicate keys (Name/name, a/%61) are a
        # second identity; sensitive synonym keys (jwt, api_key,
        # numbered variants) never register -- delegate the event
        # authority, token_count/country_code keep.
        from .catalog_value import decoded_squashed_key
        from .event_value import _sensitive_key
        from .privacy_value import _is_plaintext_field
        seen = set()
        for k, v in value.items():
            # Leet plaintext keys (``p@ssword``) ride beside the
            # synonym keys already refused (policy-check-k);
            # judgement delegates the privacy authority,
            # token_count/country_code keep.
            if type(k) is not str or len(k) > 256 \
                    or _unsafe_text(k) or _filler(k) \
                    or _secret_shaped(k) or _sensitive_key(k) \
                    or _is_plaintext_field(k):
                return False
            # Variant/wrapped/QP shadow keys (``enabled\u3002``
            # / ``[enabled]`` / ``enabl=65d`` / ``=61`` beside
            # ``a``) are a second identity (policy-check-k);
            # key identity delegates the catalog authority.
            fold = decoded_squashed_key(k) or k.strip().casefold()
            if fold in seen:
                return False
            seen.add(fold)
            if not bounded_value_ok(v, _depth + 1, _budget, cap):
                return False
        return True
    return False


def finite_number(value: Any):
    """Finite real number (never bool/str/NaN/Inf), else None."""
    if type(value) not in (int, float):
        return None
    from .timestamp_value import judged_finite_number

    return judged_finite_number(value)


def canonical_rel_path(value: Any, *, allow_parent: bool = False):
    """Canonical repo-relative path, or None for garbage/escape shapes.

    ``.`` and empty segments collapse (``./src/security`` is
    ``src/security`` -- a dot segment must never bypass a blocked
    prefix), dotfiles keep their dot (``.env``/``.github`` are not
    ``env``/``github``), Windows trailing dot/space per segment is
    stripped (the OS strips it too), and colon/control segments
    (drive/ADS/NUL) are garbage.  ``..`` is garbage unless
    ``allow_parent`` (gate matching strips it and still matches).
    Case is preserved; compare with :func:`path_key`.
    """
    if type(value) is not str or len(value) > _MAX_TEXT \
            or not value.strip() or _unsafe_text(value) \
            or _filler(value) or _secret_shaped(value):
        return None
    # Second spellings of the same path (policy-check-j):
    # Unicode dot/fullwidth slash, entity/percent encoding and
    # Unicode-whitespace wrapping read as a different prefix
    # beside the bare path; only OWS wrapping keeps.
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _named_entity_shadow
    # Variant slash/dot/colon separators and QP spelling
    # (policy-check-k): ``src\u29f8security`` /
    # ``src\u2024security`` / ``C\u2236windows`` /
    # ``src=2fsecurity`` read as a different prefix beside
    # ``src/security``; encoded/variant judgement delegates
    # the catalog authority.
    if _named_entity_shadow(value) \
            or _encoded_variant_refused(value.strip(" \t")) \
            or any(ch in value for ch in
                   "\u3002\uff0e\uff61\uff0f\uff3c\u2215\u2044"
                   "\u29f5\u29f6\u29f7\u29f8\u29f9\u29fa"
                   "\u29fb\u29fc\u29fd\u29fe\u29ff\u2572"
                   "\u2024\u2236\ua789\u2982\u30fb\u00b7"
                   "\u2022\u22c5") \
            or value[0].isspace() and value[0] not in " \t" \
            or value[-1].isspace() and value[-1] not in " \t":
        return None
    from .protocol_value import decoded_identity_text
    if decoded_identity_text(value) != value:
        return None
    text = value.replace("\\", "/").strip(" \t")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    parts = []
    for seg in text.split("/"):
        if seg in EMPTY_OR_DOT_SEGMENTS:
            continue
        if seg == "..":
            if allow_parent is not True:
                return None
            parts.append(seg)
            continue
        if ":" in seg:
            return None
        seg = seg.rstrip(". ")
        if not seg:
            return None
        parts.append(seg)
    return "/".join(parts) if parts else None


def path_key(rel: str) -> str:
    """Case-insensitive comparison key (Windows/macOS filesystems)."""
    if type(rel) is not str or len(rel) > _MAX_TEXT:
        return ""
    folded = _unicodedata.normalize("NFKC", rel)
    for ch in "\u3002\uff61\u2024":
        folded = folded.replace(ch, ".")
    for ch in ("\u2215\u2044\u29f8\u29f5\u2572"):
        folded = folded.replace(ch, "/")
    for ch in "\u2236\ua789\u2982":
        folded = folded.replace(ch, ":")
    return folded.replace("\\", "/").casefold()


def prefix_entries(value: Any) -> tuple:
    """Blocked-prefix list shape: a bare string is ONE prefix.

    Non-string/empty/garbage entries contribute nothing (never
    str()-ified into ``"None"``/``"123"`` prefixes); each entry is
    canonicalised so ``./src/security/`` blocks ``src/security``.
    """
    if type(value) is str:
        raw = [value]
    elif type(value) in (list, tuple, set, frozenset):
        raw = list(value)[:_MAX_SCAN]
    else:
        return ()
    out = []
    for item in raw:
        canon = canonical_rel_path(item)
        if canon and canon not in out:
            out.append(canon)
            if len(out) >= _MAX_ENTRIES:
                break
    return tuple(out)


def mapping_or_empty(value: Any) -> dict:
    """Dict rows only; a stored string/list row reads empty."""
    return value if type(value) is dict else {}


def exact_dict_copy(value: Any) -> dict:
    """Plain copy of an exact dict only; subclasses/garbage read
    empty (sole authority, ci-other-cluster-a19)."""
    return dict(value) if type(value) is dict else {}


def exact_str_or_empty(value: Any) -> str:
    """Exact string only, else empty; subclass hooks never run
    (sole authority, ci-other-cluster-a19)."""
    return value if type(value) is str else ""


def bounded_exact_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Exact string within cap only; garbage/subclasses read None
    (sole authority, ci-other-cluster-a19)."""
    judged = _judged_cap(cap)
    if type(value) is not str or judged is None or len(value) > judged:
        return None
    return value


def bool_fact(params: Any, key: str) -> Optional[bool]:
    """Exact bool fact from a params dict; anything else reads None
    (sole authority, ci-other-cluster-a19)."""
    if type(params) is not dict or type(key) is not str:
        return None
    value = dict.get(params, key)
    return value if type(value) is bool else None


def scope_set(value: Any) -> set:
    """Held-scope shape: a bare string is ONE scope, sequences keep
    string entries only, dict keys are not scopes."""
    if type(value) is str:
        raw = [value]
    elif type(value) in (list, tuple, set, frozenset):
        raw = list(value)[:_MAX_SCAN]
    else:
        return set()
    out = set()
    for item in raw:
        # Built-in account scopes (account:grant /
        # account:manage_children, gateway write gate) read as a
        # labelled secret to the text authority and were dropped,
        # so a held write scope never granted (ci-check-a2).
        # Exact account:<verb> grammar only; password:/token:
        # labelled values still refuse via _secret_shaped.
        _acct_scope = (
            type(item) is str
            and item.strip().startswith("account:")
            and item.strip()[8:].replace("_", "").isalpha()
            and item.strip()[8:].islower())
        if type(item) is str and len(item) <= 256 and item.strip() \
                and not _unsafe_text(item) \
                and (_acct_scope or not _secret_shaped(item)) \
                and not _identity_refused(item):
            # Fullwidth spelling is the same scope, not a
            # second ledger entry (policy-check-k); case keeps.
            out.add(_unicodedata.normalize("NFKC", item.strip()))
            if len(out) >= _MAX_ENTRIES:
                break
    return out


def pending_seq_or_none(value: Any):
    """Audit seq for a pending id: a real non-negative int only.

    A dict/list seq must never repr into ``pending:{...}`` -- such a
    card could neither be approved nor rejected reliably.
    """
    seq = strict_int(value)
    if seq is None or seq < 0:
        return None
    return seq


# --- dual-engine retention policy contract shapes (policy-check-d) ---


def policy_error_parts(error: Any) -> dict:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'retention policy core refused')


# --- budget/email policy adapter shapes (policy-check-e) ---


def judged_policy_int(value: Any, default: int = 0) -> int:
    """Wire int (int or digit string) bounded; garbage reads default.

    bool/float/container verdict fields must never int()-coerce
    (True -> 1 unpriced event, 1.9 -> 1 remaining)."""
    judged_default = default if type(default) is int \
        and abs(default) <= 10 ** 18 else 0
    number = wire_int(value)
    if number is None:
        return judged_default
    return number


def judged_policy_text(value: Any, cap: int = 256) -> str:
    """Single-line bounded identity text; containers read empty."""
    return single_line_text(value, cap)


def judged_policy_usd_text(value: Any) -> Optional[str]:
    """Finite real USD amount as decimal text; else None.

    A container/bool/NaN amount must never str()-repr into IPC."""
    number = finite_number(value)
    if number is None or isinstance(value, bool):
        return None
    return repr(float(number))


def judged_policy_ms(value: Any) -> Optional[int]:
    """Epoch-ms wire int within datetime range; else None."""
    number = wire_int(value)
    if number is None or not -62135596800000 <= number <= 253402300799999:
        return None
    return number


# --- gateway policy residual shapes (policy-check-f) ---


def judged_metadata(value: Any) -> dict:
    """Plain-dict token metadata only; evil subclasses read empty.

    A dict subclass ``get`` hook must never run on the auth path
    (it can crash the gate and leak its message); stored JWT
    metadata is a plain dict by construction."""
    return value if type(value) is dict else {}


def exact_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Exact bounded text only; garbage/subclasses read None.

    A str subclass ``__str__``/``strip`` hook must never run on a
    policy gate (it can crash the gate and leak its message), and
    a container must never str()-repr into a channel/kind/sender
    field.  Callers pass plain text by construction."""
    judged = _judged_cap(cap)
    if type(value) is not str or judged is None or len(value) > judged \
            or _unsafe_text(value) or _filler(value) \
            or _secret_shaped(value):
        return None
    return value


def judged_epoch(value: Any) -> Optional[int]:
    """Account epoch: a real non-negative int only.

    ``True``/``1.9``/``"1"`` must never int()-coerce into a
    matching epoch (revocation precheck, policy-check-f)."""
    number = strict_int(value)
    if number is None or number < 0 or number > 10 ** 18:
        return None
    return number


def finite_positive_number_or_none(value: Any) -> Optional[float]:
    """Exact finite number > 0 only (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not _math.isfinite(number) or number <= 0:
        return None
    return number


def bytes_or_none(value: Any) -> Optional[bytes]:
    """Exact bytes-like only, copied to bytes (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) in (bytes, bytearray, memoryview):
        return bytes(value)
    return None


def bounded_int_or_none(value: Any,
                        maximum: int = 10000) -> Optional[int]:
    """Exact int in 0..maximum only; an astronomical limit never
    widens the bound silently (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) is not int or type(maximum) is not int \
            or not 0 <= value <= maximum:
        return None
    return value


def int_in_range_or_none(value: Any, lo: int,
                         hi: int) -> Optional[int]:
    """Exact int inside lo..hi only (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int:
        return None
    return value if lo <= value <= hi else None


def int_in_range_or_default(value: Any, lo: int, hi: int,
                            default: Any) -> Any:
    """Exact int inside lo..hi only, else the caller default
    (sole authority, ci-other-cluster-a23). Bool/str/evil
    subclass and astronomical ints read the default, never
    clamp into range."""
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int:
        return default
    return value if lo <= value <= hi else default


def int_in_range_or_raise(value: Any, lo: int, hi: int,
                          message: Any) -> int:
    """Exact int inside lo..hi only, else ValueError(message).

    Sole authority (ci-other-cluster-a24): per-family page/offset/
    limit faces each copied the same band check with only bounds and
    message differing.  A non-exact message reads a generic label so
    judgement never str()-ifies a caller object into the error.
    """
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int or not lo <= value <= hi:
        raise ValueError(message if type(message) is str
                         else "invalid integer")
    return value


def clamped_int_or_none(value: Any, lo: int,
                        hi: int) -> Optional[int]:
    """Exact int at/above lo clamped to hi; below lo/garbage None.

    Sole authority (ci-other-cluster-a24): explicit-limit faces
    clamp an astronomical limit instead of refusing it, but a
    negative/garbage limit must never read as "all rows".
    """
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int or value < lo:
        return None
    return min(value, hi)


def nonneg_int_or_none(value: Any) -> Optional[int]:
    """Exact non-negative int only (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) is not int or value < 0:
        return None
    return value


def bounded_count_or_zero(value: Any) -> int:
    """Exact count in 0..10**12 only; out-of-range reads 0
    (sole authority, ci-guard-value-cluster22)."""
    if type(value) is not int:
        return 0
    return value if 0 <= value <= 10 ** 12 else 0


def decoded_copies(text: str) -> list:
    """Up to three percent/entity-decoded copies of text (sole
    authority, ci-guard-value-cluster22)."""
    import html
    from urllib.parse import unquote
    copies = []
    current = text
    for _ in range(3):
        decoded = unquote(html.unescape(current))
        if decoded == current:
            break
        copies.append(decoded)
        current = decoded
    return copies


def single_line_or_none(value: Any, cap: int) -> Optional[str]:
    """Bounded non-blank single-line text only (sole authority,
    ci-guard-value-cluster22)."""
    if type(value) is not str or type(cap) is not int \
            or not value.strip() or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def epoch_us(value: Any) -> int:
    """Aware datetime to epoch microseconds (sole authority,
    ci-guard-value-cluster22)."""
    from datetime import datetime, timezone
    # Ordinal arithmetic, not astimezone/datetime-minus-
    # timedelta: an extreme aware stamp (9999-12-31-23:59)
    # overflowed both and crashed instead of yielding its
    # exact epoch value (ci-check-cluster-a26).  Naive
    # values keep the old local-zone reading via astimezone.
    # A broken tzinfo (utcoffset raises, returns a non-timedelta,
    # or an offset beyond +/-24h) crashed the authority instead
    # of reading garbage; fields then read as UTC, fail-closed
    # for expiry comparisons (ci-check-cluster-a27).
    broken_tz = False
    try:
        offset = value.utcoffset() if value.tzinfo else None
    except Exception:
        offset = None
        broken_tz = True
    if offset is None and not broken_tz:
        try:
            value = value.astimezone(timezone.utc)
            offset = value.utcoffset()
        except Exception:
            offset = None
    days = value.toordinal() \
        - datetime(1970, 1, 1).toordinal()
    seconds = value.hour * 3600 + value.minute * 60 \
        + value.second
    micros = value.microsecond
    if offset is not None:
        seconds -= offset.days * 86400 + offset.seconds
        micros -= offset.microseconds
    return (days * 86400 + seconds) * 1000000 + micros


def exact_int_between(value: Any, lo: int, hi: int) -> bool:
    """Exact int inside lo..hi only (sole authority,
    ci-other-cluster-a22)."""
    return type(value) is int and type(lo) is int \
        and type(hi) is int and lo <= value <= hi


def index_or_none(value: Any, bound: Any) -> Optional[int]:
    """Exact in-range index only; garbage never clamps to 0
    (sole authority, ci-other-cluster-a22)."""
    if type(value) is not int or type(bound) is not int:
        return None
    return value if 0 <= value < bound else None


def shadow_spelling(text: str) -> bool:
    """Mixed-script homoglyph spelling; a pure non-Latin name
    is a real name, not a shadow of an ASCII one (sole
    authority, ci-other-cluster-a22)."""
    if not any(ch.isascii() and ch.isalpha() for ch in text):
        return False
    from src.common.principal_names import shadow_fold_text

    demarked = "".join(
        ch for ch in _unicodedata.normalize("NFKD", text)
        if not _unicodedata.category(ch).startswith("M")
        and ch not in JOINER_CHARS).casefold()
    return shadow_fold_text(text) != demarked


def installed_version_or_none(distribution: Any,
                              module: Any = None) -> Optional[str]:
    """Installed distribution version or None (sole authority,
    ci-guard-value-cluster27): per-preset status faces each
    copied the find_spec + importlib.metadata probe with only
    names differing.  With ``module`` given, an absent import
    spec reads None before metadata is consulted (the guarded
    form); without it, metadata alone decides.  The probed
    package is never imported."""
    import importlib.util
    from importlib import metadata

    if type(distribution) is not str or not distribution:
        return None
    if module is not None:
        if type(module) is not str or not module:
            return None
        try:
            if importlib.util.find_spec(module) is None:
                return None
        except (ImportError, ValueError, AttributeError,
                TypeError):
            return None
    try:
        return metadata.version(distribution)
    except metadata.PackageNotFoundError:
        return None


def opponent_status(provider: Any, licence: Any, binary: Any,
                    note: Any, runs_key: Any = "runs_agent") -> dict:
    """Whole-machine opponent status dict (sole authority,
    ci-guard-value-cluster28): ten opponent preset faces each
    copied the PATH presence probe plus the same nine-key dict
    with only provider/licence/binary/note differing.  Presence
    probe only; the opponent is never executed, bundled or
    installed, and any run needs Hughes approval."""
    import shutil

    if type(runs_key) is not str:
        runs_key = "runs_agent"
    return {
        "provider": provider,
        "licence": licence,
        "installed": type(binary) is str
        and shutil.which(binary) is not None,
        "installed_version": None,
        "bundled": False,
        runs_key: False,
        "second_authority": False,
        "approval_required": True,
        "note": note,
    }


def cli_tool_status(provider: Any, licence: Any,
                    pinned_version: Any, binary: Any,
                    note: Any) -> dict:
    """Pinned CLI part status dict (sole authority,
    ci-guard-value-cluster28): six hot CLI preset faces each
    copied the PATH probe plus the same eight-key dict with
    only provider/licence/pin/binary/note differing.  PATH
    probe only; the tool is never executed."""
    import shutil

    return {
        "provider": provider,
        "licence": licence,
        "pinned_version": pinned_version,
        "cli_present": type(binary) is str
        and shutil.which(binary) is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": note,
    }


def path_tool_status(provider: Any, licence: Any, binaries: Any,
                     runs_key: Any, note: Any,
                     pinned_version: Any = None) -> dict:
    """PATH-probe tool status dict (sole authority,
    ci-guard-value-cluster29): five preset faces each copied
    the shutil.which presence probe plus the same status dict
    (pinned faces carry pinned_version, unpinned omit it) with
    only provider/licence/binaries/runs-key/note differing.
    Presence probe only; the tool is never executed, bundled
    or installed, and any run needs Hughes approval."""
    import shutil

    status = {"provider": provider, "licence": licence}
    if pinned_version is not None:
        status["pinned_version"] = pinned_version
    if type(runs_key) is not str:
        runs_key = "runs_code"
    status["installed"] = type(binaries) in (tuple, list) and any(
        type(binary) is str and shutil.which(binary) is not None
        for binary in binaries)
    status["bundled"] = False
    status[runs_key] = False
    status["approval_required"] = True
    status["note"] = note
    return status


def preset_status(provider: Any, pinned_version: Any, licence: Any,
                  installed_version: Any, preset_args: Any,
                  runs_key: Any, note: Any) -> dict:
    """Pinned dev preset status dict (sole authority,
    ci-guard-value-cluster28): five preset faces each copied
    the same nine-key dict around their installed-version
    probe with only provider/pin/licence/runs-key/note
    differing.  Status only; nothing is installed or run."""
    if type(runs_key) is not str:
        runs_key = "runs_code"
    return {
        "provider": provider,
        "pinned_version": pinned_version,
        "licence": licence,
        "installed": installed_version is not None,
        "installed_version": installed_version,
        "preset_args": list(preset_args)
        if type(preset_args) in (tuple, list) else [],
        "bundled": False,
        runs_key: False,
        "note": note,
    }
