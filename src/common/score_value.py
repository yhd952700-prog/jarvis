"""Feedback score shape judgement sole authority (score-check 20261227).

Feedback model/service/repository previously stored any score
verbatim (NaN/inf/999/string/bool/container secret dicts),
accepted container ids and unbounded text, crashed on
unhashable ids and tampered store rows, echoed tampered rows,
silently overwrote duplicate repository ids, and handed out
live references callers could mutate to poison the store.
Dataset conversion (data_value) already judged its face; this
module judges the feedback face fail-closed, delegating text /
label / score / stamp limits to data_value so there is one
limit set, never a second copy. Stock bad rows are skipped on
read, never rewritten or deleted here.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.data_value import dataset_id_or_none, feedback_fields_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import SHADOW_IL_VARIANTS
from src.common.policy_value import FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES

__all__ = [
    "convergence_threshold_or_default", "critique_fields_judged",
    "delta_fields_judged", "entry_fields_judged",
    "critique_text_list_or_none", "critique_text_or_none",
    "feedback_fields_judged", "feedback_id_or_none",
    "feedback_row_or_none", "feedback_uuid_or_none",
    "result_fields_judged",
    "score_or_none", "target_score_or_default",
]

MAX_ID_CHARS = 500
_FIELDS = ("feedback_id", "task_id", "workflow_id", "agent_id",
           "input_context", "ai_output", "human_label", "score",
           "created_at")


def _exact_text_or_none(value: Any, limit: int) -> Any:
    """None stays None; exact bounded single-line str, else False."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > limit:
        return False
    if any(ord(ch) < 32 or 0x7F <= ord(ch) <= 0x9F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return False
    return value


def _identity_refused(text: str) -> bool:
    """Entity/injection/edge identity is a second ledger
    (score-check-c): ``alice&ampbob``/``alice;bob``/``.alice``
    rode beside the bare name.  ``AT&T``/dotted ids keep.

    Namespace/leet-reserved/labelled spellings are the same
    second identity (score-check-d): ``human密alice`` /
    ``subject:alice`` / ``nu11`` / ``alice•`` / ``«alice»`` /
    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``passw0rd`` rode feedback/entry ids while the member /
    profile / principal faces already refused them; judgement
    delegates to those authorities, no copy.  Bare email,
    ``café``, ``llama3:8b``, ``read:docs``, ``alice密bob``
    keep."""
    from src.common.grant_value import (
        _named_entity_shadow, _nonascii_separator_copies)
    from src.common.path_value import mixed_homoglyph
    from src.common.principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES, overlay_mark_refused,
        reserved_principal_identity)
    from src.common.profile_value import _labelled_bad_text
    from src.common.retention_value import shadow_word

    # Shadow spellings beside the bare name (critique-check-c):
    # mixed-script homoglyph (аlice/hughеs), fullwidth
    # (ａlice), combining overlay (a\u0336lice) and format
    # glyphs glued to ASCII (hughes\u200d) rode feedback/entry
    # ids while the principal authority already refused or
    # normalized them; judgement delegates there / path, no
    # copy.  Pure-script names, café, emoji ZWJ sequences and
    # bare email keep.
    import unicodedata

    cf_glued = any(
        unicodedata.category(ch) == "Cf" and any(
            neighbour.isascii() and neighbour.isalnum()
            for neighbour in (
                text[index - 1] if index else "",
                text[index + 1]
                if index + 1 < len(text) else ""))
        for index, ch in enumerate(text))
    if mixed_homoglyph(text) or overlay_mark_refused(text) \
            or any(0xFF10 <= ord(ch) <= 0xFF19
                   or 0xFF21 <= ord(ch) <= 0xFF3A
                   or 0xFF41 <= ord(ch) <= 0xFF5A
                   for ch in text) \
            or cf_glued:
        return True

    # Wrapped CJK brackets and fullwidth separators are the
    # same second identity (score-check-e): ``【alice】`` /
    # ``《alice》`` / ``alice：bob`` / ``alice－bob`` /
    # ``alice＿bob`` rode feedback/entry ids and known
    # dimension names beside the bare spelling while the
    # backup/space/agent faces already refused them.  Pure
    # CJK names, café and ASCII separators keep.
    if _named_entity_shadow(text) \
            or any(ch in ";|,?#<>[]()«»•【】《》「」『』〔〕〖〗〈〉"
                   for ch in text) \
            or any(ch in "\u3002\uff0e\uff0f\uff3c\uff1a\uff0d"
                         "\uff3f\u2010\u2011"
                         "\u2012\u2013\u2014\u2015" for ch in text) \
            or text.strip() != text \
            or text.startswith(".") or text.endswith(".") \
            or ".." in text:
        return True
    # Tenant/org namespace identity (critique-check-d):
    # tenant:/org:/workspace:/department:alice rode feedback/
    # entry ids beside the bare name while space:/company:/
    # team: already refused; stem judgement delegates to the
    # mascot synonym authority, no copy.
    from src.common.mascot_value import _synonym_namespace_refused

    if reserved_principal_identity(text) \
            or _labelled_bad_text(text) \
            or _synonym_namespace_refused(text):
        return True
    # Leet reserved placeholders: shadow word with 1 respelt
    # l and i (nu11/undef1ned/gl0bal_legacy), squashed compare
    # against the principal reserved set.
    squashed_reserved = {
        "".join(ch for ch in name if ch.isalnum())
        for name in RESERVED_PRINCIPAL_IDENTITIES}
    for candidate in (text, text.replace("1", "i")):
        if shadow_word(candidate) in squashed_reserved:
            return True
    # A namespace/leet/glued token inside a spaced name is
    # the same second identity (score-check-e): ``teacher
    # account:alice`` / ``lead human密alice`` / ``team
    # nu11`` / ``team taxid<digits>`` rode beside the bare
    # name while the report/member/space faces already
    # refused the token.  Bare reserved words in prose
    # (``null corp``), ``Alice Smith``, ``read:docs guide``
    # and ``café ★`` keep: only a token that itself judges
    # refused and carries a namespace separator, a leet
    # reserved spelling, or a glued label counts.
    if any(ch.isspace() for ch in text):
        from src.common.space_value import _glued_label

        exact_reserved = {
            name.casefold()
            for name in RESERVED_PRINCIPAL_IDENTITIES}
        for token in text.split():
            if token.casefold() in exact_reserved:
                continue
            if shadow_word(token) in squashed_reserved \
                    or shadow_word(
                        token.replace("1", "i")) \
                    in squashed_reserved:
                return True
            if (":" in token or any(
                    ord(ch) > 127 for ch in token)) \
                    and _identity_refused(token):
                return True
            if _glued_label(token):
                return True
    # Non-ASCII separator namespace copies fold to the colon
    # spelling the principal authority already refuses.
    return any(reserved_principal_identity(copy)
               for copy in _nonascii_separator_copies(text))


