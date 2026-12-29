"""Crew process judgement (CrewAI audit 2026-12-29, MIT design).

CrewAI crews run sequential (fixed order) or hierarchical (a manager
delegates and validates). Hierarchical without a manager must be
refused, never silently downgraded to sequential; garbage mode never
defaults to sequential. Guardrail retries are capped (CrewAI default
3) with exact-int attempts only.
"""
from __future__ import annotations

MAX_GUARDRAIL_RETRIES = 3


def judged_crew_process(mode, manager=None):
    """Exact 'sequential'/'hierarchical' or None.

    Hierarchical requires an exact non-empty str manager id.
    """
    if mode == "sequential" and type(mode) is str:
        return "sequential"
    if mode == "hierarchical" and type(mode) is str:
        if type(manager) is str and manager.strip():
            return "hierarchical"
        return None
    return None


def judged_guardrail_retry(attempt, max_retries=MAX_GUARDRAIL_RETRIES):
    """True only for exact int attempt in [0, max_retries)."""
    if type(attempt) is not int or type(max_retries) is not int:
        return False
    if max_retries <= 0:
        return False
    return 0 <= attempt < max_retries
