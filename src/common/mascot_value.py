"""Mascot (avatar-state) value judgement: single authority.

Mascot-check 2026-12-26. The 13-state engine, its persistence
journal/snapshot, the presentation adapter and the snapshot API
all judge ids / epochs / seqs / detail text / collaborators /
payloads here; no surface keeps a second copy of these bounds.

Rules: ids are single-line bounded strings (never ``str()``-ified
reprs); epochs are finite non-bool numbers inside the datetime
range; seqs are true ints inside SQLite INTEGER range; detail
text is string-only and capped (non-strings read empty, never
repr); collaborators keep only valid ids, deduped and capped;
payloads must be JSON-native bounded mappings so the journal can
always persist them.
"""

from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import math
import re
import unicodedata
from typing import Any
from .policy_value import canonical_text
from .distill_value import bare_email_text as _bare_email
from src.common.policy_value import int_in_range_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import DASH_UNDERSCORE_MARKS
from src.common.policy_value import NEWLINE_TAB_CHARS
from src.common.policy_value import SHADOW_IL_VARIANTS
judged_avatar_method = _failure_method_or_none

__all__ = [
    "MAX_ID_CHARS",
    "MAX_DETAIL_CHARS",
    "MAX_COLLABORATORS",
    "mascot_id_or_none",
    "mascot_event_type_or_none",
    "epoch_or_none",
    "past_epoch_or_none",
    "seq_or_none",
    "next_seq_or_none",
    "detail_text",
    "collaborators_or_empty",
    "payload_or_none",
    "detail_or_empty",
    "activity_or_none",
    "persist_path_or_none",
    "applied_flag",
    "seen_ids_or_empty",
    "meta_seq_or_none",
    "presentation_verdict_or_none",
    "judged_avatar_space",
    "judged_avatar_method",
    "judged_avatar_params",
    "avatar_error_parts",
]

MAX_ID_CHARS = 200
MAX_DETAIL_CHARS = 2000
MAX_COLLABORATORS = 50
_MAX_EPOCH = 253402300799.0  # 9999-12-31T23:59:59Z
_MAX_SEQ = 2**63 - 1
_MAX_PAYLOAD_KEYS = 100
_MAX_PAYLOAD_ITEMS = 100
_MAX_PAYLOAD_DEPTH = 5
_MAX_PAYLOAD_STR = 10000


_INVISIBLE = frozenset(
    "\u00ad\u034f\u061c\u180e\ufe0e\ufe0f")


def _is_invisible(ch: str) -> bool:
    # Variation selectors (FE00-FE0F, E0100-E01EF) and tag
    # characters split one visual identity into shadow ids
    # (mascot-check-b); FE0E/FE0F alone were judged before.
    # Noncharacters are not for interchange and rode ids/text
    # verbatim (avatar-check-d, profile-check-d parity).
    code = ord(ch)
    return (ch in _INVISIBLE or 0xFE00 <= code <= 0xFE0F
            or 0xE0100 <= code <= 0xE01EF
            or 0xE0000 <= code <= 0xE007F
            or 0xFDD0 <= code <= 0xFDEF
            or code & 0xFFFE == 0xFFFE)


_canonical = canonical_text


def _has_visible(text: str) -> bool:
    """Only combining marks / joiners is an invisible identity."""
    return any(
        unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES
        and ch not in JOINER_CHARS
        and not _is_invisible(ch)
        for ch in text)


# Invisible fillers with visible categories (braille blank,
# Hangul fillers, object replacement): pure-filler or
# filler-suffixed spellings are shadow identities/text
# (avatar-check-e, principal-check-h shape).
_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _has_substance(text: str) -> bool:
    """Letters/digits/ideographs/symbols are substance; pure
    punctuation/marks/fillers are no identity or detail."""
    return any(
        unicodedata.category(ch)[0] in "LN"
        or unicodedata.category(ch) == "So"
        for ch in text)


def _homoglyph_shadow(text: str) -> bool:
    """Cyrillic/Greek lookalike spelling of a Latin identity:
    judgement folds via the one shadow authority
    (principal_names.shadow_fold_text, oauth-check-d shape)."""
    from src.common.principal_names import shadow_fold_text
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")).casefold()
    return shadow_fold_text(text) != demarked


def _has_control(text: str) -> bool:
    # ZWJ/ZWNJ stay legal (emoji sequences); other format/control
    # characters (incl. bidi overrides, soft hyphen, CGJ, ALM,
    # variation selectors) do not ride into ids/text.
    return any(
        ch not in JOINER_CHARS
        and (_is_invisible(ch)
             or unicodedata.category(ch)
             in UNSAFE_TEXT_CATEGORIES)
        for ch in text)


def _shadow_glyph(text: str) -> bool:
    """PUA/unassigned/enclosing glyphs and a leading combining
    mark are invisible shadow padding (f; principal parity)."""
    stripped = text.lstrip()
    if stripped and unicodedata.category(stripped[0]) in NONSPACING_ENCLOSING_MARK_CATEGORIES:
        return True
    return any(
        unicodedata.category(ch) in UNASSIGNED_PRIVATE_MARK_CATEGORIES
        or "\u20d0" <= ch <= "\u20f0"
        for ch in text)