def feedback_id_or_none(value: Any) -> Optional[str]:
    """Lookup id: exact bounded single-line text, else None."""
    judged = _exact_text_or_none(value, MAX_ID_CHARS)
    if not judged or _identity_refused(judged):
        return None
    return judged


def feedback_uuid_or_none(value: Any) -> Optional[str]:
    """Repository id: canonical non-zero UUID text (data_value)."""
    if type(value) is not str:
        return None
    return dataset_id_or_none(value)


def score_or_none(value: Any, allow_none: bool = True) -> Any:
    """Score in [0, 1] as float; None only when allowed.

    Returns False on garbage so a judged None stays distinct.
    Exact int/float only: bool/string/container/NaN/inf refuse.
    """
    if value is None:
        return None if allow_none is True else False
    if type(value) not in (int, float):
        return False
    # Range-check ints before float(): 10**400 crashed the sole
    # authority with OverflowError (score-check-b).
    if type(value) is int and not 0 <= value <= 1:
        return False
    score = float(value)
    if score != score or score in (float("inf"), float("-inf")) \
            or not 0.0 <= score <= 1.0:
        return False
    return score + 0.0  # -0.0 normalizes to positive zero


def feedback_fields_judged(feedback_id: Any, task_id: Any,
                           workflow_id: Any, agent_id: Any,
                           input_context: Any, ai_output: Any,
                           human_label: Any, score: Any,
                           created_at: Any) -> Optional[dict]:
    """Judged feedback fields dict, or None on any garbage field."""
    fid = feedback_id_or_none(feedback_id)
    if fid is None:
        return None
    ids = {}
    for name, value in (("task_id", task_id),
                        ("workflow_id", workflow_id),
                        ("agent_id", agent_id)):
        judged = _exact_text_or_none(value, MAX_ID_CHARS)
        if judged is False or (judged
                               and _identity_refused(judged)):
            return None
        ids[name] = judged
    # Exact types before delegating: str/float subclasses with
    # hooks never reach data_value's isinstance checks.
    for value in (input_context, ai_output, human_label,
                  created_at):
        if value is not None and type(value) is not str:
            return None
    judged_score = score_or_none(score)
    if judged_score is False:
        return None
    converted = feedback_fields_or_none({
        "input_context": input_context, "ai_output": ai_output,
        "human_label": human_label, "score": judged_score,
        "created_at": created_at})
    if converted is None:
        return None
    return {
        "feedback_id": fid, **ids,
        "input_context": input_context, "ai_output": ai_output,
        "human_label": human_label, "score": judged_score,
        "created_at": converted["created_at"],
    }


