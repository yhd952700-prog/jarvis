"""Space membership shape judgement (member-check-b 2026-12-26).

Single authority for what a ``space_memberships`` row may look
like on read and how member-surface arguments are judged.
Principal judgement delegates to ``principal_names`` (canonical
principal, ``role:`` reserved names refused), space-id shape to
``record_value``, role vocabulary to ``company_space.roles``.

Before this, the member faces judged almost nothing beyond the
write-side principal/role: a list ``space_id`` crashed sqlite
binding (ProgrammingError, not a clean miss); legacy rows rode
back raw -- a shadow row ``' human:bob '`` was invisible to bob,
undeletable, and coexisted with a second canonical bob row; a
pre-CHECK ``role='OWNER'``/``'superuser'`` row and a reserved
``role:admin`` admin row listed as members (the reserved row
even resolved and could add members); ``created_at`` inf/text
rode into gateway JSON; ``required_roles='owner'`` was iterated
character by character and refused the owner; and a bare-string
``owners='alice'`` visibility set matched member ``'a'``.

Read faces fail closed without promoting legacy garbage: a row
is a membership only when its stored space_id/principal_id are
already canonical and its role is exactly a Space role; anything
else is skipped (never rewritten, never upgraded into access).
A garbage ``created_at`` reads 0.0.  ``required_roles``: a bare
string is ONE role; specified-but-all-invalid reads ``()`` so
the caller denies instead of allowing any member.

Member residual (member-check 2026-12-27): the squad members
(``src/team/store.py``), the gateway member projection, and the
ai team_store members judged almost nothing -- container
kind/name/model/agent ``str()``-rode into storage (secret repr
included), a container owner/id crashed sqlite binding,
``active="false"`` read enabled on write and in the projection,
huge names were stored unbounded, and legacy garbage rows
(blob name, ``active=2``/``"false"``, inf/text epochs, unknown
ai role/status) rode back raw.  Text/flag/base-url judgement
delegates to ``catalog_value``; garbage writes are refused
without echo, garbage reads are a clean miss, legacy garbage
rows are skipped (never rewritten).

Member residual d (member-check-d 2026-12-27): the dual-engine
member policy contract and its company_space adapter judged no
shapes -- a container space str()-rode (secret repr) into the
sidecar IPC envelope, huge space/existing_role rode unbounded,
unhashable method / bare-string params / non-mapping response
or sidecar outcome crashed, secret-named params rode into the
request, container error reprs and transport/sidecar exception
text echoed, and a container existing_role read None (bypassing
the existing-owner guard).  Contract shapes delegate to
``failure_value``; member authorization keeps no global_legacy
bucket -- garbage space refuses before IPC, garbage
existing_role refuses fail-closed, never None.

Member residual e (member-check-e 2026-12-27): the gateway
space_guard member gates judged no shapes -- is_root="false"/1
read root on every gate, container space/principal/agent
str()-rode as repr lookup keys, a garbage agent id read
unbound, bare-string/dict goal assignees and dict tasks hid
space-bound assignments, garbage group refs crashed, one
garbage membership row killed the visible-space list, a
missing is_root read unlimited scope, and a garbage principal
read root in a zero-account tree.  Only real True is root;
present-but-garbage ids/names/collections fail closed, while
genuinely unset (empty/None) keeps the legacy owner rule.

Member residual f (member-check-f 2026-12-27): shadow/invisible/
consistency shapes -- a giant-int epoch crashed float(), future
epochs pinned member rows fresh, evil dict/role hooks crashed
row reads, fullwidth space/gate ids were second identities
beside the canonical Space (the Space face already folded
NFKC, the member face did not), shadow role/status spellings
read garbage/idle, pure-punctuation names and secret-shaped or
reserved space ids rode in, and required-role / gate-name
collections scanned unbounded (an endless iterable hung the
gate).  Identity folding delegates to ``principal_names``
shadow judgement; stored shadow rows still skip fail-closed,
never promoted.

Member residual g (member-check-g 2026-12-28): homoglyph /
reserved-placeholder identities still rode the member face --
a Cyrillic-homoglyph or ``null``/``none``/``undefined`` space
or principal row read as a canonical membership beside the
real identity, reserved owner/member/agent/model ids rode in
squad rows, and evil str-subclass space/principal/gate values
were promoted to the canonical identity.  Reserved/homoglyph
judgement delegates to ``session_value`` (the session face
already refused these); exact str only, cafe/Chinese kept.

Member residual i (member-check-i 2026-12-28): extended
namespace prefixes (``space:``/``company:``/``system:``/
``member:`` and separator spellings ``human/alice``), Windows
alias/path identities (``CON``/``con.txt``/``alice.``/
``alice:ads``/``a/b``/``../alice``) still rode member/owner/
agent/gate identities beside the bare identity, and private-
use/unassigned codepoints rode space ids.  Namespace
judgement delegates to ``principal_names`` (the one reserved-
identity authority), component judgement to ``path_value``;
model ids keep legitimate colon/slash forms.

Member residual k (member-check-k 2026-12-28): wrapped/tail-
variant identities (``[alice]``/``alice•``), overlay and
non-ASCII-namespace and leet-reserved space ids, labelled PII /
synonym-secret values and leet sensitive spellings rode member
identities and squad name/kind; leet/wrapped shadow row keys
presented a second identity; wrapped/leet team status read
idle (failed revived); a bare email owner was refused.
Judgement delegates to principal_names / catalog / retention /
redaction / privacy authorities; bare email keeps.

Member residual m (member-check-m 2026-12-29): spaced/wrapped
second identities (``teacher account:alice``, ``team nu11``,
wrapped name/email-local), synonym-namespace shadow row keys
(``account:role`` beside the exact field), leet shadow params
keys and bank params in the error envelope, wrapped/leet team
role reading as no row, and an evil str subclass riding the
gate-name collection.  Judgement delegates to the mascot /
principal / catalog / retention authorities; prose, bare email
and model colon/slash forms keep.

Member residual l (member-check-l 2026-12-28): synonym
namespace identities (``account:alice`` and the non-ASCII
separator / leet-stem spellings) rode member model/name/
gate-name beside the bare identity, bank/pin labelled values
(``my pin is <digits>``, spaced credit-score) and dot/slash/
leet labelled values rode member identities and squad
name/kind, and bank/pin/PII/synonym params keys rode the
dual-engine IPC envelope.  Judgement delegates to the mascot
synonym-namespace / labelled-text / secret-key authorities;
bare email, model colon/slash forms and prose keep.
"""

