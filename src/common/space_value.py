"""Space/company shape judgement (space-check 2026-12-27).

Single authority for what a Space/company row may look like on
read and how Space-surface arguments are judged.  Principal
judgement delegates to ``principal_names``, space-id shape to
``member_value``/``record_value``, label text to
``catalog_value``, wall intro/task shapes to ``wall_value``,
role vocabulary to ``company_space.roles``, path components to
``path_value``.

Before this, the Space body judged almost nothing beyond the
owner/member faces: a 100k or newline company name landed, an
evil str subclass name crashed create/rename with its secret
hook text, container company/space/legacy ids crashed sqlite
binding, stored garbage rows (blob name, ``role:`` owner, inf
epochs, 5k names) rode back raw from list/get, the legacy
store ``str()``-ified container names/intros into secret
reprs, legacy ``add_task`` wrote status/assignee swapped,
the converged adapter split a bare-string principals value
character by character (``"alice"`` saw account ``"a"``'s
Space), ``dry_run="false"`` read as a dry run, and one
garbage legacy row killed the whole migration batch.

space-check-b residuals: fullwidth/NFD spellings were shadow
Space/company/bot identities, reserved ``role:``/``principal:``
/``global_legacy``/``__unassigned__`` and secret-shaped or
invisible/noncharacter ids posed as Spaces, combining-mark
split secrets rode names/departments, evil dict/role/status
hooks crashed row reads, shadow duplicate keys presented two
identities in one row, future epochs pinned rows fresh,
astronomical counts/versions rode raw, the office layout dict
face bypassed the strict JSON judgement (secret/NaN/unbounded/
alias), secret template/scene text rode office rows, and
file-map paths accepted ADS/reserved/trailing-dot aliases and
shadow-duplicate manifest entries.

space-check-c residuals: homoglyph/filler duplicate keys
presented two identities in one row/layout/meta, separator-
split secrets (``sk.``/``sk_``) rode names/ids/layouts, and
Windows-alias ids (``CON``/trailing dot/ADS colon) posed as
Spaces/bots.

company-check-b residuals: homoglyph company names bypassed
the duplicate gate, shadow forbidden keys and split-secret /
invisible layout text landed then read back as an empty layout,
shadow ownership keys read as no-Space global, garbage binding
rows blocked company deletion while listing no bots, garbage
ensure actors audited as "system", container templates crashed
raw and deep layouts recursed to RecursionError.

company-check-c residuals: reserved placeholder company
names/departments (null/undefined/n/a) rode as real labels,
and reserved/homoglyph owners minted shadow companies.

company-check-d residuals: separator/encoded namespace
owners (``agent.alice``/``agent%3Aalice``) minted shadow
companies beside the bare owner, namespace labels
(``agent:alice``/``space:acme``) rode as company names and
departments, private-use/unassigned glyphs rode layout text
and file paths as shadow twins, and company-synonym
ownership keys (``firm_id``/``enterprise_id``) read as
no-Space global.

redteam-check-d residuals: enclosing-mark (Me) suffixes
minted shadow Space/bot identities, joiner-spelled
principals rode legacy-member/file-map rows as a second
principal beside the owner face that refused them, and
homoglyph manifest twins presented two identical files.

space-check-d residuals: separator/camel spellings
(``space-id``/``space id``/NBSP/``spaceId``) were shadow
ownership/row/layout keys beside the canonical
``space_id``/``theme_color`` -- ownership meta read as
"no Space given" and landed global, rows/layouts
presented two identities.

tenant-check residuals: percent-encoded shadow ids
(``alice%3aads``/``%2e%2e%2falice``) posed as tenants beside
the bare id, separator-split secrets (``sk@-``/``sk#-``)
rode ids/names, leading combining marks rode names, and
header/bare ownership synonyms (``x-tenant-id``/``scope``/
``customer_id``) read as no-Space global.

isolation-check residuals: remaining-punctuation split
secrets (``s;k-``/``sk·-``) rode ids/names, isolation
synonym ownership keys (``partition_id``/``realm_id``/
``space_key``) read as no-Space global, percent-encoded
canonical keys (``space%5fid``) shadowed ``space_id``, and
unbounded keys rode meta/row/layout scans.

isolation-check-b residuals: entity/escape/QP-encoded
canonical keys (``space&#95;id``/``space\\u005fid``/
``space=5Fid``) shadowed ``space_id``/``theme_color``,
filler glyphs rode office layout text/keys, quoted-printable
secrets (``=73k-``) rode names/ids/layouts/paths, slug/ref/
uuid/code and pod/cluster/vault ownership keys read as
no-Space global, entity/injection/edge ids posed as Spaces,
and the layout dict face scanned unbounded garbage keys.

space-check-e residuals: entity spellings rode Space/company
names, departments, owners, layout text/keys and file paths
beside the id face that refused them, Khmer filler glyphs
rode labels, the department colon-prose fallback bypassed
secret/entity judgement (QP secret landed), synonym/encoded
secret keys (``jwt``/``&#97;pi_key``) rode office layouts,
encoded vocabulary (``r&#101;ady``/``pr&#105;vate``/
``own&#101;r``) read the wrong word, and punctuation-only
garbage keys collided on the empty canonical key and hid
true rows/meta/layouts.

space-check-f residuals: wrapped/overlay/non-ASCII-namespace
labels (``[Acme]``/strike-overlay/``human<CJK>alice``) rode
names/owners/ids beside the department face that refused
them, a bare-email owner read empty beside the principal
face that keeps it, leet secret keys (``passw0rd``/``t0ken``)
rode office layouts, wrapped/leet vocabulary
(``[private]``/``pr1vate``/``[ready]``) read the wrong word,
wrapped/variant paths posed beside the bare file, parent/
affiliate/merchant and leet ownership keys read as no-Space
global, and
a leet shadow row key (``0wner``) presented a second owner.

company-check-e residuals: quoted-printable identity
(``alice=26bob``/``caf=C3=A9``) rode names/owners/ids/
layouts/paths beside the entity/percent spellings already
refused, and QP vocabulary read the wrong word; unicode
ideographic-dot and unicode-dash owners/ids were second
identities beside the bare spelling; parent/affiliate/
merchant and firm-slug/ref/uuid/code/key ownership keys
read as no-Space global; a 1000-key garbage prefix hid the
true row/meta; shadow design keys half-read the
layout; and the department colon-prose fallback bypassed
encoded/namespace/reserved judgement.

isolation-check-c residuals: sandbox/container/instance and
name/title/handle/urn/arn/key ownership spellings read as
no-Space global, leet shadow/wrapped/variant keys rode office
layouts, leet reserved placeholders posed as ids/names/owners,
and a duplicate manifest prefix hid the true file.

department-check-d residuals: labelled PII / synonym-secret
department values and leet sensitive spellings rode beside
the tag/filename/layout faces that refused them, synonym
department keys in a binding row presented a second
department or read as unset, and colon/comma spacing
variants split one department into two labels.

tenant-check-d residuals: tenant stems (tenancy/lessee/
subtenant/lease/x-tenant-name) and CJK ownership keys
(租户/空间/公司id) read as no-Space global, and glued
labelled PII (magiclink/creditcard/taxid + value) rode
Space ids/names beside the filename face that refused it.

tenant-check-e residuals: identifier/reference/number and
prefixed (current/active/primary) ownership keys, CJK
prefixed/context ownership keys (当前租户/租户上下文), and
leet/token glued labelled PII (magic1ink/creditc4rd,
``team taxid<digits>``) rode beside the tenant-check-d
faces that refused the bare spellings.

space-check-g residuals: space-token namespace/leet/variant
labels (``lead human<CJK>alice`` / ``teacher account:alice`` /
``team nu11``) rode names/departments/layout text beside the
whole-label face that refused them, and synonym/non-ASCII
namespace shadow keys (``account:space_id`` /
``human<CJK>owner``) were ignored in ownership meta and rows,
presenting a second ownership/owner declaration.

Write faces refuse garbage without echo.  Read faces skip
rows that are not canonical Spaces fail-closed (never
rewritten, never promoted into visibility); garbage/future
epochs read 0.0.  Legacy wall rows written with swapped
status/assignee read back un-swapped only when the swap is
unambiguous (status outside the vocabulary, assignee inside
it); the stored row itself is never rewritten.
"""

from __future__ import annotations

from src.common.principal_names import (RESERVED_SPACE_IDS,
                                        RESERVED_SPACE_PREFIXES)

import functools
import math
import re
import time
import unicodedata
from typing import Any, Dict, Optional

from .catalog_value import label_or_none
from .mcp_value import mcp_classify_text
from .member_value import member_epoch, member_space_id_or_none
from .path_value import component_or_none, filler_or_noncharacter
from .principal_names import principal_or_none
from .wall_value import WALL_STATUSES, wall_intro_out, wall_task_out
from src.common.policy_value import JOINER_CHARS, has_substance
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import PRIVATE_SHARED_AREAS

#: Gateway caps company names at 128 and space names at 64;
#: the store bound only refuses unbounded/multiline names and
#: leaves room for the migration rename suffix.
SPACE_NAME_MAX = 256
_RAW_ID_MAX = 4096
_COUNT_MAX = 10_000_000
_VERSION_MAX = 1_000_000
_RESERVED_IDS = RESERVED_SPACE_IDS
_RESERVED_PREFIXES = RESERVED_SPACE_PREFIXES