def feedback_row_or_none(row: Any, cls: type) -> Optional[dict]:
    """Judged fields off a stored row; exact class, fields present.

    A deleted field is tampering, not None; evil properties and
    subclass rows refuse. Extra attributes never ride along:
    callers rebuild a clean copy from the judged dict.
    """
    if type(row) is not cls:
        return None
    try:
        stored = vars(row)
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if type(stored) is not dict:
        return None
    values = {}
    for name in _FIELDS:
        if name not in stored:
            return None
        values[name] = stored[name]
    return feedback_fields_judged(
        values["feedback_id"], values["task_id"],
        values["workflow_id"], values["agent_id"],
        values["input_context"], values["ai_output"],
        values["human_label"], values["score"],
        values["created_at"])


# --- Reflection critique face (score-check-b 20261228) -------------
# Critique scores were unjudged beside the feedback face: overall
# 999 passed/converged, NaN became final_score, string/evil-float
# scores crashed formatting, duplicate dimensions coexisted, and
# secret text rode summary/feedback.  Same authority, same [0, 1]
# judgement; secret shape delegates to session_value.

MAX_CRITIQUE_TEXT = 4096
MAX_CRITIQUE_ITEMS = 256
MAX_CRITIQUE_SCORES = 64


def critique_text_or_none(value: Any, allow_empty: bool = True):
    # One judgement tree: org/auth/mascot layers re-judge the
    # same long body; keep the memo across the whole call so
    # each distinct string scans once (critique long text).
    from src.common.redaction import judgement_scope

    with judgement_scope():
        return _critique_text_or_none_scan(value, allow_empty)


