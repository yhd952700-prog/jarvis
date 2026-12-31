"""合规证据形状判定唯一权威（evidence-check c 20261226）。

evidence-check 已判定证据链 source/claim 形状，evidence-check-b
已判定 HD-05 bundle 形状；残留面是合规 registry 证据
（add/review/list/report）与框架 mark-implemented 证据追加，及 GDPR/SOC2/ISO 残留面（compliance-check）：
裸串 control_ids 绝不逐字拆后误升单字控件、"false" 绝不批准
证据、容器绝不以 repr 骑行进证据/活动日志、篡改行绝不崩报告
或虚增分数。通用判定委托 memory_value，不另造第二权威。
"""
from __future__ import annotations

from src.common.policy_value import SEVERITY_WORDS as _SEVERITY_WORDS
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES

from typing import Any, Optional
import math
from src.common.policy_value import has_surrogate
from src.common.policy_value import exact_bool_or_none as _exact_bool_or_none
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES
compliance_answer = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)
compliance_approved = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
compliance_danger_flag = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)
compliance_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

__all__ = [
    "compliance_approved",
    "compliance_category_key",
    "compliance_erased_count",
    "compliance_risk_level",
    "exact_store_get",
    "exact_store_values",
    "compliance_count",
    "compliance_details",
    "compliance_enum_list",
    "compliance_epoch",
    "compliance_flag",
    "compliance_scale",
    "compliance_str_list",
    "compliance_text_dict",
    "compliance_control_ids",
    "compliance_enum",
    "compliance_id",
    "compliance_limit",
    "compliance_optional_text",
    "compliance_priority",
    "compliance_text",
    "valid_enum_member",
    "compliance_answer",
    "compliance_danger_flag",
    "compliance_exact_count",
    "compliance_exact_enum",
    "compliance_exact_enum_list",
    "compliance_exact_epoch",
    "compliance_exact_id",
    "compliance_exact_optional",
    "compliance_exact_str_list",
    "compliance_exact_text",
    "compliance_exact_text_dict",
    "compliance_exact_text_or_none",
    "compliance_exact_rows",
    "compliance_exact_store_rows",
    "compliance_metadata_or_empty",
    "compliance_exact_enum_or_raise",
    "compliance_exact_enum_list_or_empty",
    "compliance_exact_str_list_or_empty",
    "exact_row_fields",
    "compliance_exact_scope_list",
    "compliance_scope_key",
    "compliance_identity_or_none",
    "compliance_stored_identity_key",
]

_PRIORITIES = tuple(reversed(_SEVERITY_WORDS))


# compliance-check-c: old helpers delegate to the exact authority
# below; isinstance judgement let evil strip/eq hooks fabricate
# frameworks/titles and secret/bidi text ride into the registry.


def compliance_text(value: Any, what: str) -> str:
    """Required evidence/control text: exact bounded text only,
    secret-shaped/bidi refused, else ValueError."""
    return compliance_exact_text(value, what)


def compliance_optional_text(value: Any, what: str) -> str:
    """Optional text: empty stays empty, garbage is refused."""
    return compliance_exact_optional(value, what)


def compliance_id(value: Any) -> Optional[str]:
    return compliance_exact_id(value)


def compliance_control_ids(value: Any) -> list:
    """Bare string is one control id; garbage/evil entries dropped,
    deduped.  Evil containers fabricate nothing."""
    judged = compliance_exact_str_list(value)
    return judged if judged is not None else []


def compliance_enum(value: Any, enum_cls: Any, what: str) -> Any:
    return compliance_exact_enum_or_raise(value, enum_cls, what)


def valid_enum_member(value: Any, enum_cls: Any) -> bool:
    """Tampered-row check: only a real enum member counts."""
    return type(value) is enum_cls


def _decoded_shadow(text: str) -> str:
    """Entity/percent/escape-decoded judgement spelling, bounded
    rounds (gdpr-check-g).  Ordinary prose (``100% coverage``,
    ``rock & roll``) decodes to itself."""
    import html
    import re
    from urllib.parse import unquote

    decoded = text
    for _ in range(3):
        # QP spelling (gdpr-check-i): "=61lice" / "=68igh" /
        # "=70rofile" read a wrong person / medium risk / a
        # category scope never erased, while entity/percent
        # spellings already resolved.  Only =XX sequences
        # decode; "a=b" and "100% coverage" keep.
        if re.search(r"=[0-9A-Fa-f]{2}", decoded):
            import quopri
            decoded = quopri.decodestring(
                decoded.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
        nxt = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)),
            re.sub(r"\\x([0-9a-fA-F]{2})",
                   lambda m: chr(int(m.group(1), 16)),
                   unquote(html.unescape(decoded))))
        if nxt == decoded or len(nxt) > len(decoded):
            break
        decoded = nxt
    return decoded


