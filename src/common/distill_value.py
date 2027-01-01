"""Distill example-store shape authority (distill-check 20261227).

Exact shapes only: containers/evil subclasses never stringify into
stored examples, metadata or errors; false-strings never read true;
verdict indices never wrap. Secret-shape judgement delegates to
redaction.contains_secret (sole secret authority)."""
from __future__ import annotations

import math
import unicodedata as _unicodedata
import re as _re
from typing import Any, Optional
from src.common.policy_value import JOINER_CHARS, exact_bool_or_none
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import bounded_int_or_none
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES
from src.common.policy_value import SHADOW_IL_VARIANTS
from src.common.policy_value import USER_ASSISTANT_ROLES


def _re_labelled_stem(text: str) -> bool:
    """Labelled-PII stem present (pin/bank/passport/...), as
    opposed to a pure split-secret token phrase."""
    return bool(_re.search(
        r"(?i)(?<![a-z])(?:pin|bank|passport|ssn|credit|account|"
        r"magic|national|ssh|passw0rd|password)(?![a-z])"
        r"|身份证|银行卡|护照|账号|账户|验证码|信用分",
        text))


MAX_BODY = 200_000
MAX_META = 512
MAX_ID = 128
MAX_EPOCH = 4102444800.0  # 2100-01-01
MAX_COST = 1_000_000.0
# Written exam pass line, sole authority (exam-check-c): the
# evaluator and the registration gate both read these, so a
# tampered instance/class attribute never lowers the bar.
EXAM_MIN_STUDENT_RATE = 0.80
EXAM_MAX_GAP_TO_TEACHER = 0.10
# Example categories, sole authority (exam-check-d): the
# evaluator, the store and the evidence face all read these, so
# a nonsense/shadow category in fabricated evidence never rides
# beside the canonical ones the evaluator emits.
CATEGORY_LABELS = {
    "briefing": "简报",
    "email_draft": "邮件草稿",
    "summary": "资料摘要",
    "other": "其他",
}
CATEGORIES = tuple(CATEGORY_LABELS.keys())
# Wrapped vocabulary strip set (exam-check-h): Chinese-bracket
# wrapped category/level/role (《summary》 / 《敏感》) and
# variant-tail label (资料摘要。) read unknown beside the
# 【summary】 spelling already stripped.
_WRAP_STRIP = " .;:[]«»(){}【】「」『』《》〈〉〔〕，。、：；"


def exact_text(value: Any, max_len: int = MAX_META,
               allow_empty: bool = False) -> Optional[str]:
    if type(max_len) is not int:
        return None
    if type(value) is not str or len(value) > max_len:
        return None
    if allow_empty is not True and not value.strip():
        return None
    return value


def secret_shaped(text: str) -> bool:
    from src.common.redaction import memoised_judgement
    return memoised_judgement(
        'distill.secret_shaped', text, _secret_shaped_uncached)