def _critique_text_or_none_scan(value: Any, allow_empty: bool = True):
    """Exact bounded critique text, else None.

    Newlines/tabs stay (feedback prose); other controls, bidi
    controls, surrogates, private-use/unassigned/noncharacter
    glyphs, a leading combining mark, and secret-shaped text
    refuse.  Chinese/cafe text stays.
    """
    import unicodedata

    if type(value) is not str or len(value) > MAX_CRITIQUE_TEXT:
        return None
    if not value:
        return value if allow_empty is True else None
    if not value.strip():
        # Whitespace-only text is an invisible verdict, same
        # as filler glyphs (critique-check-b); empty stays.
        return None
    if unicodedata.combining(value[0]):
        return None
    for ch in value:
        code = ord(ch)
        if ch in "\n\t":
            continue
        if code < 32 or 0x7F <= code <= 0x9F \
                or 0xD800 <= code <= 0xDFFF:
            return None
        # Critique-check: format/line-separator/non-plain-space/
        # enclosing shadow glyphs (ZWJ, soft hyphen, NBSP,
        # U+2028) rode critique text beside the bidi set.
        category = unicodedata.category(ch)
        if category in FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES \
                or 0x20D0 <= code <= 0x20F0 \
                or 0xFE20 <= code <= 0xFE2F \
                or (category == "Zs" and ch != " "):
            return None
    # Filler glyphs are all-invisible text (score-check-c);
    # delegate to the path authority, no copy.
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(value):
        return None
    # Separator-split secret is the same secret (s.k-/sk@-/ghp/.):
    # delegate to the org/auth split-secret authorities, no copy.
    from src.common.auth_value import _split_secret as _auth_split
    from src.common.org_value import _split_secret as _org_split

    if _org_split(value) or _auth_split(value):
        return None
    # Encoded / unicode-hyphen secret (%73k-..., sk&#45;...,
    # sk\u2010...) rode critique text (score-check-c): decode
    # via the protocol authority, hyphens fold plain.
    from src.common.protocol_value import decoded_identity_text
    from src.common.redaction import contains_secret

    decoded = decoded_identity_text(value)
    folded = "".join(
        "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015"
        else ch for ch in decoded)
    if folded != value and (contains_secret(folded)
                            or _org_split(folded)
                            or _auth_split(folded)):
        return None
    # Quoted-printable secret (=73k-..., sk=2D...) is the same
    # secret (reflect-check-b): bounded =XX decode, secret
    # shape only -- bare a=20b prose keeps.
    if "=" in value:
        import re

        qp = re.sub(
            r"=([0-9A-Fa-f]{2})",
            lambda m: chr(int(m.group(1), 16)), value[:8192])
        if qp != value[:8192] and (contains_secret(qp)
                                   or _org_split(qp)
                                   or _auth_split(qp)):
            return None
    # Labelled PII / synonym-secret / bank-pin tokens rode
    # critique text (score-check-d): ``magic_link-<value>`` /
    # ``bank_account-<digits>`` / ``pin code 1234`` /
    # ``passw0rd`` while the profile/mascot faces already
    # refused them.  Token-wise delegation keeps prose
    # (``password manager notes``, ``token count 5``).
    from src.common.mascot_value import _CHEAP_INVALID_ID
    from src.common.profile_value import _labelled_bad_text

    tokens = value.split()

    def _labelled_copies(token):
        """Separator/leet spellings of one labelled token.

        ``magic.link.<value>`` / ``magic/link/<value>`` and
        leet labels (``magic_1ink-<value>`` /
        ``credit_sc0re-750`` / ``bank_acc0unt-<digits>``) rode
        critique text beside the hyphen/underscore forms
        already refused (critique-check-c); the leet table
        delegates to retention, judgement to profile/mascot.
        Only label segments fold: the value segment keeps its
        digits so the digit/long-tail gate still applies.
        """
        from src.common.retention_value import _LEET_WORD

        copies = {token}
        # Dot/slash copies only for label-shaped tokens
        # (``magic.link.<value>``): a decimal in prose
        # (``(0.85)``) is not a separator spelling.
        dotted = token.replace(".", "-").replace("/", "-")
        dotted_segments = dotted.split("-")
        bases = [token]
        if len(dotted_segments) >= 3 and any(
                ch.isalpha() for ch in dotted_segments[0]):
            bases.append(dotted)
        for base in bases:
            copies.add(base)
            segments = base.replace("_", "-").split("-")
            if len(segments) > 1:
                for one in SHADOW_IL_VARIANTS:
                    folded = [
                        segment.translate(_LEET_WORD)
                        .replace("l", one, 1)
                        if one == "i" else
                        segment.translate(_LEET_WORD)
                        for segment in segments[:-1]]
                    copies.add("-".join(
                        folded + [segments[-1]]))
                    copies.add("_".join(
                        folded + [segments[-1]]))
        return copies

    def _token_labelled(token):
        return any(
            _labelled_bad_text(copy)
            or (any(ch.isdigit() for ch in copy)
                and ("_" in copy or "-" in copy)
                and _CHEAP_INVALID_ID.search(copy))
            for copy in _labelled_copies(token))

    for token in tokens:
        # Mascot cheap-invalid shapes are id shapes; in prose
        # only the labelled ``bank_account-<digits>`` form
        # applies (``a=20b, fish & chips`` keeps).
        if _token_labelled(token):
            return None
    for first, second in zip(tokens, tokens[1:]):
        # Spaced label+value (``secret <value>`` / ``token
        # <value>`` / ``magic_1ink <value>``) is the hyphen
        # form already refused; prose pairs without a digit
        # value (``secret recipe``, ``token authentication``)
        # keep, and only a sensitive label itself pairs
        # (``based on 3 suggestions`` is engine prose).
        from src.common.privacy_value import _is_plaintext_field
        from src.common.redaction import _is_pii_key
        from src.common.retention_value import _LEET_WORD

        label_forms = {
            first, first.translate(_LEET_WORD),
            first.translate(_LEET_WORD).replace("l", "i", 1)}
        # ci-cluster-shard20: the hyphen copy judges via
        # profile, which does not read single-word
        # secret/token labels; the mascot labelled-text
        # authority judges the spaced pair itself.
        from src.common.mascot_value import (
            _labelled_bad_text as _mascot_labelled)

        if any(ch.isdigit() for ch in second) \
                and any(_is_plaintext_field(form)
                        or _is_pii_key(form)
                        for form in label_forms) \
                and (_token_labelled(f"{first}-{second}")
                     or _mascot_labelled(f"{first} {second}")):
            return None
    for first, second, third in zip(tokens, tokens[1:],
                                    tokens[2:]):
        # ``pin code 1234`` is a labelled credential; a short
        # metric tail (``token count 5``) is prose and keeps.
        # Leet label segments (``credit sc0re 750``) judge the
        # same via the token copies.
        if sum(ch.isdigit() for ch in third) >= 4 \
                and _token_labelled(
                    f"{first}_{second}-{third}"):
            return None
        if sum(ch.isdigit() for ch in third) >= 3 \
                and any(ch.isdigit()
                        for ch in first + second) \
                and _token_labelled(
                    f"{first}_{second}-{third}"):
            return None
    return value