def _invisible_char(ch: str) -> bool:
    if ch in JOINER_CHARS:
        return False
    code = ord(ch)
    # Enclosing marks (Me / U+20D0-U+20F0) are invisible shadow
    # padding (redteam-check-d; principal-check-j shape).
    return unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp", "Me") \
        or 0x20D0 <= code <= 0x20F0 \
        or ch == "\u034f" or 0xFE00 <= code <= 0xFE0F \
        or 0xE0100 <= code <= 0xE01EF or 0xE0000 <= code <= 0xE007F \
        or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE


def _has_invisible(text: str) -> bool:
    return any(_invisible_char(ch) for ch in text)


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _secret_variant(text: str) -> bool:
    """Exact, space-split and combining-mark-split secret shapes."""
    from .session_value import secret_shaped_text
    variants = {
        text,
        text.replace(" ", ""),
        "".join(ch for ch in text
                if not unicodedata.category(ch).startswith("M")),
        "".join(ch for ch in text if ch != " "
                and not unicodedata.category(ch).startswith("M")),
        # Separator-split secret is the same secret
        # (space-check-c: ``sk.``/``sk_`` spellings rode).
        "".join("-" if ch in "./|:_@#+=~% \t" else ch for ch in text
                if not unicodedata.category(ch).startswith("M")),
        # tenant-check: deleting the separator is the same
        # secret too (``s@k-`` -> ``sk-``).
        "".join(ch for ch in text if ch not in "./|:_@#+=~% \t"
                and not unicodedata.category(ch).startswith("M")),
    }
    if any(secret_shaped_text(variant) for variant in variants):
        return True
    # isolation-check: every punctuation separator is the same
    # split (``s;k-``/``s,k-``/``sk·-``/en-dash rode ids/names
    # past the separator table); judgement delegates to the
    # grant all-punctuation authority, no second table here.
    from .grant_value import _split_secret
    if _split_secret(text):
        return True
    # isolation-check-b: quoted-printable secret (``=73k-``)
    # rode names/ids/layouts/paths past every decoder above;
    # decoding delegates to the threat authority, judgement of
    # the decoded copy stays with the secret authorities.
    if "=" in text:
        from .threat_value import _decode_encoded
        decoded = _decode_encoded(text)
        if decoded != text and (secret_shaped_text(decoded)
                                or _split_secret(decoded)):
            return True
    return False


def _reserved_or_homoglyph(text: str) -> bool:
    # Reserved-placeholder / homoglyph judgement delegates to
    # the session authority (member-check-g precedent).
    from .session_value import _reserved_or_homoglyph as judge
    return judge(text)


def _namespace_shadow(text: str, *, colon: bool = False) -> bool:
    """Namespace-separator second identity (company-check-d).

    ``agent.alice``/``agent;alice``/``agent@alice`` beside
    ``alice`` minted shadow companies while permission already
    refused the same spellings; namespace stems delegate to
    principal_names, judgement spelling to its shadow fold.
    Dashed/underscored/spaced names (``agent-alice``,
    ``Team Alpha``) and emails keep.  Labels also refuse the
    colon spelling (``agent:alice`` company name), while a
    display colon with a space (``Team: Alpha``) keeps.
    """
    from .principal_names import (
        RESERVED_PRINCIPAL_NAMESPACES, shadow_fold_text)
    folded = shadow_fold_text(text).strip()
    for prefix in RESERVED_PRINCIPAL_NAMESPACES:
        stem = prefix[:-1]
        for sep in (".", ";", "\u3002"):
            if folded.startswith(stem + sep) \
                    and len(folded) > len(stem) + 1:
                return True
        if folded.startswith(stem + "@"):
            rest = folded[len(stem) + 1:]
            if rest and "." not in rest:
                return True
        if colon and folded.startswith(stem + ":"):
            rest = folded[len(stem) + 1:]
            if rest and not rest[0].isspace():
                return True
    return False


def _label_shadow(text: str, *, display: bool = False) -> bool:
    """Wrapped/overlay/variant/non-ASCII-namespace label.

    space-check-f: ``[Acme]``/``Acme•``/strike-overlay and
    ``human<CJK>alice`` rode names beside the department
    face (department-check-c) that already refused them;
    judgement delegates to principal/catalog/grant.
    """
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _nonascii_separator_copies
    from .principal_names import (
        identity_edge_refused, overlay_mark_refused)
    if overlay_mark_refused(text) \
            or identity_edge_refused(text):
        return True
    if _encoded_variant_refused(text):
        # Display names keep typographic dashes (company-
        # check-e); identity faces refuse them outright.
        if display is not True:
            return True
        twin = "".join(
            "-" if ch in "\u2010\u2011\u2012\u2013\u2014"
            "\u2015\u2212\ufe58\ufe63" else ch
            for ch in text)
        if twin == text or _encoded_variant_refused(twin):
            return True
    return any(_namespace_shadow(copy, colon=True)
               for copy in _nonascii_separator_copies(text))


def _shadow_candidates(key: str) -> set:
    """Leet/wrapped judgement spellings of a key."""
    from .retention_value import shadow_word
    return {shadow_word(key),
            shadow_word(key.replace("1", "i"))} - {""}


def _leet_reserved(text: str) -> bool:
    """Leet reserved placeholder is the same placeholder.

    isolation-check-c: ``nu11``/``undef1ned``/``n0ne``/
    ``gl0bal_legacy`` posed as Space ids/names/owners beside
    the department face that already refused them; judgement
    delegates to the retention shadow-word authority.
    """
    return bool(_shadow_candidates(text) & {
        "null", "undefined", "none", "globallegacy",
        "unassigned"})


def _token_shadow(text: str) -> bool:
    """Space-token namespace/leet/variant label (space-check-g).

    ``lead human<CJK>alice`` / ``teacher account:alice`` /
    ``team nu11`` / ``lead alice\u2022bob`` rode names beside
    the whole-label face that refused each token alone;
    judgement delegates to mascot/grant/retention per token.
    Ordinary prose tokens (``sales,`` / ``Team:`` / star)
    keep: edge punctuation is stripped before judging.
    """
    if " " not in text:
        return False
    from .mascot_value import _synonym_namespace_refused
    for token in text.split(" "):
        token = token.strip(",:;")
        if not token or not any(ch.isalnum() for ch in token):
            # Pure-punctuation prose token (``fish & chips`` /
            # ``modern \u2022 calm``) carries no identity.
            continue
        # ci49: exact reserved word inside a multiword name
        # (null corp) is prose; leet spellings still refuse.
        if _synonym_namespace_refused(token) \
                or (_leet_reserved(token) and token.casefold()
                    not in {"null", "undefined", "none",
                            "global_legacy", "unassigned"}) \
                or _label_shadow(token, display=True):
            return True
    return False


def _namespace_key_candidates(key: str) -> set:
    """Tail-field candidates of a namespace shadow key.

    ``account:space_id`` / ``human<CJK>owner`` beside the
    exact field were ignored as unrelated keys, presenting
    a second ownership/owner declaration (space-check-g);
    synonym judgement delegates to mascot, non-ASCII
    separator copies to grant.  ``read:docs`` keeps.
    """
    from .grant_value import _nonascii_separator_copies
    from .mascot_value import _synonym_namespace_refused
    copies = [key, *_nonascii_separator_copies(key)]
    if not any(_synonym_namespace_refused(copy)
               or _label_shadow(copy) for copy in copies):
        return set()
    out = set()
    for copy in copies:
        if ":" in copy:
            tail = copy.rsplit(":", 1)[1]
            if tail:
                out |= _shadow_candidates(tail)
                out.add(_canonical_key(tail))
    return out - {""}


def _qp_shadow(text: str) -> bool:
    """Quoted-printable spelling is a second identity.

    ``alice=26bob``/``caf=C3=A9``/``Acme=20Corp`` rode
    names/owners/ids/layouts/paths beside the entity and
    percent spellings already refused (company-check-e);
    decoding delegates to the threat authority.  A bare
    equals without a hex pair (``a=b``) keeps.
    """
    if "=" not in text:
        return False
    import re
    if not re.search(r"=[0-9A-Fa-f]{2}", text):
        return False
    from .threat_value import _decode_encoded
    return _decode_encoded(text) != text


def _unicode_dash_shadow(text: str) -> bool:
    # Unicode dash spellings are a second identity beside
    # the ASCII hyphen (company-check-e owner/id faces;
    # display names keep typographic dashes).
    return any(ch in "\u2010\u2011\u2012\u2013\u2014\u2015"
               "\u2212\ufe58\ufe63" for ch in text)


def _shadow_glyph(text: str) -> bool:
    # Private-use/unassigned glyphs are invisible shadow
    # padding (company-check-d layout/path twins; principal
    # identity faces already refuse Co/Cn outright).
    return any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES
               for ch in text)


