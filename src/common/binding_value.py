"""Pump binding shape judgement sole authority (binding-check).

The resident-pump binding (probation gate / governance gate /
orchestrator executor) read queue items and verdicts with ``str()``
and truthiness: a container ``bot_id`` became its repr (secret
included) as the employee lookup key, a container goal description
was executed as repr text, probation ``allowed=1/"yes"/"on"`` read
as allow, governance ``allowed="false"`` / a garbage verdict / a
control exception read as allow past the emergency-stop gate, and
non-dict items/verdicts/outcomes crashed the gate and executor.
Identity text delegates to ``agent_value``, goal text to
``goal_value``, slip ids to ``probation_value``; this module only
judges binding shapes.  Exact types only -- evil subclass hooks
never run -- and every gate face fails closed: only a true ``True``
allows, garbage defers, never str()-ified.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Optional, Tuple

from src.common.agent_value import agent_id_or_none, token_count_or_none
from src.common.goal_value import goal_text_or_none
from src.common.probation_value import slip_id_or_none
from src.common.profile_value import judge_single_line
from src.common.principal_names import (
    reserved_principal_identity, shadow_fold_text)
from src.common.session_value import secret_shaped_text
from src.common.policy_value import exact_str_or_none
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import exact_dict_or_none as _exact_dict_or_none
from src.common.policy_value import DASH_UNDERSCORE_MARKS
exact_dict_or_none = _exact_dict_or_none  # sole authority: policy_value.exact_dict_or_none (ci-other-cluster-a21)

MAX_REASON_CHARS = 512
MAX_RESULT_CHARS = 20000
#: One outstanding slip per Bot is cached; the cache itself is
#: bounded so garbage bot keys cannot grow it without limit.
MAX_PENDING_BOTS = 1024

_BOT_KEYS = ("bot_id", "assignee_id", "employee_name", "bot")
_GOAL_KEYS = ("description", "title", "goal")


_exact_text = exact_str_or_none  # sole authority (ci-other-cluster-a18)


def _split_secret(text: str) -> bool:
    """Separator-split secret is the same secret (bind-check).

    ``s.k-<token>``/``sk/-<token>``/``ghp/.<token>`` rode reason
    past the exact secret scan; compact and separator-folded
    spellings judge by the session secret authority (auth-check-g
    shape, separator set widened per owner-check-l)."""
    if secret_shaped_text(text):
        return True
    # Encoded / unicode-hyphen secret is the same secret (e):
    # ``%73k-...`` / ``sk&#45;...`` / ``sk<U+2010>...`` rode
    # reason/goal/result past the raw scan.  Decoding delegates
    # to the protocol authority, hyphens fold to the plain
    # separator (approval-check-m shape); bare %/& prose keeps.
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    folded = "".join(
        "-" if ch in "‐‑‒–—―−﹘﹣－" else ch
        for ch in decoded)
    if folded != text and secret_shaped_text(folded):
        return True
    compact = "".join(
        ch for ch in text
        if ch not in "./|:_@#+=~% \t"
        and not unicodedata.category(ch).startswith("M"))
    if compact != text and secret_shaped_text(compact):
        return True
    for repl in DASH_UNDERSCORE_MARKS:
        folded = re.sub(r"[./|:@#+=~% \t]+", repl, text)
        folded = re.sub(r"[-_]{2,}", repl, folded)
        if folded != text and secret_shaped_text(folded):
            return True
    # Free text: compacting the whole sentence joins the word
    # before the secret onto its prefix and hides the boundary
    # (``x s.k-<token>``); judge long separator tokens alone.
    for token in text.split():
        if len(token) < 16 or not any(
                ch in token for ch in "./|:_@#+=~%"):
            continue
        compact = "".join(
            ch for ch in token
            if ch not in "./|:_@#+=~%"
            and not unicodedata.category(ch).startswith("M"))
        if secret_shaped_text(compact):
            return True
        for repl in DASH_UNDERSCORE_MARKS:
            folded = re.sub(r"[./|:@#+=~%]+", repl, token)
            folded = re.sub(r"[-_]{2,}", repl, folded)
            if secret_shaped_text(folded):
                return True
    return False


def _unsafe(text: str, *, multiline: bool = False) -> bool:
    """Secret-shaped or format/control text never rides a binding
    face (b): identity/reason/goal/result text all reached the
    executor, ledger and approval faces verbatim."""
    if _split_secret(text):
        return True
    for index, char in enumerate(text):
        if multiline is True and char in "\n\t":
            continue
        # CGJ (Mn) split one visual name into shadow identities
        # and rode goal/result text (c); variation selectors are
        # identity-splitting after ASCII, legitimate only as
        # emoji presentation in free text.
        if char == "\u034f":
            return True
        if "\ufe00" <= char <= "\ufe0f" or \
                "\U000e0100" <= char <= "\U000e01ef":
            if multiline is not True or index == 0 or \
                    ord(text[index - 1]) < 128:
                return True
            continue
        # Private-use/unassigned/enclosing glyphs split one
        # visual identity/text into shadows and rode reason/
        # goal/result verbatim (bind-check; auth-check-g shape).
        if unicodedata.category(char) == "Me" \
                or "\u20d0" <= char <= "\u20f0" \
                or "\ufe20" <= char <= "\ufe2f":
            return True
        if unicodedata.category(char) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES:
            return True
    return False


_ENCODED_SHADOW_RE = re.compile(
    r"%(?:3a|2f|5c|00|25(?:3a|2f|5c|00))", re.IGNORECASE)
_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _mixed_homoglyph(text: str) -> bool:
    """Latin + lookalike spelling is a shadow identity: the
    Cyrillic-а ``alice`` resolved to nobody and read legacy/
    promoted past the probation gate (bind-check).  Fold
    judgement delegates to the principal shadow authority;
    pure-script and accented-Latin (café) names stay."""
    if not any(ch.isascii() and ch.isalpha() for ch in text):
        return False
    for ch in text:
        if ch.isascii() or not unicodedata.category(ch).startswith("L"):
            continue
        if "LATIN" in unicodedata.name(ch, ""):
            continue
        folded = shadow_fold_text(ch)
        if len(folded) == 1 and folded.isascii() and folded.isalpha():
            return True
    return False


def judged_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line id (agent_value authority), exact str."""
    text = _exact_text(value)
    # Raw length first: huge padding was strip-scanned unbounded
    # before the cap applied (b).
    if text is None or len(text) > 320 or _unsafe(text):
        return None
    # NFD spelling of a probation Bot resolved to nobody and
    # read legacy/promoted past the gate (c): fold to NFC.
    # Fullwidth/math spellings are the same identity too
    # (bind-check): NFKC folds them onto the one lookup key.
    canonical = unicodedata.normalize(
        "NFKC", unicodedata.normalize("NFC", text)).strip()
    judged = agent_id_or_none(canonical)
    if not judged:
        return None
    # Namespace/reserved second identities (agent:alice beside
    # alice), Windows device/alias stems (CON/con.txt/alice.),
    # slash/ADS/encoded shadow shapes rode bot/owner/goal/
    # blocked_by beside the bare name while approval/member
    # faces already refused them (bind-check).  Judgement
    # delegates to the principal/path authorities, no copies.
    from src.common.grant_value import _named_entity_shadow
    from src.common.path_value import _windows_alias_stem
    if _named_entity_shadow(canonical) \
            or any(ch in judged for ch in ";|,#<>?。") \
            or reserved_principal_identity(canonical) \
            or reserved_principal_identity(judged) \
            or judged.endswith(".") \
            or _windows_alias_stem(judged.split(":", 1)[0]) \
            or any(ch in judged for ch in "/\\\u2044\u2215\u29f8") \
            or _ENCODED_SHADOW_RE.search(judged) \
            or judged.startswith(":") or judged.endswith(":") \
            or "::" in judged or ": " in judged or " :" in judged \
            or ":$" in judged \
            or judged.rsplit(":", 1)[-1].casefold() == "ads" \
            or any(ch in _INVISIBLE_FILLERS for ch in judged) \
            or _mixed_homoglyph(judged) \
            or unicodedata.category(judged[0]).startswith(("P", "S")) \
            or unicodedata.category(judged[-1]).startswith(("P", "S")) \
            or ".." in judged:
        # Edge-punctuation identity (.alice/-alice/(alice)) resolved
        # to nobody and read legacy/promoted past the probation
        # gate (d); a..b is the same second identity.  Entity/
        # injection spelling (alice&ampbob/alice;bob/alice。bob)
        # is the same second ledger (e); named-entity judgement
        # delegates to the grant authority, AT&T/café keep.
        return None
    return judged