def _secret_shaped_uncached(text: str) -> bool:
    """Exact, separator/entity/percent-split secret is the same
    secret (distill-check-b): ``s,k-...`` / ``&#115;k-...`` /
    ``%73k-...`` rode sanitize/meta/rows into the store and
    few-shot prompt while other faces refused them. Split
    judgement delegates to the grant authority, decoded copies
    judge too; ordinary prose keeps."""
    from src.common.compliance_value import _synonym_spaced_secret
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret

    # training-check-e: space-separated synonym secret
    # (magic_link/invite_code/reset_code <value>, p@ssword
    # <value>) rode question/answer into split, exam and the
    # exported JSONL while job/dataset faces refused it;
    # judgement delegates to the compliance joined-secret
    # leaf authority. Password-manager / token-count prose keeps.
    if contains_secret(text) or _split_secret(text) \
            or _synonym_spaced_secret(text):
        return True
    # distill-check-d: leet/synonym/variant-colon secret labels
    # (p@ssword:/s3cret=/reset_code=/token\u2236) rode sanitize,
    # meta and rows into the store while payload/approval faces
    # refused them. Label pattern delegates to the payload
    # authority; leet folding only respells the label. Prose
    # without an assignment mark (password manager) keeps.
    from src.common.payload_value import _SECRET_TEXT
    from src.common.principal_names import shadow_fold_text

    leet = text.translate(str.maketrans({
        "@": "a", "3": "e", "0": "o", "1": "i", "5": "s",
        "7": "t", "$": "s"}))
    for candidate in (text, leet, shadow_fold_text(text),
                      shadow_fold_text(leet)):
        if _SECRET_TEXT.search(candidate):
            return True
    if "=" in text and len(text) <= 1_000_000:
        # pool-check-d: quoted-printable secret (=73k-... /
        # sk=2D...) rode task rows while encoded spellings
        # refused; decode bounded and judge the true text.
        # distill-check-e: the old 8192 cap let a QP secret
        # after a long prefix ride sanitize/body/rows while
        # entity/percent/split spellings at the same offset
        # refused; body text is capped at MAX_BODY upstream.
        import quopri

        try:
            decoded = quopri.decodestring(
                text.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
        except Exception:
            decoded = ""
        if decoded and decoded != text and (
                contains_secret(decoded) or _split_secret(decoded)):
            return True
    if "\\" in text and len(text) <= 1_000_000:
        # distill-check-e: CSS-escape secret (\73k-... /
        # \000073k-...) rode sanitize/body/rows; decode the
        # bounded CSS forms and judge the true text. Windows
        # paths (C:\temp) carry no hex escape and keep.
        import re as _re

        def _css(match: Any) -> str:
            digits = next(
                g for g in match.groups() if g is not None)
            code = int(digits, 16)
            return chr(code) if 0 < code <= 0x10FFFF \
                else match.group(0)

        decoded = _re.sub(
            r"\\(?:([0-9a-fA-F]{6})|([0-9a-fA-F]{1,5})[ \t]"
            r"|([0-9a-fA-F]{2})(?![0-9a-fA-F]))",
            _css, text)
        if decoded != text and (
                contains_secret(decoded) or _split_secret(decoded)):
            return True
    if any(ch in text for ch in "%&\\"):
        import html as _html
        from urllib.parse import unquote

        decoded = text
        for _ in range(3):
            nxt = _html.unescape(unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt
            if contains_secret(decoded) or _split_secret(decoded):
                return True
    return False


def pii_shaped(text: str) -> bool:
    """Labelled PII judgement delegates to the redaction
    authority (training-check-e): voter id / pickup code /
    labelled ID rode training text while dataset/job faces
    refused them."""
    from src.common.redaction import pii_violations

    return bool(pii_violations(text))


def labelled_bad_text(text: str) -> bool:
    """Labelled bank/pin/PII judgement delegates to the
    compliance windowed authority (training-check-f):
    bank_account-<digits> / pin code <digits> / dot-slash
    magic.link.<value> rode answer and meta labels while
    the question face (exam-check-g) refused them. Prose
    (bank account explained, pin count) keeps."""
    import re

    if not isinstance(text, str):
        return True
    text = str.__str__(text)
    from src.common.compliance_value import _labelled_bad

    # Production seed source_id (seed-<n>-<category>) is an
    # identifier, not a seed-phrase label value.
    if re.fullmatch(
            r"seed-\d+-(?:briefing|email_draft|summary|other)",
            text):
        return False
    # exam-check-h: separator respelling (my.pin.is.<digits> /
    # my/pin/is/<digits> / my-pin-is-<digits>) rode question,
    # keyword and answer beside the spaced spelling already
    # refused; pin-count prose keeps (no pin-is value).
    if re.search(r"\bmy[.\-/ _]pin[.\-/ _]is[.\-/ _]\d",
                 text, re.IGNORECASE):
        return True
    if _labelled_bad(text):
        return True
    # training-check-g: spaced-leet / dot labelled values
    # (credit sc0re 750 / magic_1ink <value> / my.pin.is.1234)
    # rode answer and meta while actor/member faces refused
    # them; judgement delegates to the mascot labelled
    # authority, spaced leet folds only label tokens (actor
    # shape), dot/slash copies judge too. Version/pin-count
    # prose keeps.
    from src.common.mascot_value import _labelled_bad_text

    if _labelled_bad_text(text):
        return True
    import re as _re2

    _dot = _re2.sub(r"(?<=[A-Za-z])[./]+(?=[A-Za-z])", " ", text)
    _dot = _re2.sub(r"(?<=[A-Za-z])[./]+(?=\d)", " ", _dot)
    for copy in {_dot}:
        if copy != text and (_labelled_bad(copy)
                             or _labelled_bad_text(copy)):
            return True
    tokens = text.split()
    if len(tokens) >= 2:
        from src.common.retention_value import _LEET_WORD

        for one in SHADOW_IL_VARIANTS:
            folded = [
                (token.translate(_LEET_WORD).replace("l", one, 1)
                 if one == "i" else token.translate(_LEET_WORD))
                if any(ch.isalpha() for ch in token) else token
                for token in tokens]
            copy = " ".join(folded)
            if copy != text and (_labelled_bad(copy)
                                 or _labelled_bad_text(copy)):
                return True
    return False


def read_text_value(value: Any, limit: int = 100000) -> str:
    """Read-face text: non-text/control/secret reads empty,
    never repr-rides (sole authority, ci-other-cluster-b13).
    Exact int within 10**15 reads as digits; non-exact limit
    falls back to the default cap so evil int subclass
    comparison hooks never run."""
    if type(limit) is not int:
        limit = 100000
    if type(value) is int:
        return str(value) if abs(value) <= 10 ** 15 else ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(_unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES
           and ch not in "\n\t\r" for ch in text):
        return ""
    if secret_shaped(text):
        return ""
    return text


def bare_email_text(text: str) -> bool:
    """Exact bare email keeps (principal ruling, exam-check-g);
    labelled email still refuses via labelled/PII judgement."""
    import re

    return re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text) is not None


def namespace_identity_refused(text: str) -> bool:
    """Synonym/non-ASCII namespace and leet-reserved identity
    judgement delegates to compliance/mascot (training-check-f):
    account:alice / human\u5bc6alice / nu11 posed as source_id
    beside the bare identity other faces refuse. seed-1-summary,
    chat:123, alice/bob keep."""
    if not isinstance(text, str):
        return True
    text = str.__str__(text)
    from src.common.compliance_value import _namespace_rest
    from src.common.mascot_value import _leet_reserved

    return _namespace_rest(text) is not None or _leet_reserved(text)


_BIDI_CONTROLS = frozenset(
    chr(c) for c in (*range(0x202A, 0x202F), *range(0x2066, 0x206A),
                     0xFEFF, 0x200E, 0x200F))


def _invisible_format_glyph(text: str) -> bool:
    """Cf/Zl/Zp/CGJ judgement (distill-check-e): exam text
    refused these glyphs while body/meta text served them in
    stored rows. ZWNJ/ZWJ keep (Persian text, emoji), as do
    variation selectors."""
    import unicodedata

    return any(
        (unicodedata.category(ch) in FORMAT_SEPARATOR_CATEGORIES
         and ch not in JOINER_CHARS)
        or ch == "\u034f" for ch in text)


def meta_text(value: Any, allow_empty: bool = True) -> Optional[str]:
    text = exact_text(value, MAX_META, allow_empty=allow_empty)
    if text is None:
        return None
    if any(ord(ch) < 32 and ch not in "\t" for ch in text):
        return None
    if any(ch in _BIDI_CONTROLS for ch in text) \
            or _invisible_format_glyph(text):
        return None
    # distill-check-d: filler glyphs rode meta labels as an
    # invisible shadow (pure-filler teacher stored); judgement
    # delegates to the path authority, as exam text does.
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(text):
        return None
    if text:
        # distill-check-f: shadow identity spelling (mixed
        # homoglyph / fullwidth / combining overlay / format
        # or variation glyph glued to ASCII) and synonym /
        # non-ASCII namespace or leet-reserved labels rode
        # teacher/source meta beside the bare identity the
        # score/profile/member faces already refuse;
        # judgement delegates to path/principal/compliance/
        # mascot, no copy. Pure-script names, café, seed:/
        # teacher: clean namespaces, read:docs and llama3:8b
        # keep; a spaced reason sentence is no identity label.
        import unicodedata as _ud

        from src.common.path_value import mixed_homoglyph
        from src.common.principal_names import overlay_mark_refused

        if mixed_homoglyph(text) or overlay_mark_refused(text) \
                or any(0xFF10 <= ord(ch) <= 0xFF19
                       or 0xFF21 <= ord(ch) <= 0xFF3A
                       or 0xFF41 <= ord(ch) <= 0xFF5A
                       for ch in text) \
                or any((_ud.category(ch) == "Cf"
                        or 0xFE00 <= ord(ch) <= 0xFE0F
                        or 0xE0100 <= ord(ch) <= 0xE01EF)
                       and any(n.isascii() and n.isalnum()
                               for n in (
                                   text[i - 1] if i else "",
                                   text[i + 1]
                                   if i + 1 < len(text) else ""))
                       for i, ch in enumerate(text)):
            return None
        if not any(ch.isspace() for ch in text) \
                and namespace_identity_refused(text):
            return None
        # training-check-g: wrapped 【alice】/[alice], variant
        # alice\u2022bob and spaced teacher account:alice rode
        # meta/source beside the bare identity; a namespace
        # token anywhere, or a wrapped/variant single-token
        # identity, is the second identity. Alice Smith,
        # seed:teacher-claude, read:docs keep.
        # distill-check-g: 《alice》/〈alice〉/〔alice〕 wrapped
        # and fullwidth-separator alice：bob/alice／bob rode
        # beside the 【alice】 spelling already refused.
        if any(namespace_identity_refused(token)
               for token in text.split()):
            return None
        import re as _re_meta

        if not any(ch.isspace() for ch in text) and (
                (len(text) >= 2
                 and text[0] in "[\u300c\u300e\u3010\u00ab({"
                 "\u300a\u3008\u3014"
                 and text[-1] in "]\u300d\u300f\u3011\u00bb)}"
                 "\u300b\u3009\u3015")
                or any(ch in text for ch in "\u2022\u00b7\u30fb\u2027")
                or _re_meta.search(
                    r"[A-Za-z0-9][－＿．：／＼][A-Za-z0-9]",
                    text)):
            return None
        # distill-check-e: labelled PII rode meta labels and
        # the served origin_trace while teacher/source rows
        # refused it; judgement delegates to redaction.
        if pii_shaped(text) and not bare_email_text(text):
            return None
        # Namespaced identifiers (seed:teacher-claude) are meta
        # labels, not credential assignments; the KV secret
        # pattern reads "seed:" as a label. Plain identifier
        # values under a namespace prefix stay allowed, but
        # distill-check-e: teacher:sk-<secret> hid behind the
        # exemption; a secret-shaped suffix never rides it.
        import re as _re

        namespaced = _re.fullmatch(
            r"(?:seed|teacher|source|model):"
            r"([A-Za-z0-9][A-Za-z0-9._-]{0,127})", text)
        clean_ns = bool(namespaced) and not (
            secret_shaped(namespaced.group(1))
            or labelled_bad_text(namespaced.group(1)))
        if (secret_shaped(text) or labelled_bad_text(text)) \
                and not clean_ns:
            return None
    return text


def body_text(value: Any) -> Optional[str]:
    text = exact_text(value, MAX_BODY)
    # distill-check-d: bidi/interlinear glyphs rode stored
    # question/answer while exam text refused them.
    if text is not None and (
            any(ch in _BIDI_CONTROLS or "\ufff9" <= ch <= "\ufffb"
                for ch in text)
            or _invisible_format_glyph(text)):
        return None
    if text is not None:
        # distill-check-e: punctuation-only body stored and
        # trained while exam text refused it as no question;
        # digit/emoji/CJK points keep.
        import unicodedata

        if not any(unicodedata.category(ch)[0] in "LN"
                   or unicodedata.category(ch) == "So"
                   for ch in text):
            return None
    if text is None or not exam_fold(text):
        # training-check-c: filler-only text (Hangul/Braille
        # blank) stored as a wholly invisible example; a body
        # that folds to nothing is no body. Mixed prose keeps.
        return None
    return text


# Data-level classification, sole authority (training-check-c):
# the store gate and the training faces read one alias table, so
# a shadow-spelled sensitive row never trains beside the bare
# spelling the ingest gate refused.
LEVEL_ALIASES = {
    "public": "public", "公开": "public", "external": "public",
    "internal": "internal", "内部": "internal", "内部级": "internal",
    "confidential": "internal",
    "sensitive": "sensitive", "敏感": "sensitive",
    "敏感级": "sensitive", "secret": "sensitive", "机密": "sensitive",
    # training-check-e: router sensitive synonyms and the
    # 机密级 spelling read unknown beside 内部级/敏感级.
    "机密级": "sensitive", "绝密": "sensitive", "秘密": "sensitive",
    "隐私": "sensitive", "top_secret": "sensitive",
    "top-secret": "sensitive", "classified": "sensitive",
    "restricted": "sensitive", "private": "sensitive",
    "personal": "sensitive", "pii": "sensitive",
}


def level_or_none(value: Any) -> Optional[str]:
    if value is None or type(value) is not str or len(value) > 64:
        return None
    level = LEVEL_ALIASES.get(value.strip().lower())
    if level is not None:
        return level
    # distill-check-d: variant-tail / leet sensitive spelling
    # read unknown beside the encoded spelling that read true.
    # training-check-e: wrapped [sensitive] / «sensitive»
    # read unknown beside the bare spelling.
    folded = exam_fold(value).strip(_WRAP_STRIP)
    level = LEVEL_ALIASES.get(folded)
    if level is not None:
        return level
    leet = folded.translate(str.maketrans({
        "@": "a", "3": "e", "0": "o", "1": "i", "5": "s",
        "7": "t", "$": "s"}))
    level = LEVEL_ALIASES.get(leet)
    if level is not None:
        return level
    # distill-check-e: topSecret / top secret read unknown
    # beside top_secret/top-secret; separator/camel respelling
    # is the one level. Negations (non-sensitive) squash to a
    # non-alias and keep reading unknown.
    import re as _re

    def _squash(word: str) -> str:
        camel = _re.sub(r"(?<=[a-z])(?=[A-Z])", " ", word)
        # training-check-g + distill-check-g: variant and
        # colon/comma/semicolon/pipe/backslash/fullwidth
        # separator respelling read unknown beside the
        # canonical spelling; negations squash to a non-alias.
        return _re.sub(
            r"[\s_\-./:;,|\\\\\u2022\u00b7\u30fb\u3002\u2027"
            r"－＿．：／＼，；｜]+", "", camel.lower())

    squashed = _squash(value.strip().strip(_WRAP_STRIP))
    # distill-check-f: leet compound top s3cret / top-s3cret
    # read unknown beside top_secret and the leet single word
    # s3nsitive; the squashed spelling leet-folds too.
    squashed_leet = squashed.translate(str.maketrans({
        "@": "a", "3": "e", "0": "o", "1": "i", "5": "s",
        "7": "t", "$": "s"}))
    for alias, canonical in LEVEL_ALIASES.items():
        if _squash(alias) in (squashed, squashed_leet):
            return canonical
    return None


flag_or_none = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


def _bounded_float(value: Any, maximum: float) -> Optional[float]:
    """Bound before converting: a giant int (10**400) crashed
    float() instead of reading invalid (distill-check-b)."""
    if type(maximum) not in (int, float) \
            or not math.isfinite(maximum):
        return None
    if type(value) is int:
        if not 0 <= value <= maximum:
            return None
        return float(value)
    if type(value) is not float:
        return None
    if not math.isfinite(value) or not 0.0 <= value <= maximum:
        return None
    return value + 0.0  # -0.0 reads 0.0 (distill-check-e)


def epoch_or_none(value: Any) -> Optional[float]:
    return _bounded_float(value, MAX_EPOCH)


def cost_or_none(value: Any) -> Optional[float]:
    number = _bounded_float(value, MAX_COST)
    if number is None:
        return None
    return number + 0.0  # -0.0 reads 0.0 (exam-check-c)


count_or_none = bounded_int_or_none


def judged_indices(value: Any, size: int, limit: int) -> list:
    """Verdict order: exact in-range ints, deduped, capped; -1/999
    never wrap or crash."""
    if type(value) not in (list, tuple):
        return []
    out: list = []
    seen = set()
    for item in value:
        if type(item) is not int or not 0 <= item < size:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
        if len(out) >= limit:
            break
    return out


def judged_scores(value: Any, size: int) -> Optional[list]:
    if type(value) not in (list, tuple) or len(value) != size:
        return None
    out = []
    for item in value:
        if type(item) is int:
            if not -10 ** 15 <= item <= 10 ** 15:
                return None
            out.append(float(item))
        elif type(item) is float and math.isfinite(item):
            out.append(item + 0.0)  # -0.0 reads 0.0
        else:
            return None
    return out


# Variant punctuation reads as its canonical mark in exam
# judgement (exam-check-e): well‐known / alpha。 respellings
# inflated total beside well-known / alpha. Judgement only;
# CJK prose keeps its meaning, only the mark folds.
_EXAM_VARIANT_PUNCT = str.maketrans({
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-",
    "−": "-", "。": ".", "｡": ".", "·": ".", "・": ".",
    "•": ".", "∶": ":", "꞉": ":", "\u2982": ":",
    "\u02d0": ":", "\u02d1": ":", "\u16eb": ":",
    "\u0701": ":", "\u2027": ".", "\u02f8": ".",
    "\u02cd": ".", "\u2044": "/", "\u2215": "/",
    "\u29f8": "/", "\u29f5": "/", "\u2571": "/",
    "\u2572": "/", "\u2216": "/",
    # exam-check-g: one-dot leader / halfwidth middle dot /
    # turned comma respellings inflated total beside the
    # canonical dot; curly apostrophe never matched don't.
    "\u2024": ".", "\uff65": ".", "\ua78f": ".",
    "\u2e31": ".", "\u2019": "'", "\u2018": "'",
    "\u02bc": "'",
    # exam-check-h: fullwidth / CJK separator respellings
    # (alice：bob / alpha，beta / alpha、beta) inflated total
    # beside the canonical separator spelling.
    "－": "-", "＿": "_", "．": ".", "：": ":", "／": "/",
    "＼": "\\", "，": ",", "、": ",", "；": ";", "｜": "|",
})


def exam_fold(text: str) -> str:
    """One exam spelling (exam-check-b/c/d/e): entity/percent
    decoding (protocol authority), quoted-printable letter
    decoding and variant punctuation, plus fullwidth/case and
    the principal shadow fold, whitespace collapsed, so a
    homoglyph, zero-width, encoded or whitespace respelling of
    a question/keyword/source is the same item, never a second
    one beside it. The evaluator used to count QP and variant
    respellings twice while the evidence face decoded QP to
    one, and a QP keyword could never match a canonical
    answer. Only =XX spellings of an ASCII letter/digit decode
    (a=20b equation/prose keeps). Judgement only."""
    import re

    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text)
    if "=" in decoded:
        decoded = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16))
            if chr(int(m.group(1), 16)).isascii()
            and chr(int(m.group(1), 16)).isalnum()
            else m.group(0), decoded)
    # exam-check-g: camel respelling (emailDraft) inflated
    # total and a camel keyword never matched the spaced
    # answer, beside the category/level squash that already
    # read it true; split camel humps before case folding.
    decoded = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", decoded)
    decoded = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", decoded)
    folded = shadow_fold_text(decoded.translate(_EXAM_VARIANT_PUNCT))
    # exam-check-f: a leet respelling (4lpha / alph@) was a
    # second item and a leet keyword could never match the
    # canonical answer, beside the leet category spelling that
    # already read true; a wrapped [alpha?] respelling likewise
    # inflated total and a wrapped keyword never matched.
    # Leet folds only inside a token carrying at least two
    # letters, so a=20b / 100% / version 101 keep.

    def _leet(match: Any) -> str:
        token = match.group(0)
        if sum(ch.isalpha() for ch in token) < 2:
            return token
        return token.translate(str.maketrans({
            "@": "a", "4": "a", "3": "e", "0": "o", "1": "i",
            "5": "s", "7": "t", "$": "s"}))

    folded = re.sub(r"[A-Za-z0-9@$]+", _leet, folded)
    # exam-check-g: hyphen/underscore separator respelling
    # (well-known / well_known / well known) inflated total
    # and a separated keyword never matched the spaced
    # answer; quoted respelling ("alpha?" / 'alpha') likewise.
    folded = re.sub(r"(?<=[a-z0-9])[-_]+(?=[a-z0-9])", " ", folded)
    # distill-check-f: dot/slash separator respelling
    # (well.known / alpha/beta) inflated total and a separated
    # keyword never matched the spaced answer, beside the
    # hyphen/underscore spelling already folded and the
    # dot/slash level/category/role vocabulary; letter-flanked
    # dot/slash folds, decimals and versions keep their dot.
    # distill-check-g: backslash respelling (alpha\\beta)
    # inflated total beside the slash spelling; letter-
    # flanked only, so a+b and decimals keep their mark.
    folded = re.sub(r"(?<=[A-Za-z])[/.\\\\]+(?=[A-Za-z])", " ", folded)
    # exam-check-h: colon/comma/semicolon/pipe separator
    # respelling (alpha:beta / alpha, beta / well:known)
    # inflated total and a separated keyword never matched
    # the spaced answer, beside the hyphen/dot/slash spelling
    # already folded. Letter-flanked only, so 12:30 / 1,000 /
    # a+b keep their mark.
    folded = re.sub(
        r"(?<=[A-Za-z])[:;,|]+(?=\s*[A-Za-z])", " ", folded)
    # exam-check-h: Chinese-bracket wrapped respelling
    # (【alpha?】 / 《alpha?》 / 「alpha?」) inflated total
    # beside the ASCII-bracket spelling already unwrapped.
    folded = re.sub(
        r"(?<![\w])[\[«({\"'“‘【《〈「『〔]"
        r"([^\]»)}\"'”’】》〉」』〕]*)"
        r"[\]»)}\"'”’】》〉」』〕](?![\w])",
        r"\1", folded)
    folded = re.sub(r"\s+([?.!,:;])", r"\1", folded)
    return " ".join(folded.split())