def _encoded_shadow(text: str) -> bool:
    """Percent-encoded separator/namespace spelling (f):
    ``alice%3aads`` / ``%2e%2e%2falice`` / double-encoded
    forms are the decoded identity beside the bare one;
    a bare percent (``100% coverage``) keeps."""
    decoded = text
    for _ in range(3):
        nxt = re.sub(
            r"%([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
        if nxt == decoded:
            break
        decoded = nxt
    if decoded == text:
        return False
    # Encoded-word shadow (e): alice%5fbob / %61lice / alice%20bob
    # decode to a word/space identity beside the bare one
    # (grant-check-k parity); a bare percent with no hex pair
    # (``100%``) keeps.
    if re.search(r"%[0-9a-fA-F]{2}", text):
        return True
    if any(ch in decoded for ch in "/\\:\x00"):
        return True
    from src.common.principal_names import (
        reserved_principal_identity)
    return reserved_principal_identity(decoded) \
        or decoded.strip() in DOT_SEGMENTS


def _colon_shadow(text: str) -> bool:
    """ADS/device-stream colon spellings (f): edge/double
    colon, ``::$DATA`` and colon-space are a second identity;
    ``llama3:8b`` / ``read:docs`` keep (consent parity)."""
    if (text.startswith(":") or text.endswith(":")
            or "::" in text or ": " in text or " :" in text):
        return True
    from src.common.path_value import _windows_alias_stem
    return ":" in text and _windows_alias_stem(
        text.split(":", 1)[0])


def _nonascii_fold_variants(text: str) -> list[str]:
    """Non-ASCII separator folds (g): a CJK/emoji/currency run
    between ASCII halves split a secret/label/namespace the
    ASCII spelling already refused (consent-check-l parity).
    Whole-run and last-char folds keep a CJK PII label intact
    (label + separator + number)."""
    if text.isascii():
        return []
    variants = []
    for fold in ("", " ", "_", ":"):
        variants.append(re.sub(r"[^\x00-\x7f]+", fold, text))
        variants.append(re.sub(
            r"([^\x00-\x7f])[^\x00-\x7f](?=[\x00-\x7f])",
            r"\1" + fold, text))
    return [v for v in dict.fromkeys(variants) if v != text]


# Synonym namespace stems (h/i, metric-check-d): attribution /
# org-form / tenant / workspace stems and their CJK spellings
# pose beside the bare identity (tenant:alice / 租户:alice
# beside alice) while account:/actor: already refused.  One
# authority: member/metrics faces delegate here, no copy.
_SYNONYM_NAMESPACE_STEMS = frozenset((
    "account", "person", "identity", "contact",
    "operator", "sender", "author", "creator",
    "approver", "reviewer", "manager", "leader",
    "staff", "worker", "actor", "delegate", "proxy",
    "representative", "nominee", "trustee", "shareholder",
    "founder", "director", "controller", "proprietor",
    "stakeholder", "association", "society", "union",
    "guild", "chamber", "federation", "confederation",
    "alliance", "coalition", "consortium", "syndicate",
    "cartel", "trust", "foundation", "charity",
    "nonprofit", "cooperative", "collective",
    "institution", "agency", "bureau", "ministry",
    "authority", "government",
    "org", "workspace", "department", "project",
    "customer", "client", "vendor", "supplier",
    "tenant", "tenancy", "lessee", "renter", "occupant",
    "resident", "subtenant", "cotenant", "multitenant",
    "lease", "lessor", "landlord", "organisation",
    "organization", "division", "unit", "crew", "squad",
    "chapter", "branch", "office",
    "租户", "空间", "公司", "工作空间", "组织", "账户",
    "所有者", "主人", "成员", "员工", "企业", "团队",
    "部门", "项目", "客户"))


def _synonym_namespace_refused(text: str) -> bool:
    """Synonym namespace identity (h, member-check-l): account:/
    person:/identity:/contact:/operator:/sender:/author:/
    creator:/approver:/reviewer:/manager:/leader:/staff:/
    worker:alice, the non-ASCII separator spelling and the
    leet stem (4ccount:alice) pose beside the bare identity
    (owner-check-p synonym list; read:docs/llama3:8b keep,
    dotted kernel names untouched).  One authority: the
    member face delegates here instead of copying the stems.
    """
    synonym_stems = _SYNONYM_NAMESPACE_STEMS
    from src.common.retention_value import _LEET_WORD
    # ci49: fold variants fabricate a colon out of a CJK
    # possessive (``成员的Bot`` -> ``成员:Bot``); a Chinese
    # display name is not a namespace identity.  Folds only
    # judge when an ASCII stem precedes the non-ASCII
    # separator (``human<sep>alice``); an explicit colon
    # (``成员:alice``) still judges via the text itself.
    variants = _nonascii_fold_variants(text) \
        if text[:1].isascii() else []
    for candidate in [text, *variants]:
        head = candidate.split(":", 1)[0] if ":" in candidate \
            else ""
        head = head.strip("[]()\u00ab\u00bb").casefold()
        if head in synonym_stems:
            return True
        # Leet stem respells the same namespace head; 1 folds
        # to l in the retention table and to i beside it.
        folded = head.translate(_LEET_WORD)
        if folded in synonym_stems or \
                folded.replace("l", "i", 1) in synonym_stems:
            return True
    return False


def _secret_shaped(text: str) -> bool:
    # Bare email is an identity, not a credential (h;
    # principal-check-o keep list, profile/vault parity).
    # Text faces judge labelled PII separately.
    if _bare_email(text.strip()):
        return False
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # Non-ASCII separator split secret / labelled PII (g):
    # sk-<CJK>token, magic<CJK>link, CJK label<CJK>number rode
    # detail/payload; folded spellings delegate to the session
    # secret and redaction PII authorities.  Benign CJK prose
    # and cafe spellings fold to no secret/PII and keep.
    if not text.isascii():
        from src.common.redaction import pii_violations
        for variant in _nonascii_fold_variants(text):
            if secret_shaped_text(variant) \
                    or pii_violations(variant):
                return True
    # Variant-separator synonym secret (h): magic\u2022link /
    # invite\u2044code <value> rode detail/payload while the
    # spaced spelling already refused.
    if any(ch in text for ch in
           "\u2022\u2044\u29f5\u2982\u2e31\u0589\u0964\u2237"):
        for fold in (" ", "_", "-"):
            variant = re.sub(
                "[\u2022\u2044\u29f5\u2982\u2e31\u0589"
                "\u0964\u2237]+", fold, text)
            if secret_shaped_text(variant):
                return True
    # Encoded secret is the same secret (avatar-check-g):
    # percent/entity/escape spellings rode detail/id/payload
    # while profile-check-f already refused them; decoding
    # delegates to the protocol authority, no second decoder.
    candidates = [text]
    if any(ch in text for ch in "&%\\"):
        from src.common.protocol_value import decoded_identity_text
        decoded = decoded_identity_text(text)
        if decoded != text:
            if secret_shaped_text(decoded):
                return True
            candidates.append(decoded)
    if "&" in text:
        # Legacy entity separator glued to the token
        # (sk&hyphen<tok>) decodes to no plain secret either.
        for variant in (
                re.sub(r"&(?:hyphen|dash|minus|lowbar|sol|colon"
                       r"|period|comma|amp|lt|gt|quot|apos|nbsp"
                       r"|copy|reg|trade|hellip|mdash|ndash);?",
                       "-", text),
                re.sub(r"&(?:hyphen|dash|minus|lowbar|sol|colon"
                       r"|period|comma|amp|lt|gt|quot|apos|nbsp"
                       r"|copy|reg|trade|hellip|mdash|ndash);?",
                       "", text)):
            if variant != text and secret_shaped_text(variant):
                return True
    return any(_separator_split_secret(candidate)
               for candidate in candidates)


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_LABELLED_BAD_DIRECT_NEGATIVE_CACHE: set = set()


def _labelled_bad_text_direct(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _LABELLED_BAD_DIRECT_NEGATIVE_CACHE:
            return False
        result = _labelled_bad_text_direct_scan(text)
        if not result:
            if len(_LABELLED_BAD_DIRECT_NEGATIVE_CACHE) >= 8192:
                _LABELLED_BAD_DIRECT_NEGATIVE_CACHE.clear()
            _LABELLED_BAD_DIRECT_NEGATIVE_CACHE.add(text)
        return result
    return _labelled_bad_text_direct_scan(text)


def _labelled_bad_text_direct_scan(text: str) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text (i):
    ``身份证号-<number>`` / ``magic_link-<value>`` / ``信用分 750``
    / ``passw0rd`` rode id/event/detail/payload/persist beside
    the profile/department/tag faces that already refused
    them; judgement delegates to the profile authority, bare
    topic/prose and bare email keep."""
    # Bank/pin labelled shapes (h): bank_account-<digits> /
    # account_number / national_id / id_number rode id/persist
    # and ``pin code 1234`` rode detail while pin: already
    # refused; pin count / bank account explained prose keeps.
    # ci-cluster-shard23: short alpha labelled values
    # (invite_code-abcdef / ssh_key-abcdef) rode exam text
    # while digit/long values already refused; the label
    # must start a token and carry a joined value, bare
    # topic/prose (invite_code? / ssh_key explained) keeps.
    if re.search(
            r"(?i)(?:^|[\s/])(?:magic[._\-]?link"
            r"|invite[._\-]?code|reset[._\-]?code"
            r"|ssh[._\-]?key|access[._\-]?key[._\-]?id"
            r"|pin[._\-]?code)[-_.][A-Za-z0-9]{4,}", text):
        return True
    # Spaced squashed label + digit-bearing value
    # (whatsapp-check): ``magiclink abc123xyz`` rode outbound
    # beside the joined spelling; prose tails (``magic link
    # expired``) keep via the digit requirement.
    if re.search(
            r"(?i)(?:^|[\s/])(?:magic[._\-]?link"
            r"|invite[._\-]?code|reset[._\-]?code)"
            r"\s+(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{4,}", text):
        return True
    # ci-cluster-shard27: identity labels with all-alpha
    # values (voter id: ABCDEFGH / passport/ABCDEFG) rode
    # preview/label while digit values already refused; an
    # explicit colon/equals or slash identity label carrying
    # a 6+ letter value is the same labelled PII.  Prose
    # (voter id explained / passport photo / passport: photo)
    # and topic paths (docs/passport/guide.md) keep.
    if re.search(
            r"(?i)(?:^|[\s\-_])(?:voter[ _\-]?id|passport"
            r"|national[ _\-]?id|id[ _\-]?number)"
            r"\s*[:=]\s*[A-Za-z]{6,}", text) \
            or re.search(
                r"(?i)(?:^|[\s\-_])(?:voter|passport)"
                r"/[A-Za-z]{6,}(?:$|[\s\-_])", text):
        return True
    if re.search(
            r"(?i)(?:^|[\s\-_])(?:bank[ _\-]?account(?:[ _\-]?number)?"
            r"|account[ _\-]?number|national[ _\-]?id"
            r"|id[ _\-]?number|pin[ _\-]?code)"
            r"[\s\-_:]+[^\s]*\d", text) \
            or re.search(r"(?i)\bpin\s+(?:code\s+)?(?:is\s+)?\d",
                         text):
        return True
    # Squashed labelled secret/PII (i, company-check-h
    # filename parity): magiclink<value> / taxid<digits> /
    # sshkey<value> / accesskeyid<value> / invitecode<value>
    # / resetcode<value> rode detail/id/persist while the
    # separated magic_link/tax_id spellings already refused;
    # a bare label with no value and glued non-labels
    # (score750 / note abc123xyz) keep.
    squashed = re.sub(r"[-_]+", "", text).casefold() \
        if " " not in text else ""
    for label in ("magiclink", "invitecode", "resetcode",
                  "taxid", "sshkey", "accesskeyid"):
        if squashed.startswith(label) \
                and len(squashed) > len(label):
            rest = squashed[len(label):]
            if any(ch.isdigit() for ch in rest) \
                    or len(rest) >= 12:
                return True
    from src.common.profile_value import _labelled_bad_text as judge
    if " " not in text:
        return judge(text)
    # Spaced prose keeps (h keep list): ``password manager
    # notes`` / ``token count 5`` are prose, not a labelled
    # value; spaced labelled PII (``信用分 750`` / ``credit
    # score 750`` / ``alarm code 1234``) still refuses via
    # the PII-key prefix, and colon/joined forms via the
    # redaction/retention authorities.
    # Space+glued labelled value (k): ``credit score750`` /
    # ``magic linkabc123xyz`` / ``pin code1234`` rode every
    # face while the hyphen/underscore/spaced-value spellings
    # already refused; a token gluing letters to digits
    # delegates the whole text to the profile authority.
    # Prose with no glued token (``token count 5`` /
    # ``password manager notes``) and glued non-labels
    # (``gpt-4 guide`` / ``note abc123xyz``) keep.
    if any(any(ch.isalpha() for ch in token)
           and any(ch.isdigit() for ch in token)
           for token in text.split()):
        if judge(text):
            return True
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key, pii_violations
    from src.common.retention_value import _joined_secret
    # Separator-folded copy fabricates bank-card digit runs
    # from ids (crypto-<digits>-1-<hex>, ci45): PII judges
    # the presented text, joined-secret judges copies.
    if pii_violations(text):
        return True
    for copy in {text, text.replace("-", " "),
                 text.replace("_", " ")}:
        if _joined_secret(copy):
            return True
    # ci55: "Apache License 2.0" / "GNU ... License v3" is a
    # license phrase, not a labelled secret value; strip the
    # version tail before token judgement (license key/value
    # shapes without a version tail still judge).
    _lic_tail = re.sub(
        r"(?i)(\blicen[cs]e)\s+v?\d+(?:\.\d+)*\s*(?:\([A-Za-z]+(?:\s+v?\d+(?:\.\d+)*)?\))?\s*$",
        r"\1", text)
    tokens = [t for t in re.split(r"[-_ ]+", _lic_tail) if t]
    # ci-cluster-shard20: single-word credential labels
    # (``secret abc123def456`` / ``token abc123def456``)
    # rode beside the joined/spaced PII labels already
    # refused; the prefix loop below requires ``_`` in the
    # prefix.  A digit-bearing value token right after the
    # label refuses; prose (``secret recipe`` / ``token
    # count 5`` / ``token authentication``) keeps.
    for i, token in enumerate(tokens[:-1]):
        if token.casefold().strip(":=") in ("secret", "token") \
                and any(ch.isdigit() for ch in tokens[i + 1]):
            return True
    for token in tokens:
        if _is_plaintext_field(token) and (
                "_" in token or "-" in token or "@" in token
                or any(a.isdigit() and b.isalpha()
                       for a, b in zip(token, token[1:]))) and (
                len([c for c in token if c.isdigit()]) >= 2
                or "@" in token
                or any(a.isdigit() and b.isalpha()
                       for a, b in zip(token, token[1:]))):
            return True
    # ci55: joining space-separated prose tokens with "_"
    # fabricated a pii prefix (``... field username <long
    # prose>`` -> ``..._username``), refusing the vault
    # approval detail and plain prose as labelled secrets.
    # A digit rest is a labelled value either way; an alpha
    # long rest only refuses when the prefix was originally
    # joined by [-_] and the rest is one value token.
    spans = [(m.group(), m.start(), m.end())
             for m in re.finditer(r"[^-_ ]+", text)]
    # Only two cut shapes can return True below: the value
    # token right after the prefix (allowing an is/was
    # connector) carries a digit, or the final cut leaves a
    # single joined alpha rest. Every other cut was pure
    # O(n^2) prefix/rest joining on long evidence text
    # (99k-char blob timed out at 300s, ci40266); candidate
    # cuts judge identically.

    def _value_has_digit(cut: int) -> bool:
        idx = cut
        while idx < len(tokens) and tokens[idx].casefold().strip(
                ":=") in ("is", "was"):
            idx += 1
        return idx < len(tokens) and any(
            ch.isdigit() for ch in tokens[idx])

    candidate_cuts = [
        cut for cut in range(1, len(tokens))
        if cut == len(tokens) - 1 or _value_has_digit(cut)]
    for cut in candidate_cuts:
        prefix = "_".join(tokens[:cut])
        rest = tokens[cut] if cut == len(tokens) - 1 else ""
        from src.common.profile_value import _name_only_topic_prefix
        if _name_only_topic_prefix(tokens[:cut]):
            continue
        if not (_is_pii_key(prefix) and "_" in prefix):
            continue
        # ci-cluster-shard19: a digit anywhere later in prose
        # fabricated a labelled value (``Bank account
        # explained, pin count is 3.``); the value must be
        # the token right after the label, allowing only an
        # ``is``/``was`` connector (``credit score is 750``
        # still refuses, prose words break the label).
        value_tokens = tokens[cut:]
        while value_tokens and value_tokens[0].casefold().strip(
                ":=") in ("is", "was"):
            value_tokens = value_tokens[1:]
        if value_tokens and any(
                ch.isdigit() for ch in value_tokens[0]):
            return True
        joined = cut >= 2 and len(spans) == len(tokens) and all(
            " " not in text[spans[i][2]:spans[i + 1][1]]
            for i in range(cut - 1))
        # ci55: separator-folded copies fabricate a joined
        # prefix before Chinese sentence prose; an alpha
        # labelled value is one token-shaped rest.
        if joined and len(tokens) - cut == 1 and len(rest) >= 12 \
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._~+/=-]*",
                                 rest):
            return True
    # Glued spaced labels (restore-check-m): ``credit
    # score750`` / ``magic link<value>`` / ``pin code1234``
    # / ``bank account<digits>`` rode display beside the
    # separated forms already refused and the profile face
    # that already split the glued value; split it here
    # with the same pii/labelled authorities, prose
    # (``token count 5`` / ``credit score explained``)
    # keeps.
    labelled = {
        "bank_account", "bank_account_number", "account_number",
        "national_id", "id_number", "ssh_key", "access_key_id",
        "pin_code", "magic_link", "invite_code", "reset_code",
        "credit_score"}
    if tokens:
        glued = re.fullmatch(r"(.+?)(\d+)", tokens[-1])
        if glued:
            prefix = "_".join(tokens[:-1] + [glued.group(1)])
            from src.common.profile_value import (
                _name_only_topic_prefix)
            if not _name_only_topic_prefix(
                    tokens[:-1] + [glued.group(1)]) and (
                    _is_pii_key(prefix)
                    or prefix.casefold() in labelled):
                return True
        squashed = "_".join(tokens).casefold()
        for label in labelled:
            if squashed.startswith(label) \
                    and len(squashed) > len(label):
                rest = squashed[len(label):].lstrip("-_")
                # ci55: multi-token alpha rest is prose
                # (``credit score explained in detail``),
                # not a labelled value; digit rest and a
                # single/glued value token still refuse.
                # ci-cluster-shard19: the digit must sit in
                # the value token right after the label
                # (``is`` connector allowed), not anywhere
                # later in prose (``bank account explained,
                # pin count is 3`` keeps).
                value_tokens = tokens[label.count("_") + 1:]
                while value_tokens and value_tokens[0].casefold(
                ).strip(":=") in ("is", "was"):
                    value_tokens = value_tokens[1:]
                digit_value = bool(value_tokens) and any(
                    ch.isdigit() for ch in value_tokens[0])
                if rest and (digit_value
                             or (len(rest) >= 12 and len(tokens)
                                 <= label.count("_") + 2)):
                    return True
    return False


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_LABELLED_BAD_NEGATIVE_CACHE: set = set()


def _labelled_bad_text(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _LABELLED_BAD_NEGATIVE_CACHE:
            return False
        result = _labelled_bad_text_scan(text)
        if not result:
            if len(_LABELLED_BAD_NEGATIVE_CACHE) >= 8192:
                _LABELLED_BAD_NEGATIVE_CACHE.clear()
            _LABELLED_BAD_NEGATIVE_CACHE.add(text)
        return result
    return _labelled_bad_text_scan(text)


def _labelled_bad_text_scan(text: str) -> bool:
    """Labelled text by direct or folded spelling (report-l).

    Dot/slash pin-is (``my.pin.is.1234``) and space-leet
    labels (``magic_1ink <value>`` / ``credit sc0re 750``)
    rode report text/title/cell beside the spaced spellings
    already refused.  Separator-folded and label-token
    leet-folded copies judge by the direct authority; the
    value token keeps its digits, prose (``version 1.2.3`` /
    ``docs/guide`` / ``token count 5``) keeps.
    """
    from src.common.profile_value import _bare_identifier_shape
    if _bare_identifier_shape(text):
        return False
    # ci55: license version tail is not a labelled value.
    text = re.sub(r"(?i)(\blicen[cs]e)\s+v?\d+(?:\.\d+)*\s*(?:\([A-Za-z]+(?:\s+v?\d+(?:\.\d+)*)?\))?\s*$",
                  r"\1", text)
    if _labelled_bad_text_direct(text):
        return True
    separated = re.sub(
        r"(?<=[A-Za-z])[/.]+(?=[A-Za-z0-9])", " ", text)
    copies = {separated}
    # Glued labelled value (agent-check-d): credit score750 /
    # pin code1234 rode beside the spaced spellings already
    # refused; a digit-glued copy judges by the direct
    # authority.  Spaced phrases only, so score750 / llama3
    # single tokens and token count prose keep.
    if " " in text:
        copies.add(re.sub(r"(?<=[A-Za-z])(\d)", r" \1", text))
        copies.add(re.sub(r"(?<=[A-Za-z])(\d)", r" \1",
                          separated))
    for base in (text, separated):
        for one in SHADOW_IL_VARIANTS:
            table = str.maketrans(
                {"0": "o", "1": one, "3": "e", "4": "a",
                 "5": "s", "7": "t"})
            # ci-cluster-shard19: leet folds only a digit
            # embedded before a letter (``magic_1ink`` /
            # ``sc0re``); a trailing numeric suffix is an
            # id number, and folding it fabricated a label
            # (``junk-7312`` -> ``junk-tel2``).
            copies.add(" ".join(
                token.translate(table)
                if any(ch.isdigit() and any(
                    later.isalpha() for later in token[i + 1:])
                    for i, ch in enumerate(token))
                else token
                for token in base.split(" ")))
    return any(copy != text
               and _labelled_bad_text_direct(copy)
               for copy in copies)


def _leet_reserved(text: str) -> bool:
    """Leet reserved placeholder (i): ``nu11`` / ``n0ne`` /
    ``undef1ned`` / ``gl0bal_legacy`` posed beside the bare
    reserved refusal; shadow word delegates to retention
    (1 folds l/i, profile-check-h shape)."""
    from src.common.principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES)
    from src.common.retention_value import shadow_word
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    return bool({shadow_word(text),
                 shadow_word(text.replace("1", "i"))} & reserved)


def _space_token_identity_refused(text: str) -> bool:
    """Space-token second identity (k): ``teacher
    account:alice`` / ``lead human<CJK>alice`` / ``team nu11``
    / ``lead alice\u2022bob`` posed beside the bare identity
    on id/event/detail/payload/persist while the whole-token
    spellings already refused (report/member/space parity).
    Only a token that is itself a namespace/leet-reserved/
    variant-separator identity refuses; prose tokens
    (``read:docs guide`` / ``Team: Alpha`` / ``modern
    \u2022 calm`` / plain ``null``) keep."""
    tokens = text.split()
    if len(tokens) < 2:
        return False
    from src.common.principal_names import (
        reserved_principal_identity)
    for token in tokens:
        if ":" in token and token.split(":", 1)[1].strip(
                "[](){}") and (
                _synonym_namespace_refused(token)
                or reserved_principal_identity(token)):
            return True
        # Leet reserved token only as a respelling (digit
        # present); the plain word is prose/a name.
        if any(ch.isdigit() for ch in token) \
                and _leet_reserved(token):
            return True
        if not token.isascii() and any(
                ":" in variant
                and variant.split(":", 1)[1].strip("[](){}")
                and (reserved_principal_identity(variant)
                     or _synonym_namespace_refused(variant))
                for variant in _nonascii_fold_variants(token)):
            return True
        if re.search(
                r"[^\W\d_][\u2022\u2044\u00b7\u0589\u0964"
                r"\u2237][^\W\d_]", token):
            return True
    return False


def _separator_split_secret(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    # Separator-split secret (``sk-|<token>``, ``sk-/<token>``)
    # compacts back to the plain secret; adjacent-token windows
    # keep the boundary.  Prescreened to secret fragments so
    # benign detail text stays linear (mascot-check-d).
    # Prescreen on the separator-compacted spelling too:
    # s_k-/s.k- carry no contiguous "sk" fragment (f).
    lowered = re.sub(r"[/|:;,._@#+=~%\u00b7\u2010-\u2015\u2212\s]+", "",
                     text.lower())
    if not any(fragment in lowered for fragment in (
            "sk", "ghp", "gho", "github", "akia", "aiza",
            "eyj", "xox", "bearer", "password", "passwd", "secret",
            "credential", "private", "api_key", "api-key",
            "apikey")):
        return False

    # Separator-split spellings (f): s_k-/sk@-/s.k-/ghp/. compact
    # or fold back to the plain secret; judgement delegates to
    # the session authority on every folded spelling.
    separators = ("/|:;,._@#+=~%\u00b7"
                  "\u2010\u2011\u2012\u2013\u2014\u2015\u2212")

    def variants_of(part: str):
        cleaned = "".join(
            ch for ch in part
            if not _is_invisible(ch)
            and unicodedata.category(ch) != "Mn")
        yield "".join(
            ch for ch in cleaned
            if not ch.isspace() and ch not in separators)
        for fold in DASH_UNDERSCORE_MARKS:
            yield re.sub(
                "[" + re.escape(separators) + r"\s]+", fold,
                cleaned)

    tokens = text.split()
    for start in range(len(tokens)):
        joined = ""
        for token in tokens[start:start + 4]:
            joined += token
            for variant in variants_of(joined):
                if variant != joined \
                        and secret_shaped_text(variant):
                    return True
    return any(
        variant != text and secret_shaped_text(variant)
        for variant in variants_of(text))


def _judged_cap(cap: Any) -> int | None:
    return int_in_range_or_none(cap, 1, 100000)


def mascot_id_or_none(value: Any, *, cap: int = MAX_ID_CHARS) -> str | None:
    """Agent/task/session/run id: bounded single line, never a
    reserved principal namespace spelling."""
    return _mascot_text_or_none(value, cap=cap, identity=True)


def mascot_event_type_or_none(
        value: Any, *, cap: int = MAX_ID_CHARS) -> str | None:
    """Event type: bounded single line, but NOT an identity.

    Legitimate engine event types are dotted namespaces that
    share stems with reserved principals (``session.open``,
    ``user.cancel``, ``agent.paused``, ``bot.status``); judging
    them as agent ids (ci37-mascot, CI 52351514520) rejected
    every such event, so locked/paused/listening states never
    transitioned.  All other bounds (control/shadow/secret/
    slash/trailing-dot) still apply exactly as for ids.
    """
    return _mascot_text_or_none(value, cap=cap, identity=False)


def _mascot_text_or_none(
        value: Any, *, cap: int, identity: bool) -> str | None:
    judged_cap = _judged_cap(cap)
    if type(value) is not str or judged_cap is None:
        return None
    if len(value) > judged_cap + 1024:
        return None
    # Single-line contract (e): newline/tab/control inside an
    # id folded to a space ("a\nb" -> "a b"), a shadow of the
    # spaced spelling; edge ASCII spaces still strip.
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           and ch not in JOINER_CHARS for ch in value):
        return None
    # NFKC identity (e): fullwidth/NFD spellings are the same
    # agent/avatar beside the canonical one (session parity);
    # Zs variants and space runs fold to one spelling.
    text = " ".join(_canonical(
        unicodedata.normalize("NFKC", value.strip())).split())
    if (not text or len(text) > judged_cap or _has_control(text)
            or not _has_substance(text)
            or any(ch in _FILLERS for ch in text)
            or _homoglyph_shadow(text)
            or _shadow_glyph(text)
            or _encoded_shadow(text)
            or _colon_shadow(text)
            or "/" in text or "\\" in text
            or text.endswith(".")
            or _secret_shaped(text)
            or _labelled_bad_text(text)):
        return None
    # Reserved/namespace spellings never pose as an
    # agent/avatar id (f): judgement delegates to the one
    # principal authority (agent:/bot:/space:/null/...),
    # Windows alias stems to the path authority (CON/nul/
    # COM1/con.txt beside the bare identity).
    # Entity/legacy/injection/edge spellings (g/f):
    # alice&ampbob / alice&copybob / alice;bob / .alice /
    # [alice] posed beside the bare identity, and rode event
    # types too because identity=False skipped the whole
    # block (f).  Shape delegates to principal, named
    # entities to grant; AT&T / 100% / star / llama3:8b and
    # dotted event types (session.open) keep.  Only the
    # reserved-namespace / Windows-alias half is identity-only.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.grant_value import _named_entity_shadow
    from src.common.principal_names import (
        identity_shape_refused, overlay_mark_refused)
    # Variant/overlay/wrapped identity (h): alice\u2022bob /
    # alice\u2044bob / a\u0336lice / \u00abalice\u00bb / alice\u2022
    # posed beside the bare identity on id/event/collaborator/
    # seen faces while catalog/principal faces refused them.
    if identity_shape_refused(text) \
            or _named_entity_shadow(text) \
            or _encoded_variant_refused(text) \
            or overlay_mark_refused(text) \
            or any(ch in text for ch in ";|<>?#,") \
            or ".." in text \
            or text[0] in ".-([{\u00ab\u2039\u300c\u300e\u3008\u300a\u3010\u3014\u3016" \
            or text[-1] in ")]}" + "\u00bb\u203a\u300d\u300f\u3009\u300b\u3011\u3015\u3017\u2022\u3002" \
            or _space_token_identity_refused(text):
        return None
    if identity:
        from src.common.path_value import _windows_alias_stem
        from src.common.principal_names import (
            reserved_principal_identity)
        if reserved_principal_identity(text) \
                or _leet_reserved(text) \
                or _windows_alias_stem(text):
            return None
        # Non-ASCII namespace separator (g): human<CJK>alice /
        # role<emoji>alice posed beside the bare identity;
        # alice<CJK>bob and pure-CJK names keep.
        if not text.isascii() and any(
                reserved_principal_identity(variant)
                for variant in _nonascii_fold_variants(text)
                if ":" in variant):
            return None
        # Synonym namespace identity (h): judgement delegates
        # to _synonym_namespace_refused, the one stem authority
        # the member face shares (member-check-l).
        if _synonym_namespace_refused(text):
            return None
    return text


def epoch_or_none(value: Any) -> float | None:
    """Finite epoch seconds inside the datetime range; bool is not
    an epoch and numeric strings are not coerced."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or number < 0 or number > _MAX_EPOCH:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0 (e)


def past_epoch_or_none(value: Any, now: Any,
                       skew: float = 300.0) -> float | None:
    """Epoch that is not in the future (clock-skew tolerance).

    A far-future event/updated_at/deadline pinned the mascot in
    completed forever and defeated prune (mascot-check-c)."""
    epoch = epoch_or_none(value)
    moment = epoch_or_none(now)
    # Skew itself is judged (e): nan/inf/huge skew pinned a
    # far-future epoch as past forever, a string skew crashed
    # the pure judge.  Garbage skew fails closed.
    if finite_number_or_none(skew) is None \
            or not 0 <= skew <= 86400:
        return None
    if epoch is None or moment is None or epoch > moment + skew:
        return None
    return epoch


def seq_or_none(value: Any) -> int | None:
    """True-int sequence inside SQLite INTEGER range, with one
    headroom value: _MAX_SEQ itself is the exhausted sentinel
    for next_seq, never an assignable event seq (assigning it
    overflowed next_seq past SQLite range and crashed emit)."""
    return int_in_range_or_none(value, 0, _MAX_SEQ - 1)


def next_seq_or_none(value: Any) -> int | None:
    """Next assignable seq: 1.._MAX_SEQ, where _MAX_SEQ reads
    exhausted (no seq left to assign) and must round-trip
    export/import/meta instead of reading back as 1 (reuse)."""
    return int_in_range_or_none(value, 1, _MAX_SEQ)


def detail_text(value: Any, *, cap: int = MAX_DETAIL_CHARS) -> str:
    """Waiting prompt / blocked reason / step text: string-only,
    capped; anything else reads empty (never a repr)."""
    judged_cap = _judged_cap(cap)
    if type(value) is not str or judged_cap is None:
        return ""
    window = value[:judged_cap + 1024]
    from src.common.redaction import pii_violations
    if pii_violations(window) \
            or _labelled_bad_text(window) \
            or _space_token_identity_refused(window) \
            or _shadow_glyph(window) or _secret_shaped(window) \
            or _has_control(
            window.replace("\n", "").replace("\t", "")):
        return ""
    text = _canonical("".join(
        ch for ch in window
        if ch in NEWLINE_TAB_CHARS
        or (not _is_invisible(ch)
            and unicodedata.category(ch)
            not in UNSAFE_TEXT_CATEGORIES)))
    if text.strip() and (not _has_substance(text)
                         or any(ch in _FILLERS for ch in text)):
        return ""
    return text[:judged_cap]


_CHEAP_INVALID_ID = re.compile(
    r"[;|<>?#,/\\\x00-\x1f\x7f-\x9f"
    r"\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5"
    r"\ue000-\uf8ff\ufe00-\ufe0f"
    r"\u2022\u2044\u29f5\u2982\u2e31\u0589\u0964\u2237"
    r"\u00ab\u00bb\u0332-\u0338\u033f]"
    r"|%[0-9a-fA-F]{2}|\.\."
    r"|&(?:[A-Za-z][A-Za-z0-9]+;|amp|copy|sol|lowbar|hyphen"
    r"|colon|period|comma|lt|gt|quot|apos|nbsp|reg|trade"
    r"|hellip|mdash|ndash|dash|minus)(?![A-Za-z])"
    r"|^\s*[.\-([{]|[])}]\s*$|\.\s*$"
    r"|(?:human|subject|login|agent|role|chief|bot|space"
    r"|session|user|guest|viewer|assistant|owner|member"
    r"|team)[^\x00-\x7f]"
    # Namespace-colon / leet-reserved / labelled-digit rows
    # (i): 10001 human:aliceN rows hid the real collaborator
    # and 200001 hid the seen id; every shape here is one
    # mascot_id_or_none already refuses.
    r"|^\s*(?:human|subject|login|agent|role|chief|bot|space"
    r"|session|user|guest|viewer|assistant|owner|member|team"
    r"|principal|company|system|admin|root|service|group"
    r"|employee|ceo|jarvis|device|account|person|identity"
    r"|contact|operator|sender|author|creator|approver"
    r"|reviewer|manager|leader|staff|worker)\s*:"
    r"|^\s*(?i:nu11|n0ne|undef1ned|gl0bal_legacy)\s*$"
    # Passport/bank labelled rows (h): 10001 passport-<digit>
    # rows hid the real collaborator, 200001 the seen id.
    # Space-token / tortoise-bracket / glued-label rows (k):
    # 10001 such rows hid the real collaborator/seen id;
    # every shape here is one mascot_id_or_none refuses.
    r"|\s(?:account|person|identity|contact|operator|sender"
    r"|author|creator|approver|reviewer|manager|leader|staff"
    r"|worker|human|agent|bot|space|session|user|owner"
    r"|member|team|principal|company|system|admin|employee"
    r"|device)\s*:"
    r"|\s(?i:nu11|n0ne|undef1ned|gl0bal_legacy)(?:\s|$)"
    # Wrapped / attribution-namespace / squashed-label rows
    # (i): 10001 【aliceN】 rows hid the real collaborator
    # (and each judged row was expensive); every shape here
    # is one mascot_id_or_none already refuses.
    r"|^\s*[\u3014\u3016\u3010\u300a\u300c\u300e\u3008]"
    r"|^\s*(?:actor|delegate|proxy|representative|nominee"
    r"|trustee|shareholder|founder|director|controller"
    r"|proprietor|stakeholder|association|society|union"
    r"|guild|chamber|federation|confederation|alliance"
    r"|coalition|consortium|syndicate|cartel|trust"
    r"|foundation|charity|nonprofit|cooperative|collective"
    r"|institution|agency|bureau|ministry|authority"
    r"|government)\s*:"
    r"|^(?:magiclink|invitecode|resetcode|taxid|sshkey"
    r"|accesskeyid)[^ ]*\d"
    r"|^(?:身份证号|取件码|信用分|magic_link|invite_code"
    r"|reset_code|voter[-_ ]id|credit[-_ ]score"
    r"|alarm[-_ ]code|passport|bank_account|account_number"
    r"|national_id|id_number|pin_code)[-_ ][^ ]*\d"
    r"|^(?:credit score|magic link|pin code)[^ ]*\d")


def _cheap_invalid_id(item: str) -> bool:
    # Garbage-prefix rows with a definitely-refused shape
    # (injection/entity/encoded/control/filler) never eat the
    # judged-candidate budget (f): 10001 "bad;N" rows hid the
    # real collaborator behind them.  Conservative: every
    # shape here is one mascot_id_or_none already refuses.
    return _CHEAP_INVALID_ID.search(item) is not None


def collaborators_or_empty(value: Any) -> list[str]:
    """Collaborator ids: a bare string is one id; only valid ids
    survive, deduped in order and capped."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    result: list[str] = []
    seen_folded: set[str] = set()
    # Prefix masking (e/g): garbage rows hid real
    # collaborators behind them (10000 empty rows in g);
    # cheap rows never eat the judged-candidate budget, the
    # output cap still bounds the result.
    candidates = 0
    for item in value[:1000000]:
        if type(item) is not str or not item.strip() \
                or len(item) > MAX_ID_CHARS + 1024 \
                or item.casefold() in seen_folded \
                or _cheap_invalid_id(item):
            continue
        candidates += 1
        if candidates > 10000:
            break
        judged = mascot_id_or_none(item)
        # Case-shadow duplicate (e): alice/ALICE are one
        # collaborator, not two load-bearing rows.
        if judged is not None \
                and judged.casefold() not in seen_folded:
            seen_folded.add(judged.casefold())
            result.append(judged)
            if len(result) >= MAX_COLLABORATORS:
                break
    return result


def _json_value_or_none(value: Any, depth: int,
                        budget: list[int] | None = None) -> Any:
    if budget is None:
        budget = [10000, 1000000]
    budget[0] -= 1
    if budget[0] < 0:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        # JS-unsafe int (f): 9007199254740993 rode the journal
        # and read back a different number in the sidecar.
        return value if abs(value) <= 2**53 - 1 else None
    if type(value) is float:
        # Bounded canonical float (e): 1e308 rode the journal,
        # -0.0 was a second spelling of 0.0.
        if not math.isfinite(value) or abs(value) > 1e15:
            return None
        return value + 0.0
    if type(value) is str:
        budget[1] -= len(value)
        if (budget[1] < 0 or len(value) > _MAX_PAYLOAD_STR
                or any(ch in _FILLERS for ch in value)
                or _shadow_glyph(value)
                or _has_control(
                    value.replace("\n", "").replace("\t", ""))
                or _secret_shaped(value)
                or _labelled_bad_text(value)
                or _space_token_identity_refused(value)):
            return None
        # Bare email value keeps (i; model-check-l params
        # parity): author=alice@example.com rejected the
        # whole payload while the id face kept it.  Labelled
        # email still judges as PII below.
        if _bare_email(value.strip()):
            return value
        from src.common.redaction import pii_violations
        if pii_violations(value):
            return None
        return value
    if depth >= _MAX_PAYLOAD_DEPTH:
        return None
    if type(value) in (list, tuple):
        if len(value) > _MAX_PAYLOAD_ITEMS:
            return None
        items = [_json_value_or_none(item, depth + 1, budget)
                 for item in value]
        # A rejected nested value rejects the payload rather than
        # silently rewriting the producer's event.
        if any(item is None and original is not None
               for item, original in zip(items, value)):
            return None
        return items
    if _plain_mapping(value):
        return _payload_mapping_or_none(value, depth + 1, budget)
    return None


def _plain_mapping(value: Any) -> bool:
    # Evil dict subclasses run hooks on items()/get() and throw
    # secret-bearing text; only plain dict / mappingproxy judge.
    from types import MappingProxyType
    return type(value) is dict or type(value) is MappingProxyType


def _secret_key(key: str, value: Any) -> bool:
    from src.common.log_value import _secret_key as judge
    if judge(key, value):
        return True
    # Synonym/leet sensitive keys (h): magic_link/invite_code/
    # p@ssword/passw0rd/s3cret/api-k3y rode the journal payload
    # while memory/context faces dropped them; judgement
    # delegates to the privacy plaintext-field authority
    # (author/token_count/country_code keep).
    from src.common.privacy_value import _is_plaintext_field
    if _is_plaintext_field(key):
        return True
    # PII keys (i): voter_id/credit_score/sexual_orientation/
    # hiv_status/marriage_certificate/alarm_code/交易流水号
    # rode payload/detail beside the layout face that already
    # dropped them; judgement delegates to redaction
    # (author/token_count/country_code keep).
    from src.common.redaction import _is_pii_key
    if _is_pii_key(key):
        return True
    # Non-ASCII separator sensitive key (g): magic<CJK>link
    # rode payload/detail beside magic_link.
    if not key.isascii() and any(
            _is_plaintext_field(variant)
            for variant in _nonascii_fold_variants(key)):
        return True
    # Shadow secret key names (``pass word``, ``api key``) carried
    # plaintext past the segment judge (mascot-check-d);
    # typed-fact keys (tokens_in, author) keep.
    from src.common.principal_names import shadow_fold_text
    squashed = "".join(
        ch for ch in shadow_fold_text(key) if ch.isalnum())
    # Secret synonyms (g): jwt/signature/csrf/dsn/backup_code
    # rode the journal payload while memory/context faces
    # already dropped them; country_code/token_count keep.
    return squashed in (
        "password", "passphrase", "passcode", "apikey",
        "clientsecret", "accesstoken", "refreshtoken",
        "privatekey", "secretkey", "sessionid", "cookie",
        "jwt", "signature", "csrf", "dsn", "databaseurl",
        "connectionstring", "backupcode", "accesskey",
        "masterkey", "authcode", "verificationcode",
        "onetimecode",
        # Bank/pin/ssh keys (h): bank_account/account_number/
        # national_id/id_number/ssh_key/access_key_id/pin_code
        # rode payload/detail/params beside passport_number
        # and pin, which already dropped.
        "bankaccount", "bankaccountnumber", "accountnumber",
        "nationalid", "idnumber", "sshkey", "accesskeyid",
        "pincode") \
        or squashed.endswith(("password", "passphrase", "apikey")) \
        or re.fullmatch(r"apikey[0-9]+", squashed) is not None


def _payload_mapping_or_none(value: Any, depth: int,
                             budget: list[int] | None = None,
                             ) -> dict | None:
    if budget is None:
        budget = [10000, 1000000]
    budget[0] -= 1
    if (budget[0] < 0 or not _plain_mapping(value)
            or len(value) > _MAX_PAYLOAD_KEYS):
        return None
    result: dict[str, Any] = {}
    seen_keys: set[str] = set()
    from src.common.retention_value import shadow_word
    for key, item in value.items():
        if type(key) is str and _secret_key(key, item) \
                and re.fullmatch(r"[A-Za-z0-9_@.\- ]+", key):
            continue
        judged_key = mascot_id_or_none(key, cap=100)
        # Leet shadow duplicate (h): 4uthor beside author is
        # one key, never a second identity in the payload.
        folded_key = shadow_word(judged_key) if judged_key else ""
        if judged_key is not None and _secret_key(judged_key, item):
            continue  # dropped secret keys never collide (h)
        if judged_key is None or folded_key in seen_keys:
            # Duplicate normalized/case-shadow keys ("a " / "a",
            # "Alice" / "ALICE") never silently overwrite the
            # producer's first value (e).
            return None
        seen_keys.add(folded_key)
        judged = _json_value_or_none(item, depth, budget)
        if judged is None and item is not None:
            return None
        result[judged_key] = judged
    return result


def payload_or_none(value: Any) -> dict | None:
    """Event payload: bounded JSON-native mapping or None.

    ``None`` payload reads as the empty mapping (producers may
    omit it); anything else non-mapping or non-JSON is rejected
    so the journal never fails to persist an applied event.
    """
    if value is None:
        return {}
    return _payload_mapping_or_none(value, 0)


def detail_or_empty(value: Any) -> dict:
    """Stored scope/task detail: known display keys judged, other
    JSON-native bounded entries kept; bad shapes read empty."""
    if not _plain_mapping(value):
        return {}
    result: dict[str, Any] = {}
    budget = [10000, 1000000]
    seen_keys: set[str] = set()
    from itertools import islice
    # islice: list(...) materialized a 500k-key stored detail
    # whole before the 1000 cap ever applied (d).  Scan past
    # skipped garbage rows (e) and valid unknown prefix rows
    # (mascot-check-d): 1000 unknown keys hid the known prompt
    # behind them.  Unknown entries cap at 991 (reserving room
    # for the 9 known keys, total stays <=1000); known display
    # keys always judge.
    unknown = 0
    known_keys = ("prompt", "waiting_for", "reason", "waiting_on",
                  "employee_id", "task_id", "run_id",
                  "session_id", "seq")
    from src.common.retention_value import shadow_word

    def _shadow_known(key: Any) -> str:
        # Shadow 1-variant (h): wa1ting_for read unknown beside
        # waiting_for (1 folds i as well as l, profile parity).
        raws = {shadow_word(key),
                shadow_word(key.replace("1", "i"))} \
            if type(key) is str else {""}
        for known in known_keys:
            if raws & {known, known.replace("_", "")}:
                return known
        return shadow_word(key) if type(key) is str else ""

    for key, item in islice(value.items(), 1000000):
        # Garbage prefix (g): 100000 unknown rows hid the
        # known prompt past the old scan cap; once the unknown
        # cap is full, non-known keys skip cheaply and known
        # keys still judge wherever they sit.  Shadow known
        # spellings ([prompt]/pr0mpt) judge too (g): the cheap
        # skip read them unknown and hid the stored prompt.
        if unknown >= 991 and type(key) is str \
                and unicodedata.normalize(
                    "NFKC", key).strip().casefold() \
                not in known_keys \
                and _shadow_known(key) not in known_keys:
            continue
        # Shadow known key (h): [prompt]/prompt\u3002/pr0mpt
        # read empty/unknown beside the stored prompt; the
        # shadow word delegates to retention, exact key wins.
        shadow_known = _shadow_known(key)
        if shadow_known in known_keys \
                and key.casefold() != shadow_known \
                and key.strip().casefold() != shadow_known \
                and shadow_known in value:
            continue
        if type(key) is str and shadow_known not in known_keys \
                and _secret_key(key, item) \
                and re.fullmatch(r"[A-Za-z0-9_@.\- ]+", key):
            continue
        judged_key = mascot_id_or_none(key, cap=100)
        if judged_key is None and (
                shadow_known in known_keys
                or (re.fullmatch(r"[a-z][a-z0-9]*", shadow_known)
                    and type(key) is str
                    and key.strip().strip(
                        "[](){}«»‹›「」『』〈〉《》【】•。·")
                    .casefold() == shadow_known)):
            # Wrapped unknown key ([author]) reads its true
            # name (g), never a second identity beside it;
            # noncharacter garbage folding to a letter (i)
            # never rides as an unknown entry.
            judged_key = shadow_known
        if judged_key is None or (
                judged_key.casefold() not in known_keys
                and shadow_known not in known_keys
                and _secret_key(judged_key, item)):
            continue
        # Case-variant known key (e): "Prompt" hid the waiting
        # prompt from exact-key readers; canonicalise known
        # display keys, unknown keys keep their spelling.
        if judged_key.casefold() in known_keys:
            judged_key = judged_key.casefold()
        elif shadow_known in known_keys:
            judged_key = shadow_known
        # Leet/wrapped duplicate (g): 4uthor beside author is
        # one key in detail too (payload parity), first wins.
        folded_key = shadow_word(judged_key) \
            or judged_key.casefold()
        if folded_key in seen_keys:
            continue
        seen_keys.add(folded_key)
        if judged_key in ("prompt", "waiting_for", "reason", "waiting_on"):
            result[judged_key] = detail_text(item)
        elif judged_key in ("employee_id", "task_id", "run_id",
                            "session_id"):
            judged = mascot_id_or_none(item)
            if judged is not None:
                result[judged_key] = judged
        elif judged_key == "seq":
            judged_seq = seq_or_none(item)
            if judged_seq is not None:
                result[judged_key] = judged_seq
        else:
            if unknown >= 991:
                continue
            unknown += 1
            judged = _json_value_or_none(item, 0, budget)
            if judged is not None or item is None:
                result[judged_key] = judged
    return result


def _exact_key_view(value: Any) -> dict | None:
    """Exact-str-key view: evil subclass keys never run eq
    hooks on lookup or forge a field (e)."""
    if not _plain_mapping(value):
        return None
    view: dict[str, Any] = {}
    for key, item in value.items():
        if type(key) is not str:
            return None
        view[key] = item
    return view


def activity_or_none(value: Any) -> dict | None:
    """Stored collaborating activity: judged shape or None."""
    raw_view = _exact_key_view(value)
    if raw_view is None:
        return None
    # Shadow keys hid the true fields (f): "Collaborators" /
    # fullwidth spellings read an empty collaboration beside
    # the stored one (detail known-key parity).  Duplicate
    # folded keys fail closed, never pick a spelling.
    view: dict[str, Any] = {}
    from src.common.retention_value import shadow_word
    for key, item in raw_view.items():
        folded = unicodedata.normalize(
            "NFKC", key).strip().casefold()
        # Wrapped/leet shadow keys (g): [type]/typ3/[task_id]
        # read empty beside the stored activity (detail
        # parity); shadow word delegates to retention.
        shadow = shadow_word(key)
        shadows = {shadow, shadow_word(key.replace("1", "i"))}
        for known in ("type", "collaborators", "task_id", "step"):
            if folded == known or shadows & {
                    known, known.replace("_", "")}:
                if known in view:
                    return None
                view[known] = item
                break
    if type(view.get("type")) is not str:
        return None
    # Shadow type spelling reads the true activity (e): a
    # ZWSP/fullwidth "collaborating" hid real collaboration.
    # Wrapped/leet spellings ([collaborating]/coll4borating)
    # read the true word too (g); garbage still refuses.
    from src.common.principal_names import shadow_fold_text
    # Shadow 1-variant type (h): collaborat1ng read empty
    # beside coll4borating, which already read true.
    if shadow_fold_text(view["type"]).strip() != "collaborating" \
            and shadow_word(view["type"]) != "collaborating" \
            and shadow_word(
                view["type"].replace("1", "i")) != "collaborating":
        return None
    return {
        "type": "collaborating",
        "collaborators": collaborators_or_empty(view.get("collaborators")),
        "task_id": mascot_id_or_none(view.get("task_id")),
        "step": detail_text(view.get("step"), cap=500),
    }


def persist_path_or_none(value: Any) -> str | None:
    """Persistence db path: bounded single-line str/PathLike only.

    Containers/None/numbers are never str()-ified into a repr
    filename (secret riding the path and status()).
    """
    import os
    from pathlib import (Path, PosixPath, PurePosixPath,
                         PureWindowsPath, WindowsPath)
    if type(value) in (Path, PosixPath, WindowsPath,
                       PurePosixPath, PureWindowsPath):
        value = os.fspath(value)
    if type(value) is not str or len(value) > 5120:
        return None
    text = value.strip()
    if (not text or len(text) > 4096 or _has_control(text)
            or _secret_shaped(text)):
        return None
    # Windows alias/reserved segments (CON.json, ADS colon,
    # trailing dot) name one file under several spellings;
    # delegate the alias half to path_value (d).  Drive/root
    # and "." / ".." navigation segments stay legal paths.
    from src.common.path_value import alias_component_or_none
    for segment in text.replace("\\", "/").split("/"):
        if segment in EMPTY_DOT_SEGMENTS or (
                len(segment) == 2 and segment[1] == ":"):
            continue
        # NBSP/ideographic-space segments are visual shadows of
        # the ASCII-space file (one db, two spellings).
        if any(ch != " " and unicodedata.category(ch) == "Zs"
               for ch in segment):
            return None
        # Shadow segment spellings (e): fullwidth/NFD/homoglyph
        # and filler/pure-punctuation segments name one db
        # under a second visual spelling.
        # Entity segment (g): alice&ampbob.db is a second
        # spelling of the db file beside the bare name;
        # shape delegates to principal, entities to grant.
        from src.common.catalog_value import (
            _encoded_variant_refused)
        from src.common.grant_value import _named_entity_shadow
        from src.common.principal_names import (
            identity_shape_refused, overlay_mark_refused,
            reserved_principal_identity)
        if (unicodedata.normalize("NFKC", segment) != segment
                or _shadow_glyph(segment)
                or _encoded_shadow(segment)
                or _encoded_variant_refused(segment)
                or overlay_mark_refused(segment)
                or segment[0] in "([{\u00ab\u3014\u3016"
                # Wrapped segment (g): alice].db / alice\u00bb.db
                # named one db under a second spelling while
                # the leading-wrap spelling already refused.
                or any(ch in segment for ch in
                       "[](){}\u00ab\u00bb\u2039\u203a"
                       "\u300c\u300d\u300e\u300f"
                       "\u3008\u3009\u300a\u300b\u3010\u3011"
                       "\u3014\u3015\u3016\u3017")
                or identity_shape_refused(segment)
                or _named_entity_shadow(segment)
                or any(ch in _FILLERS for ch in segment)
                or not _has_substance(segment)
                or _homoglyph_shadow(segment)):
            return None
        # Labelled/leet-reserved/non-ASCII-namespace segment
        # (i): 身份证号-<number>.db / magic_link-<value>.db /
        # nu11.db / human<CJK>alice.db named one db under a
        # spelling the id face already refused.
        stem = segment.rsplit(".", 1)[0] if "." in segment \
            else segment
        if _labelled_bad_text(segment) \
                or _labelled_bad_text(stem) \
                or _space_token_identity_refused(segment) \
                or _space_token_identity_refused(stem) \
                or _leet_reserved(stem) \
                or (not segment.isascii() and any(
                    reserved_principal_identity(variant)
                    for variant in _nonascii_fold_variants(segment)
                    if ":" in variant)):
            return None
        if alias_component_or_none(segment) is None:
            return None
    return text


def seen_ids_or_empty(value: Any) -> list[str]:
    """Exported seen_event_ids: list/tuple of judged ids only; a
    bare string is not iterated character by character."""
    if type(value) not in (list, tuple):
        return []
    result: list[str] = []
    seen: set[str] = set()
    # Prefix masking (e/g): garbage rows past the old scan
    # cap hid real seen ids (200000 empty rows in g); cheap
    # rows never eat the judged-candidate budget.
    candidates = 0
    for item in value[:1000000]:
        if type(item) is not str or not item.strip() \
                or len(item) > MAX_ID_CHARS + 1024 \
                or item.casefold() in seen \
                or _cheap_invalid_id(item):
            continue
        candidates += 1
        if candidates > 200000:
            break
        judged = mascot_id_or_none(item)
        if judged is not None and judged.casefold() not in seen:
            seen.add(judged.casefold())
            result.append(judged)
            if len(result) >= 10000:
                break
    return result


def meta_seq_or_none(value: Any) -> int | None:
    """Stored meta next_seq text: short digit string in seq range;
    huge-digit garbage never reaches int() conversion limits."""
    if type(value) is not str or len(value) > 64:
        return None
    # Fullwidth digits read the true seq (h; restore parity).
    text = unicodedata.normalize("NFKC", value.strip())
    if (not text or len(text) > 19
            or (len(text) > 1 and text.startswith("0"))
            or any(ch not in "0123456789" for ch in text)):
        # Leading-zero spelling (e) is a second meta identity.
        return None
    return next_seq_or_none(int(text))


_PRESENTATION_DETAIL_KEYS = frozenset(
    {"waiting_prompt", "blocked_reason", "blocked_waiting_on"})
_ACTIVITY_BADGE_KEYS = (
    "activity", "label_zh", "icon", "tone", "animation_class",
    "reduced_motion_class", "static_badge")


_DETAIL_KEYS_BY_STATE = {
    "waiting_for_input": ["waiting_prompt"],
    "blocked": ["blocked_reason", "blocked_waiting_on"],
}
_VERDICT_KEYS = frozenset({
    "state", "badge", "animation_class", "reduced_motion_class",
    "static_badge", "activity_badge", "detail_keys"})

# Badge icon/tone and animation classes are single CSS-class
# tokens the core emits (dot/neutral, mascot-anim-idle);
# multiword spellings injected extra classes when concatenated
# and upper/fullwidth/punct/emoji spellings were shadow badges
# beside the canonical one (badge-check).
_BADGE_TOKEN = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
_ANIMATION_TOKEN = re.compile(
    r"mascot-anim-[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
_STATE_TOKEN = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z")


def _badge_token_or_none(value: Any, pattern: re.Pattern,
                         cap: int) -> str | None:
    if type(value) is not str or len(value) > cap \
            or not pattern.match(value) \
            or mascot_id_or_none(value, cap=cap) is None:
        return None
    return value


def _animation_token_or_none(value: Any) -> str | None:
    # The suffix judges like an icon token (badge-check-c): a
    # reserved/leet suffix (mascot-anim-nu11 / -null /
    # -global-legacy) rode beside the canonical class while the
    # same spelling as icon or state was refused, because the
    # whole prefixed token is not itself a reserved spelling.
    if _badge_token_or_none(value, _ANIMATION_TOKEN, 128) is None:
        return None
    suffix = value[len("mascot-anim-"):]
    if _badge_token_or_none(suffix, _BADGE_TOKEN, 64) is None:
        return None
    return value


def presentation_verdict_or_none(
        value: Any, state: str,
        collaborating: bool = False) -> dict | None:
    """TS presentation verdict backfill: only the shape the core
    really emits; tampered badge/class/detail_keys read None so
    the caller fails closed instead of riding containers or
    crashing on unknown detail keys."""
    # Exact-str keys only (e): evil subclass keys ran eq hooks
    # in set membership / lookup and could forge fields.
    if (type(value) is not dict
            or any(type(key) is not str for key in value)
            or type(state) is not str or len(state) > 64
            or not _STATE_TOKEN.match(state)
            or mascot_id_or_none(state, cap=64) is None
            or type(collaborating) is not bool
            or not set(value) <= _VERDICT_KEYS
            or type(value.get("state", state)) is not str
            or value.get("state", state) != state):
        return None
    badge = value.get("badge")
    if type(badge) is not dict \
            or any(type(key) is not str for key in badge) \
            or set(badge) != {"icon", "tone"}:
        return None
    icon = _badge_token_or_none(badge.get("icon"), _BADGE_TOKEN, 64)
    tone = _badge_token_or_none(badge.get("tone"), _BADGE_TOKEN, 64)
    animation = _animation_token_or_none(value.get("animation_class"))
    reduced = mascot_id_or_none(value.get("reduced_motion_class"), cap=128)
    static = value.get("static_badge")
    if (icon is None or tone is None or animation is None
            or reduced is None or type(static) is not str
            or not static.strip() or static != static.strip()
            or len(static) > 64
            or reduced != "mascot-static"
            or _has_control(static) or not _has_substance(static)
            or any(ch in _FILLERS for ch in static)
            or _homoglyph_shadow(static)
            or _shadow_glyph(static)
            or mascot_id_or_none(static, cap=64) is None
            or unicodedata.normalize("NFKC", static) != static
            or static != _canonical(static)
            or _secret_shaped(static)):
        return None
    detail_keys = value.get("detail_keys")
    # Detail fields surface only in their own state (TS core
    # contract): a tampered verdict never surfaces a waiting
    # prompt / blocked reason on an idle mascot.
    if (type(detail_keys) is not list
            or any(type(key) is not str for key in detail_keys)
            or detail_keys != _DETAIL_KEYS_BY_STATE.get(state, [])):
        return None
    activity = value.get("activity_badge")
    if collaborating != (activity is not None):
        return None
    if activity is not None:
        if type(activity) is not dict \
                or any(type(key) is not str for key in activity) \
                or set(activity) != set(_ACTIVITY_BADGE_KEYS):
            return None
        cleaned = {}
        for key in _ACTIVITY_BADGE_KEYS:
            text = activity.get(key)
            # Activity fields judge like the main badge (e):
            # PUA/namespace icon/tone/animation rode verbatim
            # while badge icon/tone went through mascot_id.
            if (type(text) is not str or not text.strip()
                    or text != text.strip()
                    or len(text) > 128 or _has_control(text)
                    or not _has_substance(text)
                    or _shadow_glyph(text)
                    or _homoglyph_shadow(text)
                    or unicodedata.normalize("NFKC", text) != text
                    or text != _canonical(text)
                    or mascot_id_or_none(text, cap=128) is None
                    or any(ch in _FILLERS for ch in text)
                    or _secret_shaped(text)):
                return None
            cleaned[key] = text
        if (cleaned["activity"] != "collaborating"
                or _badge_token_or_none(
                    cleaned["icon"], _BADGE_TOKEN, 64) is None
                or _badge_token_or_none(
                    cleaned["tone"], _BADGE_TOKEN, 64) is None
                or _animation_token_or_none(
                    cleaned["animation_class"]) is None
                or cleaned["reduced_motion_class"] != "mascot-static"
                or cleaned["label_zh"] != cleaned["label_zh"].strip()
                or _homoglyph_shadow(cleaned["label_zh"])
                or unicodedata.normalize(
                    "NFKC", cleaned["label_zh"]) != cleaned["label_zh"]
                or cleaned["label_zh"] != _canonical(cleaned["label_zh"])
                or cleaned["static_badge"]
                != cleaned["static_badge"].strip()
                or _homoglyph_shadow(cleaned["static_badge"])
                or unicodedata.normalize(
                    "NFKC", cleaned["static_badge"])
                != cleaned["static_badge"]
                or cleaned["static_badge"]
                != _canonical(cleaned["static_badge"])):
            return None
        activity = cleaned
    return {
        "badge": {"icon": icon, "tone": tone},
        "animation_class": animation,
        "reduced_motion_class": reduced,
        "static_badge": static,
        "activity_badge": activity,
        "detail_keys": list(detail_keys),
    }


# avatar-check 2026-12-27: dual-engine avatar adapter envelope
# judgement delegates failure_value, no second copy.


def judged_avatar_space(value):
    """Bounded single-token envelope Space; garbage reads None.

    Wrapped/leet-sentinel spellings (``[alice]`` /
    ``gl0bal_legacy`` / ``nu11``) rode the envelope beside
    the bare Space (i); the mascot id judgement refuses
    them, the ``global_legacy`` sentinel keeps."""
    # Exact sentinel keeps (k): the failure token layer
    # refuses ``global_legacy`` as a reserved spelling, but
    # the envelope contract names it the global Space.
    if type(value) is str and value == "global_legacy":
        return value
    from src.common.failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    if judged is None or judged == "global_legacy":
        return judged
    return judged if mascot_id_or_none(judged) == judged else None


applied_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)


def judged_avatar_params(value):
    """Real mapping params, secret-named keys dropped; else None.

    Labelled PII values and PII keys rode envelope params
    (i; model-check-l params parity): PII/secret keys drop,
    a labelled value anywhere refuses the whole params,
    bare email keeps."""
    # Labelled/space-token/wrapped value anywhere refuses
    # the whole params (i/k): the failure layer would
    # otherwise drop just that key and read clean.

    def _bad_value(item, depth=0):
        if depth > 64:
            return True
        if type(item) is str:
            wrapped = len(item) >= 2 and unicodedata.category(
                item[0]) == "Ps" and unicodedata.category(
                item[-1]) == "Pe"
            return _labelled_bad_text(item) \
                or _space_token_identity_refused(item) or wrapped
        if type(item) is dict:
            return any(_bad_value(sub, depth + 1)
                       for sub in item.values())
        if type(item) is list:
            return any(_bad_value(sub, depth + 1) for sub in item)
        return False

    if _bad_value(value):
        return None
    from src.common.failure_value import failure_params_or_none
    judged = failure_params_or_none(value)
    if judged is None:
        return None

    def _clean(item, depth=0):
        if type(item) is str:
            # Space-token / wrapped identity value (k):
            # ``teacher account:alice`` / tortoise-bracket
            # wrapped author rode params beside the bare
            # identity the id face already refused.
            wrapped = len(item) >= 2 and unicodedata.category(
                item[0]) == "Ps" and unicodedata.category(
                item[-1]) == "Pe"
            return None if _labelled_bad_text(item) \
                or _space_token_identity_refused(item) \
                or wrapped else item
        # Deep nesting (h): labelled PII / pin_code at depth
        # 6-7 rode params unchecked past the old depth-5
        # passthrough; judge every level, refuse absurd depth.
        if depth > 64:
            return None
        if type(item) is dict:
            cleaned = {}
            seen_folded = set()
            from src.common.retention_value import shadow_word
            for key, sub in item.items():
                if type(key) is str and _secret_key(key, sub):
                    continue
                # Shadow duplicate key (k): 4uthor / wrapped
                # author beside author is one key, first
                # spelling wins (member/report params parity).
                folded = shadow_word(key) \
                    if type(key) is str else ""
                if folded and folded in seen_folded:
                    continue
                if folded:
                    seen_folded.add(folded)
                sub_cleaned = _clean(sub, depth + 1)
                if sub_cleaned is None and sub is not None:
                    return None
                cleaned[key] = sub_cleaned
            return cleaned
        if type(item) is list:
            cleaned = [_clean(sub, depth + 1) for sub in item]
            if any(sub is None and original is not None
                   for sub, original in zip(cleaned, item)):
                return None
            return cleaned
        return item

    return _clean(judged)


def avatar_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    # Error params judge like avatar params (k): bank_account
    # and shadow-duplicate keys rode the error envelope while
    # the params face already dropped them.
    parts["params"] = judged_avatar_params(parts["params"]) or {}
    if parts["message"] == "model failure core refused":
        safe = mascot_id_or_none(label, cap=64) or "avatar"
        parts["message"] = f"{safe} core refused"
    return parts
