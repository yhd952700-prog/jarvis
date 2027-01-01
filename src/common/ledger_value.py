"""Finance-ledger judgement (ledger check 2026-12-26).

Single authority for the finance ledger's identity and
date faces.  The old write faces str()-ified whatever
arrived: an account name of ``["Cash"]`` landed as the
repr ``"['Cash']"``, a 100k-char name landed whole, and a
newline in the name injected a fake transaction line
into the Beancount export (the memo face was bounded in
memo-check; the account name beside it was not).
``space_id`` was str()-ified the same way, so a list
became a Space of its own.  Period bounds were compared
as raw strings, so ``since="garbage"`` silently read as
an empty ledger and a reversed tax period silently
produced a zero worksheet.

Invalid reads None so the caller refuses the write/read
fail-closed; nothing is truncated or str()-ified into
the financial record.
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from datetime import date
from typing import Any, Optional
from src.common.policy_value import JOINER_CHARS, exact_bool_or_none as _exact_bool_or_none
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import index_or_none as ledger_index_or_none
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import NULL_WORDS
from src.common.policy_value import FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES
ledger_flag_or_none = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)

MAX_ACCOUNT_NAME_CHARS = 100
MAX_SPACE_ID_CHARS = 128
#: A double-entry posting beyond this is not a posting.
MAX_ENTRY_LINES = 1000
#: A chart of accounts beyond this in one Space is not a
#: chart; each add rewrites the whole ledger file.
MAX_ACCOUNTS_PER_SPACE = 10000
#: The five account types; sole judgement in
#: account_type_or_none (account-check 2026-12-26).
ACCOUNT_TYPES = ("asset", "liability", "equity",
                 "income", "expense")
#: Bidi/zero-width format characters that spoof account
#: identity (a second, visually identical account).
#: ZWNJ/ZWJ stay allowed: they are meaningful in names.
_SPOOF_FORMAT = frozenset(
    "\u200b\u200e\u200f\u061c\ufeff"
    "\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069")

_DATE_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


#: ZWNJ/ZWJ stay allowed (meaningful in names); every
#: other format/surrogate/line-separator char spoofs or
#: crashes identity faces (ledger check E).
_ALLOWED_FORMAT = frozenset(JOINER_CHARS)


def _unsafe_text(text: str, *, multiline: bool = False) -> bool:
    from .path_value import filler_or_noncharacter
    if filler_or_noncharacter(text):
        return True
    for ch in text:
        if ch in _ALLOWED_FORMAT:
            continue
        category = unicodedata.category(ch)
        # Enclosing marks (U+20D0-20F0 / U+FE20-FE2F,
        # mixed Mn/Me), private-use (Co) and unassigned
        # (Cn) are shadow suffixes with no legitimate
        # ledger text (expense check E).
        if category in FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES \
                or "\u20d0" <= ch <= "\u20f0" \
                or "\ufe20" <= ch <= "\ufe2f":
            return True
        if category == "Cc" and not (
                multiline is True and ch in "\n\r\t"):
            return True
    return False


#: System-generated path/id shapes whose random tail is not
#: a secret (ci shard25, run 53184780013): the upgrade
#: downloader/stage/self-check mkdtemp dirs
#: (``jarvis-upgrade-download-<pid>-<8 random>``), the
#: backup id (``<timestamp>-<uuid8>``) and pytest tmp dirs.
#: Judging the whole path compacted across ``/`` fabricated
#: a long token and randomly refused ~0.3% of download
#: artifact paths (measured 1/300), killing ledger.record
#: for a download that had already verified.  Exact
#: generated shapes only (generated-id precedent): the
#: random tail is masked before judging, the rest of the
#: path is judged whole, so a real secret beside a
#: generated segment still refuses.
_GENERATED_TAIL = re.compile(
    r"(?<![A-Za-z0-9_-])"
    r"(jarvis-(?:upgrade-download|upgrade-stage|selfcheck)"
    r"-\d+)-[A-Za-z0-9_]{8}(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_-])"
    r"(\d{8}T\d{6}Z)-[0-9a-f]{8}(?![0-9a-f])"
    r"|(?<=/)(?:pytest-of-[A-Za-z0-9_.-]+|pytest-\d+"
    r"|test_[A-Za-z0-9_]{1,30}\d+)(?=/)")


def _mask_generated_tails(text: str) -> str:
    return _GENERATED_TAIL.sub(
        lambda m: m.group(1) or m.group(2) or "pytest-tmp",
        text)


def _mascot_labelled_bad(text: str) -> bool:
    # Same generated-tail masking for the labelled face:
    # it judged the whole artifact path and refused the
    # same random tail on read-back (stored artifact_path
    # read None) even where the write face accepted it.
    from .mascot_value import _labelled_bad_text
    return _labelled_bad_text(_mask_generated_tails(text))


def _secret_shaped(text: str) -> bool:
    # Separator-split secret is the same secret
    # (ledger check G); delegate split judgement.
    from .audit_value import _split_secret
    from .session_value import secret_shaped_text
    text = _mask_generated_tails(text)
    if secret_shaped_text(text) or _split_secret(text):
        return True
    compact = "".join(
        ch for ch in text if ch not in "./|:_@#+=~% \t")
    return compact != text and (
        secret_shaped_text(compact) or _split_secret(compact))


def _bare_email(value: Any) -> bool:
    # Bare-email judgement sole authority is
    # distill_value.bare_email_text (ci-other-cluster-b11):
    # the backup copy used a looser pattern, so
    # password=<v>@x.yz / bank_account=<d>@x.yz / pin=<d>@x.yz
    # read as a bare email and rode backup text past the
    # secret/PII judgement every other face applies.
    from .distill_value import bare_email_text
    return type(value) is str and bare_email_text(value)


def _clean_text(value: Any, cap: int) -> Optional[str]:
    # Canonical identity delegates usage_label_or_none
    # (ledger check G): NFKC+Zs folding+whitespace collapse
    # is one identity; homoglyph/filler/noncharacter/pure-
    # punctuation/reserved/split-secret spellings refuse.
    # Blank reads None here (required face).
    if _bare_email(value) and len(value) <= cap:
        return value
    from .usage_value import usage_label_or_none
    label = usage_label_or_none(value, cap)
    if not label:
        return None
    # Variant-separator / non-ASCII namespace / leet
    # reserved / wrapped-edge spellings are a second
    # identity beside the bare one (expense check H):
    # alice•bob / human<CJK>alice / nu11 / [alice] rode
    # id/account/category/merchant.  Judgement delegates
    # to the catalog/grant/principal/retention authorities;
    # AT&T, café, CJK labels and CON category keep.
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _nonascii_separator_copies
    from .principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES,
        reserved_principal_identity)
    from .retention_value import shadow_word
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    if _encoded_variant_refused(label) \
            or {shadow_word(label),
                shadow_word(label.replace("1", "i"))} & reserved \
            or any(reserved_principal_identity(copy)
                   for copy in
                   _nonascii_separator_copies(label)):
        return None
    if " " not in label and (
            ".." in label or "::" in label
            or unicodedata.category(label[0])[0] in "PS"
            and unicodedata.category(label[0]) != "So"
            or label[-1] in "•。"):
        return None
    # Labelled PII / synonym-secret / leet-sensitive text
    # (expense check H): 身份证号-<number> / magic_link-<v>
    # / passw0rd rode id/category/merchant beside the tag /
    # department faces that already refused them; judgement
    # delegates to the profile authority, bare topic/prose
    # (magic_link, password-manager) keeps.
    from .profile_value import _labelled_bad_text
    if _labelled_bad_text(label):
        return None
    # Reserved placeholders are not identities/labels
    # (expense check D): ``null``/``undefined`` rode as
    # expense id/category/merchant/account.  Squashed
    # case/shadow spelling is the same placeholder;
    # ``null corp`` is a real label and keeps.
    if _unsafe_text(label):
        return None
    # Named-entity spelling is a second identity/label
    # (expense check G): alice&ampbob / star&ampbranch rode
    # beside the bare name; bare & prose (AT&T) keeps.
    from .grant_value import _named_entity_shadow
    if _named_entity_shadow(label):
        return None
    squashed = "".join(label.casefold().split())
    if squashed in NULL_WORDS:
        return None
    return label


def _vocab_or_none(value: Any, words) -> Optional[str]:
    """Vocab word read through shadow spelling, else None.

    Wrapped/leet spellings (``[asset]`` / ``4sset`` /
    ``asset。``) read unknown and the legacy row was
    silently dropped beside the case/space spellings that
    already read the true word (ledger check L); shadow
    judgement delegates to retention, garbage still refuses.
    """
    if type(value) is not str or len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or _unsafe_text(text):
        return None
    from .principal_names import shadow_fold_text
    from .retention_value import shadow_word
    folded = shadow_fold_text(text)
    shadows = {shadow_word(text),
               shadow_word(text.replace("1", "i"))}
    for word in words:
        if folded == shadow_fold_text(word) \
                or shadow_word(word) in shadows:
            return word
    return None


def account_type_or_none(value: Any) -> Optional[str]:
    """Canonical account type, else None.

    The write face compared raw: ``" Asset "`` was refused
    while name/currency beside it were normalized, and a
    legacy ``" Income "`` row was silently dropped from
    the tax worksheet (kind check on the raw string).
    """
    return _vocab_or_none(value, ACCOUNT_TYPES)


def _namespace_or_alias(label: str) -> bool:
    """Namespace-prefix / Windows-alias second identity.

    ``agent:alice`` and ``CON``/``con.txt`` rode as account
    names and Space ids beside the bare identity while
    approval/budget/member faces already refused them
    (tax-check E).  Judgement delegates to the approval
    reserved-identity authority and the path alias-stem
    authority; hierarchy colon (``Assets:Cash``), real
    labels and non-Latin names keep.  Account/Space faces
    only: expense category/merchant labels keep ``CON``
    (expense check D), so this never enters _clean_text.
    """
    from .approval_value import _reserved_identity
    from .path_value import _windows_alias_stem

    return _reserved_identity(label) \
        or _windows_alias_stem(label)


def account_name_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line account name within cap, or None."""
    label = _clean_text(value, MAX_ACCOUNT_NAME_CHARS)
    if label is None or _namespace_or_alias(label):
        return None
    return label