def exam_text_or_none(value: Any, max_len: int = MAX_BODY,
                      identity: bool = False) -> Optional[str]:
    """Exam question/keyword/source text (exam-check-b/d):
    shadow glyphs, invisible filler and separator-split secrets
    rode the exam report while other faces refused them; a
    filler-only question passed a wholly invisible exam.
    Judgement delegates to the grant / path / redaction
    authorities. Cafe/Chinese prose keeps. Identity text
    (source id) also refuses injection separators that split
    one identity downstream."""
    if type(max_len) is not int:
        return None
    text = exact_text(value, max_len)
    if text is None:
        return None
    from src.common.grant_value import (
        _leading_mark, _shadow_glyph, _split_secret)
    from src.common.path_value import filler_or_noncharacter

    # exam-check-g: labelled PII / bank-pin text
    # (身份证号-<number> / magic_link-<value> / pin code
    # <digits>) rode question and keyword beside the
    # mascot/profile faces that already refused it; judgement
    # delegates to the compliance windowed labelled authority
    # (grant -> mascot/profile), prose keeps. A bare email
    # was refused by the PII scan beside the principal keep
    # ruling; exact bare email keeps, labelled email refuses.
    import re as _re_email

    bare_email = _re_email.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if _shadow_glyph(text) or _leading_mark(text) \
            or filler_or_noncharacter(text) \
            or secret_shaped(text) or _split_secret(text) \
            or (pii_shaped(text) and not bare_email) \
            or labelled_bad_text(text) or not exam_fold(text):
        return None
    # exam-check-e: LRM/RLM and interlinear glyphs rode the
    # question text payload/guard faces refuse; punctuation-
    # only text is no question, keyword or source at all (a
    # "!" keyword passed any answer containing "!"). CJK,
    # digit and emoji points keep.
    if any(ch in _BIDI_CONTROLS or "\ufff9" <= ch <= "\ufffb"
           for ch in text):
        return None
    import unicodedata

    # exam-check-f: Cf format glyphs (U+2064/U+180E/tag chars),
    # Zl/Zp separators and CGJ rode the question/keyword text
    # sample/payload faces refuse. ZWNJ/ZWJ keep (Persian text,
    # emoji sequences), as do variation selectors.
    if _invisible_format_glyph(text):
        return None

    if not any(unicodedata.category(ch)[0] in "LN"
               or unicodedata.category(ch) == "So"
               for ch in text):
        return None
    if identity:
        from src.common.catalog_value import _encoded_variant_refused
        from src.common.grant_value import _named_entity_shadow
        from src.common.principal_names import identity_shape_refused

        # exam-check-e: QP/percent/variant-slash/colon/hyphen/
        # bullet source spellings and wrapped-reserved
        # placeholders posed beside the canonical identity;
        # judgement delegates to the catalog/principal
        # authorities, no copy here.
        # training-check-e: wrapped [ex-1], variant-tail
        # ex-1。 and namespace-synonym subject:/login: ids
        # posed beside the canonical identity.
        # exam-check-g: synonym / non-ASCII namespace source
        # (account:ex-1 / human密ex-1 / role<emoji>ex-1) and
        # leet reserved placeholder (nu11 / gl0bal_legacy)
        # posed beside the bare identity grant/gdpr/device
        # faces already refuse; judgement delegates to the
        # compliance namespace authority and the mascot leet
        # reserved authority. read:docs / llama3:8b /
        # alice/bob keep.
        from src.common.compliance_value import _namespace_rest
        from src.common.mascot_value import _leet_reserved

        if _namespace_rest(text) is not None \
                or _leet_reserved(text):
            return None
        folded_id = exam_fold(text)
        # exam-check-h: Chinese-bracket wrapped (【ex-1】 /
        # 《ex-1》) and fullwidth-separator (alice：bob /
        # alice／bob) source posed beside the bare identity
        # secret/org faces already refuse.
        if _named_entity_shadow(text) \
                or _encoded_variant_refused(text) \
                or identity_shape_refused(text) or any(
                ch in text for ch in ";|?#,<>") \
                or any(ch in text for ch in "－＿．：／＼") \
                or text.strip() != text \
                or (len(text) >= 2
                    and text[0] in "[«({【《〈「『〔"
                    and text[-1] in "]»)}】》〉」』〕") \
                or folded_id.endswith((".", ":", ";")) \
                or folded_id.split(":", 1)[0] in (
                    "subject", "login", "chief", "guest",
                    "viewer", "human", "bot", "assistant") \
                and ":" in folded_id:
            return None
    return text


