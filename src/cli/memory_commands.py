"""Memory management CLI commands for Jarvis AI OS.

Provides command-line interface for memory system operations:
- memory add, memory get, memory search, memory delete
- memory list, memory stats, memory clear
- memory export, memory import

MemoryCommandManager judgement sole authority is the TS core
``sidecar/src/memory-cli-judgement.ts`` (IPC
``memory.cli``, global_legacy envelope); this module
only probes typed facts and refills local text, and
fails closed when the core is unavailable.
"""

from __future__ import annotations

import argparse
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from src.common.atomic_write import atomic_write_text
from src.common.search_value import (
    search_identity_or_none,
    search_limit,
    search_query_or_none,
    search_tags_clean,
)
from src.common.cli_value import (
    command_label,
    dict_or_raise,
    enum_or_raise,
    finite_number_or_raise,
    int_or_raise,
    namespace_or_raise,
    optional_text_or_raise,
    path_text_or_raise,
    text_list_or_raise,
    text_or_raise,
)


class CliMemoryType(str, Enum):
    """Types of memory entries."""
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    WORKING = "working"
    META = "meta"


@dataclass
class CliMemoryEntry:
    """A single memory entry."""
    memory_id: str
    content: str
    memory_type: CliMemoryType
    category: str = "general"
    tags: list[str] = field(default_factory=list)
    importance: float = 0.5
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_accessed: str | None = None
    access_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        text_or_raise(self.memory_id, "memory_id")
        text_or_raise(self.content, "content", allow_empty=True)
        enum_or_raise(self.memory_type, "memory_type", CliMemoryType)
        text_or_raise(self.category, "category", allow_empty=True)
        text_list_or_raise(self.tags, "tags")
        self.importance = finite_number_or_raise(
            self.importance, "importance", minimum=float("-inf"))
        text_or_raise(self.created_at, "created_at")
        optional_text_or_raise(self.last_accessed, "last_accessed")
        int_or_raise(self.access_count, "access_count", minimum=0)
        dict_or_raise(self.metadata, "metadata")


