"""Situation-brief admission judgement sole authority.

World Monitor audit (queue 94, 2026-12-29; AGPL-3.0-only,
learn design only, no code taken): cross-stream correlation
with source attribution.  A situation brief may publish only
when every signal carries source attribution and a freshness
judgement; stale signals publish labelled stale, never as
realtime.  An escalation or deescalation claim needs at
least two independent signal streams corroborating -- a
single source never claims escalation.  An AI-generated
brief must be labelled as generated and carry its source
list.  Garbage reads None and never publishes.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["brief_may_claim_escalation", "judged_situation_brief"]

STREAMS = frozenset((
    "news", "conflict", "maritime", "aviation", "market",
    "cyber", "climate", "infrastructure",
))
CLAIMS = frozenset(("escalation", "deescalation", "steady"))


def judged_situation_brief(
    *,
    streams: Any,
    sources_attributed: Any,
    fresh: Any,
    ai_generated: Any,
    ai_labelled: Any,
    source_list_present: Any,
    claim: Any,
) -> Optional[str]:
    """Named admission verdict; garbage reads None."""
    flags = (sources_attributed, fresh, ai_generated,
             ai_labelled, source_list_present)
    if any(type(flag) is not bool for flag in flags):
        return None
    if not isinstance(claim, str) or claim not in CLAIMS:
        return None
    if not isinstance(streams, (tuple, list)):
        return None
    if any(not isinstance(s, str) or s not in STREAMS
           for s in streams):
        return None
    distinct = set(streams)
    if not distinct:
        return "refuse_no_signals"
    if not sources_attributed:
        return "refuse_unattributed"
    if ai_generated and not ai_labelled:
        return "refuse_unlabelled_ai"
    if ai_generated and not source_list_present:
        return "refuse_no_source_list"
    if claim in ("escalation", "deescalation"):
        if len(distinct) < 2:
            return "refuse_single_stream"
        if not fresh:
            return "refuse_stale_escalation"
        return "publish_" + claim
    if not fresh:
        return "publish_stale_labelled"
    return "publish_steady"


def brief_may_claim_escalation(**kwargs: Any) -> bool:
    """True only for a corroborated fresh escalation claim."""
    return judged_situation_brief(**kwargs) == "publish_escalation"