def keywords_or_none(value: Any) -> Optional[list]:
    """Bare string is one invalid shape, never split into chars.

    Empty/missing keywords are no exam item at all (exam-check-b):
    any gibberish answer used to pass an item with no expected
    points. Secret/shadow keywords are refused, never echoed.
    """
    if type(value) not in (list, tuple) or not value or len(value) > 100:
        return None
    out = []
    seen = set()
    for item in value:
        text = exam_text_or_none(item, 200)
        if text is None:
            return None
        key = exam_fold(text)
        if key not in seen:
            seen.add(key)
            out.append(text)
    return out or None


def _shadow_key_refused(row: dict, canonical: Any) -> bool:
    """Encoded/filler shadow key beside the exact key is a
    second payload (distill-check-d): a shadow sensitive
    classification rode training/rows beside the exact
    internal one. Judgement folds through exam_fold, the one
    spelling authority; extra ordinary keys keep."""
    import re as _re

    def _squash(word: str) -> str:
        # distill-check-f: punctuation respelling
        # (classification# / @classification / class#ification)
        # beside the exact key was a second payload the fold
        # never matched; judgement squashes every non-word
        # mark, ordinary extra keys keep.
        return _re.sub(r"[^\w]+", "", exam_fold(word),
                       flags=_re.UNICODE)

    folded_canonical = {_squash(name) for name in canonical}
    for key in row:
        if type(key) is not str:
            return True
        # training-check-e: wrapped [classification] and
        # variant-tail classification。 beside the exact key
        # were a second payload the fold never matched.
        # training-check-f: slash/space respelling
        # (classification/ / classificatio n) likewise.
        # @classification leet-folds to aclassification in
        # exam_fold, so the raw squashed spelling judges too.
        raw = _re.sub(r"[^\w]+", "", key.lower(),
                      flags=_re.UNICODE)
        if key not in canonical and (
                _squash(key) in folded_canonical
                or raw in folded_canonical):
            return True
    return False