class MemoryCommandManager:
    """In-memory memory manager for CLI operations.

    Provides CRUD, search, and import/export operations on a
    simulated memory store.

    Judgement sole authority is the TS core
    ``sidecar/src/memory-cli-judgement.ts`` (IPC
    ``memory.cli``, global_legacy envelope, dual-engine
    300th batch A); this class only probes in the old
    order, extracts typed facts and refills local text.
    Core unavailable raises fail-closed; no Python
    fallback verdict is fabricated.
    """

    def __init__(self) -> None:
        self._memories: dict[str, CliMemoryEntry] = {}

    @staticmethod
    def _judge(phase: str, params: dict[str, Any]) -> dict[str, Any]:
        from src.dual_engine import memory_cli_judgement as contract

        return contract.judge(
            "memory_cli", contract.GLOBAL_SPACE,
            {"phase": phase, **params})

    def _entry_facts(
        self,
        entries: list[CliMemoryEntry],
        memory_type: str | None = None,
        category: str | None = None,
        query_lower: str | None = None,
    ) -> list[dict[str, Any]]:
        # Old-order probes only: equality, substring match,
        # sort rank and opaque codes. Text stays local.
        # Tampered rows (search-check-d): container content/tags/
        # category/importance crashed the whole search or rode
        # repr into facts.  Only judged shapes probe; garbage
        # reads empty/zero and never matches.
        def _text(value: Any) -> str:
            return value if isinstance(value, str) else ""

        def _num(value: Any) -> float:
            if isinstance(value, bool) or not isinstance(
                    value, (int, float)):
                return 0.0
            number = float(value)
            return number if number == number and abs(
                number) != float("inf") else 0.0

        stamps = sorted({_text(e.created_at) for e in entries})
        ranks = {stamp: rank for rank, stamp in enumerate(stamps)}
        categories: list[Any] = []
        types = list(CliMemoryType)
        facts = []
        for entry in entries:
            entry_category = _text(entry.category)
            if entry_category not in categories:
                categories.append(entry_category)
            entry_type = entry.memory_type if isinstance(
                entry.memory_type, CliMemoryType) else None
            content = _text(entry.content)
            facts.append({
                "type_eq": bool(
                    memory_type and entry_type is not None
                    and entry_type.value == memory_type),
                "category_eq": bool(
                    category and entry_category == category),
                "content_match": bool(
                    query_lower is not None
                    and query_lower in content.lower()),
                "tag_match": bool(
                    query_lower is not None and any(
                        query_lower in t.lower()
                        for t in search_tags_clean(entry.tags))),
                "importance": _num(entry.importance),
                "importance_int": isinstance(
                    entry.importance, int) and not isinstance(
                    entry.importance, bool),
                "created_rank": ranks[_text(entry.created_at)],
                "content_len": len(content),
                "type_code": types.index(entry_type)
                if entry_type is not None else -1,
                "category_code": categories.index(entry_category),
                "access_count": int(_num(entry.access_count)),
            })
        return facts

    def add_memory(
        self,
        content: str,
        memory_type: str = "episodic",
        category: str = "general",
        tags: list[str] | None = None,
        importance: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Add a new memory entry."""
        try:
            probed_type = CliMemoryType(memory_type)
            type_error: Exception | None = None
        except Exception as exc:  # noqa: BLE001 - replayed by verdict
            probed_type = CliMemoryType.EPISODIC
            type_error = exc
        verdict = self._judge("add", {
            "type_valid": type_error is None,
            "tags_truthy": bool(tags),
            "metadata_truthy": bool(metadata),
        })
        if verdict.get("action") == "raise_type":
            raise type_error  # type: ignore[misc]
        mem_id = str(uuid.uuid4())
        entry = CliMemoryEntry(
            memory_id=mem_id,
            content=content,
            memory_type=probed_type,
            category=category,
            tags=tags if verdict.get("use_tags") else [],
            importance=importance,
            metadata=metadata if verdict.get("use_metadata") else {},
        )
        self._memories[mem_id] = entry
        return {
            "id": entry.memory_id,
            "content": entry.content,
            "type": entry.memory_type.value,
            "category": entry.category,
            "tags": entry.tags,
            "importance": entry.importance,
            "created_at": entry.created_at,
        }

    def get_memory(self, memory_id: str) -> dict[str, Any]:
        """Get a memory entry by ID."""
        entry = self._memories.get(memory_id)
        verdict = self._judge(
            "exists", {"exists": entry is not None})
        if not verdict.get("found"):
            raise ValueError(f"Memory not found: {memory_id}")
        entry.access_count += 1
        entry.last_accessed = datetime.utcnow().isoformat()
        return {
            "id": entry.memory_id,
            "content": entry.content,
            "type": entry.memory_type.value,
            "category": entry.category,
            "tags": entry.tags,
            "importance": entry.importance,
            "created_at": entry.created_at,
            "last_accessed": entry.last_accessed,
            "access_count": entry.access_count,
            "metadata": entry.metadata,
        }

    def search_memory(
        self,
        query: str,
        memory_type: str | None = None,
        category: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Search memories by keyword."""
        # Entrance judgement (search-check-d): container queries
        # crashed .lower(); garbage/empty reads no results and is
        # never echoed.  Bool/huge limits and garbage filters
        # judge through search_value, never ride through.
        judged_query = search_query_or_none(query)
        limit = search_limit(limit, default=10, high=1000)
        if judged_query is None:
            return {"query": "", "total": 0, "limit": limit,
                    "items": []}
        memory_type = search_identity_or_none(memory_type)
        category = search_identity_or_none(category)
        query = judged_query
        query_lower = query.lower()
        entries = list(self._memories.values())
        verdict = self._judge("search", {
            "has_type_filter": bool(memory_type),
            "has_category_filter": bool(category),
            "limit_is_int": True,
            "limit": limit,
            "entries": self._entry_facts(
                entries, memory_type, category, query_lower),
        })
        if verdict.get("action") == "raise_limit":
            raise TypeError(
                "slice indices must be integers or None or "
                "have an __index__ method")
        return {
            "query": query,
            "total": verdict["total"],
            "limit": limit,
            "items": [
                {
                    "id": entries[index].memory_id
                    if isinstance(entries[index].memory_id, str)
                    else "",
                    "content": entries[index].content
                    if isinstance(entries[index].content, str)
                    else "",
                    "type": entries[index].memory_type.value
                    if isinstance(entries[index].memory_type,
                                  CliMemoryType) else "",
                    "category": entries[index].category
                    if isinstance(entries[index].category, str)
                    else "",
                    "tags": search_tags_clean(entries[index].tags),
                    "importance": entries[index].importance
                    if isinstance(entries[index].importance,
                                  (int, float))
                    and not isinstance(entries[index].importance,
                                       bool) else 0.0,
                    "created_at": entries[index].created_at
                    if isinstance(entries[index].created_at, str)
                    else "",
                }
                for index in verdict["order"]
            ],
        }

    def delete_memory(self, memory_id: str) -> dict[str, Any]:
        """Delete a memory entry."""
        verdict = self._judge(
            "exists", {"exists": memory_id in self._memories})
        if not verdict.get("found"):
            raise ValueError(f"Memory not found: {memory_id}")
        del self._memories[memory_id]
        return {"status": "deleted", "memory_id": memory_id}

    def list_memories(
        self,
        memory_type: str | None = None,
        category: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        """List memories with optional filtering."""
        entries = list(self._memories.values())
        verdict = self._judge("list", {
            "has_type_filter": bool(memory_type),
            "has_category_filter": bool(category),
            "limit_is_int": isinstance(limit, int),
            "offset_is_int": isinstance(offset, int),
            "limit": int(limit) if isinstance(limit, int) else 0,
            "offset": int(offset) if isinstance(offset, int) else 0,
            "entries": self._entry_facts(
                entries, memory_type, category),
        })
        if verdict.get("action") == "raise_slice":
            raise TypeError(
                "slice indices must be integers or None or "
                "have an __index__ method")
        items = []
        for index, cut_down in zip(
                verdict["order"], verdict["cut_down"], strict=True):
            entry = entries[index]
            items.append({
                "id": entry.memory_id,
                "content": (
                    entry.content[:80] + "..."
                    if cut_down else entry.content),
                "type": entry.memory_type.value,
                "category": entry.category,
                "tags": entry.tags,
                "importance": entry.importance,
                "created_at": entry.created_at,
            })
        return {
            "total": verdict["total"],
            "limit": limit,
            "offset": offset,
            "items": items,
        }

    def memory_stats(self) -> dict[str, Any]:
        """Get memory system statistics."""
        entries = list(self._memories.values())
        verdict = self._judge("stats", {
            "entries": self._entry_facts(entries),
        })
        types = list(CliMemoryType)
        categories: list[Any] = []
        for entry in entries:
            if entry.category not in categories:
                categories.append(entry.category)
        return {
            "total_memories": verdict["total"],
            "by_type": {
                types[row["code"]].value: row["count"]
                for row in verdict["by_type"]
            },
            "by_category": {
                categories[row["code"]]: row["count"]
                for row in verdict["by_category"]
            },
            "total_accesses": verdict["total_accesses"],
            "avg_importance": verdict["avg_importance"],
        }

    def _select(
        self,
        entries: list[CliMemoryEntry],
        memory_type: str | None,
        category: str | None,
    ) -> dict[str, Any]:
        return self._judge("select", {
            "has_type_filter": bool(memory_type),
            "has_category_filter": bool(category),
            "entries": self._entry_facts(
                entries, memory_type, category),
        })

    def clear_memory(
        self,
        memory_type: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """Clear memories (optionally filtered)."""
        items = list(self._memories.items())
        verdict = self._select(
            [entry for _id, entry in items], memory_type, category)
        for index in verdict["order"]:
            del self._memories[items[index][0]]
        return {
            "cleared": verdict["count"],
            "remaining": len(self._memories),
        }

    def export_memory(
        self,
        memory_type: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """Export memories to a serializable format."""
        entries = list(self._memories.values())
        verdict = self._select(entries, memory_type, category)
        exported = []
        for index in verdict["order"]:
            entry = entries[index]
            exported.append({
                "id": entry.memory_id,
                "content": entry.content,
                "type": entry.memory_type.value,
                "category": entry.category,
                "tags": entry.tags,
                "importance": entry.importance,
                "created_at": entry.created_at,
                "access_count": entry.access_count,
                "metadata": entry.metadata,
            })
        return {
            "format": "jarvis-memory-v1",
            "exported_at": datetime.utcnow().isoformat(),
            "count": verdict["count"],
            "memories": exported,
        }

    def import_memory(self, data: dict[str, Any]) -> dict[str, Any]:
        """Import memories from exported data."""
        items = data.get("memories", [])
        id_values: list[Any] = []

        def code(value: Any) -> int:
            if value not in id_values:
                id_values.append(value)
            return id_values.index(value)

        existing_codes = [code(key) for key in self._memories]
        facts = []
        probed = []
        for item in items:
            has_id = "id" in item
            try:
                probed_type = CliMemoryType(item.get("type", "episodic"))
                type_error: Exception | None = None
            except Exception as exc:  # noqa: BLE001 - verdict replays
                probed_type = CliMemoryType.EPISODIC
                type_error = exc
            try:
                importance = float(item.get("importance", 0.5))
                importance_error: Exception | None = None
            except Exception as exc:  # noqa: BLE001 - verdict replays
                importance = 0.5
                importance_error = exc
            facts.append({
                "has_id": has_id,
                "id_code": code(item["id"]) if has_id else -1,
                "type_valid": type_error is None,
                "importance_ok": importance_error is None,
                "has_content": "content" in item,
                "has_category": "category" in item,
                "has_tags": "tags" in item,
                "has_created_at": "created_at" in item,
                "has_access_count": "access_count" in item,
                "has_metadata": "metadata" in item,
            })
            probed.append((probed_type, type_error,
                           importance, importance_error))
        verdict = self._judge("import", {
            "existing_id_codes": existing_codes,
            "items": facts,
        })
        for item, step, probe in zip(items, verdict["plan"], probed, strict=True):
            probed_type, type_error, importance, imp_error = probe
            if step["action"] == "skip":
                continue
            if step["action"] == "raise_type":
                raise type_error  # type: ignore[misc]
            if step["action"] == "raise_importance":
                raise imp_error  # type: ignore[misc]
            mem_id = (
                item["id"] if step["use_id"] else str(uuid.uuid4()))
            entry = CliMemoryEntry(
                memory_id=mem_id,
                content=(
                    item["content"] if step["has_content"] else ""),
                memory_type=probed_type,
                category=(
                    item["category"]
                    if step["has_category"] else "general"),
                tags=item["tags"] if step["has_tags"] else [],
                importance=importance,
                created_at=(
                    item["created_at"] if step["has_created_at"]
                    else datetime.utcnow().isoformat()),
                access_count=(
                    item["access_count"]
                    if step["has_access_count"] else 0),
                metadata=(
                    item["metadata"] if step["has_metadata"] else {}),
            )
            self._memories[mem_id] = entry
        return {
            "imported": verdict["imported"],
            "skipped": verdict["skipped"],
            "total": len(self._memories),
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_memory_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register memory subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_mem = subparsers.add_parser("memory", help="Memory system management")
    mem_sub = p_mem.add_subparsers(dest="memory_command", required=True)

    # memory add
    p_add = mem_sub.add_parser("add", help="Add a new memory")
    p_add.add_argument("content", help="Memory content text")
    p_add.add_argument(
        "--type",
        default="episodic",
        choices=["episodic", "semantic", "procedural", "working", "meta"],
        help="Memory type",
    )
    p_add.add_argument("--category", default="general", help="Memory category")
    p_add.add_argument("--tag", action="append", dest="tags", help="Add a tag (repeatable)")
    p_add.add_argument("--importance", type=float, default=0.5, help="Importance (0.0-1.0)")
    p_add.add_argument("--metadata", help="JSON string with metadata")

    # memory get
    p_get = mem_sub.add_parser("get", help="Get a memory by ID")
    p_get.add_argument("memory_id", help="Memory identifier")

    # memory search
    p_search = mem_sub.add_parser("search", help="Search memories")
    p_search.add_argument("query", help="Search query")
    p_search.add_argument("--type", help="Filter by memory type")
    p_search.add_argument("--category", help="Filter by category")
    p_search.add_argument("--limit", type=int, default=10, help="Result limit")

    # memory delete
    p_delete = mem_sub.add_parser("delete", help="Delete a memory")
    p_delete.add_argument("memory_id", help="Memory identifier")

    # memory list
    p_list = mem_sub.add_parser("list", help="List memories")
    p_list.add_argument("--type", help="Filter by memory type")
    p_list.add_argument("--category", help="Filter by category")
    p_list.add_argument("--limit", type=int, default=20, help="Result limit")
    p_list.add_argument("--offset", type=int, default=0, help="Pagination offset")

    # memory stats
    mem_sub.add_parser("stats", help="Show memory system statistics")

    # memory clear
    p_clear = mem_sub.add_parser("clear", help="Clear memories")
    p_clear.add_argument("--type", help="Clear only this type")
    p_clear.add_argument("--category", help="Clear only this category")
    p_clear.add_argument("--force", action="store_true", help="Confirm clear operation")

    # memory export
    p_export = mem_sub.add_parser("export", help="Export memories to JSON")
    p_export.add_argument("--type", help="Filter by memory type")
    p_export.add_argument("--category", help="Filter by category")
    p_export.add_argument("--output", help="Output file path (prints to stdout if not set)")

    # memory import
    p_import = mem_sub.add_parser("import", help="Import memories from JSON file")
    p_import.add_argument("file", help="Path to memory export JSON file")


# =====================================================================
# Command Handler
# =====================================================================


def handle_memory_command(
    args: argparse.Namespace, manager: MemoryCommandManager
) -> int:
    """Dispatch a memory CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: MemoryCommandManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        namespace_or_raise(args)
        if args.memory_command == "add":
            metadata = (json.loads(text_or_raise(args.metadata, "metadata"))
                        if args.metadata else None)
            result = manager.add_memory(
                content=args.content,
                memory_type=args.type,
                category=args.category,
                tags=args.tags,
                importance=args.importance,
                metadata=metadata,
            )
        elif args.memory_command == "get":
            result = manager.get_memory(args.memory_id)
        elif args.memory_command == "search":
            result = manager.search_memory(
                query=args.query,
                memory_type=args.type,
                category=args.category,
                limit=args.limit,
            )
        elif args.memory_command == "delete":
            result = manager.delete_memory(args.memory_id)
        elif args.memory_command == "list":
            result = manager.list_memories(
                memory_type=args.type,
                category=args.category,
                limit=args.limit,
                offset=args.offset,
            )
        elif args.memory_command == "stats":
            result = manager.memory_stats()
        elif args.memory_command == "clear":
            if not args.force:
                print(json.dumps({"error": "Use --force to confirm memory clear"}, indent=2))
                return 1
            result = manager.clear_memory(
                memory_type=getattr(args, "type", None),
                category=args.category,
            )
        elif args.memory_command == "export":
            result = manager.export_memory(
                memory_type=getattr(args, "type", None),
                category=args.category,
            )
            if getattr(args, "output", None):
                output = path_text_or_raise(args.output, "output")
                atomic_write_text(
                    output,
                    json.dumps(result, indent=2, ensure_ascii=False),
                )
                result = {"status": "exported", "file": output, "count": result["count"]}
        elif args.memory_command == "import":
            with open(path_text_or_raise(args.file, "file"), "r", encoding="utf-8") as f:
                data = json.load(f)
            result = manager.import_memory(data)
        else:
            print(f"Unknown memory command: {command_label(args.memory_command)}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