def _shadow_fold_key(text: str) -> str:
    """Duplicate judgement spelling (critique-check-d).

    Leet/wrapped/trailing-punctuation spellings (``g00d`` /
    ``【good】`` / ``good。`` / ``well-done`` beside ``well
    done``) listed one verdict twice while case/fullwidth
    duplicates already refused.  Fold delegates to the
    principal shadow fold and the retention leet table;
    pure-numeric tokens keep their digits (``level 1`` and
    ``level 2`` stay distinct).
    """
    from src.common.principal_names import shadow_fold_text
    from src.common.retention_value import _LEET_WORD

    folded = shadow_fold_text(text)
    tokens = []
    for token in folded.replace("-", " ").replace("_", " ").split():
        token = token.strip(
            "【】《》「」『』〔〕〖〗〈〉[]()«»<>.,;:!?。、；：！？")
        if any(ch.isalpha() for ch in token) \
                and any(ch.isdigit() for ch in token):
            token = token.translate(_LEET_WORD)
        tokens.append(token)
    return " ".join(tokens)


def critique_text_list_or_none(value: Any):
    """Exact bounded list/tuple of non-empty critique text."""
    if type(value) not in (list, tuple) \
            or len(value) > MAX_CRITIQUE_ITEMS:
        return None
    judged = []
    seen = set()
    for item in value:
        text = critique_text_or_none(item, allow_empty=False)
        if text is None:
            return None
        # Shadow duplicates (good/GOOD/fullwidth) are one
        # verdict listed twice (critique-check).
        fold = _shadow_fold_key(text)
        if fold in seen:
            return None
        seen.add(fold)
        judged.append(text)
    return judged


def _known_values_or_none(values: Any, cap: int):
    """Bounded known dimension/phase set, or None.

    The known set was built unbounded: 100k garbage names (or
    one 100k-char name, or a blank name) rode beside the real
    dimensions (critique-check-b).  Names are exact bounded
    tokens, shadow duplicates refuse.
    """
    if type(cap) is not int \
            or type(values) not in (set, frozenset, tuple, list) \
            or len(values) > cap:
        return None
    known = set()
    seen = set()
    for value in values:
        if type(value) is not str or not value \
                or len(value) > MAX_ENTRY_ID_CHARS \
                or value.strip() != value \
                or _identity_refused(value):
            return None
        fold = _shadow_fold_key(value)
        if fold in seen:
            return None
        seen.add(fold)
        known.add(value)
    return known