from __future__ import annotations

from src.common.principal_names import (RESERVED_SPACE_IDS,
                                        RESERVED_SPACE_PREFIXES)

import math
import re
import time
import unicodedata
from itertools import islice
from typing import Any, Dict, Optional, Tuple

from ..company_space.roles import SPACE_ROLES, parse_space_role
from .catalog_value import base_url_or_none, flag_or_none, label_or_none
from .path_value import component_or_none
from .principal_names import principal_or_none, shadow_fold_text
from .record_value import record_id_or_none
from .distill_value import bare_email_text
from src.common.policy_value import JOINER_CHARS, has_substance
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_member_method = _failure_method_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import SHADOW_IL_VARIANTS

#: Same epoch ceiling as the other *_value authorities (2100-01-01).
MEMBER_EPOCH_MAX = 4102444800.0


_RESERVED_SPACE_IDS = RESERVED_SPACE_IDS
_RESERVED_SPACE_PREFIXES = RESERVED_SPACE_PREFIXES
_RAW_ID_MAX = 4096


def _invisible_char(ch: str) -> bool:
    if ch in JOINER_CHARS:
        return False
    code = ord(ch)
    # Enclosing marks (Me / U+20D0-U+20F0) are invisible shadow
    # padding (redteam-check-d; principal-check-j shape).
    return unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES \
        or 0x20D0 <= code <= 0x20F0 \
        or ch == "\u034f" or 0xFE00 <= code <= 0xFE0F \
        or 0xE0100 <= code <= 0xE01EF or 0xE0000 <= code <= 0xE007F \
        or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _reserved_or_homoglyph(text: str) -> bool:
    from .session_value import _reserved_or_homoglyph as judge
    return judge(text)


def _secret_variant(text: str) -> bool:
    from .session_value import secret_shaped_text
    compact = "".join(
        ch for ch in shadow_fold_text(text) if not ch.isspace())
    return secret_shaped_text(text) or secret_shaped_text(compact)


_bare_email = bare_email_text


