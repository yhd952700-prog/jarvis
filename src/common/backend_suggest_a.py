"""Backend suggestion A single authorities (Hughes 2026-12-19).

Mature cores reused, no second systems:
- OpenAPI contract judgement via schema_value sole authority;
  deterministic TypeScript client generation from the contract.
- Backup/restore drill status over the existing drill evidence and
  SQLite integrity_check; the drill itself stays scripts/ops.
- Hybrid search fusion: weighted reciprocal-rank fusion (the mature
  RRF method) as the single fusion authority; vector_store delegates.
- Content-addressed file store: Go-engine sha256 (common.file_hash)
  + atomic_write + portalocker; identical bytes stored once, version
  index with reference counts and garbage collection.
Queue fairness/backpressure lives in tasks.local_scheduler (claim
order by per-Space running count; global max_queue backpressure).
"""
from __future__ import annotations
from .atomic_write import read_bounded_text
from .sqlite_connection import connect_sqlite_readonly

import json
import re
import sqlite3
import time
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, Iterable, List, Mapping, Tuple

# ---------------------------------------------------------------- contract

_IDENT = re.compile(r"[^0-9A-Za-z]+")


def _op_name(method: str, path: str, operation_id: str = "") -> str:
    if operation_id:
        clean = _IDENT.sub("", operation_id)
        if clean:
            # A digit-leading operationId is not a TS identifier.
            if clean[0].isdigit():
                return "op" + clean
            return clean[:1].lower() + clean[1:]
    raw = f"{method}_{path}"
    parts = [p for p in _IDENT.split(raw) if p]
    if not parts:
        return "operation"
    return parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def generate_ts_client(spec: Mapping[str, Any]) -> str:
    """Deterministic TS client from an OpenAPI 3 spec; fail-closed.

    Garbage shapes raise ValueError with a fixed message: container
    shapes used to crash with AttributeError or str()-ify into the
    generated client, and a bare ``^3.`` version prefix accepted
    garbage versions.  Judgement is schema_value's alone.
    """
    from .schema_value import openapi_paths_or_none, openapi_version_or_none

    paths = openapi_paths_or_none(spec)
    if paths is None or openapi_version_or_none(spec.get("openapi")) is None:
        raise ValueError("invalid OpenAPI spec shape")
    lines = [
        "// GENERATED from openapi.yaml by scripts/generate_api_client.py — do not edit.",
        "export interface ApiOperation { method: string; path: string }",
        "export const API_OPERATIONS: Record<string, ApiOperation> = {",
    ]
    seen: Dict[str, str] = {}
    for path in sorted(paths):
        for method, operation_id in paths[path].items():
            name = _op_name(method, path, operation_id)
            if name in seen and seen[name] != f"{method} {path}":
                name = f"{name}_{len(seen)}"
            seen[name] = f"{method} {path}"
            lines.append(
                f'  {name}: {{ method: "{method.upper()}", path: {json.dumps(path)} }},'
            )
    lines.append("};")
    lines.append(f"export const API_OPERATION_COUNT = {len(seen)};")
    return "\n".join(lines) + "\n"


#: contract_status 缓存：openapi.yaml 约 2MB，全量解析+生成客户端实测
#: 约 8.5 秒；健康端点高频轮询绝不能每次重跑。文件 stamp（mtime+size）
#: 不变则结果必然不变，缓存精确无陈旧；文件一变自动失效重算。
_CONTRACT_CACHE: Dict[str, Any] = {}


def _judged_contract_result(value: Any):
    """Exact cached contract result, else None (tamper recomputes)."""
    if type(value) is not dict or set(value) != {
            "available", "operations", "paths"}:
        return None
    available = value["available"]
    operations = value["operations"]
    paths = value["paths"]
    if type(available) is not bool or type(operations) is not int \
            or type(paths) is not int \
            or not 0 <= paths <= 4096 \
            or not 0 <= operations <= 4096 * 8:
        return None
    if not available and (operations or paths):
        return None
    return {"available": available, "operations": operations,
            "paths": paths}