def critique_fields_judged(overall_score: Any, scores: Any,
                           summary: Any, strengths: Any,
                           weaknesses: Any, suggestions: Any,
                           dimension_values: Any):
    """Judged critique fields dict, or None on any garbage.

    ``scores`` is a sequence of (dimension_value, score, feedback)
    triples already extracted by the consumer; dimension values
    must be known and unique (duplicates were two verdicts for
    one dimension).  Overall must itself be a judged [0, 1]
    score: 999/NaN/bool/string never pass or converge.
    """
    overall = score_or_none(overall_score, allow_none=False)
    if overall is False:
        return None
    if type(scores) not in (list, tuple) \
            or len(scores) > MAX_CRITIQUE_SCORES:
        return None
    known = _known_values_or_none(
        dimension_values, MAX_CRITIQUE_SCORES)
    if known is None:
        return None
    judged_scores = []
    seen = set()
    for entry in scores:
        if type(entry) not in (list, tuple) or len(entry) != 3:
            return None
        dim, raw_score, feedback = entry
        if type(dim) is not str or dim not in known or dim in seen:
            return None
        seen.add(dim)
        score = score_or_none(raw_score, allow_none=False)
        text = critique_text_or_none(feedback)
        if score is False or text is None:
            return None
        judged_scores.append((dim, score, text))
    # Overall outside every dimension is a fabricated verdict:
    # 0.99 over 0.0/0.0 dimensions passed and converged
    # (critique-check).  A weighted summary lies within range.
    if judged_scores:
        dim_scores = [score for _, score, _ in judged_scores]
        if not min(dim_scores) <= overall <= max(dim_scores):
            return None
    judged_summary = critique_text_or_none(summary)
    judged_lists = [critique_text_list_or_none(v) for v in
                    (strengths, weaknesses, suggestions)]
    if judged_summary is None or any(v is None for v in judged_lists):
        return None
    # Same text as strength+weakness+suggestion is one verdict
    # in contradictory buckets (critique-check-b).
    seen_text = set()
    for judged_list in judged_lists:
        for text in judged_list:
            fold = _shadow_fold_key(text)
            if fold in seen_text:
                return None
            seen_text.add(fold)
    return {"overall_score": overall, "scores": judged_scores,
            "summary": judged_summary, "strengths": judged_lists[0],
            "weaknesses": judged_lists[1],
            "suggestions": judged_lists[2]}


def target_score_or_default(value: Any, default: float = 0.8) -> float:
    """Judged [0, 1] target; garbage reads the default, never a
    NaN/inf/string target that never/always converges or crashes."""
    judged = score_or_none(value, allow_none=False)
    return default if judged is False else judged


def convergence_threshold_or_default(value: Any,
                                     default: float = 0.05) -> float:
    """Judged [0, 1] threshold; garbage reads the default."""
    judged = score_or_none(value, allow_none=False)
    return default if judged is False else judged


# --- Reflection journal/result face (reflect-check 20261228) -------
# Critique scores were judged in score-check-b, but the faces
# around them still echoed garbage: IterationDelta 999/NaN/
# secret, ReflectionEntry secret id/content/metadata and
# future/NaN timestamps, ReflectionResult 999/NaN final_score
# and 'yes' converged.  Same authority, same text/secret
# judgement; final_output stays the caller's real output.

MAX_REFLECTION_ITERATION = 10000
MAX_REFLECTION_METADATA = 64
MAX_REFLECTION_TOTAL_MS = 86400000.0
MAX_ENTRY_ID_CHARS = 128


def _iteration_or_none(value: Any):
    return int_in_range_or_none(value, 0, MAX_REFLECTION_ITERATION)


