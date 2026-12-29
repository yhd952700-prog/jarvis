"""Learning-transfer judgement sole authority (Agno audit 20261229).

Agno (Apache-2.0, design learned, no code taken) persists user
profiles/memories across sessions and transfers learned knowledge
across users so the system improves globally.  Jarvis keeps Space
isolation: a user profile or user memory never crosses a Space or
user boundary, and general learned knowledge crosses only with
explicit owner approval, de-identification and provenance.
Garbage reads None and never transfers.
"""

_KINDS = ("user_profile", "user_memory", "learned_knowledge",
          "session_fact")
_SCOPES = ("same_space", "cross_space", "cross_user")
_PRIVATE_KINDS = ("user_profile", "user_memory")
MAX_PROVENANCE = 256


def judged_learning_transfer(kind, *, scope, owner_approved,
                             deidentified, provenance):
    if kind not in _KINDS or scope not in _SCOPES:
        return None
    if type(owner_approved) is not bool \
            or type(deidentified) is not bool:
        return None
    if type(provenance) is not str \
            or len(provenance) > MAX_PROVENANCE:
        return None
    if scope == "same_space":
        return "transfer_same_space"
    if kind in _PRIVATE_KINDS or kind == "session_fact":
        return "refuse_private_transfer"
    if not owner_approved:
        return "refuse_unapproved_transfer"
    if not deidentified:
        return "refuse_not_deidentified"
    if not provenance.strip():
        return "refuse_no_provenance"
    return "transfer_approved"


def learning_may_transfer(kind, **kwargs) -> bool:
    return judged_learning_transfer(kind, **kwargs) in (
        "transfer_same_space", "transfer_approved")