def _labelled_or_secret(text: str) -> bool:
    """Labelled PII / synonym-secret value / leet sensitive
    spelling carried by a member identity or name/kind
    (member-check-k; tag-check-d shape).  Delegates to the
    redaction / retention / privacy authorities; a bare email
    identity and bare topic words keep."""
    if _bare_email(text):
        return False
    # Bank/pin labelled values and dot/slash/leet labelled
    # values (member-check-l): judgement delegates to the
    # mascot labelled-text authority (which delegates to
    # profile/redaction/privacy); spaced leet labels
    # (magic_1ink <value> / credit sc0re 750) fold only the
    # label tokens, the value token keeps its digits, and
    # prose (pin count is 3) keeps.
    from .mascot_value import _labelled_bad_text
    if _labelled_bad_text(text):
        return True
    tokens = text.split()
    if len(tokens) >= 2:
        from .retention_value import _LEET_WORD
        for one in SHADOW_IL_VARIANTS:
            folded = [
                token.translate(_LEET_WORD).replace("l", one, 1)
                if one == "i" else token.translate(_LEET_WORD)
                for token in tokens[:-1]]
            copy = " ".join(folded + [tokens[-1]])
            if copy != text and _labelled_bad_text(copy):
                return True
    from .privacy_value import _is_plaintext_field
    if _is_plaintext_field(text) and (
            "_" in text or "-" in text or "@" in text
            or any(a.isdigit() and b.isalpha()
                   for a, b in zip(text, text[1:]))) and (
            len([c for c in text if c.isdigit()]) >= 2
            or "@" in text
            or any(a.isdigit() and b.isalpha()
                   for a, b in zip(text, text[1:]))):
        return True
    from .redaction import pii_violations
    from .retention_value import _joined_secret
    for copy in {text, text.replace("-", " "),
                 text.replace("-", "\uff1a")}:
        if pii_violations(copy) or _joined_secret(copy):
            return True
    return False


def _row_view(row: Any, fields: Tuple[str, ...]) -> Optional[Dict[str, Any]]:
    """Exact-str-key view of a stored row, or None.

    Evil dict/str-subclass hooks never run (unbound items
    iteration); a shadow spelling of a known field beside the
    exact field refuses the whole row instead of presenting
    two identities (member-check-f)."""
    if type(row) is not dict:
        return None
    out: Dict[str, Any] = {}
    from .mascot_value import _nonascii_fold_variants, \
        _synonym_namespace_refused
    from .retention_value import shadow_word
    squashed_fields = {shadow_word(field) for field in fields}
    for key, value in dict.items(row):
        if type(key) is not str:
            return None
        if key not in fields and (
                shadow_fold_text(key).strip() in fields
                # Leet/wrapped shadow keys (0wner/[role]) present
                # a second identity beside the exact field
                # (member-check-k); shadow-word judgement
                # delegates to retention, 1 respells l and i.
                or shadow_word(key) in squashed_fields
                or shadow_word(key.replace("1", "i"))
                in squashed_fields
                # Synonym-namespace shadow key (account:role /
                # account<CJK>role) beside the exact field is a
                # second identity (member-check-m); judgement
                # delegates to the mascot stem authority.
                or any(":" in candidate
                       and _synonym_namespace_refused(candidate)
                       and candidate.split(":", 1)[1] in fields
                       for candidate in
                       [key, *_nonascii_fold_variants(key)])):
            return None
        out[key] = value
    return out


def member_space_id_or_none(value: Any) -> Optional[str]:
    """Canonical bounded single-token space id, or None.

    Fullwidth/NFD spellings fold to the one identity the Space
    face already uses; reserved, secret-shaped, invisible and
    substanceless ids are refused (member-check-f)."""
    if type(value) is not str or len(value) > _RAW_ID_MAX:
        return None
    # ci57: store-generated sp-/co- hex16 ids are canonical;
    # ~1/2000 draws read secret-shaped and add_member then
    # refused the Space create_company had just made.
    if re.fullmatch(r"(?:sp|co)-[0-9a-f]{16}", value):
        return value
    text = unicodedata.normalize("NFKC", value).strip()
    ident = record_id_or_none(text)
    if not ident or any(_invisible_char(ch) for ch in ident) \
            or not _has_substance(ident) or _secret_variant(ident):
        return None
    squashed = "".join(shadow_fold_text(ident).split())
    if squashed in _RESERVED_SPACE_IDS \
            or squashed.startswith(_RESERVED_SPACE_PREFIXES) \
            or _reserved_or_homoglyph(ident):
        return None
    # Same component judgement as the Space face (redteam-check-f:
    # human:/agent: second identities, Windows aliases CON/con.txt,
    # trailing dot, ADS colon and slash ids rode the member face
    # straight into store/guard while space_id refused them).
    if component_or_none(ident) is None:
        return None
    # Wrapped/tail-variant, overlay, non-ASCII-namespace,
    # variant-separator and leet-reserved space ids posed
    # beside the bare Space while member/owner faces already
    # refused them (member-check-k).  Edge/overlay judgement
    # delegates to principal_names, label shape to catalog,
    # leet-reserved to catalog's retention delegation, and
    # labelled/secret values to redaction/privacy.
    from .catalog_value import _leet_reserved_refused
    from .mascot_value import _synonym_namespace_refused
    from .principal_names import identity_edge_refused, \
        overlay_mark_refused
    if _synonym_namespace_refused(ident) \
            or identity_edge_refused(ident) \
            or overlay_mark_refused(ident) \
            or _leet_reserved_refused(ident) \
            or label_or_none(ident, 256) is None \
            or _labelled_or_secret(ident):
        return None
    return ident