def _change_or_none(value: Any):
    """Score change in [-1, 1]; exact, finite, -0.0 normalized."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not -1 <= value <= 1:
        return None
    change = float(value)
    if change != change or change in (float("inf"), float("-inf")) \
            or not -1.0 <= change <= 1.0:
        return None
    return change + 0.0


def delta_fields_judged(from_iteration: Any, to_iteration: Any,
                        overall_change: Any, dimension_changes: Any,
                        description: Any, dimension_values: Any):
    """Judged iteration-delta fields dict, or None on garbage."""
    start = _iteration_or_none(from_iteration)
    end = _iteration_or_none(to_iteration)
    change = _change_or_none(overall_change)
    if start is None or start < 1 or end is None \
            or end <= start or change is None:
        return None
    known = _known_values_or_none(
        dimension_values, MAX_CRITIQUE_SCORES)
    if known is None:
        return None
    if type(dimension_changes) is not dict \
            or len(dimension_changes) > MAX_CRITIQUE_SCORES:
        return None
    judged_changes = {}
    for dim, raw in dimension_changes.items():
        if type(dim) is not str or dim not in known:
            return None
        judged = _change_or_none(raw)
        if judged is None:
            return None
        judged_changes[dim] = judged
    judged_description = critique_text_or_none(description)
    if judged_description is None:
        return None
    return {"from_iteration": start, "to_iteration": end,
            "overall_change": change,
            "dimension_changes": judged_changes,
            "description": judged_description}


def _metadata_value_judged(value: Any):
    """(True, judged copy) for scalar/text-list metadata values."""
    if value is None or type(value) is bool:
        return True, value
    if type(value) is int:
        return (True, value) if abs(value) <= 10 ** 12 \
            else (False, None)
    if type(value) is float:
        if value != value or value in (float("inf"), float("-inf")) \
                or abs(value) > 1e12:
            return False, None
        return True, value + 0.0
    if type(value) is str:
        judged = critique_text_or_none(value)
        return (judged is not None), judged
    if type(value) in (list, tuple):
        judged = critique_text_list_or_none(value)
        return (judged is not None), judged
    return False, None


def entry_fields_judged(entry_id: Any, iteration: Any,
                        phase_value: Any, content: Any,
                        metadata: Any, timestamp: Any,
                        phase_values: Any):
    """Judged journal-entry fields dict, or None on garbage.

    Metadata is a judged copy: caller lists never alias into
    the entry (journal metadata once shared the critique's
    suggestions list, so tampering via metadata poisoned it).
    Timestamps beyond a small clock-skew horizon refuse: a
    far-future entry is tampering, not a journal record.
    """
    import time

    judged_id = critique_text_or_none(entry_id, allow_empty=False)
    if judged_id is None or len(judged_id) > MAX_ENTRY_ID_CHARS \
            or "\n" in judged_id or "\t" in judged_id \
            or _identity_refused(judged_id):
        return None
    judged_iteration = _iteration_or_none(iteration)
    if judged_iteration is None or judged_iteration < 1:
        return None
    known = _known_values_or_none(
        phase_values, MAX_CRITIQUE_SCORES)
    if known is None:
        return None
    if type(phase_value) is not str or phase_value not in known:
        return None
    judged_content = critique_text_or_none(content)
    if judged_content is None:
        return None
    if type(metadata) is not dict \
            or len(metadata) > MAX_REFLECTION_METADATA:
        return None
    judged_metadata = {}
    seen_keys = set()
    for key, raw in metadata.items():
        judged_key = critique_text_or_none(key, allow_empty=False)
        if judged_key is None or len(judged_key) > MAX_ENTRY_ID_CHARS \
                or "\n" in judged_key or "\t" in judged_key:
            return None
        # Shadow/encoded duplicate keys are one field listed
        # twice; secret synonym keys never ride metadata
        # (score-check-c; sensitive set delegates event_value).
        # PII/leet-sensitive keys and leet shadow duplicates
        # rode beside them (score-check-d): ``voter_id`` /
        # ``credit_score`` / ``身份证号`` / ``passw0rd`` /
        # ``4uthor`` beside ``author``; judgement delegates
        # to the redaction/privacy/retention authorities.
        from src.common.event_value import _sensitive_key
        from src.common.principal_names import shadow_fold_text
        from src.common.privacy_value import _is_plaintext_field
        from src.common.protocol_value import decoded_identity_text
        from src.common.redaction import _is_pii_key
        from src.common.retention_value import shadow_word

        decoded_key = decoded_identity_text(judged_key)
        fold = " ".join(shadow_fold_text(decoded_key).split())
        shadow_folds = {fold, shadow_word(decoded_key),
                        shadow_word(decoded_key.replace("1", "i"))}
        # Bank/pin/ssh keys (critique-check-c): bank_account /
        # pin_code / ssh_key and separator/case spellings rode
        # entry metadata beside the PII keys already refused,
        # while the mascot payload face already dropped them;
        # judgement delegates to that authority, no copy
        # (author/token_count/country_code keep).
        from src.common.mascot_value import _secret_key

        # Glued PII keys (score-check-e): ``taxid`` /
        # ``driverlicense`` / ``socialsecurity`` /
        # ``creditcard`` rode entry metadata beside the
        # underscore spellings already refused; underscore-
        # split variants delegate to the same redaction /
        # privacy authorities, no second label table
        # (author/token_count/country_code keep).
        squashed_key = "".join(
            ch for ch in decoded_key if ch not in "-_ ")
        glued_key = len(squashed_key) <= 256 and any(
            _is_pii_key(variant)
            or _is_plaintext_field(variant)
            for variant in (
                squashed_key[:i] + "_" + squashed_key[i:]
                for i in range(2, len(squashed_key) - 1)))
        # Ownership metadata keys (critique-check-d):
        # tenant_id/space_id/org_id and CJK 租户/空间 rode
        # journal metadata as a second Space verdict beside
        # the entry itself; judgement delegates to the space
        # ownership authority (author/note/token_count keep).
        from src.common.space_value import (
            _OWNERSHIP_KEYS, ownership_meta_view)

        if shadow_folds & seen_keys \
                or _sensitive_key(decoded_key) \
                or _is_pii_key(decoded_key) \
                or _is_plaintext_field(decoded_key) \
                or _secret_key(decoded_key, raw) \
                or glued_key \
                or decoded_key in _OWNERSHIP_KEYS \
                or ownership_meta_view({decoded_key: raw}) is None:
            return None
        seen_keys.update(shadow_folds)
        # Shadow reserved keys ( score/Score/fullwidth/entity
        # score) bypassed the entry score/iteration
        # reconciliation, and structural keys are a second
        # entry verdict (reflect-check-b).
        if judged_key.strip() != judged_key \
                or _identity_refused(judged_key):
            return None
        reserved = ("score", "iteration", "previous_score",
                    "suggestions", "strengths", "weaknesses")
        structural = ("phase", "entry_id", "content",
                      "timestamp", "critique")
        # Verdict keys beside the reserved set (reflect-check-c):
        # final_score/converged/iterations/overall_score and
        # delta fields rode metadata as a second headline, and
        # leet spellings (sc0re/final_sc0re) bypassed the fold
        # compare; squashed shadow forms judge the same.
        verdict = structural + (
            "final_score", "converged", "iterations",
            "overall_score", "from_iteration", "to_iteration",
            "overall_change", "dimension_changes",
            "description")
        squashed = {
            "".join(ch for ch in name if ch.isalnum())
            for name in verdict + reserved}
        key_forms = {
            "".join(ch for ch in form if ch.isalnum())
            for form in shadow_folds}
        if fold in structural or (fold in reserved
                                  and judged_key != fold) \
                or (key_forms & squashed
                    and judged_key not in reserved):
            return None
        if judged_key == "score":
            judged_value = score_or_none(raw, allow_none=False)
            if judged_value is False:
                return None
        elif judged_key == "previous_score":
            judged_value = score_or_none(raw)
            if judged_value is False:
                return None
        elif judged_key == "iteration":
            judged_value = _iteration_or_none(raw)
            if judged_value is None or judged_value < 1:
                return None
        elif judged_key in ("suggestions", "strengths",
                            "weaknesses"):
            judged_value = critique_text_list_or_none(raw)
            if judged_value is None:
                return None
        else:
            ok, judged_value = _metadata_value_judged(raw)
            if not ok:
                return None
        judged_metadata[judged_key] = judged_value
    if type(timestamp) not in (int, float):
        return None
    if type(timestamp) is int \
            and not 946684800 <= timestamp <= 4102444800:
        return None
    judged_timestamp = float(timestamp)
    if judged_timestamp != judged_timestamp \
            or judged_timestamp in (float("inf"), float("-inf")) \
            or judged_timestamp < 946684800 \
            or judged_timestamp > time.time() + 300:
        # Epoch/placeholder stamps are not journal records
        # (critique-check-b; 2000-01-01 floor as approval).
        return None
    return {"entry_id": judged_id, "iteration": judged_iteration,
            "phase": phase_value, "content": judged_content,
            "metadata": judged_metadata,
            "timestamp": judged_timestamp + 0.0}


def result_fields_judged(iterations: Any, final_score: Any,
                         converged: Any, total_time_ms: Any):
    """Judged reflection-result scalar fields, or None.

    final_output is deliberately not judged here: it is the
    caller's real output and returns untouched (the journal
    already placeholders secret-shaped output text).
    """
    judged_iterations = _iteration_or_none(iterations)
    judged_score = score_or_none(final_score, allow_none=False)
    if judged_iterations is None or judged_score is False \
            or type(converged) is not bool:
        return None
    if type(total_time_ms) not in (int, float):
        return None
    if type(total_time_ms) is int \
            and not 0 <= total_time_ms <= MAX_REFLECTION_TOTAL_MS:
        return None
    judged_ms = float(total_time_ms)
    if judged_ms != judged_ms \
            or judged_ms in (float("inf"), float("-inf")) \
            or not 0.0 <= judged_ms <= MAX_REFLECTION_TOTAL_MS:
        return None
    return {"iterations": judged_iterations,
            "final_score": judged_score, "converged": converged,
            "total_time_ms": judged_ms + 0.0}