def _glued_label(text: str) -> bool:
    """Glued labelled PII/secret value (tenant-check-d).

    ``magiclink<value>`` / ``creditcard<digits>`` /
    ``taxid<digits>`` rode Space ids/names beside the
    separated spellings and the filename face (company-
    check-h) that already refused them; judgement delegates
    to redaction / privacy, trying the squashed prefix and
    its underscore-split spellings (``credit_card``) so no
    second label table lives here.  Prose tails without a
    digit/long value (``credit-score-explained``) keep.
    """
    import re as _re
    # tenant-check-e: a glued label in a later space token
    # (``team taxid<digits>``) and leet glued labels
    # (``magic1ink``/``creditc4rd``/``tax1d``) rode beside
    # the whole-text bare spelling refused above; judge
    # each token and the leet-folded prefix copies (shadow
    # judgement delegates to retention, no second table).
    parts = [text, *text.split(" ")]
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key
    from .retention_value import shadow_word
    for part in parts:
        squashed = _re.sub(r"[-_ ]+", "", part)
        if len(squashed) > 256:
            continue
        for cut in range(2, len(squashed)):
            prefix, rest = squashed[:cut], squashed[cut:]
            if not (any(ch.isdigit() for ch in rest)
                    or len(rest) >= 12):
                continue
            prefixes = {prefix, shadow_word(prefix),
                        shadow_word(prefix.replace("1", "i"))}
            variants = set()
            for folded in prefixes:
                if not folded:
                    continue
                variants.add(folded)
                variants |= {
                    folded[:i] + "_" + folded[i:]
                    for i in range(2, len(folded) - 1)}
            if any(_is_pii_key(v) or _is_plaintext_field(v)
                   for v in variants):
                return True
    return False


def _label_judged_uncached(value: Any, high: int) -> Optional[str]:
    if isinstance(value, str):
        value = str.__str__(value)
    text = label_or_none(value, high)
    if text is None and type(value) is str \
            and _unicode_dash_shadow(value):
        # Display names keep typographic dashes (company-check-e:
        # "Acme‐Corp"); the identity-label authority refuses them
        # as second identities, which is the owner/id faces' rule,
        # not the display face's.  Judge an ASCII-dash twin, keep
        # the original spelling; every check below still runs on
        # the preserved text.
        twin = "".join(
            "-" if ch in "‐‑‒–—―−﹘﹣" else ch
            for ch in value)
        if label_or_none(twin, high) is not None:
            text = unicodedata.normalize("NFKC", value).strip()
    from .grant_value import (
        _encoded_shadow, _leading_mark, _named_entity_shadow)
    # space-check-e: entity spellings (``alice&ampbob``) and
    # Khmer filler glyphs rode names/departments beside the
    # id/layout faces that refused them; entity judgement
    # delegates to grant, filler judgement to path.
    if text is None or _leading_mark(text) \
            or _qp_shadow(text) \
            or _encoded_shadow(text) \
            or _named_entity_shadow(text) \
            or filler_or_noncharacter(text) \
            or _namespace_shadow(text, colon=True) \
            or _label_shadow(text, display=True) \
            or not _has_substance(text) \
            or _has_invisible(text) \
            or _secret_variant(text) \
            or _glued_label(text) \
            or _leet_reserved(text) \
            or _token_shadow(text) \
            or _reserved_or_homoglyph(text):
        # company-check-c: "null"/"undefined"/"n/a" company
        # names and departments rode as real labels beside
        # the placeholder vocabulary every other face refuses.
        return None
    return text


_label_judged_cached = functools.lru_cache(maxsize=8192)(
    _label_judged_uncached)


def _label_judged(value: Any, high: int) -> Optional[str]:
    # Pure label judgement re-run per row read in hot paths
    # (CI 53033426177 casbin p95); memoise bounded exact inputs.
    if type(value) is str and len(value) <= 512 and type(high) is int:
        return _label_judged_cached(value, high)
    return _label_judged_uncached(value, high)


def company_owner_or_none(value: Any) -> Optional[str]:
    """Canonical company owner principal, or None.

    Reserved placeholders and homoglyph spellings are not
    owners (company-check-c: owner "null"/Cyrillic-"alice"
    minted shadow companies beside the real owner).
    """
    owner = principal_or_none(value)
    if owner is None or _reserved_or_homoglyph(owner) \
            or _leet_reserved(owner):
        return None
    # redteam-check-i: namespace-prefixed owners (agent:/human:/
    # space:/...) minted a second owner beside the bare name and
    # shadow companies under it; judgement delegates to the
    # approval reserved-identity authority (space/company
    # folded into it redteam-check-j; no second list here).
    from .approval_value import _reserved_identity
    if _reserved_identity(owner):
        return None
    # company-check-d: separator/encoded namespace owners
    # (agent.alice/agent%3Aalice/human.alice) minted shadow
    # companies beside the bare owner; encoded judgement
    # delegates to the grant authority.
    from .grant_value import _encoded_shadow, _named_entity_shadow
    # space-check-e: entity owner (``alice&ampbob``) minted a
    # second owner beside the id face that refused it.
    if _encoded_shadow(owner) or _named_entity_shadow(owner) \
            or _qp_shadow(owner) or _unicode_dash_shadow(owner) \
            or "\u3002" in owner \
            or _namespace_shadow(owner) \
            or _label_shadow(owner):
        return None
    # redteam-check-n: Windows-alias/path owners (CON, alice.,
    # a/b) minted shadow companies beside the approval/budget
    # faces that already refuse them; component judgement
    # delegates to the path authority.
    # space-check-f: a bare-email owner is the principal
    # face's kept identity, not a Windows component; the
    # component judgement must not read it empty.
    import re as _re
    if component_or_none(owner) is None and not _re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", owner):
        return None
    return owner


def space_name_or_none(value: Any) -> Optional[str]:
    """Bounded single-line Space/company name, else None."""
    return _label_judged(value, SPACE_NAME_MAX)


def company_name_key(value: Any) -> str:
    """Duplicate-judgement key for a company name, '' if garbage.

    Homoglyph/fullwidth/combining spellings are the same company
    name (company-check-b: a Cyrillic-A "Acme" bypassed the
    same-owner duplicate gate and minted a shadow company);
    judgement spelling delegates to the mcp classify authority,
    stored/display names are never rewritten.
    """
    judged = space_name_or_none(value)
    if judged is None:
        # A homoglyph spelling is refused as a *stored* name, but
        # its duplicate key must still fold onto the company it
        # shadows -- otherwise create_company reports "name
        # required" instead of DuplicateCompanyName and the
        # shadow-duplicate semantics are unobservable.  Bounded
        # exact text with substance only; garbage stays "".
        if type(value) is not str or len(value) > SPACE_NAME_MAX:
            return ""
        raw = " ".join(value.split())
        if not raw or not _has_substance(raw) \
                or _has_invisible(raw) or _secret_variant(raw):
            return ""
        judged = raw
    # company-check-f: wrapped/variant spellings ([Acme] /
    # Acme• / alice•bob) are refused as stored names, but
    # their duplicate key missed the company they shadow;
    # fold the wrapper/variant spelling onto the bare name
    # for judgement only, stored names never rewritten.
    folded = judged.strip()
    # company-check-h: CJK wrappers (【Acme】/《Acme》/「Acme」)
    # and CJK trailing punctuation missed the duplicate key
    # beside the ASCII wrappers folded above.
    pairs = {"[": "]", "(": ")", "«": "»", "<": ">",
             "【": "】", "《": "》", "「": "」", "〔": "〕",
             "〈": "〉", "『": "』", "﹝": "﹞"}
    while len(folded) > 2 and folded[0] in pairs \
            and folded[-1] == pairs[folded[0]]:
        folded = folded[1:-1].strip()
    folded = folded.rstrip("•·。、:;：；")
    for variant in "•·⁄⧵⧸∕":
        folded = folded.replace(variant, ".")
    return " ".join(mcp_classify_text(folded).split())


def shadow_key_or_none(value: Any) -> Optional[str]:
    """Squashed judgement spelling of a key/word, else None.

    Separator/camel spellings are the same key
    (space-check-d: ``space-id``/``spaceId`` shadowed
    ``space_id``); judgement delegates to the canonical-key
    authority below.
    """
    if type(value) is not str or len(value) > 256:
        return None
    return _canonical_key(value)


_OWNERSHIP_KEYS = frozenset({"space_id", "company_id", "agent_id"})
_OWNERSHIP_SQUASHED = frozenset(
    {"spaceid", "companyid", "agentid"})