def _judged_free_text(value: Any, max_chars: int) -> Optional[str]:
    text = _exact_text(value)
    if text is None or len(text) > max_chars + 64:
        return None
    judged = goal_text_or_none(text.strip(), max_chars) \
        if max_chars <= 20000 else None
    if not judged or _unsafe(judged, multiline=True):
        return None
    return judged


def reason_or_empty(value: Any) -> str:
    """Judged single-line reason, else empty (never riding)."""
    text = _exact_text(value)
    if text is None or len(text) > MAX_REASON_CHARS + 64 \
            or _unsafe(text):
        return ""
    return judge_single_line(text, MAX_REASON_CHARS) or ""


def slip_or_none(value: Any) -> Optional[str]:
    """Approval slip id (probation_value authority), exact str."""
    text = _exact_text(value)
    if text is None or len(text) > 320 or _unsafe(text):
        return None
    return slip_id_or_none(unicodedata.normalize("NFC", text))


def _first_present(item: Dict[str, Any], keys: Tuple[str, ...]):
    """(present, value): first key that is neither absent nor empty.

    A present-but-garbage value is returned as-is for the caller to
    refuse -- it never falls through to a later key, so a container
    ``bot_id`` cannot be masked by a valid ``assignee_id``.
    """
    for key in keys:
        value = item.get(key)
        if value is None:
            continue
        if type(value) is str and len(value) <= 20064 \
                and not value.strip():
            continue
        return True, value
    return False, None