def member_epoch(value: Any) -> float:
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 63:
        return 0.0
    result = float(value)
    if not math.isfinite(result) or result < 0 \
            or result > MEMBER_EPOCH_MAX or result > time.time() + 300:
        return 0.0
    return result + 0.0


def member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored membership row, or None when it is not a
    canonical membership (legacy shadow/reserved/garbage rows are
    skipped fail-closed, never promoted)."""
    row = _row_view(
        row, ("space_id", "principal_id", "role", "created_at",
              "company_id"))
    if row is None:
        return None
    space_id = member_space_id_or_none(row.get("space_id"))
    raw_principal = row.get("principal_id")
    principal = principal_or_none(raw_principal) \
        if type(raw_principal) is str \
        and not _reserved_or_homoglyph(raw_principal) else None
    role = row.get("role")
    if type(role) is not str:
        return None
    if space_id is None or space_id != row.get("space_id"):
        return None
    if principal is None or principal != row.get("principal_id"):
        return None
    if role not in SPACE_ROLES:
        return None
    out = {
        "space_id": space_id,
        "principal_id": principal,
        "role": role,
        "created_at": member_epoch(row.get("created_at")),
    }
    if "company_id" in row:
        company_id = member_space_id_or_none(row.get("company_id"))
        if company_id is None or company_id != row.get("company_id"):
            return None
        out["company_id"] = company_id
    return out


#: Required-role entries past this deny (member-check-f).
MAX_REQUIRED_ROLES = 64


def required_roles_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Required-role judgement: None = unspecified (any member);
    a bare string is one role; specified-but-all-invalid = ()
    (deny), never silently unspecified.

    Exact list/tuple/set/frozenset only: evil/generator/dict
    iterables are specified-but-invalid (deny), never iterated
    (their hooks could fabricate a match or scan unbounded);
    over-cap lists deny rather than truncate (member-check-f).
    Output deduplicates in input order (canonical order for
    set input, so it stays deterministic).
    """
    if value is None:
        return None
    if type(value) is str:
        if not value.strip():
            return None
        role = parse_space_role(value)
        return (role,) if role else ()
    if type(value) not in (list, tuple, set, frozenset):
        return ()
    # Over-cap specified roles deny, never silently truncate
    # into an allow (member-check-f); exact containers only,
    # so evil/generator hooks never run (role-check-b).
    if len(value) > MAX_REQUIRED_ROLES:
        return ()
    if not value:
        return None
    roles = []
    for item in value:
        role = parse_space_role(item)
        if role and role not in roles:
            roles.append(role)
    if type(value) in (set, frozenset):
        roles.sort(key=SPACE_ROLES.index)
    return tuple(roles)


# --- squad / ai-team member residual shapes (member-check 20261227) ---

MEMBER_KIND_MAX = 64
MEMBER_NAME_MAX = 128
MEMBER_OWNER_MAX = 256
MEMBER_MODEL_ID_MAX = 128
MEMBER_AGENT_ID_MAX = 256
MEMBER_FAILURES_MAX = 1000000
TEAM_MEMBER_STATUSES = ("idle", "running", "failed")