# redteam-check-n: synonym ownership keys ({"space": ...},
# tenant/workspace/bot/owner ids) read as no-Space global beside
# the canonical keys; refuse the whole meta fail-closed.
_OWNERSHIP_SYNONYMS = frozenset({
    "space", "company", "agent", "bot", "tenant", "workspace",
    "tenantid", "workspaceid", "botid", "ownerid",
    # redteam-check-p: org/team/project/namespace/scope/account
    # ids are the same ownership declaration beside the
    # canonical keys; refuse the whole meta fail-closed.
    "orgid", "teamid", "projectid", "namespace", "scopeid",
    "organisationid", "organizationid", "groupid", "accountid",
    # tenant-check: header spellings and bare/customer/client
    # synonyms are the same ownership declaration.
    "namespaceid", "scope", "org", "team", "project", "group",
    "account", "owner", "userid", "customerid", "clientid",
    "organization", "organisation", "customer", "client",
    "xtenantid", "xspaceid", "xcompanyid", "xworkspaceid",
    "xorgid", "xaccountid",
    # isolation-check: partition/shard/realm/domain/zone/cell/
    # environment/segment/slice/boundary/dataspace ids and
    # key/header spellings are the same isolation declaration.
    "partitionid", "shardid", "realmid", "domainid", "zoneid",
    "cellid", "environmentid", "envid", "segmentid", "sliceid",
    "boundaryid", "isolationid", "dataspaceid",
    "partition", "shard", "realm", "domain", "zone", "cell",
    "environment", "env", "segment", "slice", "boundary",
    "isolation", "dataspace",
    "tenantkey", "spacekey", "companykey", "workspacekey",
    "xpartitionid", "xtenant", "xspace", "xcompany",
    "xworkspace", "xorg", "xaccount",
    # company-check-d: firm/enterprise/business/corp and
    # sub-unit ids are the same company ownership declaration.
    "firmid", "enterpriseid", "businessid", "corpid",
    "corporationid", "holdingid", "subsidiaryid",
    "divisionid", "branchid", "departmentid", "unitid",
    "xfirmid", "xenterpriseid", "xbusinessid", "xcorpid",
    # isolation-check-b: slug/ref/uuid/guid/code spellings of
    # the same stems and pod/cluster/vault ids are the same
    # ownership declaration beside the canonical keys.
    "spaceslug", "companyslug", "tenantslug", "workspaceslug",
    "orgslug", "agentslug", "botslug", "ownerslug",
    "customerslug", "clientslug",
    "spaceref", "companyref", "tenantref", "workspaceref",
    "orgref", "agentref", "botref", "ownerref",
    "spaceuuid", "companyuuid", "tenantuuid", "workspaceuuid",
    "orguuid", "agentuuid", "botuuid",
    "spaceguid", "companyguid", "tenantguid",
    "spacecode", "companycode", "tenantcode", "workspacecode",
    "orgcode",
    "podid", "clusterid", "vaultid"})
# company-check-e: parent/affiliate/franchise/brand/store/
# merchant/seller/vendor/partner/supplier/factory ids and
# slug/ref/uuid/guid/code/key spellings of the company
# stems are the same ownership declaration.
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset({
    "parentcompanyid", "holdingcompanyid", "groupcompanyid",
    "affiliateid", "franchiseid", "brandid", "storeid",
    "shopid", "merchantid", "sellerid", "vendorid",
    "partnerid", "supplierid", "factoryid", "manufacturerid",
    "distributorid", "resellerid",
} | {stem + suffix
     for stem in ("firm", "enterprise", "business", "corp",
                  "corporation", "holding", "subsidiary",
                  "division", "branch", "department", "unit",
                  # space-check-f: parent/affiliate/merchant
                  # stems take the same suffix spellings.
                  "parent", "affiliate", "franchise", "brand",
                  "store", "shop", "merchant", "seller",
                  "vendor", "partner", "supplier", "factory",
                  "manufacturer", "distributor", "reseller")
     for suffix in ("id", "slug", "ref", "uuid", "guid",
                    "code", "key")})
# isolation-check-c: sandbox/container/instance/vm/node/host/
# region/bucket/database/schema scope ids, name/title/handle/
# urn/arn spellings of the ownership stems, key spellings of
# the isolation stems, and bare pod/cluster/vault/sandbox/
# container/instance read as no-Space global beside the
# canonical keys; refuse the whole meta fail-closed.
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset({
    "pod", "cluster", "vault", "sandbox", "container",
    "instance",
} | {stem + suffix
     for stem in ("space", "company", "tenant", "workspace",
                  "org", "agent", "bot", "owner", "customer",
                  "client", "team", "project", "group",
                  "account", "user", "namespace", "scope",
                  "organisation", "organization")
     for suffix in ("name", "title", "handle", "urn", "arn")}
    | {stem + suffix
       for stem in ("partition", "shard", "realm", "domain",
                    "zone", "cell", "environment", "env",
                    "segment", "slice", "boundary", "isolation",
                    "dataspace", "pod", "cluster", "vault",
                    "sandbox", "container", "instance", "vm",
                    "node", "host", "region", "bucket",
                    "database", "schema")
       for suffix in ("id", "key", "name", "title", "handle",
                      "urn", "arn", "slug", "ref", "uuid",
                      "guid", "code")})


# company-check-f: bare company stems and the franchisee/
# licensee/dealer/retailer/wholesaler/conglomerate/acquirer/
# employer/entity/ultimate-parent/root-company spellings are
# the same ownership declaration beside the canonical keys;
# name/title/handle/urn/arn spellings of the company stems
# too.  Refuse the whole meta fail-closed.
_COMPANY_STEMS = (
    "firm", "enterprise", "business", "corp", "corporation",
    "holding", "subsidiary", "division", "branch",
    "department", "unit", "parent", "affiliate", "franchise",
    "brand", "store", "shop", "merchant", "seller", "vendor",
    "partner", "supplier", "factory", "manufacturer",
    "distributor", "reseller", "franchisee", "licensee",
    "dealer", "retailer", "wholesaler", "conglomerate",
    "acquirer", "employer", "headquarters", "hq",
    "legalentity", "entity", "ultimateparent", "rootcompany",
    "topcompany", "ownercompany", "owningcompany",
    "controllingcompany", "acquiringcompany",
    "registeredcompany", "incorporation", "parentcompany",
    "holdingcompany", "groupcompany")
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    set(_COMPANY_STEMS)
    | {stem + suffix
       for stem in _COMPANY_STEMS
       for suffix in ("id", "slug", "ref", "uuid", "guid",
                      "code", "key", "name", "title", "handle",
                      "urn", "arn")}
    | {"x" + stem + "id" for stem in _COMPANY_STEMS})

# company-check-h: identity stems (principal/member/employee/
# person/human/actor/worker/admin/chief/ceo/founder/...) and
# org-form stems (association/society/union/federation/
# alliance/consortium/trust/foundation/charity/nonprofit/
# cooperative/institution/agency/...) are the same ownership
# declaration beside owner/user/agent and the company stems;
# bare and id/slug/name spellings read as no-Space global.
# Refuse the whole meta fail-closed.
_IDENTITY_ORG_STEMS = (
    "principal", "member", "employee", "staff", "person",
    "human", "identity", "subject", "actor", "worker",
    "operator", "admin", "manager", "chief", "ceo",
    "founder", "director", "executive", "supervisor",
    "controller", "proprietor", "shareholder",
    "stakeholder", "trustee", "nominee", "representative",
    "delegate", "proxy", "association", "society", "union",
    "guild", "chamber", "federation", "confederation",
    "alliance", "coalition", "consortium", "syndicate",
    "cartel", "trust", "foundation", "charity", "nonprofit",
    "cooperative", "collective", "institution", "agency",
    "bureau", "ministry", "authority", "government")
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    set(_IDENTITY_ORG_STEMS)
    | {stem + suffix
       for stem in _IDENTITY_ORG_STEMS
       for suffix in ("id", "slug", "ref", "uuid", "guid",
                      "code", "key", "name", "title", "handle",
                      "urn", "arn")}
    | {"x" + stem + "id" for stem in _IDENTITY_ORG_STEMS})

# tenant-check-d: tenant stems (tenancy/lessee/renter/
# occupant/resident/subtenant/cotenant/lease/lessor/
# landlord, plurals, x-tenant-name) and CJK ownership keys
# (租户/空间/公司/工作空间/组织/账户/所有者/主人/成员/
# 员工/企业/团队/部门) read as no-Space global beside the
# canonical keys; refuse the whole meta fail-closed.
_TENANT_STEMS = (
    "tenant", "tenancy", "lessee", "renter", "occupant",
    "resident", "subtenant", "cotenant", "multitenant",
    "lease", "lessor", "landlord", "tenants", "lessees",
    "renters", "occupants", "residents")
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    set(_TENANT_STEMS)
    | {stem + suffix
       for stem in _TENANT_STEMS
       for suffix in ("id", "slug", "ref", "uuid", "guid",
                      "code", "key", "name", "title", "handle",
                      "urn", "arn")}
    | {"x" + stem + suffix
       for stem in _TENANT_STEMS
       for suffix in ("id", "name", "title", "handle", "urn",
                      "arn", "slug", "ref", "uuid", "guid",
                      "code", "key")})
_CJK_OWNERSHIP_STEMS = (
    "租户", "空间", "公司", "工作空间", "组织", "账户",
    "所有者", "主人", "成员", "员工", "企业", "团队",
    "部门", "单位", "机构")
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    set(_CJK_OWNERSHIP_STEMS)
    | {stem + suffix
       for stem in _CJK_OWNERSHIP_STEMS
       for suffix in ("id", "名称", "名字", "编号", "标识",
                      "代码")})