def _stock_unwrap(value: Any) -> Any:
    """Stock wrapped/encoded spelling resolved to its bare form
    (gdpr-check-g): ``(alice)`` / ``.alice`` / ``&#97;lice`` /
    ``%61lice`` stock rows are alice, so access/erasure never
    leave personal data behind a second identity.  A spaced
    label keeps unless fully wrapped (``[draft] report``)."""
    if type(value) is not str or len(value) > 256:
        return value
    import re
    import unicodedata

    text = _decoded_shadow(value).strip()
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch) not in FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES
        and ch != "\u034f"
        and not ("\ufe00" <= ch <= "\ufe0f")
        and not (0x20D0 <= ord(ch) <= 0x20F0))
    pairs = {"(": ")", "[": "]", "{": "}", "<": ">"}
    for _ in range(4):
        if len(text) >= 2 and text[0] in pairs \
                and text[-1] == pairs[text[0]]:
            text = text[1:-1].strip()
            continue
        if " " in text:
            break
        stripped = text
        while stripped and unicodedata.category(
                stripped[0])[0] in "PS" \
                and unicodedata.category(stripped[0]) != "So":
            stripped = stripped[1:]
        while stripped and unicodedata.category(
                stripped[-1])[0] in "PS" \
                and unicodedata.category(stripped[-1]) != "So":
            stripped = stripped[:-1]
        if stripped == text:
            break
        text = stripped
    if " " not in text:
        text = re.sub(r"\.{2,}", ".", text)
        text = re.sub(r":{2,}", ":", text)
    # Overlay/variant stock spelling (gdpr-check-j):
    # "a\u0336lice" / "alice\u2022bob" / "p\u0336rofile"
    # stock rows resolved to nobody / no category, leaving
    # personal data behind erasure while wrapped/encoded
    # rows already resolved.  Trigger judgement delegates
    # principal/catalog, folding delegates memory recall;
    # accent spelling (café) keeps, no accent merging.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused

    if (overlay_mark_refused(text)
            or _encoded_variant_refused(text)) \
            and _namespace_rest(text) is None:
        from src.common.memory_value import recall_fold

        folded = recall_fold(text)
        if folded:
            text = folded
    return text


def _shadow_word(value: Any) -> Optional[str]:
    """Recognizable shadow spelling of a status word (gdpr-check-d):
    case / NBSP / invisible-inserted "HIGH" reads its true level,
    so a tampered shadow risk never hides a pending duty."""
    if type(value) is not str or len(value) > 64:
        return None
    import unicodedata

    # Encoded/wrapped spelling (gdpr-check-g): "h&#105;gh" /
    # "%68igh" / "(high)" / ".high," read garbage/medium,
    # hiding a pending duty while the plain spelling counts.
    # Decode bounded rounds and strip edge punctuation; the
    # judgement spelling only, stored text never rewritten.
    value = _decoded_shadow(value)
    # NFKC (gdpr-check-f): a fullwidth "ｈｉｇｈ" is the same
    # risk word, not a garbage word hiding a pending duty;
    # enclosing/Me marks strip like other invisibles.
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value)
        if unicodedata.category(ch) not in FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES
        and ch != "\u034f"
        and not ("\ufe00" <= ch <= "\ufe0f")
        and not (0x20D0 <= ord(ch) <= 0x20F0)
        and not (0xFDD0 <= ord(ch) <= 0xFDEF)
        and ord(ch) & 0xFFFE != 0xFFFE)
    word = " ".join(text.split()).casefold()
    while word and unicodedata.category(word[0])[0] in "PS" \
            and unicodedata.category(word[0]) != "So":
        word = word[1:].lstrip()
    while word and unicodedata.category(word[-1])[0] in "PS" \
            and unicodedata.category(word[-1]) != "So":
        word = word[:-1].rstrip()
    if not word:
        return None
    # Homoglyph shadow (compliance-check-d): "hіgh" with a
    # Cyrillic і read garbage, hiding a pending duty while
    # the fullwidth spelling already read true.  Shadow
    # folding delegates the principal-names authority.
    from src.common.principal_names import shadow_fold_text

    return shadow_fold_text(word) or None


_LEET_WORD = str.maketrans({
    "@": "a", "0": "o", "1": "i", "3": "e",
    "4": "a", "5": "s", "7": "t", "$": "s"})


def _shadow_candidates(value: Any) -> set:
    """Shadow word plus its leet respelling (compliance-
    check-g): "h1gh" / "cr1tical" / "appr0ved" read
    medium/unknown, hiding a pending duty while the plain
    spelling counted; approval/retention faces already
    read leet vocab true.  Both spellings judge."""
    word = _shadow_word(value)
    if word is None:
        return set()
    candidates = {word, word.translate(_LEET_WORD),
                  word.translate(str.maketrans({"1": "l"}))}
    # Variant-separator shadow word (gdpr-check-j):
    # "h\u2022igh" read medium/unknown, hiding a pending
    # breach duty while wrapped/leet spellings already read
    # true; squashing delegates the retention shadow-word
    # authority, no local variant table.
    from src.common.retention_value import shadow_word

    squashed = shadow_word(value)
    if squashed:
        candidates.add(squashed)
    return candidates


def compliance_priority(value: Any) -> str:
    for word in _PRIORITIES:
        if word in _shadow_candidates(value):
            return word
    return "medium"


def compliance_limit(value: Any, default: int = 50) -> int:
    # A garbage/astronomical default never widens the bound
    # (gdpr-check-d).
    if type(value) is not int:
        value = default if type(default) is int else 50
    return min(10000, max(0, value))


def compliance_count(value: Any, default: int = 0) -> int:
    """Exact int count clamped [0, 10_000_000]; garbage reads default."""
    if type(value) is not int:
        value = default if type(default) is int else 0
    return min(10_000_000, max(0, value))


def compliance_scale(value: Any, default: int = 3) -> int:
    """1-5 likelihood/impact scale; garbage reads default."""
    if type(value) is not int:
        return default if type(default) is int and 1 <= default <= 5 else 3
    return min(5, max(1, value))


def compliance_epoch(value: Any) -> Optional[float]:
    """Exact finite bounded epoch, else None (huge ints never crash)."""
    return compliance_exact_epoch(value)


def compliance_str_list(value: Any) -> list:
    """Bare string is one entry, never char-split; garbage dropped."""
    judged = compliance_exact_str_list(value)
    return judged if judged is not None else []


def compliance_enum_list(value: Any, enum_cls: Any) -> list:
    """Bare string/enum is one member; garbage/evil entries dropped."""
    judged = compliance_exact_enum_list(value, enum_cls)
    return judged if judged is not None else []


def compliance_text_dict(value: Any) -> dict:
    """Only exact text key/value pairs survive; secret/evil never ride."""
    judged = compliance_exact_text_dict(value)
    return judged if judged is not None else {}