def _judged_label(value: Any, cap: int, *, fold: bool = False,
                  identity: bool = False,
                  component: bool = False) -> Optional[str]:
    if type(cap) is not int:
        return None
    if fold and type(value) is str and len(value) <= cap + 1024:
        value = unicodedata.normalize("NFKC", value)
    text = label_or_none(value, cap)
    if text is None or not _has_substance(text):
        return None
    # Synonym namespace identity (member-check-l):
    # account:/person:/worker:alice, the non-ASCII separator
    # spelling and the leet stem rode model/name/gate-name
    # beside the bare identity; judgement delegates to the
    # mascot stem authority, model colon/slash forms keep.
    from .catalog_value import _leet_reserved_refused
    from .mascot_value import _nonascii_fold_variants, \
        _synonym_namespace_refused
    from .principal_names import identity_edge_refused, \
        reserved_principal_identity
    if _synonym_namespace_refused(text) \
            or identity_edge_refused(text):
        # Wrapped name/kind/model (<wrapped alice>, wrapped
        # email local) beside the bare identity
        # (member-check-m); edge judgement delegates to
        # principal_names, symbol names keep.
        return None
    for token in text.split():
        if _synonym_namespace_refused(token) \
                or _leet_reserved_refused(token) \
                or identity_edge_refused(token) \
                or any(reserved_principal_identity(variant)
                       for variant
                       in _nonascii_fold_variants(token)):
            # Spaced second identity (teacher account:alice /
            # lead human<CJK>alice / team nu11) beside the bare
            # one while the unspaced spelling already refused
            # (member-check-m); Alice Smith and prose keep.
            return None
    if _labelled_or_secret(text):
        return None
    if identity:
        from .principal_names import identity_edge_refused
        if identity_edge_refused(text):
            # Wrapped/tail-variant identity ([alice]/alice•)
            # beside the bare one (member-check-k).
            return None
        from .principal_names import reserved_principal_identity
        if (_reserved_or_homoglyph(text)
                or reserved_principal_identity(text)
                or any(_invisible_char(ch) for ch in text)):
            # Namespace prefixes (human:/agent:/space:/company:/
            # system:/member: and separator spellings) and
            # enclosing-mark shadows are a second identity beside
            # the bare one, never a distinct member/owner
            # (redteam-check-f, member-check-i).
            return None
        if component and not _bare_email(text) \
                and component_or_none(text) is None:
            # Windows alias/path identities (CON/con.txt/alice./
            # alice:ads/a/b/../alice) beside the bare identity;
            # judgement delegates to the path authority.  A bare
            # email is an identity, not a path component
            # (member-check-i keep; member-check-k regression).
            return None
        if not component:
            # Model ids keep colon/slash forms (llama3:8b,
            # openai/gpt-4) but never a Windows device stem.
            from .path_value import _windows_alias_stem
            if _windows_alias_stem(text):
                return None
    return text


def member_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Bounded single-line member text, else None (no str() ride)."""
    return _judged_label(value, cap)


def member_owner_or_none(value: Any) -> Optional[str]:
    return _judged_label(value, MEMBER_OWNER_MAX, fold=True, identity=True,
                         component=True)


def member_id_or_none(value: Any) -> Optional[str]:
    return _judged_label(value, MEMBER_AGENT_ID_MAX, fold=True, identity=True,
                         component=True)


def member_flag_or_none(value: Any) -> Optional[bool]:
    """Active/escalated flag: only real True/False/1/0 judge."""
    return flag_or_none(value)


def member_optional_text(value: Any, cap: int) -> Optional[str]:
    """Optional member text: unset/empty reads "", garbage None."""
    if value is None:
        return ""
    if type(value) is str and not value.strip():
        return ""
    return _judged_label(value, cap, fold=True, identity=True,
                         component=True)


def member_model_id_or_none(value: Any) -> Optional[str]:
    """Optional model id: unset reads None, garbage reads False-y
    sentinel via ``member_model_id_judged``; here None = unset."""
    if value is None or (type(value) is str and not value.strip()):
        return None
    return _judged_label(value, MEMBER_MODEL_ID_MAX, fold=True, identity=True)


def squad_member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored squad-member row, or None when it is not a
    judged member (legacy garbage rows skipped fail-closed)."""
    row = _row_view(
        row, ("member_id", "owner", "kind", "name", "agent_id",
              "model_id", "active", "created_at", "updated_at"))
    if row is None:
        return None
    member_id = member_id_or_none(row.get("member_id"))
    owner = member_owner_or_none(row.get("owner"))
    kind = member_text_or_none(row.get("kind"), MEMBER_KIND_MAX)
    name = member_text_or_none(row.get("name"), MEMBER_NAME_MAX)
    agent_id = member_optional_text(row.get("agent_id"), MEMBER_AGENT_ID_MAX)
    active = flag_or_none(row.get("active"))
    if (
        member_id is None
        or owner is None
        or kind is None
        or name is None
        or agent_id is None
        or active is None
    ):
        return None
    raw_model = row.get("model_id")
    if raw_model is not None and not (type(raw_model) is str and not raw_model.strip()):
        model_id = member_model_id_or_none(raw_model)
        if model_id is None:
            return None
    else:
        model_id = None
    created = member_epoch(row.get("created_at"))
    updated = member_epoch(row.get("updated_at"))
    return {
        "member_id": member_id,
        "owner": owner,
        "kind": kind,
        "name": name,
        "agent_id": agent_id,
        "model_id": model_id,
        "active": 1 if active else 0,
        "created_at": created,
        "updated_at": max(updated, created),
    }