# tenant-check-e: identifier/reference/number/no/pk/fk and
# external/internal/unique-id spellings, prefixed
# current/active/primary/selected/default/parent/root/
# home/owning spellings, and tenant relation spellings
# (tenant_owner/scope/context/boundary/workspace) read as
# no-Space global beside the id/slug/ref spellings above;
# CJK prefixed/context spellings (当前租户/所属公司/
# 租户上下文/租户范围/标识符) likewise.  Unrelated
# note/count/primary_key/reference keys keep.  Refuse the
# whole meta fail-closed.
_OWNERSHIP_CORE_STEMS = (
    "space", "company", "tenant", "workspace", "org",
    "agent", "bot", "owner", "customer", "client", "team",
    "project", "group", "account", "user", "namespace",
    "scope", "organisation", "organization")
_OWNERSHIP_ALL_STEMS = tuple(dict.fromkeys(
    _OWNERSHIP_CORE_STEMS + _TENANT_STEMS + _COMPANY_STEMS
    + _IDENTITY_ORG_STEMS))
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    {stem + suffix
     for stem in _OWNERSHIP_ALL_STEMS
     for suffix in ("identifier", "identifierid", "reference",
                    "referenceid", "number", "no", "pk", "fk",
                    "externalid", "internalid", "uniqueid",
                    "externalidentifier")}
    | {"x" + stem + suffix
       for stem in _OWNERSHIP_ALL_STEMS
       for suffix in ("identifier", "reference", "number")}
    | {prefix + stem + suffix
       for prefix in ("current", "active", "primary",
                      "selected", "default", "parent",
                      "root", "home", "owning")
       for stem in _OWNERSHIP_CORE_STEMS + _TENANT_STEMS
       for suffix in ("", "id", "name", "identifier")}
    | {"tenant" + suffix
       for suffix in ("owner", "scope", "context",
                      "boundary", "partition", "domain",
                      "workspace", "company", "org",
                      "account", "space")}
    | {stem + suffix
       for stem in ("space", "company")
       for suffix in ("owner", "scope", "context")})
_OWNERSHIP_SYNONYMS = _OWNERSHIP_SYNONYMS | frozenset(
    {prefix + stem
     for prefix in ("当前", "所属", "默认", "主要")
     for stem in _CJK_OWNERSHIP_STEMS}
    | {stem + suffix
       for stem in _CJK_OWNERSHIP_STEMS
       for suffix in ("上下文", "范围", "标识符", "所有者")})


def ownership_meta_view(meta: Any) -> Optional[Dict[str, Any]]:
    """Exact-str-key view of ownership meta, or None.

    Evil dict hooks never run (unbound items iteration); a
    shadow spelling of space_id/company_id/agent_id (ZWSP,
    fullwidth, upper-case) refuses the whole meta instead of
    reading as "no Space given" and landing global
    (company-check-b).  Unrelated keys pass through untouched.
    """
    if not isinstance(meta, dict):
        return None
    out: Dict[str, Any] = {}
    seen = set()
    scanned = 0
    for key, value in dict.items(meta):
        scanned += 1
        # company-check-e: a 1000-key garbage prefix hid the
        # true ownership beside it; scan wide, refuse only
        # past the wide cap.
        if type(key) is not str or len(key) > 256 \
                or scanned > 100000:
            return None
        squashed = shadow_key_or_none(key)
        # space-check-f: leet ownership keys (``space_1d`` /
        # ``sp4ce_id``) read as no-Space global beside the
        # canonical spelling; judgement delegates to the
        # retention shadow-word authority.
        candidates = _shadow_candidates(key) | {squashed} \
            | _namespace_key_candidates(key)
        if candidates & _OWNERSHIP_SQUASHED \
                and key not in _OWNERSHIP_KEYS:
            return None
        if candidates & _OWNERSHIP_SYNONYMS:
            return None
        canonical = _canonical_key(key)
        # space-check-e: punctuation-only garbage keys collide
        # on the empty canonical key and hid true ownership;
        # they carry no identity and are dropped, never eat
        # the judgement of the real keys beside them.
        if not canonical:
            continue
        if canonical in seen:
            return None
        seen.add(canonical)
        out[key] = value
    return out


def space_id_or_none(value: Any) -> Optional[str]:
    """Canonical bounded single-token Space/company/legacy id.

    Fullwidth/NFD spellings fold to the one identity (a shadow
    spelling must not address a second Space); reserved,
    opaque, invisible/noncharacter and substanceless
    ids are refused.  Raw length is judged before any strip
    scan of megabyte padding.
    """
    if not isinstance(value, str) \
            or str.__len__(value) > _RAW_ID_MAX:
        return None
    # ci57: store-generated sp-/co-/of- hex16 ids are canonical and
    # hot (every Space resolve re-judges them); the full shadow/
    # secret battery cost ~70ms/id and broke the 5ms decision
    # budget. Exact generated shape only, no widening.
    if type(value) is str and re.fullmatch(
            r"(?:sp|co|of)-[0-9a-f]{16}|(?:space|stask|bot)-[0-9a-f]{12}",
            value):
        # Legacy SpaceStore-generated space-/stask- hex12 ids are
        # the same exact generated shape; the full battery
        # randomly refused some hex suffixes as secret-shaped,
        # dropping real Spaces from list_spaces (ci40266).
        return value
    text = unicodedata.normalize("NFKC", str.__str__(value)).strip()
    ident = member_space_id_or_none(text)
    from .grant_value import (
        _encoded_shadow, _leading_mark, _named_entity_shadow)
    from .principal_names import (
        identity_edge_refused, identity_shape_refused)
    # isolation-check-b: entity/injection/edge ids
    # (``alice&ampbob``/``alice;bob``/``.alice``/``[alice]``/
    # ideographic-stop ``alice。bob``) posed as Spaces beside
    # the bare id; entity judgement delegates to grant, shape/
    # edge judgement to principal_names, no second table.
    # ``alice.bob``/``AT&T``/café keep.
    if ident is None or _leading_mark(ident) \
            or _qp_shadow(ident) or _unicode_dash_shadow(ident) \
            or _encoded_shadow(ident) \
            or _named_entity_shadow(ident) \
            or identity_shape_refused(ident) \
            or identity_edge_refused(ident) \
            or any(ch in ";|<>?#,\u3002" for ch in ident) \
            or _namespace_shadow(ident) \
            or _label_shadow(ident) \
            or _has_invisible(ident) \
            or not _has_substance(ident) \
            or _leet_reserved(ident) \
            or _glued_label(ident) \
            or _secret_variant(ident):
        return None
    squashed = ident.replace(" ", "").casefold()
    if squashed in _RESERVED_IDS \
            or squashed.startswith(_RESERVED_PREFIXES):
        return None
    # Windows-alias ids (CON/trailing dot/ADS colon) are not
    # Spaces (space-check-c); component judgement delegates
    # to the path authority.
    if component_or_none(ident) is None:
        return None
    return ident


def space_epoch(value: Any) -> float:
    result = member_epoch(value)
    if result > time.time() + 300:
        return 0.0
    return result + 0.0


def _exact_copy(value: Any) -> Optional[str]:
    return str.__str__(value) if isinstance(value, str) else None


def _canonical_key(key: str) -> str:
    # Homoglyph/filler spellings are the same key
    # (space-check-c); separator/camel spellings too
    # (space-check-d: ``space-id``/NBSP/``spaceId`` beside
    # ``space_id``).  Judgement spelling delegates to the
    # principal shadow-fold authority, then squashes to
    # letters/digits only.
    from .principal_names import shadow_fold_text
    # isolation-check: percent-encoded spellings are the same
    # key (``space%5fid``/``%73pace_id``/double-encoded beside
    # ``space_id``); bounded decode before judgement, invalid
    # percent text (``discount%``) stays literal.
    # isolation-check-b: entity/escape/QP spellings too
    # (``space&#95;id``/``space\\u005fid``/``space=5Fid``);
    # decoding delegates to the protocol and threat
    # authorities, never a second decoder here.
    folded = key
    if any(ch in folded for ch in "&%\\="):
        from .protocol_value import decoded_identity_text
        from .threat_value import _decode_encoded
        folded = decoded_identity_text(
            _decode_encoded(decoded_identity_text(folded)))
    folded = unicodedata.normalize("NFKC", folded)
    folded = "".join(
        ch for ch in folded if not _invisible_char(ch))
    folded = shadow_fold_text(folded).casefold()
    return "".join(
        ch for ch in folded
        if unicodedata.category(ch)[0] in "LN")


def _row_view(row: Any) -> Optional[Dict[str, Any]]:
    """Exact-str-key view of a stored row, or None.

    Evil dict/str-subclass hooks never run (unbound items
    iteration); shadow duplicate keys (NBSP/invisible/fullwidth
    spellings of one column) refuse the whole row instead of
    presenting two identities.
    """
    if not isinstance(row, dict):
        return None
    out: Dict[str, Any] = {}
    seen = set()
    scanned = 0
    for key, value in dict.items(row):
        scanned += 1
        # company-check-e: garbage prefix hid the true row.
        if type(key) is not str or len(key) > 256 \
                or scanned > 100000:
            return None
        canonical = _canonical_key(key)
        # space-check-e: punctuation-only garbage keys collide
        # on the empty canonical key and hid the true row.
        if not canonical:
            continue
        # space-check-f: a leet shadow key (``0wner`` beside
        # ``owner``) presented a second identity in one row.
        candidates = _shadow_candidates(key) | {canonical} \
            | _namespace_key_candidates(key)
        if candidates & seen:
            return None
        seen |= candidates
        out[key] = value
    return out