def compliance_details(value: Any) -> dict:
    """Details mapping: None reads {}, exact dict only, bounded
    plain snapshot with secrets stripped (gdpr-check-b).  Evil
    dict/list hooks never run, secret-shaped values never ride,
    node/text/int budgets refuse unbounded payloads."""
    if value is None:
        return {}
    if type(value) is not dict:
        raise ValueError("invalid compliance details")
    budget = [20000]
    chars = [1000000]

    def walk(item: Any, depth: int) -> None:
        # Total character budget (gdpr-check-d): 20000 nodes of
        # 100k text was a gigabyte payload; noncharacter/CGJ
        # keys and space-split secrets rode verbatim; 1e308
        # floats rode unbounded.
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            raise ValueError("invalid compliance details")
        if type(item) is dict:
            if len(item) > 1000:
                raise ValueError("invalid compliance details")
            # Shadow-duplicate / reserved keys (compliance-
            # check-d): {"name": .., fullwidth "name": ..}
            # double-presented one field and a "null" key rode
            # details while the text-dict face already refused
            # both.  Shadow folding delegates principal-names;
            # reserved judgement delegates approval authority.
            from src.common.approval_value import _reserved_identity
            from src.common.catalog_value import decoded_squashed_key
            from src.common.principal_names import shadow_fold_text

            seen_keys = set()
            for key, sub in dict.items(item):
                if type(key) is not str or len(key) > 256 \
                        or _unsafe_text(key) \
                        or _reserved_identity(key.strip()):
                    raise ValueError("invalid compliance details")
                # Lone shadow key (gdpr-check-j): "[name]" /
                # "name\u2022" / "«name»" rode details as a
                # second field spelling while the duplicate
                # beside "name" already refused; sensitive
                # shadow keys keep the strip contract below.
                if not _sensitive_details_key(key) \
                        and not _contains_secret_joined(key) \
                        and _stock_unwrap(key.strip()) \
                        != key.strip():
                    raise ValueError("invalid compliance details")
                # Encoded/wrapped shadow keys (gdpr-check-i):
                # "n&#97;me" / "n=61me" / "[name]" beside
                # "name" double-presented one field in details
                # while the text-dict face already refused the
                # entity spelling; key identity delegates the
                # catalog decoded-squashed authority.
                # Leet shadow keys (compliance-check-g):
                # "n4me" beside "name" double-presented one
                # field; both spellings judge (approval-o).
                folds = {decoded_squashed_key(key.strip()),
                         decoded_squashed_key(
                             key.strip().translate(_LEET_WORD)),
                         shadow_fold_text(key.strip())} - {None, ""}
                if folds & seen_keys:
                    raise ValueError("invalid compliance details")
                seen_keys |= folds
                chars[0] -= len(key)
                if chars[0] < 0:
                    raise ValueError("invalid compliance details")
                walk(sub, depth + 1)
        elif type(item) in (list, tuple):
            if len(item) > 10000:
                raise ValueError("invalid compliance details")
            for sub in item:
                walk(sub, depth + 1)
        elif type(item) is str:
            if len(item) > 100000 or _unsafe_text(item):
                raise ValueError("invalid compliance details")
            chars[0] -= len(item)
            if chars[0] < 0:
                raise ValueError("invalid compliance details")
        elif type(item) is int:
            if not -10**18 <= item <= 10**18:
                raise ValueError("invalid compliance details")
        elif type(item) is float:
            if not math.isfinite(item) or abs(item) > 10**12:
                raise ValueError("invalid compliance details")
        elif item is not None and type(item) is not bool:
            raise ValueError("invalid compliance details")

    walk(value, 0)
    # gdpr-check-f/g: split-secret values strip whole (key
    # dropped), not nulled by the export cleaner.

    def strip_secret(item: Any) -> Any:
        if type(item) is dict:
            out = {}
            for k, v in dict.items(item):
                if _contains_secret_joined(k) \
                        or _sensitive_details_key(k) \
                        or _labelled_bad(k):
                    continue
                if type(v) is str and (
                        _contains_secret_joined(v)
                        or _labelled_bad(v)):
                    # Bare secret value nulls, key kept
                    # (gdpr-check-b details contract); a secret
                    # embedded in prose drops the whole key
                    # (gdpr-check-f/g split-secret face).
                    if len(v.split()) == 1:
                        out[k] = None
                    continue
                out[k] = strip_secret(v)
            return out
        if type(item) is list:
            return [strip_secret(v) for v in item
                    if not (type(v) is str
                            and (_contains_secret_joined(v)
                                 or _labelled_bad(v)))]
        return item

    from src.common.export_value import clean_export_value

    cleaned = clean_export_value(strip_secret(value))
    if type(cleaned) is not dict:
        raise ValueError("invalid compliance details")

    def canon(item: Any) -> Any:
        # Secret values strip (existing details contract), now
        # including space-split spellings clean_export missed.
        if type(item) is float:
            return item + 0.0  # -0.0 reads canonical 0.0
        if type(item) is dict:
            out = {}
            for k, v in dict.items(item):
                if _contains_secret_joined(k) \
                        or _sensitive_details_key(k) \
                        or _labelled_bad(k):
                    continue
                if type(v) is str and (
                        _contains_secret_joined(v)
                        or _labelled_bad(v)):
                    if len(v.split()) == 1:
                        out[k] = None
                    continue
                out[k] = canon(v)
            return out
        if type(item) is list:
            return [canon(v) for v in item
                    if not (type(v) is str
                            and (_contains_secret_joined(v)
                                 or _labelled_bad(v)))]
        return item

    return canon(cleaned)


_RISK_LEVELS = ("low", "medium", "high")


def compliance_risk_level(value: Any) -> Optional[str]:
    """Judged risk word only; an evil-eq str never reads
    medium/high, a recognizable shadow spelling reads true."""
    for word in _RISK_LEVELS:
        if word in _shadow_candidates(value):
            return word
    return None