def _shadow_key_present(item: Dict[str, Any],
                        keys: Tuple[str, ...]) -> bool:
    """A shadow spelling of a known key (fullwidth ``bot_id``)
    read unnamed/empty here while another consumer could read
    it as the identity (bind-check).  Bounded scan; an item
    with more keys than the scan is garbage, fail closed."""
    if len(item) > 512:
        return True
    from src.common.protocol_value import decoded_identity_text
    for key in item:
        if type(key) is str and key in keys:
            continue
        if not isinstance(key, str):
            continue
        # Encoded shadow spelling (bot&#95;id/%62ot_id) read
        # unnamed here and the gate allowed it as no-Bot (e);
        # decoding delegates to the protocol authority.
        folded = shadow_fold_text(
            decoded_identity_text(str.__str__(key)))
        folded = re.sub(r"[- ]", "_", folded.strip())
        if folded in keys:
            return True
    return False


def shadow_key_present(item: Any, keys: Tuple[str, ...]) -> bool:
    """Public face of the shadow-key judgement for pump faces."""
    judged = exact_dict_or_none(item)
    return judged is None or _shadow_key_present(judged, keys)


def _id_conflict(item: Dict[str, Any],
                 keys: Tuple[str, ...]) -> bool:
    """Two id faces naming different identities: the gate read
    the first, another face could read the second (bind-check).
    Same identity in two spellings is one identity."""
    seen = set()
    for key in keys:
        value = item.get(key)
        if value is None or (type(value) is str
                             and len(value) <= 20064
                             and not value.strip()):
            continue
        judged = judged_id_or_none(value)
        if judged is None:
            return True
        seen.add(judged)
    return len(seen) > 1


def _alias_faces_garbage(item: Dict[str, Any],
                         keys: Tuple[str, ...]) -> bool:
    """Present-but-garbage alias face beside a valid first face
    rode other consumers verbatim (d): every present face must
    judge, even when this face does not read it."""
    for key in keys:
        value = item.get(key)
        if value is None or (type(value) is str
                             and len(value) <= 20064
                             and not value.strip()):
            continue
        if judged_id_or_none(value) is None:
            return True
    return False


def bot_key_state(item: Any) -> Tuple[str, Optional[str]]:
    """("named", key) / ("unnamed", None) / ("invalid", None)."""
    judged = exact_dict_or_none(item)
    if judged is None or _shadow_key_present(judged, _BOT_KEYS) \
            or _id_conflict(judged, ("bot_id", "assignee_id")) \
            or _id_conflict(judged, ("employee_name", "bot")) \
            or _alias_faces_garbage(judged, _BOT_KEYS):
        return "invalid", None
    present, value = _first_present(judged, _BOT_KEYS)
    if not present:
        return "unnamed", None
    key = judged_id_or_none(value)
    return ("named", key) if key else ("invalid", None)


