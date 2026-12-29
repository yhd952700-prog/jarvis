"""Instinct injection judgement (ECC audit 2026-12-29, MIT design).

Learned patterns ("instincts") are unreviewed context, never policy.
Injection is capped and confidence-gated; garbage never rides in.
"""
from __future__ import annotations

MAX_INSTINCTS = 6
MIN_CONFIDENCE = 0.7


def judged_instincts(items):
    """Return at most MAX_INSTINCTS dicts with exact str text and
    exact float/int confidence in [MIN_CONFIDENCE, 1.0], highest first.
    Bool/str/NaN/out-of-range confidence and empty text are dropped."""
    if type(items) is not list:
        return []
    out = []
    for it in items:
        if type(it) is not dict:
            continue
        text = it.get("text")
        conf = it.get("confidence")
        if type(text) is not str or not text.strip():
            continue
        if type(conf) not in (int, float) or conf != conf:
            continue
        if not (MIN_CONFIDENCE <= conf <= 1.0):
            continue
        out.append({"text": text.strip(), "confidence": float(conf),
                    "policy": False})
    out.sort(key=lambda d: -d["confidence"])
    return out[:MAX_INSTINCTS]