def contract_status(spec_path: Path) -> Dict[str, Any]:
    unavailable = {"available": False, "operations": 0, "paths": 0}
    # Exact path type only: garbage crashed with AttributeError, and a
    # symlinked spec counted a file outside the repo as the contract.
    if type(spec_path) not in (PosixPath, WindowsPath):
        return dict(unavailable)
    try:
        if spec_path.is_symlink() or not spec_path.is_file():
            return dict(unavailable)
        stat = spec_path.stat()
        stamp = (str(spec_path.resolve()), stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError):
        return dict(unavailable)
    if _CONTRACT_CACHE.get("stamp") == stamp:
        hit = _judged_contract_result(_CONTRACT_CACHE.get("result"))
        if hit is not None:
            return hit
    try:
        from src.common.schema_value import openapi_paths_or_none
        from src.common.yaml_value import parse_yaml_mapping, read_yaml_text_bounded

        text = read_yaml_text_bounded(spec_path, max_bytes=16 * 1024 * 1024)
        if text is None:
            raise ValueError("contract spec unreadable or oversize")
        spec = parse_yaml_mapping(text, max_bytes=16 * 1024 * 1024)
        # Count judged operations, never substrings of the generated
        # client (a path containing the marker inflated the count).
        generate_ts_client(spec)
        paths = openapi_paths_or_none(spec)
        if paths is None:
            raise ValueError("invalid OpenAPI spec shape")
        result = {"available": True,
                  "operations": sum(len(ops) for ops in paths.values()),
                  "paths": len(paths)}
    except Exception:
        result = dict(unavailable)
    _CONTRACT_CACHE["stamp"] = stamp
    _CONTRACT_CACHE["result"] = result
    return dict(result)


# ------------------------------------------------------------------- drill

#: backup_drill_status 缓存秒数：integrity_check 是全库扫描，健康轮询
#: 每轮重扫至多 32 个库会把端点拖到数秒；计数允许 60 秒级滞后。
_DRILL_CACHE_TTL_S = 60.0
_DRILL_CACHE: Dict[str, Any] = {}


def backup_drill_status(data_dir: Path) -> Dict[str, Any]:
    """Counts-only drill/backup status; never exposes paths or content.

    drill-check 20261227: garbage data_dir is a neutral ValueError
    (never a TypeError echo), a tampered cache entry recomputes
    instead of crashing or fabricating counts, and the cache is
    capped so health polling cannot grow it without bound.
    """
    from .backup_value import judged_backup_path
    from .restore_value import judged_drill_cache_hit

    judged = judged_backup_path(data_dir)
    if judged is None:
        raise ValueError("invalid data directory")
    key = str(judged.resolve())
    now = time.monotonic()
    hit = judged_drill_cache_hit(_DRILL_CACHE.get(key), now)
    if hit is not None:
        return hit
    result = _backup_drill_status_uncached(judged)
    if len(_DRILL_CACHE) >= 64:
        _DRILL_CACHE.clear()
    _DRILL_CACHE[key] = (now, result)
    return dict(result)


def _backup_drill_status_uncached(data_dir: Path) -> Dict[str, Any]:
    from .restore_value import (
        DRILL_BACKUP_FILES_CAP, DRILL_DATABASES_CAP, parse_drill_evidence)

    backups = 0
    # drill-check-c: the file cap stopped counting, not walking;
    # a tree of empty dirs (or a huge data dir glob) was walked
    # and materialised without bound on every health poll.
    scanned = 0
    for sub in ("backups", "backup"):
        root = data_dir / sub
        # A symlinked backup root counts files outside the data dir;
        # symlinked files likewise. Neither is drill evidence.
        if root.is_symlink() or not root.is_dir():
            continue
        try:
            for path in root.rglob("*"):
                scanned += 1
                if scanned > 100_000 \
                        or backups >= DRILL_BACKUP_FILES_CAP:
                    break
                try:
                    if path.is_file() and not path.is_symlink():
                        backups += 1
                except OSError:
                    continue
        except OSError:
            continue
    dbs = ok = 0
    candidates = []
    try:
        import os
        with os.scandir(data_dir) as entries:
            for index, entry in enumerate(entries):
                if index >= 100_000:
                    break
                if entry.name.endswith(".db"):
                    candidates.append(data_dir / entry.name)
    except OSError:
        candidates = []
    candidates.sort(key=lambda path: path.name)
    for db in candidates:
        if dbs >= DRILL_DATABASES_CAP:
            break
        if db.is_symlink() or not db.is_file():
            continue
        dbs += 1
        try:
            # readonly entry escapes ?/# in filenames; a raw f-string
            # URI misread such a db (integrity false negative).
            conn = connect_sqlite_readonly(db.resolve(), timeout=5)
            try:
                row = conn.execute("PRAGMA integrity_check").fetchone()
                ok += 1 if row and row[0] == "ok" else 0
            finally:
                conn.close()
        except (sqlite3.Error, OSError, ValueError):
            pass
    evidence = data_dir / "backup-drill-evidence.json"
    last_ok = None
    if evidence.is_symlink() or evidence.exists():
        # Present but symlinked / not a regular file / oversized /
        # garbage shape is a failed drill, never a pass and never
        # an unbounded read.
        last_ok = False
        if not evidence.is_symlink() and evidence.is_file():
            try:
                with evidence.open("rb") as fh:
                    raw = fh.read(1024 * 1024 + 1)
                last_ok = parse_drill_evidence(raw)
            except OSError:
                last_ok = False
    return {"backup_files": backups, "databases": dbs,
            "integrity_ok": ok, "last_drill_ok": last_ok}