def _canonical_id(row: Dict[str, Any], key: str) -> Optional[str]:
    ident = space_id_or_none(row.get(key))
    if ident is None or ident != _exact_copy(row.get(key)):
        return None
    return ident


def _canonical_owner(row: Dict[str, Any]) -> Optional[str]:
    owner = company_owner_or_none(row.get("owner"))
    if owner is None or owner != _exact_copy(row.get("owner")):
        return None
    return owner


def auth_space_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one authoritative Space row, or None when it is
    not a canonical Space (garbage rows skipped fail-closed)."""
    row = _row_view(row)
    if row is None:
        return None
    space_id = _canonical_id(row, "space_id")
    company_id = _canonical_id(row, "company_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if space_id is None or company_id is None or name is None \
            or owner is None:
        return None
    out: Dict[str, Any] = {
        "space_id": space_id,
        "company_id": company_id,
        "name": name,
        "owner": owner,
        "created_at": space_epoch(row.get("created_at")),
    }
    if "company_name" in row:
        company_name = space_name_or_none(row.get("company_name"))
        if company_name is None:
            return None
        out["company_name"] = company_name
    return out


def company_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one company row, or None when not canonical."""
    row = _row_view(row)
    if row is None:
        return None
    company_id = _canonical_id(row, "company_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if company_id is None or name is None or owner is None:
        return None
    out: Dict[str, Any] = {
        "company_id": company_id,
        "name": name,
        "owner": owner,
        "created_at": space_epoch(row.get("created_at")),
    }
    if "space_id" in row:
        space_id = _canonical_id(row, "space_id")
        if space_id is None:
            return None
        out["space_id"] = space_id
    if "space_name" in row:
        space_name = space_name_or_none(row.get("space_name"))
        if space_name is None:
            return None
        out["space_name"] = space_name
    return out


def legacy_map_row_out(row: Any) -> Optional[Dict[str, Any]]:
    row = _row_view(row)
    if row is None:
        return None
    legacy_id = _canonical_id(row, "legacy_space_id")
    space_id = _canonical_id(row, "space_id")
    company_id = _canonical_id(row, "company_id")
    if legacy_id is None or space_id is None or company_id is None:
        return None
    return {
        "legacy_space_id": legacy_id,
        "space_id": space_id,
        "company_id": company_id,
        "migrated_at": space_epoch(row.get("migrated_at")),
    }


def _count_or_zero(value: Any) -> int:
    return value if type(value) is int \
        and 0 <= value <= _COUNT_MAX else 0


def legacy_space_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one legacy collaboration-Space row, or None."""
    row = _row_view(row)
    if row is None:
        return None
    space_id = _canonical_id(row, "space_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if space_id is None or name is None or owner is None:
        return None
    created = space_epoch(row.get("created_at"))
    out: Dict[str, Any] = {
        "space_id": space_id,
        "name": name,
        "intro": wall_intro_out(row.get("intro")),
        "owner": owner,
        "created_at": created,
        "updated_at": max(created, space_epoch(row.get("updated_at"))),
    }
    for key in ("member_count", "task_count"):
        if key in row:
            out[key] = _count_or_zero(row.get(key))
    return out


def legacy_member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    row = _row_view(row)
    if row is None:
        return None
    space_id = _canonical_id(row, "space_id")
    # Same principal judgement as the owner face
    # (redteam-check-d: joiner-spelled "alice" rode legacy
    # membership as a second principal while company_owner
    # refused it).
    principal = company_owner_or_none(row.get("principal"))
    # space-check-e: encoded role (``own&#101;r``) read
    # invalid beside the role authority that folds it true;
    # judgement delegates to parse_space_role, no raw check.
    from ..company_space.roles import parse_space_role
    role = parse_space_role(row.get("role"))
    if space_id is None or principal is None \
            or principal != _exact_copy(row.get("principal")) \
            or role is None:
        return None
    return {
        "space_id": space_id,
        "principal": principal,
        "role": role,
        "joined_at": space_epoch(row.get("joined_at")),
    }


def legacy_task_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one legacy wall-task row via the wall authority.

    Rows written by the old swapped-column add_task (status
    holds the assignee, assignee holds ``todo``) read back
    un-swapped when unambiguous; stored rows never rewritten.
    """
    row = _row_view(row)
    if row is None:
        return None
    space_id = _canonical_id(row, "space_id")
    if space_id is None:
        return None
    item = dict(row)
    status = item.get("status")
    assignee = item.get("assignee")
    if not (type(status) is str and status in WALL_STATUSES) \
            and type(assignee) is str and assignee in WALL_STATUSES:
        item["status"], item["assignee"] = assignee, status or ""
    cleaned = wall_task_out(item, space_id=space_id, record_id="")
    if cleaned is None or not cleaned["item_id"]:
        return None
    cleaned.pop("_record_id", None)
    return cleaned


# -- company-check 2026-12-27: office / bot binding / file map --
OFFICE_LAYOUT_KEYS = frozenset(
    {"theme_color", "scale", "cutaway", "style", "zones",
     "furniture", "view"})
OFFICE_STATUSES = frozenset({"initializing", "ready", "failed"})
FILE_MAP_AREAS = PRIVATE_SHARED_AREAS


def _exact_text(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return str.__str__(value)


def bot_id_or_none(value: Any) -> Optional[str]:
    """Canonical bounded single-token bot id; reserved refused."""
    return space_id_or_none(value)


def _department_shadow(text: str) -> bool:
    """Second-label department spellings (department-check-c).

    Wrapped/trailing-variant/overlay departments (``[sales]`` /
    ``sales•`` / strike-overlay) rode bind_bot/binding beside
    the bare label while the registry face (profile-check-g)
    already refused them -- one department, two labels,
    department-shared memory split.  Non-ASCII namespace
    spellings (``human<CJK>alice``) rode beside the ASCII
    namespace refusal, and leet reserved placeholders
    (``nu11`` / ``undef1ned`` / ``gl0bal_legacy``) rode beside
    the bare reserved refusal.  Judgement delegates to the
    principal/catalog/grant/retention authorities; ordinary
    label punctuation (``sales, ops`` / ``R&D``) keeps.
    """
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _nonascii_separator_copies
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused)
    from .retention_value import shadow_word
    if overlay_mark_refused(text) \
            or identity_edge_refused(text) \
            or identity_shape_refused(text) \
            or _encoded_variant_refused(text):
        return True
    reserved = {"null", "undefined", "none", "na",
                "globallegacy"}
    if shadow_word(text) in reserved \
            or shadow_word(text.replace("1", "i")) in reserved:
        return True
    return any(_namespace_shadow(copy, colon=True)
               for copy in _nonascii_separator_copies(text))


def _department_pii_or_secret(text: str) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive department.

    department-check-d: ``身份证号-<number>`` /
    ``voter-id-<value>`` / ``magic_link-<value>`` rode
    bind_bot/registry beside the tag (tag-check-d) and
    filename (company-check-f) faces that already refused
    them, and leet ``passw0rd``/``s3cret``/``t0ken`` rode
    beside the tag/layout faces.  Judgement delegates to the
    redaction/privacy/retention authorities; bare topic
    labels (``password manager`` / ``token count`` /
    ``magic link``) carry no value and keep.
    """
    import re as _re
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key, pii_violations
    from .retention_value import _joined_secret
    # No colon-folded copy: ``password-manager`` prose keeps
    # (company-check-f filename precedent); the prefix-token
    # judgement below still catches labelled values.
    for copy in {text, text.replace("-", " "),
                 text.replace("_", " ")}:
        if pii_violations(copy) or _joined_secret(copy):
            return True
    tokens = [t for t in _re.split(r"[-_ ]+", text) if t]
    for token in tokens:
        if _is_plaintext_field(token) and any(
                ch.isdigit() or ch == "@" for ch in token):
            return True
    for cut in range(1, len(tokens)):
        prefix = "_".join(tokens[:cut])
        rest = "".join(tokens[cut:])
        if (_is_pii_key(prefix)
                or _is_plaintext_field(prefix)) \
                and (any(ch.isdigit() for ch in rest)
                     or len(rest) >= 12):
            return True
    return False


def department_or_none(value: Any) -> Optional[str]:
    """Bounded single-line department; empty reads unset ''."""
    if value is None:
        return ""
    text = _exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    # department-check-d: colon/comma spacing variants
    # (``Team : Alpha`` / ``Team:  Alpha`` / ``sales , ops``)
    # split one department into two labels or refused beside
    # the registry face that folded double spaces; fold space
    # runs and space-before-punctuation to the one label.
    # Tab stays refused by the label face below.
    import re as _re
    text = _re.sub(r" +([:,])", r"\1",
                   _re.sub(r" {2,}", " ", text.strip()))
    judged = _label_judged(text, 128)
    if judged is not None:
        return None if _department_shadow(judged) \
            or _department_pii_or_secret(judged) else judged
    # ci38: a department title "Team: Alpha" is prose, not a
    # namespace identity (team:alpha).  Colon+space with a
    # container head keeps; actor heads (agent: alice) refuse.
    m = _re.fullmatch(r"([A-Za-z][A-Za-z ]{0,30}): (\S.*)", text)
    if m and m.group(1).strip().casefold() not in (
            "agent", "human", "bot", "user", "owner", "role",
            "principal", "system", "space", "company", "admin",
            "root", "session", "device", "jarvis", "ceo",
            "employee", "member", "null", "none", "undefined"):
        from .catalog_value import label_or_none as _label
        from .grant_value import _encoded_shadow, _named_entity_shadow
        judged = _label(text, 128, allow_reserved=True)
        # space-check-e: the colon-prose fallback bypassed
        # secret/entity/filler judgement (QP secret and
        # entity spellings landed as departments).
        # company-check-e: encoded/namespace/reserved tails
        # (alice%26bob, agent.alice, null) rode the same
        # fallback beside the label face that refused them.
        tail = m.group(2).strip()
        # department-check-c: wrapped/variant/overlay/non-ASCII
        # namespace/leet-reserved tails rode the same fallback
        # beside the bare department face that refused them.
        if judged is None or _secret_variant(judged) \
                or _named_entity_shadow(judged) \
                or _encoded_shadow(judged) or _qp_shadow(judged) \
                or _namespace_shadow(tail, colon=True) \
                or _reserved_or_homoglyph(tail) \
                or _department_shadow(judged) \
                or _department_shadow(tail) \
                or _token_shadow(judged) \
                or _token_shadow(tail) \
                or _department_pii_or_secret(judged) \
                or _department_pii_or_secret(tail) \
                or filler_or_noncharacter(judged) \
                or _has_invisible(judged):
            return None
        return judged
    return None


# department-check-d: synonym department keys are the same
# department declaration beside the canonical key; in a
# binding row they presented a second department, or read as
# unset alone beside the ownership-meta face that already
# refused bare team/division/unit.  Refuse the whole row
# fail-closed; unrelated keys (note/author/token_count) keep.
_DEPARTMENT_SYNONYMS = frozenset(
    {stem + suffix
     for stem in ("dept", "division", "unit", "team", "group",
                  "section", "branch", "department")
     for suffix in ("", "id", "name", "title", "handle",
                    "urn", "arn", "slug", "ref", "uuid",
                    "guid", "code", "key")}
    - {"department"})


def binding_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Canonical bot-binding row or None (garbage skipped)."""
    row = _row_view(row)
    if row is None:
        return None
    for key in row:
        if key != "department" and (
                _shadow_candidates(key)
                | {_canonical_key(key)}) \
                & _DEPARTMENT_SYNONYMS:
            return None
    bot_id = bot_id_or_none(row.get("bot_id"))
    company_id = _canonical_id(row, "company_id")
    space_id = _canonical_id(row, "space_id")
    dept = department_or_none(row.get("department"))
    if bot_id is None or bot_id != _exact_copy(row.get("bot_id")) \
            or company_id is None or space_id is None or dept is None:
        return None
    return {"bot_id": bot_id, "company_id": company_id,
            "space_id": space_id, "department": dept,
            "created_at": space_epoch(row.get("created_at"))}


def _strict_json_object(text: Any) -> Dict[str, Any]:
    """Strict JSON object: duplicate keys / NaN / garbage -> {}."""
    import json

    if not isinstance(text, str) or len(text) > 65536:
        return {}

    from src.common.json_codec import strict_object_pairs as no_dup, finite_parse_float

    def no_const(_v):
        raise ValueError("non-finite")

    try:
        parsed = json.loads(str.__str__(text),
                            object_pairs_hook=no_dup,
                            parse_constant=no_const, parse_float=finite_parse_float)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _clean_layout_value(value: Any, budget: list, depth: int = 0):
    """Deep-copy one layout value, or None when garbage.

    Exact types only (evil subclass hooks never run), bounded
    nodes/chars/depth, finite numbers (-0.0 normalised), and
    secret/invisible text refuses the whole layout.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is str:
        budget[1] -= len(value)
        # isolation-check-b: filler glyphs rode layout text as
        # invisible shadow twins while name/id/path faces
        # refused them; judgement delegates to path authority.
        # space-check-e: entity spellings rode layout text too.
        from .grant_value import _named_entity_shadow
        if budget[1] < 0 or _has_invisible(value) \
                or _qp_shadow(value) \
                or filler_or_noncharacter(value) \
                or _shadow_glyph(value) \
                or _named_entity_shadow(value) \
                or _token_shadow(value) \
                or _secret_variant(value):
            return None
        return value
    if type(value) is list:
        out = []
        for item in value:
            cleaned = _clean_layout_value(item, budget, depth + 1)
            if cleaned is None and item is not None:
                return None
            out.append(cleaned)
        return out
    if type(value) is dict:
        out = {}
        seen = set()
        for key, item in value.items():
            if type(key) is not str or len(key) > 256 \
                    or _qp_shadow(key) \
                    or _has_invisible(key) \
                    or filler_or_noncharacter(key) \
                    or _shadow_glyph(key) \
                    or _secret_variant(key):
                return None
            canonical = _canonical_key(key)
            # space-check-e: punctuation-only garbage keys
            # collide on the empty canonical key and hid the
            # true layout; synonym/encoded secret keys
            # (``jwt``/``&#97;pi_key``) rode layout zones --
            # sensitive-key judgement delegates to event.
            if not canonical:
                continue
            # isolation-check-c: wrapped/variant/overlay keys
            # (``[author]``/``alice•bob``) rode layouts beside
            # the name/id faces that refused them.
            if _label_shadow(key):
                return None
            from .event_value import _sensitive_key
            from .grant_value import (
                _named_entity_shadow as _entity_shadow_key)
            from .privacy_value import _is_plaintext_field
            from .redaction import _is_pii_key
            # space-check-f: leet secret keys (``passw0rd`` /
            # ``t0ken``) rode layouts beside the synonym keys
            # already refused; judgement delegates to privacy.
            # company-check-f: labelled PII keys (身份证号 /
            # voter_id / credit_score) rode layout values
            # beside the text face that refused them;
            # judgement delegates to redaction.
            if _sensitive_key(canonical) \
                    or _is_plaintext_field(key) \
                    or _is_pii_key(key) \
                    or _entity_shadow_key(key):
                return None
            # isolation-check-c: a leet shadow key (``4uthor``
            # beside ``author``) presented a second identity
            # in one layout beside the row face that refused it.
            candidates = _shadow_candidates(key) | {canonical}
            if candidates & seen:
                return None
            seen |= candidates
            cleaned = _clean_layout_value(item, budget, depth + 1)
            if cleaned is None and item is not None:
                return None
            out[key] = cleaned
        return out
    return None


def office_layout_out(value: Any) -> Dict[str, Any]:
    """Stored layout read surface: only design keys survive.

    The dict face is judged exactly like the strict JSON face
    (space-check-b: secret/NaN/unbounded/evil-key layouts rode
    raw and the returned dict aliased the caller's).
    """
    parsed = _strict_json_object(value) if isinstance(value, str) \
        else (value if isinstance(value, dict) else {})
    if not isinstance(parsed, dict):
        return {}
    # isolation-check-b: the dict face scanned unbounded
    # garbage keys (200k keys ~7s) while row/meta faces cap
    # at 1000; design keys are seven, refuse past the cap.
    if len(parsed) > 1000:
        return {}
    design_canonical = {_canonical_key(k)
                        for k in OFFICE_LAYOUT_KEYS}
    out: Dict[str, Any] = {}
    seen = set()
    budget = [1000, 65536]
    for key, item in dict.items(parsed):
        if type(key) is not str or len(key) > 256:
            return {}
        canonical = _canonical_key(key)
        # space-check-e: punctuation-only garbage keys hid
        # the true design keys beside them.
        if not canonical:
            continue
        if canonical in seen:
            return {}
        seen.add(canonical)
        if key not in OFFICE_LAYOUT_KEYS:
            # company-check-e: a shadow design key
            # (theme&#95;color/Scale) half-read the layout
            # beside the exact spelling; refuse whole.
            if canonical in design_canonical:
                return {}
            continue
        cleaned = _clean_layout_value(item, budget)
        if cleaned is None and item is not None:
            return {}
        out[key] = cleaned
    return out


def _vocab_word(value: Any) -> str:
    """Judged vocabulary spelling, '' when garbage.

    space-check-e: encoded vocabulary (``r&#101;ady`` /
    ``pr&#105;vate``) read the wrong word beside the event
    authority that decodes it true; decoding delegates to
    the protocol authority.
    """
    text = _exact_text(value)
    if text is None or len(text) > 256:
        return ""
    from .protocol_value import decoded_identity_text
    from .threat_value import _decode_encoded
    # company-check-e: QP vocabulary (=70rivate) read the
    # wrong word beside entity/percent spellings.
    decoded = "".join(
        ch for ch in unicodedata.normalize(
            "NFKC", _decode_encoded(decoded_identity_text(text)))
        if not _invisible_char(ch)).strip().casefold()
    # space-check-f: wrapped/leet vocabulary (``[private]`` /
    # ``pr1vate`` / ``[ready]``) read the wrong word beside
    # the encoded spellings already folded true; judgement
    # delegates to the retention shadow-word authority.
    from .retention_value import shadow_word
    shadow = shadow_word(decoded.replace("1", "i"))
    return shadow or decoded


def office_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Canonical office row; garbage fields read neutral."""
    row = _row_view(row)
    if row is None:
        return None
    office_id = _canonical_id(row, "office_id")
    company_id = _canonical_id(row, "company_id")
    space_id = _canonical_id(row, "space_id")
    if office_id is None or company_id is None or space_id is None:
        return None
    version = row.get("version")
    attempts = row.get("init_attempts")
    template = _label_judged(row.get("template"), 64)
    scene = _label_judged(row.get("scene_id"), 256)
    status = _vocab_word(row.get("status"))
    created = space_epoch(row.get("created_at"))
    return {
        "office_id": office_id, "company_id": company_id,
        "space_id": space_id,
        "scene_id": scene or "",
        "template": template or "default",
        "layout": office_layout_out(row.get("layout")),
        "status": status if status in OFFICE_STATUSES else "failed",
        "version": version if type(version) is int
        and 1 <= version <= _VERSION_MAX else 0,
        "init_attempts": attempts if type(attempts) is int
        and 0 <= attempts <= _VERSION_MAX else 0,
        "created_at": created,
        "updated_at": max(created, space_epoch(row.get("updated_at"))),
    }


def rel_path_or_none(value: Any, *, allow_empty: bool = False
                     ) -> Optional[str]:
    """Canonical bounded relative path, else None.

    Every segment is judged by the path authority (ADS colon,
    Windows reserved stems, trailing dot/space, invisible and
    secret names refused); NFC/Zs spellings are one path.
    """
    if not isinstance(value, str) \
            or str.__len__(value) > _RAW_ID_MAX:
        return None
    text = unicodedata.normalize("NFC", str.__str__(value)).strip()
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    if not text:
        return "" if allow_empty is True else None
    if len(text) > 1024 or "\\" in text or text.startswith("/") \
            or _has_invisible(text) or _shadow_glyph(text) \
            or any(ch in text for ch in "∕⁄⧵⧸╱╲／＼"):
        # Unicode slash spellings are shadow separators beside
        # the ASCII path (redteam-check-n).
        return None
    # redteam-check-l: percent-encoded traversal (%2e%2e, ..%2f,
    # %5c, double-encoded %252e) and shell/env expansion
    # ($HOME, ${HOME}, %USERPROFILE%) are shadow spellings of
    # escaping the Space, never literal relative paths.
    import re as _re
    if _re.search(r"%(?:25)?(?:2e|2f|5c)", text, _re.IGNORECASE) \
            or _re.search(r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*"
                          r"|%[A-Za-z_][A-Za-z0-9_]*%", text):
        return None
    # redteam-check-p: ~user/... is shell home expansion, a
    # shadow spelling of escaping the Space (~draft later in
    # the path stays a literal filename).
    if text.startswith("~"):
        return None
    # space-check-e: entity path (``alice&ampbob.txt``) posed
    # beside the bare file while the id face refused it.
    from .grant_value import _named_entity_shadow
    if _named_entity_shadow(text) or _qp_shadow(text):
        return None
    # company-check-f: labelled PII / synonym-secret
    # filenames (身份证号-<号码>.txt / voter-id-<value> /
    # invite_code-<value>) rode rel paths beside the archive
    # members already refused; filename separators hide the
    # label colon/space, so judge a separator-folded copy
    # and label-prefix tokens, delegating to redaction /
    # privacy.  Prose filenames (password-manager /
    # credit-score-explained) keep: no digit/long value tail.
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key, pii_violations

    # ci53218272052 shard10: a store-generated id segment
    # (spaces/sp-<hex16>/accounts/<owner>, the migration
    # new_rel) randomly (~1% each) reads as a mod-97-valid
    # IBAN once separators fold to spaces and following
    # segments become IBAN groups, and as a leet glued
    # label (``..._tel``/``..._dob`` shadow suffixes),
    # refusing the migration map.  Exact generated shape
    # only (same shape space_id_or_none canonicalises,
    # ci57): that segment is an id, not labelled PII, so
    # the PII/label/secret probes neutralise or skip it;
    # every other segment still judges.
    def _generated(segment: str) -> bool:
        return _re.fullmatch(
            r"(?:sp|co|of)-[0-9a-f]{16}"
            r"|(?:space|stask|bot)-[0-9a-f]{12}",
            segment) is not None

    pii_probe = "/".join(
        "id" if _generated(segment) else segment
        for segment in text.split("/"))
    folded = _re.sub(r"[-_/.]+", " ", pii_probe)
    if pii_violations(pii_probe) or pii_violations(folded):
        return None
    for segment in text.split("/"):
        if _generated(segment):
            continue
        stem = segment.rsplit(".", 1)[0] \
            if "." in segment else segment
        tokens = [t for t in _re.split(r"[-_]+", stem) if t]
        for cut in range(1, len(tokens)):
            prefix = "_".join(tokens[:cut])
            rest = "".join(tokens[cut:])
            if (_is_pii_key(prefix)
                    or _is_plaintext_field(prefix)) \
                    and (any(ch.isdigit() for ch in rest)
                         or len(rest) >= 12):
                return None
        # company-check-h: glued labels (信用分750 /
        # 银行卡<号码> / magiclink<value> / voterid<value>)
        # rode beside the separated spellings refused above;
        # judge squashed-stem label prefixes the same way,
        # delegating to redaction / privacy.
        # tenant-check-d: underscore-split label spellings
        # (``creditcard`` -> ``credit_card``) rode filenames
        # too; the glued judgement above is the one authority.
        if _glued_label(stem):
            return None
    parts = text.split("/")
    for part in parts:
        # space-check-f: wrapped/variant/overlay segments
        # (``[alice].txt``/``alice•bob.txt``) posed beside
        # the bare file while archive members refused them.
        stem = part.rsplit(".", 1)[0] \
            if "." in part[1:] else part
        # Hidden segment / tilde-draft filename are literal
        # relative paths (redteam-check-l/p); ~user at path
        # start already refused above.
        probe = part[1:] if part[:1] in (".", "~") else part
        probe_stem = stem[1:] if stem[:1] in (".", "~") else stem
        if component_or_none(part) is None \
                or _label_shadow(probe) \
                or _label_shadow(probe_stem) \
                or not _has_substance(part.lstrip(".")):
            return None
    # ci49: labelled judgement refused prose filenames
    # (credit-score-explained.txt); labelled PII/secret
    # filenames with a value tail judge above, here only
    # actual credential shapes refuse.
    from .grant_value import _split_secret
    from .redaction import contains_secret
    joined = pii_probe.replace("/", "")
    if contains_secret(joined) or _split_secret(joined):
        return None
    return text


def manifest_or_none(value: Any) -> Optional[list]:
    """Manifest = bounded list of relative paths, never bare str.

    Exact list/tuple only (evil iter hooks never run); shadow
    spellings (NFC/fullwidth/case) are one file, first wins.
    """
    # isolation-check-c: a duplicate prefix ate the entry
    # cap and hid the true file beside it; scan wide, cap
    # distinct judged files.
    if type(value) not in (list, tuple) or len(value) > 100000:
        return None
    out = []
    seen = set()
    total = 0
    for item in value:
        rel = rel_path_or_none(item)
        if rel is None:
            return None
        # Homoglyph twins are one file (redteam-check-d);
        # judgement spelling delegates to the principal
        # shadow-fold authority.
        from .principal_names import shadow_fold_text
        canonical = shadow_fold_text(rel)
        if canonical not in seen:
            if len(out) >= 10000:
                return None
            total += len(rel)
            if total > 1_000_000:
                return None
            seen.add(canonical)
            out.append(rel)
    return sorted(out)


def area_or_none(value: Any) -> Optional[str]:
    """File-map area vocabulary; shadow spellings read true."""
    folded = _vocab_word(value)
    return folded if folded in FILE_MAP_AREAS else None


def file_map_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Canonical file-space-map row or None (garbage skipped)."""
    import json

    row = _row_view(row)
    if row is None:
        return None
    owner_raw = row.get("owner")
    if type(owner_raw) is str and owner_raw == "":
        owner: Optional[str] = ""
    else:
        owner = company_owner_or_none(owner_raw)
        if owner is not None and owner != _exact_copy(owner_raw):
            owner = None
    space_id = _canonical_id(row, "space_id")
    area = area_or_none(row.get("area"))
    legacy = rel_path_or_none(row.get("legacy_rel"), allow_empty=True)
    new = rel_path_or_none(row.get("new_rel"), allow_empty=True)
    manifest_raw = row.get("manifest")
    if isinstance(manifest_raw, str):
        if str.__len__(manifest_raw) > 2_000_000:
            manifest = None
        else:
            try:
                manifest = manifest_or_none(
                    json.loads(str.__str__(manifest_raw)))
            except Exception:
                manifest = None
    else:
        manifest = manifest_or_none(manifest_raw)
    if owner is None or space_id is None or area is None \
            or legacy is None or new is None or manifest is None:
        return None
    return {"owner": owner, "space_id": space_id, "area": area,
            "legacy_rel": legacy, "new_rel": new,
            "manifest": json.dumps(manifest, ensure_ascii=False),
            "migrated_at": space_epoch(row.get("migrated_at"))}