def gate_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Probation/inner gate verdict, judged; None when garbage.

    Only a true ``True`` allows -- ``1``/``"yes"``/``"on"`` are
    garbage, not consent.  Reason/approval_id are judged, mutated
    only on true ``True``.
    """
    verdict = exact_dict_or_none(value)
    if verdict is None or _shadow_key_present(
            verdict, ("allowed", "allow", "reason",
                      "approval_id", "mutated")):
        # Shadow allowed/mutated beside the exact face read
        # differently here than on another consumer (d).
        return None
    allowed = verdict.get("allowed", verdict.get("allow"))
    if "allowed" in verdict and "allow" in verdict \
            and verdict["allowed"] is not verdict["allow"]:
        # Conflicting verdict faces never read as allow (b).
        return None
    if allowed is not True and allowed is not False:
        return None
    raw_error = verdict.get("error")
    if allowed is True and raw_error is not None and not (
            type(raw_error) is str and not raw_error.strip()):
        # An allow carrying an error face is a conflicting fake
        # consent (e); the producer emits no error beside allow.
        return None
    return {
        "allow": allowed,
        "reason": reason_or_empty(verdict.get("reason")),
        "approval_id": slip_or_none(verdict.get("approval_id")),
        "mutated": verdict.get("mutated") is True,
    }


def governance_block_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Governance verdict -> judged block summary, or None = allowed.

    Only ``allowed is True`` passes; ``allowed is False`` blocks
    with a judged ``blocked_by``; anything else (``"false"``, ``1``,
    non-dict) is garbage and blocks as unavailable -- the estop
    gate never fails open on a shape it cannot read.
    """
    verdict = exact_dict_or_none(value)
    if verdict is None or _shadow_key_present(
            verdict, ("allowed", "allow", "blocked_by",
                      "reason", "error")):
        # Shadow allowed=False beside exact True passed the
        # emergency-stop gate (d).
        return {"allowed": False, "blocked_by": "unavailable",
                "reason": ""}
    if verdict.get("allowed") is True:
        # Conflicting faces beside the allow (allow=False, an
        # error, a named blocker) passed the emergency-stop
        # gate here while another consumer read the block (e);
        # the producer's allow carries empty blocker/reason.
        raw_error = verdict.get("error")
        if ("allow" in verdict and verdict["allow"] is not True) \
                or (raw_error is not None and not (
                    type(raw_error) is str
                    and not raw_error.strip())) \
                or judged_id_or_none(
                    verdict.get("blocked_by")) is not None:
            return {"allowed": False,
                    "blocked_by": "unavailable", "reason": ""}
        return None
    if verdict.get("allowed") is False:
        blocked_by = judged_id_or_none(verdict.get("blocked_by"))
        return {"allowed": False,
                "blocked_by": blocked_by or "paused",
                "reason": reason_or_empty(verdict.get("reason"))}
    return {"allowed": False, "blocked_by": "unavailable", "reason": ""}


def executor_item_or_none(item: Any) -> Optional[Dict[str, str]]:
    """Judged executor inputs, or None (caller reports failed).

    Goal text is bounded goal_value text; a container description
    is refused, never executed as repr.  Bot/owner ids are judged
    ids; absent reads empty, garbage refuses the item.
    """
    judged = exact_dict_or_none(item)
    if judged is None or _shadow_key_present(
            judged, _GOAL_KEYS + _BOT_KEYS
            + ("owner_account_id", "owner", "goal_id", "id")) \
            or _id_conflict(judged, ("bot_id", "assignee_id")) \
            or _id_conflict(judged, ("employee_name", "bot")) \
            or _id_conflict(judged, ("owner_account_id", "owner")) \
            or _alias_faces_garbage(judged, _BOT_KEYS):
        # NB: goal_id and id are NOT two faces of one identity --
        # a pump queue item legitimately carries id (queue entry)
        # beside goal_id (goal); treating the pair as a conflict
        # refused every real promoted item (ci37 s3_2).
        return None
    for key in _GOAL_KEYS:
        face = judged.get(key)
        if face is None or (type(face) is str
                            and len(face) <= 20064
                            and not face.strip()):
            continue
        if _judged_free_text(face, 20000) is None:
            # Garbage title/goal beside a valid description rode
            # the ledger face verbatim (d).
            return None
    present, raw_goal = _first_present(judged, _GOAL_KEYS)
    if not present:
        return None
    goal = _judged_free_text(raw_goal, 20000)
    if not goal:
        return None
    present, raw_bot = _first_present(
        judged, ("bot_id", "assignee_id"))
    bot_id = judged_id_or_none(raw_bot) if present else ""
    if present and not bot_id:
        return None
    # bot_patrol reads goal.owner as the owner alias face; an
    # owner-only item ran ownerless here (d).
    present, raw_owner = _first_present(
        judged, ("owner_account_id", "owner"))
    owner = judged_id_or_none(raw_owner) if present else ""
    if present and not owner:
        return None
    present, raw_goal_id = _first_present(judged, ("goal_id", "id"))
    goal_id = judged_id_or_none(raw_goal_id) if present else ""
    if present and not goal_id:
        # A garbage goal id silently read empty, losing the item
        # identity the inflight/ledger faces key on (b).
        return None
    return {"goal_text": goal, "bot_id": bot_id or "",
            "owner_account_id": owner or "", "goal_id": goal_id or ""}