EXAM_ITEM_KEYS = (
    "question", "expected_keywords", "source_example_id",
    "category")


def exam_item_keys_refused(item: Any) -> bool:
    """Exam item exact key set (exam-check-f): an extra
    api_key/error payload or a wrapped/variant-tail shadow key
    beside the exact key was silently swallowed by the
    evaluator, the job record face already refusing extra
    payloads. Production items carry exactly these keys;
    missing category/source keep."""
    if type(item) is not dict or len(item) > len(EXAM_ITEM_KEYS):
        return True
    return any(type(key) is not str or key not in EXAM_ITEM_KEYS
               for key in item)


_ROW_KEYS = (
    "example_id", "category", "question", "answer", "teacher",
    "source_kind", "source_id", "classification",
    "classification_assumed", "redactions", "origin_trace",
    "created_at", "category_label")


def row_or_none(row: Any, categories: Any, labels: Any,
                levels: Any) -> Optional[dict]:
    """Tampered stock row read-cleaning: sensitive/invalid rows are
    never served (not rewritten, not deleted here)."""
    if type(row) is not dict or _shadow_key_refused(row, _ROW_KEYS):
        return None
    # distill-check-d: injection/QP/variant example_id posed
    # beside the canonical identity in served rows while the
    # training face refused it; one identity judgement.
    example_id = exam_text_or_none(row.get("example_id"), MAX_ID,
                                   identity=True)
    # Shadow category spelling is the one canonical category
    # (distill-check-b): the row used to serve the shadow
    # spelling, invisible to canonical list/count/retrieve.
    category = category_or_none(row.get("category"), categories)
    question = body_text(row.get("question"))
    answer = body_text(row.get("answer"))
    classification = row.get("classification")
    created = epoch_or_none(row.get("created_at"))
    if (example_id is None or category is None
            or question is None or answer is None
            or type(classification) is not str
            or classification not in levels
            or classification == "sensitive" or created is None):
        return None
    # distill-check-g: namespace-identity teacher read-cleans
    # to ""; labelled bank/pin teacher refuses the row.
    if secret_shaped(example_id) \
            or any(ch in _BIDI_CONTROLS for ch in example_id) \
            or secret_shaped(question) or secret_shaped(answer) \
            or labelled_bad_text(question) \
            or labelled_bad_text(answer) \
            or (pii_shaped(question)
                and not bare_email_text(question)) \
            or (pii_shaped(answer) and not bare_email_text(answer)) \
            or any((labelled_bad_text(v) or secret_shaped(v) or (
                pii_shaped(v) and not bare_email_text(v)))
                # ci51: seed teacher label seed:teacher-<model>
                # is the built-in seed provenance, not a seed
                # phrase; secret judgement read it labelled and
                # every seed row vanished from list/retrieve.
                and not _re.fullmatch(
                    r"seed:teacher-[a-z0-9][a-z0-9._-]*", v)
                and not any(namespace_identity_refused(tok)
                            for tok in v.split())
                for v in (
                row.get("teacher"), row.get("source_kind"),
                row.get("source_id"))
                if type(v) is str) \
            or (type(row.get("source_id")) is str
                and row["source_id"]
                and meta_text(row["source_id"]) is None):
        return None
    assumed_raw = row.get("classification_assumed")
    assumed = assumed_raw if type(assumed_raw) is bool else (
        assumed_raw == 1 if type(assumed_raw) is int else False)
    redactions = count_or_none(row.get("redactions"), 100000)
    return {
        "example_id": example_id,
        "category": category,
        "question": question,
        "answer": answer,
        "teacher": meta_text(row.get("teacher")) or "",
        "source_kind": meta_text(row.get("source_kind")) or "",
        "source_id": meta_text(row.get("source_id")) or "",
        "classification": classification,
        "classification_assumed": assumed,
        "redactions": redactions if redactions is not None else 0,
        "origin_trace": meta_text(row.get("origin_trace")) or "",
        "created_at": created,
        "category_label": labels.get(category, category),
    }