def compliance_category_key(value: Any) -> Optional[str]:
    """Erasure-report category: canonical scope spelling,
    secret-shaped never rides (gdpr-check-g: a stock
    "(profile)" category reports as profile, matching the
    scope that erased it)."""
    text = compliance_scope_key(value)
    if text is None or _contains_secret_joined(text) \
            or _labelled_bad(text):
        return None
    return text


def compliance_erased_count(value: Any) -> int:
    """Erased item count without running evil __len__ hooks."""
    if type(value) is dict:
        return min(len(value), 10_000_000)
    if type(value) in (list, tuple, set, frozenset, str, bytes):
        return min(len(value), 10_000_000)
    return 1


def _judged_cap(cap: Any, default: int = 10000) -> int:
    """Exact bounded scan cap; garbage reads the constant, an
    astronomical cap never unbounds the scan (gdpr-check-d)."""
    if type(cap) is not int or cap < 0:
        return default
    return min(100000, cap)


def exact_store_get(store: Any, key: Any, row_cls: Any,
                    id_attr: str) -> Any:
    """Stored row only from an exact dict holding an exact row whose
    identity matches the key; evil stores/rows fabricate nothing."""
    if type(store) is not dict or type(key) is not str:
        return None
    row = dict.get(store, key)
    if type(row) is not row_cls:
        return None
    row_id = getattr(row, id_attr, None)
    return row if type(row_id) is str and row_id == key else None


def exact_store_values(store: Any, row_cls: Any,
                       cap: int = 10000) -> list:
    """Exact rows from an exact store, bounded; garbage rows skipped.
    Bounded scan: a tampered huge store is never fully materialized."""
    if type(store) is not dict:
        return []
    # Garbage prefix (gdpr-check-g): 10001 garbage rows hid
    # the one true row behind the scan cap; scan bounded
    # wider and collect judged rows to the cap.
    from itertools import islice

    out = []
    for row in islice(dict.values(store), 100000):
        if type(row) is row_cls:
            out.append(row)
            if len(out) >= _judged_cap(cap):
                break
    return out


def compliance_exact_store_rows(store: Any, row_cls: Any,
                                id_attr: str,
                                cap: int = 10000) -> list:
    """Exact rows whose store key matches their identity, bounded;
    key/identity-mismatch rows fabricate nothing (pci-check)."""
    if type(store) is not dict:
        return []
    from itertools import islice

    out = []
    for key, row in islice(dict.items(store), 100000):
        if type(key) is not str or type(row) is not row_cls:
            continue
        row_id = getattr(row, id_attr, None)
        if type(row_id) is str and row_id == key:
            out.append(row)
            if len(out) >= _judged_cap(cap):
                break
    return out


# --- compliance-check-b: exact shapes for HIPAA/PCI residual surfaces ---
# Evil subclasses never run hooks: type() is checked before any
# strip/eq/len, containers never ride, secret-shaped text refused.

_surrogate = has_surrogate  # sole authority (ci-other-cluster-a18)


def _unsafe_text(text: str) -> bool:
    # Body-text unsafe (gdpr-check-d): noncharacters and CGJ join
    # control/format; an emoji variation selector stays legitimate
    # in body text (identity faces refuse it via the catalog
    # label authority).
    import unicodedata

    # Invisible fillers (gdpr-check-i): Khmer/Hangul/braille
    # blank and object-replacement glyphs rode body text and
    # details while identity faces already refused them;
    # judgement delegates the path filler authority.
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(text):
        return True
    for ch in text:
        if ch in "\n\r\t":
            continue
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES \
                or ch == "\u034f" \
                or 0x20D0 <= ord(ch) <= 0x20F0 \
                or 0xFDD0 <= ord(ch) <= 0xFDEF \
                or ord(ch) & 0xFFFE == 0xFFFE:
            return True
    return False


def _sensitive_details_key(key: str) -> bool:
    """Leet/synonym/wrapped plaintext field key (gdpr-check-i):
    ``p@ssword`` / ``reset_code`` / ``[password]`` /
    ``my password`` / ``token∶`` rode details/text-dict with
    their values while privacy/session faces already judged
    them; judgement delegates the privacy plaintext-field
    authority.  ``token_count`` / ``author`` keep.

    PII/bank/pin field key (gdpr-check-k): ``voter_id`` /
    ``credit_score`` / ``alarm_code`` / ``bank_account`` /
    ``pin_code`` / ``ssh_key`` rode details/text-dict with
    their values while avatar/auth/credential faces already
    dropped them; judgement delegates the redaction PII-key
    authority (bank/pin label set is the profile labelled
    set).  Known display keys ``name`` / ``username`` /
    ``employee_id`` keep (auth/avatar precedent)."""
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key

    if _is_plaintext_field(key):
        return True
    core = key.strip().strip("[](){}<>\u00ab\u00bb").casefold()
    core = core.replace("-", "_").replace(" ", "_")
    while core and not (core[0].isalnum() or core[0] == "_"):
        core = core[1:]
    while core and not (core[-1].isalnum() or core[-1] == "_"):
        core = core[:-1]
    if core in ("name", "username", "employee_id"):
        return False
    bank = {"bank_account", "bank_account_number",
            "account_number", "national_id", "id_number",
            "ssh_key", "access_key_id", "pin_code"}
    leet = core.translate(_LEET_WORD)
    return core in bank or leet in bank \
        or _is_pii_key(core) or _is_pii_key(leet)


