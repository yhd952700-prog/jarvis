"""Chat-connect shape judgement sole authority (2026-12-26).

Hughes approved connecting chat tools, official APIs first: Telegram
(grammY-class Bot API) first, Slack Bolt / Discord.js registered,
WhatsApp official Cloud API only, WeChat via enterprise WeChat official
API only; unofficial bridges never enter production.

Rules: a reply rule is {keyword, reply, enabled?}; only true True
enables; paused only true True; garbage shapes are refused, never
repr-ridden. Beyond the rules the message is held for Hughes, never
auto-replied.
"""
from __future__ import annotations

MAX_RULES = 200
MAX_KEYWORD = 200
MAX_REPLY = 4000
MAX_LOG = 500


def clean_enabled_map(value):
    if not isinstance(value, dict):
        return {}
    out = {}
    for k, v in value.items():
        if isinstance(k, str) and k.strip():
            out[k.strip().lower()] = v is True
    return out


def clean_rule(value):
    if not isinstance(value, dict):
        return None
    keyword = value.get("keyword")
    reply = value.get("reply")
    if not isinstance(keyword, str) or not isinstance(reply, str):
        return None
    keyword = keyword.strip()
    reply = reply.strip()
    if not keyword or not reply:
        return None
    if len(keyword) > MAX_KEYWORD or len(reply) > MAX_REPLY:
        return None
    if "\n" in keyword or "\r" in keyword:
        return None
    return {"keyword": keyword, "reply": reply,
            "enabled": value.get("enabled", True) is True}


def clean_rules(value):
    if not isinstance(value, list):
        return []
    out = []
    seen = set()
    for item in value[:MAX_RULES]:
        rule = clean_rule(item)
        if rule is None:
            continue
        key = rule["keyword"].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(rule)
    return out


def evaluate_reply(text, rules, paused):
    """Return (action, reply): reply | hold | paused."""
    if paused is True:
        return ("paused", "")
    if not isinstance(text, str) or not text.strip():
        return ("hold", "")
    lowered = text.lower()
    for rule in clean_rules(rules):
        if rule["enabled"] and rule["keyword"].lower() in lowered:
            return ("reply", rule["reply"])
    return ("hold", "")


def clean_log_entry(value):
    if not isinstance(value, dict):
        return None
    out = {}
    for field in ("channel", "sender", "inbound", "action", "outbound"):
        v = value.get(field)
        out[field] = v[:MAX_REPLY] if isinstance(v, str) else ""
    if out["action"] not in ("reply", "hold", "paused"):
        return None
    return out