def space_id_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line Space id within cap, or None.

    A Space id is one identity component: namespace
    prefixes and Windows alias/path spellings (``alice.``,
    ``alice:ads``, ``a/b``) are a second Space beside the
    bare id (tax-check E), judged by the path component
    authority like every other identity face.
    """
    from .path_value import component_or_none

    label = _clean_text(value, MAX_SPACE_ID_CHARS)
    if label is None or _namespace_or_alias(label) \
            or component_or_none(label) is None:
        return None
    return label


def ledger_date_or_none(value: Any) -> Optional[str]:
    """Canonical ``YYYY-MM-DD`` ledger date, or None.

    Strict shape: an int ``20261201`` or a datetime string
    is not a ledger date, and an impossible day
    (``2026-02-31``) is refused rather than compared as a
    string bound that silently matches nothing/everything.
    """
    if type(value) is not str or len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not _DATE_SHAPE.match(text):
        return None
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def name_for_export(value: Any) -> str:
    """One-line export form of a stored (possibly legacy) name.

    Legacy rows may hold control characters written before
    this authority; export must neither crash nor let a
    name inject extra Beancount lines.
    """
    if type(value) is not str:
        return ""
    # Bare email is an account identity (expense check H);
    # export dropped it as secret-shaped while the account
    # face keeps it (ledger check L).
    if _bare_email(value.strip()):
        return value.strip()
    text = value[:1024]
    if _secret_shaped(text):
        return ""
    cleaned = "".join(
        " " if _unsafe_text(ch) else ch for ch in text)
    label = account_name_or_none(
        " ".join(cleaned.split())[:1024])
    return label if label else ""


# -- Ledger check B (2026-12-26): expense / upgrade / selfmod
# ledgers beside the finance ledger.  Same rule: shape garbage
# is refused on write and cleaned on read, never str()-ified
# into the record and never allowed to poison later reads.

#: One expense beyond this (10^13 yuan in cents) is not an
#: expense; it is also far inside SQLite's int64, so the store
#: never raises OverflowError on a gateway-supplied amount.
MAX_EXPENSE_CENTS = 10 ** 15
MAX_EXPENSE_CATEGORY_CHARS = 50
MAX_EXPENSE_MERCHANT_CHARS = 200
MAX_EXPENSE_SOURCE_CHARS = 32
MAX_EXPENSE_OCR_CHARS = 20000
MAX_LEDGER_ID_CHARS = 128
#: Account-id set bound for IN (...) faces (SQLite variables).
MAX_LEDGER_ACCOUNT_IDS = 10000
MAX_LEDGER_LABEL_CHARS = 128
MAX_LEDGER_VERSION_CHARS = 128
MAX_LEDGER_PATH_CHARS = 4096
#: Diagnostic reason text: truncated with a marker past this,
#: never refused -- losing the failure record is worse.
MAX_LEDGER_REASON_CHARS = 10000
MAX_LEDGER_DETAIL_CHARS = 1000000
MAX_SELFMOD_TITLE_CHARS = 500
MAX_SELFMOD_RATIONALE_CHARS = 10000
MAX_SELFMOD_DIFF_CHARS = 5000000
MAX_SELFMOD_EDITS = 1000
MAX_SELFMOD_COMMAND_PARTS = 100


def expense_amount_or_none(value: Any) -> Optional[int]:
    """Expense cents: a true int in (0, MAX], else None.

    Bool landed as 1 cent, float as a REAL in an INTEGER
    column, a string crashed the comparison, and a huge int
    crashed SQLite binding (gateway amount had no ceiling).
    """
    return int_in_range_or_default(value, 1, MAX_EXPENSE_CENTS, None)


def ledger_id_or_none(value: Any) -> Optional[str]:
    """Single-line ledger row id within cap, else None.

    Windows-alias / path-shaped ids (``CON``, ``a/b``,
    ``id:ads``, trailing dot) refuse (expense check D):
    the id crosses URL/path faces, where an alias is a
    second identity.  Delegate segment judgement.
    """
    label = _clean_text(value, MAX_LEDGER_ID_CHARS)
    if label is None:
        return None
    # Percent-encoded spelling is a second identity
    # (expense check F): alice%3aads / %61lice rode beside
    # the bare id, unreachable by get/delete/account filter.
    if re.search(r"%[0-9a-fA-F]{2}", label):
        return None
    # Injection/edge spellings are a second identity
    # (expense check G): alice;bob / [alice] / .alice /
    # alice..bob rode beside the bare id, unreachable by
    # get/delete/account filter.
    if any(c in label for c in ";|,"):
        return None
    from .principal_names import identity_edge_refused
    # A trailing percent is a legit label (100%, expense
    # check F), not an edge-punctuation second identity.
    if identity_edge_refused(label) and not (
            label.endswith("%") and ".." not in label
            and label[0].isalnum()):
        return None
    # Bare email is an identity, not a path segment
    # (expense check H; principal-check-o keep).
    if _bare_email(label):
        return label
    from .path_value import alias_component_or_none
    return label if alias_component_or_none(label) is not None else None


def expense_category_or_none(value: Any) -> Optional[str]:
    return _clean_text(value, MAX_EXPENSE_CATEGORY_CHARS)


def _clean_optional_text(value: Any, cap: int) -> Optional[str]:
    """Optional single-line text: empty stays empty."""
    if type(value) is str and len(value) <= cap + 1024 \
            and not value.strip():
        return ""
    return _clean_text(value, cap)


def expense_merchant_or_none(value: Any) -> Optional[str]:
    return _clean_optional_text(value, MAX_EXPENSE_MERCHANT_CHARS)


EXPENSE_SOURCES = ("manual", "ocr")


def expense_source_or_none(value: Any) -> Optional[str]:
    """Expense source vocab: manual|ocr (expense check B).

    Any label rode before (``banana`` stored and presented);
    shadow/case spellings read the true word, unknown refuses.
    """
    label = _clean_text(value, MAX_EXPENSE_SOURCE_CHARS)
    if label is not None:
        judged = _vocab_or_none(label, EXPENSE_SOURCES)
        if judged is not None:
            return judged
    # Wrapped/leet spelling read unknown (ledger check L):
    # [manual] / m4nual / 0cr beside the judged spellings.
    return _vocab_or_none(value, EXPENSE_SOURCES)


def expense_date_or_none(value: Any) -> Optional[str]:
    """Expense date within the listable period (1900-2200).

    A 9999/0001 expense wrote fine but no period list could
    ever show it (expense check B); refuse at the authority.
    Accepts a date object or canonical string.
    """
    if type(value) is date:
        text = value.isoformat()
    else:
        text = ledger_date_or_none(value)
        if text is None:
            return None
    return text if 1900 <= int(text[:4]) <= 2200 else None


def expense_account_or_none(value: Any) -> Optional[str]:
    """Expense account id; empty is the legacy root account.

    Non-empty accounts judge as ledger ids (reserved /
    Windows-alias spellings refuse, expense check D).
    """
    if type(value) is str and len(value) <= MAX_LEDGER_ID_CHARS + 1024 \
            and not value.strip():
        return ""
    return ledger_id_or_none(value)


def expense_ocr_or_none(value: Any) -> Optional[str]:
    """OCR text: multi-line, bounded, string only."""
    if type(value) is not str or len(value) > MAX_EXPENSE_OCR_CHARS:
        return None
    if _unsafe_text(value, multiline=True) \
            or _secret_shaped(value):
        return None
    # Labelled PII / synonym-secret text (expense check H)
    # rode the OCR face beside the note face; judgement
    # delegates to the profile authority per line.
    from .profile_value import _labelled_bad_text
    if any(_labelled_bad_text(line.strip())
           for line in value.splitlines() if line.strip()):
        return None
    return value


def expense_note_or_none(value: Any) -> Optional[str]:
    """Expense note: bounded trimmed text, no secret/shadow.

    The shared note authority only caps length; a split
    secret or PUA/leading-mark note landed whole in the
    expense row (expense check F).  Exact str only.
    """
    from .note_value import MAX_EXPENSE_NOTE_CHARS, note_or_none
    if type(value) is not str:
        return None
    if _bare_email(value.strip()) \
            and len(value.strip()) <= MAX_EXPENSE_NOTE_CHARS:
        return value.strip()
    note = note_or_none(value, MAX_EXPENSE_NOTE_CHARS)
    if note is None:
        return None
    from .profile_value import _labelled_bad_text
    if note and (_unsafe_text(note, multiline=True)
                 or _secret_shaped(note)
                 or _labelled_bad_text(note)
                 or unicodedata.category(note[0]).startswith("M")):
        return None
    return note


def ledger_account_ids_or_none(value: Any) -> Optional[list]:
    """Account-id set for list/delete faces.

    None stays None (unfiltered).  A bare string is ONE
    account -- iterating it per character let
    ``account_ids="alice"`` list and delete expenses of
    account ``"a"``.  Non-string entries are dropped
    fail-closed; an unrecognised container reads as the
    empty set (matches nothing), never as unfiltered.
    """
    if value is None:
        return None
    if type(value) is str:
        judged = ledger_id_or_none(value)
        return [judged] if judged is not None else []
    if type(value) in (list, tuple, set, frozenset):
        ids = []
        seen = set()
        # Garbage/duplicate prefix must not hide true ids
        # (expense check G): bounded wide scan, collect
        # judged ids to the cap; garbage does not eat it.
        for item in itertools.islice(value, 100001):
            if type(item) is str and item == "":
                judged = ""
            else:
                judged = ledger_id_or_none(item)
            if judged is None or judged in seen:
                continue
            seen.add(judged)
            ids.append(judged)
            if len(ids) >= MAX_LEDGER_ACCOUNT_IDS:
                break
        return ids
    return []


def ledger_period_or_none(year: Any, month: Any):
    """(year, month) each None or a true int in range.

    Month 13 silently read empty, a float crashed the
    format, and True read as year 1.
    """

    def _part(v, low, high):
        if v is None:
            return None, True
        if type(v) is not int:
            return None, False
        return (v, True) if low <= v <= high else (None, False)

    clean_year, ok_year = _part(year, 1900, 2200)
    clean_month, ok_month = _part(month, 1, 12)
    if not (ok_year and ok_month):
        return None
    return clean_year, clean_month


def ledger_label_or_none(value: Any) -> Optional[str]:
    """kind/status label: single-line token within cap."""
    return _clean_text(value, MAX_LEDGER_LABEL_CHARS)


def ledger_version_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return _clean_optional_text(value, MAX_LEDGER_VERSION_CHARS)


def ledger_path_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    if type(value) is str and not value.strip():
        return ""
    if type(value) is not str or len(value) > MAX_LEDGER_PATH_CHARS:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if _unsafe_text(text) or _secret_shaped(text):
        return None
    # Windows alias segments (fullwidth CON, ADS, trailing
    # dot/space) refuse; delegate segment judgement.
    # Wrapped/variant/labelled segments are a second file
    # beside the bare one (ledger check L): [alice].txt /
    # alice•bob.txt / 身份证号-<number>.txt / magic_link-<v>.txt
    # rode while company/key faces already refused them;
    # judgement delegates to the clean-text and mascot
    # labelled authorities, café/prose filenames keep.
    from .path_value import alias_component_or_none
    for segment in text.replace("\\", "/").split("/"):
        if segment in EMPTY_DOT_SEGMENTS:
            continue
        if alias_component_or_none(segment) is None \
                or _mascot_labelled_bad(segment) \
                or (" " not in segment and _clean_text(
                    segment, MAX_LEDGER_PATH_CHARS) is None):
            return None
    return text


def ledger_reason_text(value: Any) -> Optional[str]:
    """Diagnostic reason: string only, truncated with marker."""
    if value is None:
        return ""
    if type(value) is not str:
        return None
    text = value[:MAX_LEDGER_REASON_CHARS]
    # Labelled PII/bank/pin text rode the diagnostic face
    # (ledger check L): 信用分 750 / magic_link-<v> /
    # pin code 1234 beside the note/OCR faces that already
    # refused them; judgement delegates to the mascot
    # labelled authority, prose (token count 5) keeps.
    if _unsafe_text(text, multiline=True) \
            or _secret_shaped(text) \
            or _mascot_labelled_bad(text):
        return None
    if len(value) > MAX_LEDGER_REASON_CHARS:
        return text + "…[truncated]"
    return value


_DETAIL_SENSITIVE_KEYS = frozenset({
    "apikey", "api_key", "password", "passwd", "secret",
    "token", "access_token", "refresh_token", "credential",
    "credentials", "private_key", "authorization"})


def _judged_detail(value: Any) -> Optional[dict]:
    """Bounded plain copy of a detail dict, else None.

    Before (ledger check E): the caller's dict was aliased
    whole -- secret keys/values, sensitive key names,
    giant ints and unbounded breadth/depth rode the
    ledger and its presentation.
    """
    if type(value) is not dict:
        return None
    budget = [10000, MAX_LEDGER_DETAIL_CHARS]

    def walk(node: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            raise ValueError
        kind = type(node)
        if node is None or kind is bool:
            return node
        if kind is int:
            if abs(node) >= 10 ** 64:
                raise ValueError
            return node
        if kind is float:
            if node != node or node in (
                    float("inf"), float("-inf")):
                raise ValueError
            return node + 0.0  # -0.0 normalizes
        if kind is str:
            budget[1] -= len(node)
            # Bare email is an identity value, not a secret
            # (ledger check L; principal-check-o keep):
            # author=alice@example.com refused the whole
            # detail while params faces keep it.  Labelled
            # PII/bank/pin values rode beside it; judgement
            # delegates to the mascot labelled authority.
            if budget[1] < 0 or _unsafe_text(
                    node, multiline=True) \
                    or (not _bare_email(node.strip())
                        and _secret_shaped(node)) \
                    or _mascot_labelled_bad(node):
                raise ValueError
            return node
        if kind in (list, tuple):
            if len(node) > 10000:
                raise ValueError
            return [walk(item, depth + 1) for item in node]
        if kind is dict:
            if len(node) > 10000:
                raise ValueError
            out = {}
            seen_folded = set()
            for key, item in node.items():
                if type(key) is not str or len(key) > 256:
                    raise ValueError
                from .principal_names import shadow_fold_text
                folded = shadow_fold_text(
                    unicodedata.normalize("NFKC", key).strip())
                canon = unicodedata.normalize(
                    "NFKC", key).strip()
                # Separator/suffix sensitive variants are the
                # same sensitive key (ledger check H):
                # api.key / pass-word / token_value / secret2
                # rode beside the judged spellings.  Legit
                # neighbours (token_count, secretary) keep.
                squashed = re.sub(r"[._\- ]", "", folded)
                sensitive = squashed in {
                    re.sub(r"[._\- ]", "", name)
                    for name in _DETAIL_SENSITIVE_KEYS} or re.fullmatch(
                    r"(?:apikey|password|passwd|secret|token|"
                    r"accesstoken|refreshtoken|credential|"
                    r"credentials|privatekey|"
                    r"authorization)(?:value|v\d+|\d+)?",
                    squashed) is not None
                # Synonym-secret / PII keys are the same
                # sensitive key (expense check H):
                # magic_link / invite_code / passw0rd /
                # voter_id / credit_score rode the detail
                # beside the judged spellings.  Judgement
                # delegates to the privacy/redaction
                # authorities; display neighbours (name,
                # author, token_count) keep.
                from .privacy_value import _is_plaintext_field
                from .redaction import _is_pii_key
                from .retention_value import shadow_word
                if canon not in ("name", "username", "author",
                                 "token_count", "note") and (
                        _is_plaintext_field(canon)
                        or _is_plaintext_field(folded)
                        or _is_pii_key(canon)):
                    sensitive = True
                # Bank/pin/ssh keys are the same sensitive
                # key (ledger check L): pin_code /
                # bank_account / ssh_key / access_key_id
                # rode the detail while mascot payload
                # already dropped them; judgement delegates
                # to the mascot secret-key authority, display
                # neighbours (name/author/token_count/
                # country_code) keep.
                from .mascot_value import _secret_key
                if canon not in ("name", "username", "author",
                                 "token_count", "note",
                                 "country_code") \
                        and _secret_key(canon, item):
                    sensitive = True
                # Shadow duplicate keys (case/homoglyph/
                # fullwidth/leet) are one field, never two
                # (expense check H: 4uthor beside author).
                shadow = shadow_word(canon)
                shadow_i = shadow_word(canon.replace("1", "i"))
                if not canon or _unsafe_text(canon) \
                        or _secret_shaped(canon) \
                        or sensitive \
                        or canon in out \
                        or folded in seen_folded \
                        or shadow in seen_folded \
                        or shadow_i in seen_folded:
                    raise ValueError
                seen_folded.add(folded)
                seen_folded.add(shadow)
                seen_folded.add(shadow_i)
                budget[1] -= len(canon)
                if budget[1] < 0:
                    raise ValueError
                out[canon] = walk(item, depth + 1)
            return out
        raise ValueError

    try:
        return walk(value, 0)
    except (ValueError, RecursionError):
        return None


def ledger_detail_or_none(value: Any) -> Optional[dict]:
    """Detail payload: a judged dict (or None), else None."""
    if value is None:
        return {}
    return _judged_detail(value)


def stored_detail_or_empty(value: Any) -> dict:
    """Read face: stored detail judged, tampered reads {}."""
    judged = _judged_detail(value)
    return judged if judged is not None else {}


#: Stored text presentation bound (selfmod diff ceiling).
MAX_STORED_TEXT_CHARS = 5000000


def stored_text_or_empty(value: Any) -> str:
    if type(value) is not str \
            or len(value) > MAX_STORED_TEXT_CHARS:
        return ""
    # Labelled PII/bank/pin stored text read back whole
    # (ledger check L); mascot labelled judgement, prose
    # keeps.
    if _unsafe_text(value, multiline=True) \
            or _secret_shaped(value) \
            or _mascot_labelled_bad(value):
        return ""
    return value


def stored_text_or_none(value: Any) -> Optional[str]:
    text = stored_text_or_empty(value)
    return text if text else None


# -- Ledger check C (2026-12-27): economy batch ledger faces
# (ledger_report / estimate_costs).  Bare-string rows were
# iterated per character, short rows crashed IndexError,
# unhashable/container model identities crashed or rode into
# the report as keys, and a tampered core verdict (identity
# out of range, unknown="false", container cost/status)
# crashed or rode through.  Same rule: judge shape here,
# refuse garbage before any IPC, fail closed on verdicts.

MAX_LEDGER_MODEL_CHARS = 256
MAX_LEDGER_BATCH_ROWS = 100000
LEDGER_PRICING_STATUSES = ("priced", "unknown")


def ledger_model_or_none(value: Any) -> Optional[str]:
    """Model identity: single-line bounded text, else None."""
    return _clean_text(value, MAX_LEDGER_MODEL_CHARS)


def ledger_batch_rows_or_none(value: Any) -> Optional[list]:
    """Batch ledger rows normalized to 5-tuples, else None.

    Rows are (model, tokens_in, tokens_out[, cache_read,
    cache_write]).  A bare string/dict/None is not rows
    (iterating it priced characters/keys); a short or
    over-long row and a garbage model refuse the batch
    whole -- pricing half a ledger silently is worse.
    Token values keep their typed-fact judgement in the
    core adapter; only row/model shape judges here.
    """
    if type(value) not in (list, tuple) and type(
            value).__name__ not in (
            "generator", "list_iterator", "tuple_iterator"):
        return None
    rows = list(itertools.islice(
        value, MAX_LEDGER_BATCH_ROWS + 1))
    if len(rows) > MAX_LEDGER_BATCH_ROWS:
        return None
    normalized = []
    for row in rows:
        if type(row) not in (list, tuple) \
                or not 3 <= len(row) <= 5:
            return None
        model = ledger_model_or_none(row[0])
        if model is None:
            return None
        normalized.append((
            model, row[1], row[2],
            row[3] if len(row) > 3 else 0,
            row[4] if len(row) > 4 else 0,
        ))
    return normalized


def ledger_count_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 0, MAX_LEDGER_BATCH_ROWS, None)


_ROUND6_TEXT = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?\Z")


def ledger_money_or_none(value: Any) -> Optional[float]:
    """Verdict money: finite non-negative number, else None.

    The TS billing core returns round6 money as a canonical
    decimal string (``"0.5"``), never a JSON number; that
    exact form is accepted, other strings (``nan``/``inf``/
    exponent/underscore/space forms) still refuse.
    """
    if type(value) is str:
        if len(value) > 64:
            return None
        text = unicodedata.normalize("NFKC", value)
        if not _ROUND6_TEXT.match(text):
            return None
        value = float(text)
    if type(value) is int:
        if abs(value) >= 10 ** 64:
            return None
    elif type(value) is not float:
        return None
    amount = float(value)
    if amount != amount or amount in (float("inf"), float("-inf")):
        return None
    return amount + 0.0 if amount >= 0 else None


def ledger_pricing_status_or_none(value: Any) -> Optional[str]:
    return _vocab_or_none(value, LEDGER_PRICING_STATUSES)


# -- Ledger check D (2026-12-27): ops usage-ledger drilldown
# adapter + verdict backfill.  The TS core judges which rows
# are kept; this authority judges only the Python-side shape
# crossing to/from it.  Before: a tampered verdict index -1
# wrapped to another row, count 999 / duplicate indices /
# a total that did not reconcile rode through, a container
# error crashed unhashable and a secret error string echoed,
# a container actor matched a filter equal to its repr,
# secret container fields rode the output and the filters
# echo, evil __bool__/__int__ hooks ran, a 100k-digit token
# int crossed IPC whole, and bare-string/dict rows were
# iterated per character/key with no row bound.

MAX_DRILL_TEXT_CHARS = 1024
#: Token/limit decimal magnitude bound (digits).
MAX_DRILL_DECIMAL_DIGITS = 64
DRILL_ERROR_NAMES = ("ValueError", "TypeError",
                     "OverflowError", "AttributeError")
_DRILL_TEXT_FIELDS = frozenset({
    "actor", "model", "key_id", "session_id",
    "correlation_id", "route_grade", "created_at",
    "pricing_status"})
_DRILL_DECIMAL = re.compile(r"-?(?:0|[1-9]\d*)\Z")


def drill_truthy(value: Any) -> bool:
    """Truthiness without running object hooks.

    Exact scalars/containers keep Python truthiness; any
    other object reads truthy (the default) and its
    ``__bool__``/``__len__`` never runs.
    """
    kind = type(value)
    if value is None or value is False:
        return False
    if value is True:
        return True
    if kind in (int, float, complex):
        return value != 0
    if kind in (str, bytes, list, tuple, dict, set,
                frozenset):
        return len(value) > 0
    return True


def drill_text_or_none(value: Any) -> Optional[str]:
    """Exact bounded text (empty allowed), else None.

    Subclasses are refused: their hooks never run and a
    container identity can never match its repr filter.
    """
    if type(value) is not str or len(value) > MAX_DRILL_TEXT_CHARS:
        return None
    if not value.strip():
        return value if not _unsafe_text(
            value.replace("\t", "")) else None
    if value[:1] in ("\t", "\r") and value[1:2] in tuple("=+-@"):
        # CSV formula cell: keep verbatim so csv_guard can
        # neutralise it; identity cleaning ate the tab and the
        # cell exported empty (export-check-d).
        rest = value[1:]
        if not _unsafe_text(rest) and not _secret_shaped(rest):
            return value
        return None
    return _clean_text(value, MAX_DRILL_TEXT_CHARS)


def drill_rows_or_none(value: Any) -> Optional[list]:
    """Drilldown rows: exact list/tuple within bound.

    A bare string/dict is not rows (iterating it judged
    characters/keys); generator sources are outside the
    typed surface per the TS core contract.
    """
    if type(value) not in (list, tuple):
        return None
    if len(value) > MAX_LEDGER_BATCH_ROWS:
        return None
    return list(value)


def drill_int_fact(value: Any) -> dict:
    """int(value) outcome fact, exact types only, bounded.

    Evil ``__int__`` never runs (reads TypeError, as a
    container did); a huge int reads OverflowError instead
    of crossing IPC as a 100k-digit decimal.
    """
    truthy = drill_truthy(value)
    kind = type(value)
    converted = None
    error = None
    if kind is bool:
        converted = int(value)
    elif kind is int:
        if abs(value) >= 10 ** MAX_DRILL_DECIMAL_DIGITS:
            error = "OverflowError"
        else:
            converted = value
    elif kind is float:
        try:
            converted = int(value)
        except (OverflowError, ValueError) as exc:
            error = type(exc).__name__
    elif kind in (str, bytes) and len(value) <= 64:
        # Canonical decimal spelling only (ledger check H):
        # fullwidth/underscore/space/leading-zero forms are
        # shadow spellings Python int() silently accepted
        # while the TS core reads them garbage.
        text = value.decode("ascii", "replace") \
            if kind is bytes else value
        if _DRILL_DECIMAL.match(text):
            converted = int(text)
        else:
            error = "ValueError"
    elif kind in (str, bytes):
        error = "OverflowError"
    else:
        error = "TypeError"
    return {"truthy": truthy,
            "value": None if error else str(converted),
            "error": error}


def drill_field_or_none(field: str, value: Any) -> Any:
    """Output field cleaned: garbage reads None, never rides.

    Text fields keep exact bounded text; token/cost fields
    keep exact finite numbers or bounded numeric text.
    """
    if type(field) is not str:
        return None
    if field in _DRILL_TEXT_FIELDS:
        return drill_text_or_none(value)
    kind = type(value)
    if kind is int and abs(value) < 10 ** MAX_DRILL_DECIMAL_DIGITS:
        return value
    if kind is float and value == value \
            and value not in (float("inf"), float("-inf")):
        return value + 0.0
    if kind is str and len(value) <= 64 \
            and _ROUND6_TEXT.match(value):
        # Canonical numeric text only (ledger check H):
        # garbage/shadow spellings (banana, 1_000, fullwidth,
        # +5, padded) rode the token/cost output face.
        return "0" if value in ("-0", "-0.0") else value
    return None


def drill_verdict_or_none(value: Any, row_count: int) -> Optional[dict]:
    """TS drilldown verdict judged before refill, else None.

    Exact TS shape only: an error verdict is exactly
    ``{"error": <known name>}``; a success verdict's items
    are strictly increasing in-range indices whose decimal
    totals reconcile with count and total_tokens.  Garbage
    (index -1 wrap, count 999, duplicate, secret extra key)
    refuses whole -- no row is fabricated or swapped.
    """
    if type(value) is not dict:
        return None
    if set(value) == {"error"}:
        error = value["error"]
        if error in DRILL_ERROR_NAMES:
            return {"error": error}
        return None
    if set(value) != {"items", "count", "total_tokens",
                      "error"} or value["error"] is not None:
        return None
    items = value["items"]
    if type(items) is not list or len(items) > row_count:
        return None
    if type(value["count"]) is not int \
            or value["count"] != len(items):
        return None
    judged_items = []
    total = 0
    previous = -1
    for item in items:
        if type(item) is not dict \
                or set(item) != {"index", "total_tokens"}:
            return None
        index = ledger_index_or_none(item["index"], row_count)
        if index is None or index <= previous:
            return None
        previous = index
        text = item["total_tokens"]
        if type(text) is not str or len(text) > 70 \
                or not _DRILL_DECIMAL.match(text):
            return None
        amount = int(text)
        total += amount
        judged_items.append(
            {"index": index, "total_tokens": amount})
    total_text = value["total_tokens"]
    if type(total_text) is not str or len(total_text) > 76 \
            or not _DRILL_DECIMAL.match(total_text) \
            or int(total_text) != total:
        return None
    return {"items": judged_items, "count": len(items),
            "total_tokens": total, "error": None}