def public_member_out(member: Any) -> Dict[str, Any]:
    """Gateway member projection: judged fields only, never repr."""
    row = _row_view(
        member, ("member_id", "kind", "name", "model_id", "active",
                 "created_at", "updated_at")) or {}
    active = flag_or_none(row.get("active"))
    created = member_epoch(row.get("created_at"))
    updated = member_epoch(row.get("updated_at"))
    return {
        "member_id": member_id_or_none(row.get("member_id")) or "",
        "kind": member_text_or_none(row.get("kind"), MEMBER_KIND_MAX) or "",
        "name": member_text_or_none(row.get("name"), MEMBER_NAME_MAX) or "",
        "model_id": member_model_id_or_none(row.get("model_id")),
        "active": bool(active),
        "created_at": created,
        "updated_at": max(updated, created),
    }


def team_member_row_out(row: Any, roles: Tuple[str, ...]) -> Optional[Dict[str, Any]]:
    """Clean one stored ai-team member row, or None for a row whose
    role is not a team role.  Garbage status/failures/escalated/
    epochs/model fields read safe defaults, never raw."""
    if type(roles) not in (tuple, list, frozenset, set):
        return None
    row = _row_view(
        row, ("role", "agent_id", "display_name", "status",
              "consecutive_failures", "escalated", "updated_at",
              "model_config_id", "model_provider", "model_name",
              "model_base_url"))
    if row is None:
        return None
    raw_role = row.get("role")
    role = shadow_fold_text(raw_role).strip() \
        if type(raw_role) is str and len(raw_role) <= 256 else None
    if role not in roles and role:
        # Wrapped/leet role (<wrapped dev>/d3v/dev<full-stop>)
        # read as no row while wrapped/leet status already read
        # the true word (member-check-m); shadow-word judgement
        # delegates to retention, garbage still reads no row.
        from .retention_value import shadow_word
        for candidate in (shadow_word(role),
                          shadow_word(role.replace("1", "i"))):
            match = [one for one in roles
                     if shadow_word(one) == candidate]
            if match:
                role = match[0]
                break
    if role not in roles:
        return None
    raw_status = row.get("status")
    status = shadow_fold_text(raw_status).strip() \
        if type(raw_status) is str and len(raw_status) <= 256 else None
    if status not in TEAM_MEMBER_STATUSES and status:
        # Wrapped/leet status ([running]/runn1ng/f41led) read
        # idle, reviving a failed member (member-check-k);
        # shadow-word judgement delegates to retention.
        from .retention_value import shadow_word
        for candidate in (shadow_word(status),
                          shadow_word(status.replace("1", "i"))):
            if candidate in TEAM_MEMBER_STATUSES:
                status = candidate
                break
    failures = row.get("consecutive_failures")
    if type(failures) is not int or failures < 0:
        failures = 0
    base_url = base_url_or_none(row.get("model_base_url"))
    return {
        "role": role,
        "agent_id": member_optional_text(row.get("agent_id"), MEMBER_AGENT_ID_MAX) or "",
        "display_name": member_text_or_none(row.get("display_name"), MEMBER_NAME_MAX) or "",
        "status": status if status in TEAM_MEMBER_STATUSES else "idle",
        "consecutive_failures": min(failures, MEMBER_FAILURES_MAX),
        "escalated": flag_or_none(row.get("escalated")) is True,
        "updated_at": member_epoch(row.get("updated_at")),
        "model_config_id": member_optional_text(row.get("model_config_id"), MEMBER_MODEL_ID_MAX)
        or "",
        "model_provider": member_optional_text(row.get("model_provider"), MEMBER_KIND_MAX) or "",
        "model_name": member_optional_text(row.get("model_name"), MEMBER_NAME_MAX) or "",
        "model_base_url": base_url or "",
    }