# ------------------------------------------------------------------ fusion

def weighted_reciprocal_rank_fusion(
    vector_ranked: Iterable[str],
    lexical_ranked: Iterable[Tuple[str, float]],
    rrf_k: int = 60,
    *,
    space_id: Any = None,
) -> List[Tuple[str, float]]:
    """Weighted RRF adapter; judgement sole authority is the
    dual-engine TS core ``sidecar/src/search-fusion.ts``
    (IPC ``search.fusion``, fifty-ninth A). Chunk ids stay
    Python single truth (identity-encoded codes + sort
    ranks cross IPC, never an id or document text); core
    unavailable fails closed (raises), never a fabricated
    ordering or a Python fallback formula."""
    from src.dual_engine.search_fusion import judge_fusion

    return judge_fusion(
        "weighted", [vector_ranked, lexical_ranked], rrf_k,
        space_id=space_id)


# ------------------------------------------------------------ content store

class ContentAddressedStore:
    """Identical bytes stored once; versions reference blobs by sha256."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.blobs = self.root / "blobs"
        self.index_path = self.root / "index.json"
        self.blobs.mkdir(parents=True, exist_ok=True)

    def _load(self) -> Dict[str, Any]:
        try:
            data = json.loads(read_bounded_text(self.index_path))
            return data if isinstance(data, dict) else {"versions": {}}
        except Exception:
            return {"versions": {}}

    def _save(self, index: Mapping[str, Any]) -> None:
        from .atomic_write import atomic_write_json

        atomic_write_json(self.index_path, dict(index))

    def put(self, name: str, data: bytes, *, space_id: str = "system") -> Dict[str, Any]:
        import hashlib

        digest = hashlib.sha256(data).hexdigest()
        blob = self.blobs / digest[:2] / digest
        blob.parent.mkdir(parents=True, exist_ok=True)
        # temp-check: a planted symlink blob is not stored content.
        deduplicated = blob.is_file() and not blob.is_symlink()
        if not deduplicated:
            from .atomic_write import atomic_write_bytes

            atomic_write_bytes(blob, data)
        index = self._load()
        versions = index.setdefault("versions", {})
        entry = versions.setdefault(name, [])
        version = {"sha256": digest, "size": len(data),
                   "space_id": space_id, "at": time.time()}
        entry.append(version)
        self._save(index)
        return {**version, "version": len(entry), "deduplicated": deduplicated}

    def get(self, name: str, version: int = -1) -> bytes:
        entry = self._load()["versions"][name]
        digest = entry[version]["sha256"]
        # 索引里记了 put 时的 size：blob 被换大/篡改后整读无界，
        # 按声明大小有界读（垃圾 size 退回单权威默认上限）。
        size = entry[version].get("size")
        bound = size if type(size) is int and size >= 0 else 64 * 1024 * 1024
        from .atomic_write import read_bounded_bytes

        return read_bounded_bytes(self.blobs / digest[:2] / digest, bound)

    def gc(self) -> int:
        referenced = {
            v["sha256"]
            for entry in self._load()["versions"].values() for v in entry
        }
        removed = 0
        for blob in self.blobs.rglob("*"):
            if blob.is_file() and blob.name not in referenced:
                blob.unlink()
                removed += 1
        return removed

    def status(self) -> Dict[str, Any]:
        index = self._load()["versions"]
        blobs = [p for p in self.blobs.rglob("*") if p.is_file()]
        return {"names": len(index),
                "versions": sum(len(v) for v in index.values()),
                "blobs": len(blobs),
                "bytes": sum(p.stat().st_size for p in blobs)}


def suggest_a_status(data_dir: Path, repo_root: Path) -> Dict[str, Any]:
    """Counts-only status for the settings health row."""
    try:
        contract = contract_status(repo_root / "openapi.yaml")
    except Exception:
        contract = {"available": False, "operations": 0, "paths": 0}
    try:
        drill = backup_drill_status(data_dir)
    except Exception:
        drill = {"backup_files": 0, "databases": 0,
                 "integrity_ok": 0, "last_drill_ok": None}
    try:
        store = ContentAddressedStore(data_dir / "content-store").status()
    except Exception:
        store = {"names": 0, "versions": 0, "blobs": 0, "bytes": 0}
    return {"contract": contract, "backup_drill": drill, "content_store": store}