def _labelled_bad(text: str) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text
    (gdpr-check-k): ``\u8eab\u4efd\u8bc1\u53f7-<number>`` /
    ``magic_link-<value>`` / ``bank_account-<digits>`` /
    ``my pin is 1234`` / ``passw0rd`` rode identity, id,
    text and details faces while grant/profile/mascot faces
    already refused them; judgement delegates the grant
    labelled authority (which delegates mascot/profile),
    prose and bare email keep.  Spaced body text judges
    token windows so a labelled token past the head still
    counts without scanning the whole body as one label."""
    from src.common.grant_value import _labelled_bad as judge

    tokens = text.split()
    if len(tokens) <= 1:
        return judge(text)
    # Spaced body prose judges token windows, never the whole
    # sentence as one label: "Maintain a policy that
    # addresses information security..." is a PCI control
    # title, not a policy-number value (gdpr-check-k narrow
    # regression); labelled windows (``my pin is 1234`` /
    # spaced credit-score value) still refuse.
    for i in range(len(tokens)):
        for width in (1, 2, 3):
            window_tokens = tokens[i:i + width]
            window = " ".join(window_tokens)
            if any(ch.isdigit() or ch in "@-_" for ch in window) \
                    or any(len(t) >= 12 for t in window_tokens):
                if judge(window):
                    return True
    return False


def _synonym_spaced_secret(text: str) -> bool:
    """Synonym label + spaced value ("reset_code ABC123456",
    leet "p@ssword <value>"): the field name itself is not
    prose; a following value token makes it a credential,
    "password manager" and "token count is 3" keep (plain
    labels excluded). Leaf judgement (privacy field table
    only) so the distill authority can delegate here without
    the payload/session cycle (training-check-e)."""
    from src.common.privacy_value import _is_plaintext_field

    tokens = text.split()
    for i, token in enumerate(tokens[:-1]):
        core = token.strip(":=,;[]()<>\"'`")
        # The value token must carry an ASCII credential
        # fragment: a pure-CJK prose sentence after an env
        # name ("JARVIS_JWT_SECRET 已包裹；旧版会…") is a
        # finding detail, not a credential (ci45).  Mixed
        # values ("密码123456") still judge.
        value = tokens[i + 1]
        # A comma list of env names ("JARVIS_JWT_SECRET,
        # SECRET_KEY 已包裹") names fields, not a value: the
        # next token is itself a plaintext field name (ci45).
        if _is_plaintext_field(
                value.strip(":=,;[]()<>\"\'`")):
            continue
        if _is_plaintext_field(core) and (
                "_" in core or any(ch in core for ch in "@30517$")) \
                and len(value) >= 4 and (
                    # Credential value carries a digit or is a
                    # long token; prose word after a field name
                    # in code (API_KEY') else ...) keeps (ci45).
                    any(ch.isascii() and ch.isdigit()
                        for ch in value)
                    or (len(value.strip(
                        ":=,;[]()<>\"\'`")) >= 12
                        and value[0].isascii()
                        and value[0].isalnum())):
            return True
    return False


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_CONTAINS_SECRET_JOINED_NEGATIVE_CACHE: set = set()


def _contains_secret_joined(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _CONTAINS_SECRET_JOINED_NEGATIVE_CACHE:
            return False
        result = _contains_secret_joined_scan(text)
        if not result:
            if len(_CONTAINS_SECRET_JOINED_NEGATIVE_CACHE) >= 8192:
                _CONTAINS_SECRET_JOINED_NEGATIVE_CACHE.clear()
            _CONTAINS_SECRET_JOINED_NEGATIVE_CACHE.add(text)
        return result
    return _contains_secret_joined_scan(text)


def _contains_secret_joined_scan(text: str) -> bool:
    """Secret scan over split spellings (gdpr-check-d/f/g):
    space/separator/punctuation/encoded splits (``s,k-...`` /
    ``&#115;k-...``) rode body text/details verbatim while
    grant/owner faces refused them.  Judgement delegates to
    the grant split-secret authority; the local weak
    separator table is deleted, not kept in parallel.
    Long text scans in overlapping windows so a secret past
    the old 10000-token scan cap still judges."""
    from src.common.grant_value import _split_secret
    from src.common.payload_value import secret_text
    from src.common.redaction import contains_secret

    # Leet/synonym/QP secret (gdpr-check-i): "p@ssword <v>" /
    # "reset_code=<v>" / "=73k-..." rode body text/details
    # while payload/session faces already refused them;
    # judgement delegates those authorities, no local copy.
    # ci49: session labelled judgement refused prose
    # ("information security for all personnel"); labelled
    # credential shapes judge via _labelled_bad at callers.
    if contains_secret(text) or secret_text(text):
        return True
    # Synonym label + spaced value ("reset_code ABC123456"):
    # the field name itself is not prose; a following value
    # token makes it a credential, "password manager" and
    # "token count is 3" keep (plain labels excluded).
    if _synonym_spaced_secret(text):
        return True
    if len(text) <= 20000:
        return _split_secret(text)
    step = 7000
    for start in range(0, len(text), step):
        if _split_secret(text[start:start + step + 1000]):
            return True
    return False


def compliance_exact_text_or_none(value: Any, cap: int = 10000) -> Optional[str]:
    """Exact bounded text or None; secret-shaped text never rides.

    Identity faces (cap <= 256) delegate to the catalog label
    authority: NFD/NFC and NBSP/multi-space spellings are one
    identity, noncharacters/CGJ/variation selectors/pure marks
    refuse, a space-split secret still reads secret
    (gdpr-check-d).  Body text is NFC-canonical with the same
    invisible/secret judgement, spacing preserved.  A garbage
    or astronomical cap refuses instead of crashing/widening.
    """
    if type(cap) is not int or not 1 <= cap <= 100000:
        return None
    if cap <= 256:
        from src.common.catalog_value import label_or_none

        text = label_or_none(value, cap)
        if text is not None and _labelled_bad(text):
            return None
        return text
    if type(value) is not str or len(value) > cap + 1024:
        return None
    import unicodedata

    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > cap or _unsafe_text(text):
        return None
    if all(unicodedata.category(ch).startswith("M")
           or ch.isspace() for ch in text):
        return None
    return None if _contains_secret_joined(text) \
        or _labelled_bad(text) else text


def compliance_exact_text(value: Any, what: str, cap: int = 10000) -> str:
    text = compliance_exact_text_or_none(value, cap=cap)
    if text is None:
        raise ValueError(f"invalid compliance {what}")
    return text


def compliance_exact_optional(value: Any, what: str,
                              cap: int = 10000) -> str:
    """None/empty reads empty; garbage is refused, never stored."""
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return compliance_exact_text(value, what, cap=cap)


def _injection_identity(text: str) -> bool:
    """Injection-separator single-token identity (gdpr-check-i):
    ``alice;bob`` / ``alice,bob`` / ``alice#bob`` registered a
    data subject beside alice that erasure of alice never
    reached, while consent/model faces already refused them.
    A spaced display name ("Smith, John") and email plus
    addressing keep."""
    if ";" in text:
        return True
    return " " not in text and any(
        ch in text for ch in ",#?")


def compliance_exact_id(value: Any) -> Optional[str]:
    """Exact bounded id text (no whitespace/control), else None.

    One path-component identity, never a Windows alias or a
    namespace second identity (gdpr-check-f): CON/con.txt/nul,
    trailing dot, ADS colon, slash/traversal and agent:alice
    rode compliance id faces beside the bare identity while
    approval/space/member already refused them; judgement
    delegates to the path + approval authorities.  Control
    ids (A.5.1, CC6.1), uuids and café/Chinese ids keep."""
    text = compliance_exact_text_or_none(value, cap=256)
    if text is None or " " in text:
        return None
    from src.common.approval_value import _reserved_identity
    from src.common.path_value import component_or_none
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)

    # Wrapped/edge second identity (gdpr-check-g): "(alice)" /
    # ".alice" / "alice," / "a..b" rode id faces beside the
    # bare identity while principal already refused them;
    # shape/edge judgement delegates the principal authority.
    from src.common.principal_names import overlay_mark_refused

    if _reserved_identity(text) or component_or_none(text) is None \
            or identity_shape_refused(text) \
            or identity_edge_refused(text) \
            or overlay_mark_refused(text) \
            or _injection_identity(text):
        return None
    return text


def compliance_identity_or_none(value: Any) -> Optional[str]:
    """Data-subject identity or None (gdpr-check-f).

    A namespace prefix (agent:/bot:/space:/owner:/system:,
    human/alice separator spellings) is a second identity
    beside the bare name: data registered under agent:alice
    survived erasure of alice, while the consent face
    (grant authority) already refused it.  Judgement
    delegates to the approval reserved-identity authority;
    email, café/Chinese and spaced names keep."""
    text = compliance_exact_text_or_none(value, cap=256)
    if text is None:
        # Bare email identity (compliance-check-g): the label
        # authority reads alice@example.com secret-shaped and
        # refused the data subject whole, contrary to the
        # house keep (principal-check-o/vault-i/knowledge-l:
        # email is PII, not a credential).  Only the bare
        # email shape re-judges; labelled email still refuses
        # on the text face.
        import re

        from src.common.catalog_value import label_or_none

        candidate = label_or_none(value, 256, allow_secret=True)
        if candidate is None or not re.fullmatch(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                candidate):
            return None
        text = candidate
    from src.common.approval_value import _reserved_identity
    from src.common.path_value import component_or_none

    # Windows-alias / path identity (compliance-check-d):
    # CON/con.txt/alice./slash rode the data-subject face
    # beside the bare identity while the id face already
    # refused them; component judgement delegates the path
    # authority.  A colon external id (llama3:8b, gdpr-check-f
    # precedent) keeps: judge it with the colon folded, but a
    # reserved stem before the colon is still an alias.
    if _reserved_identity(text):
        return None
    # Synonym namespace second identity (gdpr-check-k):
    # account:/person:/manager:alice registered beside alice
    # and survived erasure of alice, while grant/mascot/owner
    # already refused them; stock rows resolve via
    # _namespace_rest, read:docs/llama3:8b keep.
    if _namespace_rest(text) is not None:
        return None
    # Wrapped/edge second identity (gdpr-check-g): data
    # registered under "(alice)" / ".alice" survived erasure
    # of alice; shape/edge judgement delegates principal.
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused)

    if identity_shape_refused(text) \
            or identity_edge_refused(text) \
            or overlay_mark_refused(text) \
            or _injection_identity(text):
        return None
    head = text.replace("\\", "/").split("/")[0]
    stem = head.split(":")[0].split(".")[0].strip().upper()
    from src.common.path_value import _RESERVED_STEMS

    # Bare email is not a path component; the component
    # authority refuses "@" whole (compliance-check-g).
    import re

    bare_email = re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if stem in _RESERVED_STEMS or (
            not bare_email
            and component_or_none(text.replace(":", "_")) is None):
        return None
    return text


_NAMESPACE_PREFIXES = (
    "role", "principal", "subject", "login", "chief",
    "human", "agent", "bot", "user",
    "owner", "space", "company", "system", "admin", "root",
    "service", "team", "group", "member", "employee", "ceo",
    "jarvis", "session", "device",
    # Synonym namespace heads (gdpr-check-k, grant-check-q
    # set): account:/person:/manager:alice stock rows never
    # resolved and registered beside the bare name.
    "account", "person", "identity", "contact", "operator",
    "sender", "author", "creator", "approver", "reviewer",
    "manager", "leader", "staff", "worker",
    "guest", "viewer", "assistant")

# Heads whose non-ASCII-separator spelling is the same second
# identity (gdpr-check-k, consent-check-l set): human + CJK +
# alice stock rows resolved to nobody, leaving personal data
# behind erasure; ordinary non-ASCII names keep.
_NAMESPACE_NONASCII_PREFIXES = (
    "role", "principal", "subject", "login", "chief",
    "human", "agent", "bot", "space", "owner", "system",
    "session", "guest", "viewer", "assistant", "account",
    "person", "identity", "contact", "operator", "sender",
    "author", "creator", "approver", "reviewer", "manager",
    "leader", "staff", "worker")


_NAMESPACE_SEPARATORS = (
    ":", "/", "\\", "|", "∕", "⁄", "╱", "⧸", "∶", "꞉", "／",
    ";", ",", "?", "#", "•", "·", "：", "⦂", "˸")


def _namespace_rest(text: str) -> Optional[str]:
    """Rest of a stock namespace row, else None (compliance-
    check-g): subject:/login:/chief: synonym rows and
    human•alice / agent：alice variant-separator rows never
    resolved, leaving personal data behind erasure, while
    4gent:alice / [agent]:alice resolved to a garbage
    second identity.  Head judgement strips wrapping and
    leet-folds before the prefix table."""
    for sep in _NAMESPACE_SEPARATORS:
        head, found, rest = text.partition(sep)
        if not found or not rest:
            continue
        judged = head.strip().strip("[](){}<>\u00ab\u00bb").casefold()
        judged = judged.translate(_LEET_WORD)
        if judged in _NAMESPACE_PREFIXES:
            return rest
    import re

    match = re.match(
        r"(?i)(" + "|".join(_NAMESPACE_NONASCII_PREFIXES) + r")"
        r"[^\x00-\x7f]+(?=[A-Za-z0-9])", text)
    if match:
        return text[match.end():]
    return None


def compliance_stored_identity_key(value: Any) -> Optional[str]:
    """Canonical identity of a stock stored key (gdpr-check-f).

    Stock shadow spellings (NFD/NBSP) and stock namespace rows
    (agent:alice) are the same person, so access/erasure
    resolve them instead of leaving personal data behind a
    second identity; reserved placeholders resolve to None."""
    # Stock wrapped/encoded row (gdpr-check-g): "(alice)" /
    # "&#97;lice" / "(agent:alice)" resolve to the bare
    # person before namespace partition.
    value = _stock_unwrap(value)
    # ci38: a stock namespace row (agent:alice) is refused by
    # scope judgement whole, so partition the namespace head
    # first -- otherwise access/erasure never resolves it.
    if type(value) is str and len(value) <= 256:
        import unicodedata as _ud
        cleaned0 = "".join(
            ch for ch in value
            if _ud.category(ch) not in FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES
            and ch != "\u034f"
            and not ("\ufe00" <= ch <= "\ufe0f")
            and not (0x20D0 <= ord(ch) <= 0x20F0))
        rest = _namespace_rest(cleaned0)
        if rest is not None:
            judged_rest = compliance_identity_or_none(
                _stock_unwrap(rest))
            # Case stock identity (gdpr-check-j): "Alice" /
            # "ALICE" rows survived erasure of alice; the
            # stored key is canonical casefold.
            return judged_rest.casefold() \
                if judged_rest is not None else None
    text = compliance_scope_key(value)
    if text is None and type(value) is str and len(value) <= 256:
        # Stock enclosing/invisible shadow (compliance-check-d):
        # "agent<enclosing>:alice" never resolved, leaving the
        # row behind erasure; strip shadow marks and re-judge.
        import unicodedata

        cleaned = "".join(
            ch for ch in value
            if unicodedata.category(ch) not in FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES
            and ch != "\u034f"
            and not ("\ufe00" <= ch <= "\ufe0f")
            and not (0x20D0 <= ord(ch) <= 0x20F0))
        if cleaned != value:
            text = compliance_scope_key(cleaned)
    if text is None:
        return None
    judged = compliance_identity_or_none(text)
    if judged is not None:
        return judged.casefold()
    rest = _namespace_rest(text)
    if rest is not None:
        judged_rest = compliance_identity_or_none(
            _stock_unwrap(rest))
        return judged_rest.casefold() \
            if judged_rest is not None else None
    return None


def compliance_exact_count(value: Any) -> int:
    """Exact int count clamped [0, 10_000_000]; garbage reads 0."""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, 10000000)


def compliance_exact_epoch(value: Any) -> Optional[float]:
    """Exact finite non-negative epoch, else None. Huge ints read
    None, never OverflowError (pci-check).  Beyond 2100 is
    garbage, not a future deadline (compliance-check-d; the
    2100 cap is the house convention, year-9999 evidence
    presented as collected)."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= 4102444800:
        return None
    number = float(value)
    if not math.isfinite(number) \
            or not 0 <= number <= 4102444800:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def compliance_exact_enum(value: Any, enum_cls: Any) -> Any:
    """Exact enum member or value text, else None.  A
    recognizable shadow spelling (fullwidth / invisible /
    homoglyph / case) reads its true member
    (compliance-check-d), same principle as shadow risk
    words: a tampered shadow status never reads unanswered
    while the plain spelling counts."""
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        try:
            return enum_cls(value.strip())
        except ValueError:
            pass
        words = _shadow_candidates(value)
        if not words:
            return None
        matches = [member for member in enum_cls
                   if type(member.value) is str
                   and _shadow_candidates(member.value) & words]
        return matches[0] if len(matches) == 1 else None
    return None


def compliance_exact_enum_list(value: Any, enum_cls: Any) -> Optional[list]:
    """Enum list judged; bare member/value is one, garbage container
    reads None (caller refuses / does not overwrite), garbage
    entries dropped, deduped, bounded."""
    if value is None:
        return []
    if type(value) is enum_cls or type(value) is str:
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        from itertools import islice

        items = islice(iter(value), 100000)
    else:
        return None
    out: list = []
    for item in items:
        member = compliance_exact_enum(item, enum_cls)
        if member is not None and member not in out:
            out.append(member)
            if len(out) >= len(enum_cls):
                break
    return out


def compliance_exact_str_list(value: Any) -> Optional[list]:
    """Text list judged; bare exact text is one, garbage container
    reads None, garbage/secret entries dropped, bounded."""
    if value is None:
        return []
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        from itertools import islice

        items = islice(iter(value), 100000)
    else:
        return None
    # Entries are labels: canonical identity judgement, so shadow
    # spellings dedupe instead of double-presenting (gdpr-check-d).
    from src.common.catalog_value import label_or_none

    out: list = []
    seen_folded = set()
    for item in items:
        text = label_or_none(item, 10000)
        # Case duplicates (compliance-check-g): Alice/alice/
        # ALICE presented one entry three times; set faces
        # already dedupe casefold, first spelling wins
        # (grant-check-p).
        if text and text.casefold() not in seen_folded:
            seen_folded.add(text.casefold())
            out.append(text)
            if len(out) >= 200:
                break
    return out


def compliance_exact_text_dict(value: Any) -> Optional[dict]:
    """Exact text mapping or None; secret keys/values never ride."""
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    if len(value) > 200:
        return None
    out: dict = {}
    seen = set()
    from src.common.catalog_value import decoded_squashed_key
    from src.common.principal_names import shadow_fold_text

    for key, item in dict.items(value):
        k = compliance_exact_text_or_none(key, cap=256)
        v = compliance_exact_text_or_none(item)
        # Shadow duplicate keys ("name"/"Name"/fullwidth,
        # gdpr-check-g; encoded/wrapped "n=61me"/"[name]",
        # gdpr-check-i) double-presented one field; key
        # identity delegates the catalog authority.  Leet/
        # synonym/wrapped sensitive keys ride no text dict.
        folds = ({decoded_squashed_key(k),
                  decoded_squashed_key(k.translate(_LEET_WORD)),
                  shadow_fold_text(k)} - {None, ""}) \
            if k is not None else set()
        if k is None or v is None or folds & seen \
                or _sensitive_details_key(k) \
                or _stock_unwrap(k) != k:
            return None
        seen |= folds
        out[k] = v
    return out


def compliance_exact_rows(store: Any, row_cls: Any,
                          cap: int = 10000) -> list:
    """Exact rows from an exact list store, bounded to the newest
    cap rows; evil list subclasses/rows fabricate nothing."""
    if type(store) is not list:
        return []
    cap = _judged_cap(cap)
    if not cap:
        return []
    # Garbage newest rows hid older true rows behind the
    # slice cap (gdpr-check-g); collect judged from the end,
    # bounded scan, original order preserved.
    out = []
    for row in reversed(store[-100000:]):
        if type(row) is row_cls:
            out.append(row)
            if len(out) >= cap:
                break
    out.reverse()
    return out


def compliance_metadata_or_empty(value: Any) -> dict:
    """Sanitized metadata copy; garbage/secret shapes read empty."""
    judged = compliance_exact_text_dict(value)
    return judged if judged is not None else {}


def compliance_exact_enum_or_raise(value: Any, enum_cls: Any,
                                   what: str) -> Any:
    """Exact enum member/value text, else ValueError."""
    member = compliance_exact_enum(value, enum_cls)
    if member is None:
        raise ValueError(f"invalid compliance {what}")
    return member


def compliance_exact_enum_list_or_empty(value: Any,
                                        enum_cls: Any) -> list:
    """Exact enum list; garbage container reads empty, never
    iterates evil containers or fabricates members."""
    judged = compliance_exact_enum_list(value, enum_cls)
    return judged if judged is not None else []


def compliance_exact_str_list_or_empty(value: Any) -> list:
    """Exact text list; garbage container reads empty, secret/
    bidi/evil entries dropped, bare exact text is one entry."""
    judged = compliance_exact_str_list(value)
    return judged if judged is not None else []


def exact_row_fields(row: Any, row_cls: Any) -> dict:
    """Stored fields of an exact row without running hooks;
    tampered/deleted fields read absent, never crash."""
    if type(row) is not row_cls:
        return {}
    try:
        fields = vars(row)
    except TypeError:
        return {}
    return dict(fields) if type(fields) is dict else {}


def compliance_scope_key(value: Any) -> Optional[str]:
    """Canonical erasure-scope key: catalog label judgement with
    secret-shaped selectors allowed to select (never reported),
    so a stored shadow category still matches its scope.
    Wrapped/encoded stock categories ("(profile)" /
    "&#112;rofile") are the bare category (gdpr-check-g):
    scope=["profile"] left them behind erasure."""
    from src.common.catalog_value import label_or_none

    text = label_or_none(_stock_unwrap(value), 256,
                         allow_secret=True)
    # Case stock category (gdpr-check-j): a "Profile"
    # category survived scope=["profile"] erasure and the
    # scope list presented Profile/profile/PROFILE as three
    # selectors; the scope key is canonical casefold, the
    # same set judgement grant/compliance lists already use.
    return text.casefold() if text is not None else None


def compliance_exact_scope_list(value: Any) -> Optional[list]:
    """Erasure scope selector list: exact container/text only.
    Secret-shaped selectors may select a category for deletion
    (never reported by name); garbage/evil containers read None
    so a garbage scope never widens to erase-all.  Selectors are
    canonical (gdpr-check-d): an NFC scope erases the NFD-stored
    category instead of leaving personal data behind."""
    if type(value) is str:
        items = [value] if value.strip() else []
    elif type(value) in (list, tuple, set, frozenset):
        from itertools import islice

        items = islice(iter(value), 100000)
    else:
        return None
    out: list = []
    for item in items:
        text = compliance_scope_key(item)
        if text is None:
            return None
        if text not in out:
            out.append(text)
            if len(out) >= 10000:
                break
    return out