# --- dual-engine member policy contract shapes (member-check-d) --


def judged_member_space(value: Any) -> Optional[str]:
    """Real Space for member authorization, else None.

    No global_legacy bucket here: garbage reads None and the
    caller refuses before IPC (never a repr space)."""
    return member_space_id_or_none(value)


member_root_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def judged_member_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None.

    Bank/pin/PII/synonym keys (member-check-l) drop too,
    nested included: judgement delegates to the mascot
    secret-key authority, author/token_count keep."""
    from .failure_value import failure_params_or_none
    params = failure_params_or_none(value)
    if params is None:
        return None
    from .mascot_value import _secret_key
    from .retention_value import shadow_word

    def clean(node: Any, depth: int) -> Any:
        if depth > 8:
            return node
        if type(node) is dict:
            out: Dict[str, Any] = {}
            seen = set()
            for key, item in node.items():
                if type(key) is str and _secret_key(key, item):
                    continue
                if type(key) is str:
                    # Leet shadow key (4uthor beside author) is
                    # one key, never a second identity in the
                    # envelope (member-check-m); first spelling
                    # wins, judgement delegates to retention.
                    folded = shadow_word(key)
                    folded_i = shadow_word(key.replace("1", "i"))
                    if folded in seen or folded_i in seen:
                        continue
                    seen.add(folded)
                    seen.add(folded_i)
                out[key] = clean(item, depth + 1)
            return out
        if type(node) is list:
            return [clean(item, depth + 1) for item in node]
        return node

    return clean(params, 0)


def member_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from .failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "member policy core refused"
    if "params" in parts:
        # Bank/pin/shadow params rode the error envelope while
        # the request envelope already dropped them
        # (member-check-m); same params judgement cleans both.
        parts["params"] = judged_member_params(
            parts["params"]) or {}
    return parts


# --- space_guard member-gate shapes (member-check-e) ---

MEMBER_GATE_ROWS_MAX = 1000


def _member_exact_text(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    return value


def member_gate_space(value: Any) -> Optional[str]:
    """Gate space id: "" unset (legacy), None garbage, else id."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    return member_space_id_or_none(text)


def member_gate_id(value: Any) -> Optional[str]:
    """Gate agent/group id: "" unset, None garbage, else id."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    judged = _judged_label(text, MEMBER_AGENT_ID_MAX, fold=True,
                           identity=True, component=True)
    if judged is None or any(ch.isspace() for ch in judged):
        return None
    return judged


def member_gate_name(value: Any) -> Optional[str]:
    """Gate employee name: "" unset, None garbage, else name."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    return _judged_label(text, MEMBER_NAME_MAX)


def member_gate_rows(value: Any) -> Optional[list]:
    """Gate row collection: [] unset, None garbage, else dict rows.

    Bare string/dict/scalar, non-dict rows and over-cap
    collections are garbage (None): a hidden assignment must
    never read as unassigned.  Evil subclass hooks never run.
    """
    if value is None:
        return []
    if type(value) is list:
        items = list.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1))
    elif type(value) is tuple:
        items = list(tuple.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1)))
    else:
        return None
    if len(items) > MEMBER_GATE_ROWS_MAX:
        return None
    if any(type(row) is not dict for row in items):
        return None
    return items


def member_gate_names(value: Any) -> Optional[list]:
    """Gate name collection: [] unset, bare string is ONE name,
    None garbage (dict/scalar/over-cap), else the raw entries."""
    if value is None:
        return []
    if type(value) is str:
        return [value]
    # An evil str subclass is garbage, never one name: its
    # eq/hash hooks could fabricate a gate match
    # (member-check-m); exact containers only below.
    if type(value) is list:
        items = list.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1))
    elif type(value) is tuple:
        items = list(tuple.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1)))
    elif type(value) in (set, frozenset):
        items = list(islice(iter(value), MEMBER_GATE_ROWS_MAX + 1))
    else:
        return None
    if len(items) > MEMBER_GATE_ROWS_MAX:
        return None
    return items
