"""general-task-sync entrypoint: sync.

Merge task lists handed in from several task sources into one
canonical list, keyed by normalized title. Same title in different
sources with a different status or due date is a conflict: all sides
are listed, nothing is silently overwritten, and the entry with the
latest ``updated_at`` is offered as a suggestion only.

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

Pure stdlib. No network, no file reads, no file writes, no live sync,
no write-back to any provider. This skill only merges the lists it is
given; fetching live tasks from a provider is the caller's job
(connector + account on the real machine).
"""

from __future__ import annotations

import json
import os
import sys

SKILL = "general-task-sync"
VERSION = "1.0.0"


def normalize_title(title: str) -> str:
    """Strip, collapse consecutive whitespace, lowercase."""
    return " ".join(title.split()).lower()


def _fail(message: str) -> int:
    print(json.dumps({"status": "failed", "error": message},
                     ensure_ascii=False))
    return 1


def _text(value, field: str, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where} 的 {field} 须为非空字符串。")
    return value


def _optional_text(value, field: str, where: str):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{where} 的 {field} 须为字符串或缺失。")
    return value


def sync_tasks(sources) -> dict:
    """Merge ``sources`` into canonical tasks + conflicts + summary."""
    # normalized_title -> {"title", "entries": [{provider, id, status,
    # due, updated_at}]}
    merged: dict[str, dict] = {}
    order: list[str] = []
    per_source: dict[str, int] = {}
    total_input = 0

    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("sources 的每一项须为对象。")
        provider = _text(source.get("provider"), "provider", "任务来源")
        tasks = source.get("tasks")
        if not isinstance(tasks, list):
            raise ValueError(f"来源 {provider!r} 的 tasks 须为列表。")
        per_source[provider] = per_source.get(provider, 0) + len(tasks)
        for task in tasks:
            total_input += 1
            if not isinstance(task, dict):
                raise ValueError(f"来源 {provider!r} 的任务须为对象。")
            where = f"来源 {provider!r} 的任务"
            task_id = _text(task.get("id"), "id", where)
            title = _text(task.get("title"), "title", where)
            status = _text(task.get("status"), "status", where)
            updated_at = _optional_text(task.get("updated_at"),
                                        "updated_at", where)
            due = _optional_text(task.get("due"), "due", where)
            key = normalize_title(title)
            entry = {
                "provider": provider,
                "id": task_id,
                "status": status,
                "due": due,
                "updated_at": updated_at or "",
            }
            if key not in merged:
                merged[key] = {"title": title.strip(), "entries": []}
                order.append(key)
            merged[key]["entries"].append(entry)

    canonical = []
    conflicts = []
    single_source = 0
    for key in sorted(merged):
        group = merged[key]
        entries = group["entries"]
        providers = {e["provider"]: e["id"] for e in entries}
        if len(providers) == 1:
            single_source += 1
        # Latest updated_at wins the suggestion; ties keep the first
        # entry in input order (strict > comparison, deterministic).
        best = entries[0]
        for entry in entries[1:]:
            if entry["updated_at"] > best["updated_at"]:
                best = entry
        statuses = {e["status"] for e in entries}
        dues = {e["due"] for e in entries}
        differing = []
        if len(statuses) > 1:
            differing.append("status")
        if len(dues) > 1:
            differing.append("due")
        has_conflict = bool(differing)
        canonical.append(
            {
                "title": group["title"],
                "normalized_title": key,
                "status": best["status"],
                "due": best["due"],
                "updated_at": best["updated_at"] or None,
                "providers": providers,
                "has_conflict": has_conflict,
            }
        )
        if has_conflict:
            conflicts.append(
                {
                    "title": group["title"],
                    "normalized_title": key,
                    "fields": differing,
                    "values": {
                        e["provider"]: {
                            "id": e["id"],
                            "status": e["status"],
                            "due": e["due"],
                            "updated_at": e["updated_at"] or None,
                        }
                        for e in entries
                    },
                    "suggestion": {
                        "provider": best["provider"],
                        "status": best["status"],
                        "due": best["due"],
                        "updated_at": best["updated_at"] or None,
                        "note": (
                            "建议值：取 updated_at 最新一方的状态与"
                            "截止日期，仅为建议，需人工确认后才可采用，"
                            "不自动覆盖任何来源。"
                        ),
                    },
                }
            )

    return {
        "skill": SKILL,
        "version": VERSION,
        "tasks": canonical,
        "conflicts": conflicts,
        "summary": {
            "per_source": per_source,
            "total_input": total_input,
            "merged": len(canonical),
            "conflicts": len(conflicts),
            "single_source": single_source,
        },
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        return _fail(f"参数不是合法 JSON：{exc}")
    if not isinstance(params, dict):
        return _fail("参数须为 JSON 对象。")
    sources = params.get("sources")
    if not isinstance(sources, list):
        return _fail("sources 须为列表。")
    try:
        result = sync_tasks(sources)
    except ValueError as exc:
        return _fail(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