def _judged_usage(verdict: Dict[str, Any]) -> Dict[str, int]:
    """Usage counts reconciled (b): agent_goal emits
    tokens_used == tokens_in + tokens_out; a fabricated aggregate
    rode into the monthly cap / budget record verbatim.  Any
    present-but-garbage count, a total that does not reconcile,
    or tokens with zero calls reads all-zero, never partial."""
    zero = {"total_tokens": 0, "tokens_in": 0,
            "tokens_out": 0, "calls": 0}
    if _shadow_key_present(verdict, ("tokens_used", "aggregate")):
        # Shadow usage face beside the exact counts rode the
        # budget record on another consumer (e).
        return zero
    aggregate = verdict.get("aggregate")
    if aggregate is not None and type(aggregate) is not dict:
        return zero
    if aggregate is not None and _shadow_key_present(
            aggregate, ("usage_total",)):
        return zero
    usage_total = (aggregate or {}).get("usage_total")
    if usage_total is not None and type(usage_total) is not dict:
        return zero
    if usage_total is not None and _shadow_key_present(
            usage_total, ("tokens_in", "tokens_out", "calls")):
        return zero
    usage_total = usage_total or {}
    counts = {}
    for key, source in (("total_tokens", verdict.get("tokens_used")),
                        ("tokens_in", usage_total.get("tokens_in")),
                        ("tokens_out", usage_total.get("tokens_out")),
                        ("calls", usage_total.get("calls"))):
        if source is None:
            counts[key] = None
            continue
        judged = token_count_or_none(source)
        if judged is None:
            return zero
        counts[key] = judged
    tokens_in = counts["tokens_in"] or 0
    tokens_out = counts["tokens_out"] or 0
    calls = counts["calls"] or 0
    if usage_total:
        # Producer always emits in/out/calls together; a partial
        # usage_total (calls-only) is fabricated (c).
        if counts["tokens_in"] is None or \
                counts["tokens_out"] is None or counts["calls"] is None:
            return zero
        if counts["total_tokens"] is not None and \
                counts["total_tokens"] != tokens_in + tokens_out:
            return zero
        total = tokens_in + tokens_out
    else:
        # Producer derives tokens_used from usage_total; a bare
        # positive total with zero calls is fabricated (d).
        if counts["total_tokens"]:
            return zero
        total = 0
    if total > 0 and usage_total and calls == 0:
        return zero
    return {"total_tokens": total, "tokens_in": tokens_in,
            "tokens_out": tokens_out, "calls": calls}


def executor_out_or_none(out: Any, route: Any) -> Dict[str, Any]:
    """Judged executor outcome; garbage reads failed, never crashes.

    A ``completed`` verdict whose result text is garbage, empty,
    secret-shaped or unsafe is a fake success and reads failed
    (b); usage counts must reconcile (see ``_judged_usage``).
    """
    judged_route = reason_or_empty(route)
    verdict = exact_dict_or_none(out)
    if verdict is not None and _shadow_key_present(
            verdict, ("status", "result_text", "output",
                      "error", "goal_id", "tokens_used",
                      "aggregate")):
        # Shadow outcome face (Status=failed / shadow
        # result_text or usage) beside the exact completed
        # verdict rode another consumer as a second outcome
        # (e); the whole outcome reads failed.
        verdict = None
    if verdict is None:
        return {"status": "failed", "output": "",
                "error": "executor outcome invalid",
                "route": judged_route, "goal_id": None,
                "usage": {"total_tokens": 0, "tokens_in": 0,
                          "tokens_out": 0, "calls": 0}}
    # Exact type first: evil-eq status hook raised with its own
    # text out of the executor face (c).
    completed = type(verdict.get("status")) is str \
        and verdict.get("status") == "completed"
    raw_text = verdict.get("result_text")
    result_text = _judged_free_text(raw_text, MAX_RESULT_CHARS)
    if completed:
        # A completed verdict carrying a non-empty error face or
        # a different output face is a conflicting fake success
        # (d); producer emits neither beside completed.
        raw_error = verdict.get("error")
        if raw_error is not None and not (
                type(raw_error) is str and not raw_error.strip()):
            completed = False
            result_text = None
        raw_output = verdict.get("output")
        if completed and raw_output is not None and \
                _judged_free_text(raw_output, MAX_RESULT_CHARS) \
                != result_text:
            completed = False
            result_text = None
    if completed and not result_text:
        completed = False
        result_text = None
    return {
        "status": "completed" if completed else "failed",
        "output": result_text or "",
        "error": None if completed else (
            result_text or "executor outcome invalid"),
        "route": judged_route,
        "goal_id": judged_id_or_none(verdict.get("goal_id")),
        "usage": _judged_usage(verdict),
    }