def category_or_none(value: Any, categories: Any) -> Optional[str]:
    """Exact category, or its shadow spelling folded to the one
    canonical category (exam-check-c); garbage reads None."""
    if type(value) is not str or type(categories) not in (
            tuple, list, set, frozenset, dict):
        return None
    from src.common.policy_value import exact_str_member
    if exact_str_member(value, categories):
        return value
    # training-check-e: wrapped [summary] and leet
    # summ@ry / 5ummary read unknown beside summary.
    folded = exam_fold(value).strip(_WRAP_STRIP)
    leet = folded.translate(str.maketrans({
        "@": "a", "3": "e", "0": "o", "1": "i", "5": "s",
        "7": "t", "$": "s"}))
    for known in categories:
        if type(known) is str and exam_fold(known) in (folded, leet):
            return known
    # distill-check-e: email-draft / emailDraft / the canonical
    # Chinese label read unknown beside email_draft, invisible
    # to canonical list/count/retrieve; separator/camel/label
    # respelling is the one category.
    import re as _re

    def _squash(word: str) -> str:
        camel = _re.sub(r"(?<=[a-z])(?=[A-Z])", " ", word)
        # training-check-g + distill-check-g: variant and
        # colon/comma/semicolon/pipe/backslash/fullwidth
        # separator respelling read unknown beside the
        # canonical spelling; negations squash to a non-alias.
        return _re.sub(
            r"[\s_\-./:;,|\\\\\u2022\u00b7\u30fb\u3002\u2027"
            r"－＿．：／＼，；｜]+", "", camel.lower())

    squashed = _squash(value.strip().strip(_WRAP_STRIP))
    labels = categories if type(categories) is dict else {}
    for known in categories:
        if type(known) is not str:
            continue
        if _squash(known) == squashed:
            return known
        label = labels.get(known)
        if type(label) is not str:
            label = CATEGORY_LABELS.get(known)
        if type(label) is str and value.strip().strip(_WRAP_STRIP) == label:
            return known
    return None


