"""general-mail-triage entrypoint: triage.

Chain: given emails + rules -> first matching rule wins -> each email
gets a category, a priority (high/medium/low) and an action, with a
reason naming the rule and keyword that matched.

Contract (same as the skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

This is rule-based triage only: case-insensitive substring matching
against the fields the caller supplies. It never reads a real mailbox,
never does semantic understanding, and never sends anything. If
semantic classification is needed, a model must do it separately.

Pure stdlib. No network, no file reads, no file writes.
"""

from __future__ import annotations

import json
import os
import sys

SKILL = "general-mail-triage"
VERSION = "1.0.0"

PRIORITIES = ("高", "中", "低")
DEFAULT_PRIORITY = "中"
DEFAULT_CATEGORY = "未分类"
DEFAULT_ACTION = "人工复核"

# match field -> (email field, Chinese label for the reason string)
MATCH_FIELDS = (
    ("from_contains", "from", "发件人包含"),
    ("subject_contains", "subject", "主题包含"),
    ("body_contains", "body", "正文包含"),
)


def _fail(message: str) -> int:
    print(json.dumps({"status": "failed", "error": message},
                     ensure_ascii=False))
    return 1


def _text(value, field: str):
    """Coerce a scalar to str; None becomes ''. Anything structured fails."""
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raise ValueError(f"{field} 须为字符串。")
    return str(value)


def _validate_rule(raw, index: int) -> dict:
    """Validate one rule; returns a normalised rule dict."""
    if not isinstance(raw, dict):
        raise ValueError(f"规则 #{index + 1} 须为对象。")
    category = _text(raw.get("category"), f"规则 #{index + 1} 的 category").strip()
    if not category:
        raise ValueError(f"规则 #{index + 1} 缺少 category。")
    action = _text(raw.get("action"), f"规则 #{index + 1} 的 action").strip()
    if not action:
        raise ValueError(f"规则 #{index + 1} 缺少 action。")
    priority = raw.get("priority", DEFAULT_PRIORITY)
    if priority is None:
        priority = DEFAULT_PRIORITY
    priority = str(priority).strip()
    if priority not in PRIORITIES:
        raise ValueError(
            f"规则 #{index + 1} 的 priority 须为 高/中/低之一，收到 {priority!r}。")
    match = raw.get("match") or {}
    if not isinstance(match, dict):
        raise ValueError(f"规则 #{index + 1} 的 match 须为对象。")
    criteria = []
    for key, _field, _label in MATCH_FIELDS:
        raw_needle = match.get(key)
        if raw_needle is None:
            continue
        needle = _text(raw_needle, f"规则 #{index + 1} 的 {key}").strip()
        if not needle:
            # An empty criterion counts as unspecified.
            continue
        criteria.append((key, needle))
    unknown = sorted(set(match) - {key for key, _, _ in MATCH_FIELDS})
    if unknown:
        raise ValueError(f"规则 #{index + 1} 的 match 含未知字段：{unknown}。")
    return {
        "category": category,
        "priority": priority,
        "action": action,
        "criteria": criteria,
    }


def _rule_matches(rule: dict, email: dict):
    """Return the list of matched (label, needle) pairs, or None.

    All specified criteria must match (AND). A rule with no effective
    criteria is a catch-all and matches every email.
    """
    matched = []
    for key, needle in rule["criteria"]:
        field = next(f for k, f, _ in MATCH_FIELDS if k == key)
        label = next(l for k, _, l in MATCH_FIELDS if k == key)
        haystack = email[field]
        if needle.casefold() not in haystack.casefold():
            return None
        matched.append((label, needle))
    return matched


def triage_emails(emails, rules) -> dict:
    results = []
    classified = 0
    for email in emails:
        hit_index = None
        hit_matched = None
        for index, rule in enumerate(rules):
            matched = _rule_matches(rule, email)
            if matched is not None:
                hit_index = index
                hit_matched = matched
                break
        if hit_index is None:
            results.append({
                "id": email["id"],
                "from": email["from"],
                "subject": email["subject"],
                "category": DEFAULT_CATEGORY,
                "priority": DEFAULT_PRIORITY,
                "action": DEFAULT_ACTION,
                "reason": "无规则命中。",
                "rule_index": None,
            })
            continue
        rule = rules[hit_index]
        detail = "；".join(f"{label} '{needle}'"
                           for label, needle in hit_matched)
        if detail:
            reason = f"命中规则 #{hit_index + 1}：{detail}。"
        else:
            reason = f"命中规则 #{hit_index + 1}（兜底规则，匹配全部邮件）。"
        results.append({
            "id": email["id"],
            "from": email["from"],
            "subject": email["subject"],
            "category": rule["category"],
            "priority": rule["priority"],
            "action": rule["action"],
            "reason": reason,
            "rule_index": hit_index + 1,
        })
        classified += 1
    total = len(emails)
    return {
        "skill": SKILL,
        "version": VERSION,
        "method": (
            "规则分拣：按规则顺序、首条命中为准，大小写不敏感子串匹配；"
            "不是语义理解，语义分类需模型另行判断。"
        ),
        "total": total,
        "classified": classified,
        "unclassified": total - classified,
        "results": results,
        "summary": f"共 {total} 封：{classified} 封已分类，{total - classified} 封未分类。",
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        return _fail(f"参数不是合法 JSON：{exc}")
    if not isinstance(params, dict):
        return _fail("参数须为 JSON 对象。")
    emails = params.get("emails")
    if not isinstance(emails, list):
        return _fail("emails 须为列表。")
    rules_raw = params.get("rules", [])
    if not isinstance(rules_raw, list):
        return _fail("rules 须为列表。")
    try:
        rules = [_validate_rule(raw, i) for i, raw in enumerate(rules_raw)]
        normalised = []
        for index, raw in enumerate(emails):
            if not isinstance(raw, dict):
                return _fail(f"邮件 #{index + 1} 须为对象。")
            email_id = _text(raw.get("id"), f"邮件 #{index + 1} 的 id").strip()
            if not email_id:
                return _fail(f"邮件 #{index + 1} 缺少 id。")
            normalised.append({
                "id": email_id,
                "from": _text(raw.get("from"), f"邮件 #{index + 1} 的 from"),
                "subject": _text(raw.get("subject"), f"邮件 #{index + 1} 的 subject"),
                "body": _text(raw.get("body"), f"邮件 #{index + 1} 的 body"),
            })
    except ValueError as exc:
        return _fail(str(exc))
    result = triage_emails(normalised, rules)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
