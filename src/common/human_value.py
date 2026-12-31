"""Human-decision wait shape judgement sole authority.

Human-check 20261227: a2b human waits let a viewer with
``is_root="false"`` (truthy string) bypass the person gate and
read another person's question/context, spread tampered stock
rows verbatim (secret keys riding), crashed status/list on
non-dict rows, stringified container task/question/context/
person/owner/bot into the approval and state, and accepted
unbounded question/context. This module judges those shapes
fail-closed; stock bad rows are skipped on read, never rewritten
or deleted here.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_PREFIXES

from typing import Any, Optional
import unicodedata
from .policy_value import JOINER_CHARS, safe_attr as _safe_attr
from .policy_value import UTC_Z_SUFFIXES
from .policy_value import CONTROL_SURROGATE_SEPARATOR_CATEGORIES

__all__ = [
    "MAX_HUMAN_WAITS", "MAX_PARTICIPANTS", "MAX_PARTICIPANT_SESSIONS",
    "clean_notice_audit", "clean_op_log", "clean_participant_rows",
    "clean_responsible_rows", "clean_wait_record", "judged_context",
    "judged_id", "judged_limit", "judged_optional_id",
    "judged_optional_participant_id", "judged_participant_id",
    "judged_question", "judged_responsible", "judged_text",
    "viewer_is_root", "viewer_principal", "viewer_subtree",
]

MAX_ID = 256
MAX_PARTICIPANTS = 100
MAX_PARTICIPANT_SESSIONS = 1000
MAX_HUMAN_WAITS = 1000
MAX_QUESTION = 4000
MAX_CONTEXT = 20000
MAX_NOTICE_VIOLATIONS = 1000

# ZWNJ/ZWJ are real name joiners (principal_or_none keeps them);
# every other format char spoofs identity/text on screen.
_FORMAT_KEEP = frozenset(JOINER_CHARS)


def _unsafe_char(c: str, *, multiline: bool, identity: bool) -> bool:
    if multiline is True and c in "\n\t":
        return False
    # Human-check-d: noncharacters render as nothing/replacement
    # and split one visual identity into two stock identities.
    if 0xFDD0 <= ord(c) <= 0xFDEF or (ord(c) & 0xFFFE) == 0xFFFE:
        return True
    if unicodedata.category(c) in CONTROL_SURROGATE_SEPARATOR_CATEGORIES:
        return True
    if unicodedata.category(c) == "Cf" and c not in _FORMAT_KEEP:
        return True
    # Human-check-c: soft hyphen/ALM/word-joiner rode as identity;
    # CGJ/variation-selector/tag marks are invisible in a name/id
    # (variation selectors stay legal in body text: emoji).
    if identity and (ord(c) == 0x034F
                     or 0xFE00 <= ord(c) <= 0xFE0F
                     or 0xE0100 <= ord(c) <= 0xE01EF):
        return True
    return False


def _bad(value: Any, limit: int, *, multiline: bool = False,
         identity: bool = False) -> bool:
    if type(value) is not str or len(value) > limit:
        return True
    return any(_unsafe_char(c, multiline=multiline, identity=identity)
               for c in value)


def _secret(value: str) -> bool:
    from .redaction import contains_secret
    if contains_secret(value):
        return True
    # Human-check-d: "sk- <token>"/NBSP-split secrets bypassed the
    # exact scan and rode into ids/questions/op-log labels; the
    # whitespace-compacted spelling is the same secret.
    tokens = value.split()
    if len(tokens) < 2:
        return False
    # Adjacent-token joins: "key sk- <token>" compacts to a
    # non-secret whole, but tokens[1:3] is the secret itself.
    return any(contains_secret("".join(tokens[i:i + 4]))
               for i in range(len(tokens)))


def _canonical(value: str) -> str:
    """NFC + Zs folding + whitespace collapse: one identity.

    Human-check-d: NBSP/ideographic-space spellings listed one
    person twice and a wait for "alice\\u00a0bob" never matched
    the viewer "alice bob".
    """
    folded = "".join(
        " " if unicodedata.category(c) == "Zs" else c
        for c in unicodedata.normalize("NFC", value))
    return " ".join(folded.split())


def _substance(clean: str) -> bool:
    """A visible base character, not only marks/joiners."""
    return any(not unicodedata.category(c).startswith("M")
               and unicodedata.category(c) != "Cf" for c in clean)


def _exact(record: Any) -> dict:
    """Exact-str-key view; evil subclass keys never hash/eq."""
    if type(record) is not dict:
        return {}
    return {k: v for k, v in dict.items(record) if type(k) is str}


def _identity_refused(clean: str, *, reserved: bool) -> bool:
    """Second-identity spelling (human-check-e).

    Namespace/wrapped/variant/space-token/labelled spellings
    (account:alice / 【alice】 / alice•bob / team nu11 /
    magiclink<value>) posed beside the bare id/participant
    while evaluator/mascot already refused them; judgement
    delegates to that authority, no copy here.  Ids keep
    reserved=False so operation/status spellings
    (team.decision / system.status) keep; participants keep
    reserved=True (global_legacy / nu11 never pose).
    """
    from .evaluator_value import _identity_refused as judged
    return judged(clean, reserved=reserved)


def _labelled_bad_text(clean: str) -> bool:
    """Labelled bank/pin/PII or space-token identity in text.

    Human-check-e: "my pin is 1234" / credit-score / CJK
    labelled values and "teacher account:alice" rode
    question/context/text beside the mascot text face;
    prose (token count 5 / bank account explained) and bare
    email keep via that authority.
    """
    if not clean:
        return False
    from .evaluator_value import _labelled_bad
    if _labelled_bad(clean):
        return True
    from .mascot_value import _space_token_identity_refused
    return _space_token_identity_refused(clean)


def judged_id(value: Any) -> Optional[str]:
    """Exact bounded single-line non-blank id, else None.

    Secret-shaped ids never ride as a participant/session name.
    """
    if _bad(value, MAX_ID, identity=True) or not value.strip():
        return None
    clean = _canonical(value)
    if not clean or not _substance(clean) or _secret(clean) \
            or _identity_refused(clean, reserved=False):
        return None
    return clean


def _participant_namespace_refused(clean: str) -> bool:
    """Slash/dot/pipe namespace second identity (participant-d).

    tenant/alice, tenant.alice, speaker:alice and
    participant/alice posed beside the bare participant while
    the colon spelling (tenant:alice) and the metrics face
    already refused them.  Stems delegate to the mascot
    synonym-namespace authority plus the participant-role
    stems; read:docs / docs/guide / team-alice keep.
    """
    from .mascot_value import _SYNONYM_NAMESPACE_STEMS
    from .retention_value import _LEET_WORD
    stems = _SYNONYM_NAMESPACE_STEMS | {
        "speaker", "participant", "channel", "dept",
        "用户", "说话人", "参与者", "频道", "群组", "会话"}
    for token in clean.split():
        cuts = [token.find(sep) for sep in (":", "/", ".", "|")]
        cuts = [cut for cut in cuts if cut > 0]
        if not cuts or min(cuts) >= len(token) - 1:
            continue
        head = token[:min(cuts)].strip("[]()«»").casefold()
        folded = head.translate(_LEET_WORD)
        if head in stems or folded in stems \
                or folded.replace("l", "i", 1) in stems:
            return True
    return False


def judged_participant_id(value: Any) -> Optional[str]:
    """Participant identity: human:/NFC spellings are one person.

    Participant-check-b: "alice"/"human:alice" and NFD/NFC names
    listed (and were recorded) as two participants, and the
    reserved ``role:`` namespace could pose as a speaker/owner.
    Folding delegates to the principal_names sole authority.
    Participant-check-c: ``principal:``/``global_legacy`` and
    space-shadow reserved spellings (``role :admin``) posed as
    participants too, and a whitespace-padded legit name was
    mis-killed by the raw-length cap (scan bounded, canonical
    length still capped, feature-check-b shape).
    """
    if type(value) is not str or len(value) > 4096 \
            or any(_unsafe_char(c, multiline=False, identity=True)
                   for c in value) or not value.strip():
        return None
    from .principal_names import normalize_principal
    clean = _canonical(normalize_principal(_canonical(value)) or "")
    # Thread check c: fullwidth reserved spellings
    # (ｒｏｌｅ：admin / ＿＿unassigned＿＿) posed as participants.
    squashed = unicodedata.normalize(
        "NFKC", clean).replace(" ", "").casefold()
    # Participant-check-d: global legacy / global-legacy /
    # global.legacy respell the reserved bucket beside
    # global_legacy (chain/pipeline faces already refuse).
    compact = "".join(
        c for c in squashed if c not in "_-./|")
    if not clean or len(clean) > MAX_ID \
            or squashed == "__unassigned__" \
            or compact == "globallegacy" \
            or squashed.startswith(RESERVED_SPACE_PREFIXES) \
            or not _substance(clean) or _secret(clean) \
            or _participant_namespace_refused(clean) \
            or _identity_refused(clean, reserved=True):
        return None
    return clean


def judged_optional_participant_id(value: Any) -> Optional[str]:
    """None/blank reads empty; judged participant id; garbage None."""
    if value is None:
        return ""
    if type(value) is not str or len(value) > 4096:
        return None
    if not value.strip():
        return ""
    return judged_participant_id(value)


def judged_optional_id(value: Any) -> Optional[str]:
    """None/blank reads empty; exact bounded id; garbage None."""
    if value is None:
        return ""
    if _bad(value, MAX_ID, identity=True):
        return None
    if not value.strip():
        return ""
    return judged_id(value)


def judged_question(value: Any) -> Optional[str]:
    if _bad(value, MAX_QUESTION, multiline=True) or not value.strip():
        return None
    clean = unicodedata.normalize("NFC", value.strip())
    if not _substance(clean) or _secret(clean) \
            or _labelled_bad_text(clean):
        return None
    return clean


def judged_context(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if _bad(value, MAX_CONTEXT, multiline=True) or _secret(value) \
            or _labelled_bad_text(value):
        return None
    return value


def viewer_is_root(viewer: Any) -> bool:
    """Only a real True is root; "false"/1/containers are not."""
    return _safe_attr(viewer, "is_root") is True


def viewer_principal(viewer: Any) -> str:
    principal = judged_optional_participant_id(
        _safe_attr(viewer, "principal"))
    return principal or ""


def viewer_subtree(viewer: Any) -> frozenset:
    """Judged subtree principals; property hooks never throw."""
    from .principal_names import principals_or_empty
    return principals_or_empty(_safe_attr(viewer, "subtree"))


def judged_text(value: Any, limit: int) -> Optional[str]:
    """Exact bounded multiline text (blank ok), else None.

    Secret-shaped text is refused, never stored or echoed.
    Garbage/astronomical caps refuse instead of crashing the
    comparison or silently widening the bound (human-check-c).
    """
    if type(limit) is not int or not 1 <= limit <= MAX_CONTEXT:
        return None
    if _bad(value, limit, multiline=True) or _secret(value) \
            or _labelled_bad_text(value):
        return None
    return value


def judged_limit(value: Any, default: int = 50) -> int:
    """Exact int limit clamped 1..1000; garbage reads default.

    A garbage default itself reads 50, never rides out verbatim
    into a comparison (human-check-c).
    """
    if type(default) is not int:
        default = 50
    default = max(1, min(1000, default))
    if type(value) is not int:
        return default
    return max(1, min(1000, value))


def judged_responsible(value: Any) -> Optional[list]:
    """None reads empty; exact list of bounded ids, else None.

    A bare string is garbage, never split into characters.
    """
    if value is None:
        return []
    if type(value) is not list or len(value) > 50:
        return None
    out = []
    for item in value:
        clean = judged_participant_id(item)
        if clean is None:
            return None
        if clean not in out:
            out.append(clean)
    return out


def clean_responsible_rows(value: Any) -> list:
    """Stock responsible list -> first 50 judged participant ids.

    Participant-check-b: a stock list past the write cap judged
    None as a whole and the next record_turn wiped it to [].
    """
    if type(value) is not list:
        return []
    out = []
    # Scan past a garbage head (bounded): first-50 slicing let 50
    # junk rows wipe every later valid id on the next record_turn.
    # Human-check-e: 1000 cheap garbage rows ate the whole scan
    # budget and hid the real id behind them; garbage does not
    # eat the judged budget (examined still bounded).
    # Participant-check-d: 10000 garbage rows still hid it.
    for item in list.__getitem__(value, slice(100000)):
        clean = judged_participant_id(item)
        if clean and clean not in out:
            out.append(clean)
            if len(out) >= 50:
                break
    return out


def _field_values(record: dict, field: str) -> list:
    """Exact + shadow spellings of one field (participant-d).

    Participants/Said/Responsible/Text shadow keys were a
    second dataset silently ignored beside the exact field;
    shadow judgement delegates to the retention authority.
    Exact spelling first.
    """
    from .retention_value import shadow_word
    exact, shadow = [], []
    for key, value in dict.items(record):
        if type(key) is not str:
            continue
        if key == field:
            exact.append(value)
        else:
            word = shadow_word(key)
            if word == field or word.replace("l", "i", 1) == field:
                shadow.append(value)
    return exact + shadow


def clean_participant_rows(record: Any) -> list:
    """Whitelist participant rows; garbage people/rows skipped.

    Said entries count only when exact dicts with bounded text;
    responsible only exact judged lists. Extra keys never ride.
    Names that clean to the same participant merge into one row
    (stock "alice"/" alice " must not list one person twice).
    """
    if type(record) is not dict:
        return []
    people_sets = [people for people in
                   _field_values(record, "participants")
                   if type(people) is dict]
    if not people_sets:
        return []
    from collections import deque
    from itertools import islice
    merged: dict = {}
    examined = 0
    for people in people_sets:
        # Items, never dict.get: an evil subclass key's hash/eq
        # hook must not run during judgement (human-check-d).
        # Human-check-e: garbage rows ate the scan budget and
        # hid real participants behind them (examined bounded).
        for name, person in islice(dict.items(people), 10000):
            examined += 1
            if examined > 10000:
                break
            clean_name = judged_participant_id(name)
            if clean_name is None or type(person) is not dict:
                continue
            texts = deque(maxlen=50)
            for said in _field_values(person, "said"):
                if type(said) is not list:
                    continue
                # Participant-check-d: the raw last-50 slice let
                # a garbage tail hide every real turn; judged
                # texts keep the last 50 (writer cap), examined
                # bounded.
                for entry in list.__getitem__(said, slice(10000)):
                    if type(entry) is not dict:
                        continue
                    text = None
                    for raw in _field_values(entry, "text"):
                        text = judged_text(raw, 4000)
                        if text and text.strip():
                            break
                    # Participant-check-c: blank stock said
                    # counted and overwrote last_said; the
                    # writer strips and never records blank.
                    if text and text.strip():
                        texts.append(text.strip())
            responsible = []
            for raw in _field_values(person, "responsible"):
                for part in clean_responsible_rows(raw):
                    if part not in responsible:
                        responsible.append(part)
            row = merged.get(clean_name)
            if row is None:
                merged[clean_name] = {
                    "name": clean_name, "texts": texts,
                    "responsible": responsible[:50],
                }
            else:
                # Participant-check-d: duplicate spellings
                # merging inflated said_count past the writer's
                # per-person 50 cap.
                row["texts"].extend(texts)
                for part in responsible:
                    if part not in row["responsible"]:
                        row["responsible"].append(part)
                row["responsible"] = row["responsible"][:50]
    rows = [{
        "name": row["name"], "said_count": len(row["texts"]),
        "last_said": row["texts"][-1] if row["texts"] else "",
        "responsible": row["responsible"],
    } for row in merged.values()]
    rows.sort(key=lambda r: r["said_count"], reverse=True)
    # Read face obeys the same participant cap as the write face;
    # stock rows past it never present as extra participants.
    return rows[:MAX_PARTICIPANTS]


def clean_op_log(log: Any, kind: Any, limit: Any) -> list:
    """Whitelist op-log rows newest-first; garbage skipped.

    Only the writer's fields (at/kind/label/attempt/ok/detail)
    ride out, each exact bounded; a garbage kind filter reads
    empty, a garbage limit reads the default.
    """
    # Exact type first: an evil-eq kind must not bypass the filter.
    if kind is None or (type(kind) is str and kind == ""):
        kind_clean = ""
    else:
        kind_clean = judged_id(kind)
        if kind_clean is None:
            return []
    if type(log) is not list:
        return []
    rows = []
    cap = judged_limit(limit)
    # Human-check-e: 10000 newest garbage rows hid the real op
    # row behind them; cheap garbage does not eat the judged
    # budget (examined still bounded).
    examined = 0
    for entry in reversed(log):
        examined += 1
        if examined > 100000:
            break
        if type(entry) is not dict:
            continue
        entry = _exact(entry)
        entry_kind = judged_id(entry.get("kind"))
        if entry_kind is None:
            continue
        if kind_clean and entry_kind != kind_clean:
            continue
        label = judged_text(entry.get("label", ""), 200)
        detail = judged_text(entry.get("detail", ""), 500)
        if label is None or detail is None:
            continue
        row = {"kind": entry_kind, "label": label, "detail": detail}
        # at is the writer's ISO timestamp, never free text.
        at = _judged_created_at(entry.get("at", ""))
        if at:
            row["at"] = at
        attempt = entry.get("attempt")
        if type(attempt) is int and 0 <= attempt <= 1000:
            row["attempt"] = attempt
        if type(entry.get("ok")) is bool:
            row["ok"] = entry["ok"]
        rows.append(row)
        if len(rows) >= cap:
            break
    return rows


def clean_notice_audit(items: Any, allowed: Any) -> tuple:
    """Judge notice rows: (total, by_kind, violations).

    Garbage containers read empty; garbage rows are skipped,
    never crash; violation titles bounded, extra keys dropped.
    """
    if type(items) is not list:
        return 0, {}, []
    allowed_set = {k for k in allowed if type(k) is str} \
        if type(allowed) in (list, tuple, set, frozenset) else set()
    total = 0
    by_kind: dict = {}
    violations = []
    for notice in items[:10000]:
        if type(notice) is not dict:
            continue
        notice = _exact(notice)
        kind = judged_id(notice.get("kind")) or ""
        total += 1
        # Distinct kinds bounded; overflow folds into the
        # unjudged bucket instead of a 10000-key presentation.
        bucket = kind if kind in by_kind or len(by_kind) < 1000 else ""
        by_kind[bucket] = by_kind.get(bucket, 0) + 1
        if kind not in allowed_set \
                and len(violations) < MAX_NOTICE_VIOLATIONS:
            title = judged_text(notice.get("title", ""), 200)
            violations.append({
                "id": judged_optional_id(notice.get("id", "")) or "",
                "kind": kind,
                "title": title or "",
            })
    return total, by_kind, violations


def _judged_created_at(value: Any) -> str:
    """Real past ISO timestamp text, else empty (banana/future drop)."""
    if type(value) is not str or not value or len(value) > 64:
        return ""
    text = value.strip()
    if "T" not in text and " " not in text:
        return ""  # bare date is not a wait timestamp
    from datetime import datetime, timedelta, timezone
    try:
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith(UTC_Z_SUFFIXES) else text)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed.year < 2000:
        return ""
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return ""
    return text


def clean_wait_record(record: Any, task_id: str) -> Optional[dict]:
    """Whitelist a stock wait row; garbage reads missing.

    The row must belong to ``task_id`` and carry a judged
    question/person; extra keys (secret shapes included) never
    ride out. Approval/run ids and timestamps are kept only
    when exact bounded text.
    """
    if type(record) is not dict:
        return None
    record = _exact(record)
    if judged_id(record.get("task_id")) != task_id:
        return None
    question = judged_question(record.get("question"))
    context = judged_context(record.get("context", ""))
    # Human-check-c: an empty/role:/quarantine person is a tampered
    # row, never an unowned wait any viewer may read; human:
    # spellings fold to the one person being waited on.
    person = judged_participant_id(record.get("person", ""))
    if question is None or context is None or person is None:
        return None
    clean = {"task_id": task_id, "question": question,
             "context": context, "person": person}
    for key in ("approval_id", "run_id"):
        value = judged_optional_id(record.get(key, ""))
        if value:
            clean[key] = value
    created = _judged_created_at(record.get("created_at", ""))
    if created:
        clean["created_at"] = created
    clean["status"] = "等你确认"
    return clean