def training_example_or_none(row: Any) -> Optional[dict]:
    """Training-face example row (training-check-c): only
    public/internal rows with a canonical category, a judged
    identity and a judged question may train or sit the exam.
    Sensitive/shadow-sensitive rows, nonsense categories and
    filler/secret questions rode split/exam beside the store
    gate that refused them. Answer secret phrases stay the
    export rescan / keyword filter's judgement, so a split
    secret phrase never refuses the whole heldout item."""
    if type(row) is not dict or _shadow_key_refused(row, _ROW_KEYS):
        return None
    example_id = exam_text_or_none(row.get("example_id"), MAX_ID,
                                   identity=True)
    category = category_or_none(row.get("category"), CATEGORY_LABELS)
    question = exam_text_or_none(row.get("question"))
    answer = body_text(row.get("answer"))
    classification = level_or_none(row.get("classification"))
    from src.common.compliance_value import _synonym_spaced_secret

    if (example_id is None or category is None or question is None
            or answer is None
            or _synonym_spaced_secret(answer)
            # ci-other-a43: labelled PII answer refuses even when
            # also secret-shaped (pin code <digits> rode training
            # via the not-secret exemption).  A pure split-secret
            # phrase (s.k-<value>) is not labelled PII: it stays
            # the keyword filter's judgement and never refuses
            # the whole heldout item (docstring above).
            or (labelled_bad_text(answer) and _re_labelled_stem(answer))
            or (pii_shaped(answer) and not bare_email_text(answer))
            or classification not in ("public", "internal")):
        return None
    return {"example_id": example_id, "category": category,
            "question": question, "answer": answer,
            "classification": classification}


def training_role_or_none(value: Any) -> Optional[str]:
    """Harvest role judgement (training-check-e): wrapped
    [user], leet us3r and variant-tail user。 lost the pair
    beside the QP spelling that read true. Only user /
    assistant are harvest roles; system reads None."""
    if type(value) is not str or len(value) > 64:
        return None
    folded = exam_fold(value).strip(_WRAP_STRIP)
    leet = folded.translate(str.maketrans({
        "@": "a", "3": "e", "0": "o", "1": "i", "5": "s",
        "7": "t", "$": "s"}))
    # distill-check-f: dot/slash respelling us.er / us/er
    # lost the pair beside the wrapped/leet spelling; the
    # squashed spelling is the one role.
    import re as _re

    squashed = _re.sub(r"[\s._\-/]+", "", leet)
    for role in USER_ASSISTANT_ROLES:
        if folded == role or leet == role or squashed == role:
            return role
    return None
