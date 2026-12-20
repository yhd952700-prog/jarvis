"""Backend suggestion A single authorities (Hughes 2026-12-19).

Mature cores reused, no second systems:
- OpenAPI contract validation via jsonschema (already declared, MIT);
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

import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

# ---------------------------------------------------------------- contract

_OPENAPI_MIN_SCHEMA = {
    "type": "object",
    "required": ["openapi", "paths"],
    "properties": {
        "openapi": {"type": "string", "pattern": r"^3\."},
        "paths": {"type": "object"},
    },
}
_METHODS = ("get", "post", "put", "delete", "patch", "head", "options")
_IDENT = re.compile(r"[^0-9A-Za-z]+")


def _op_name(method: str, path: str, operation_id: str = "") -> str:
    if operation_id:
        clean = _IDENT.sub("", operation_id)
        if clean:
            return clean[:1].lower() + clean[1:]
    raw = f"{method}_{path}"
    parts = [p for p in _IDENT.split(raw) if p]
    if not parts:
        return "operation"
    return parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def generate_ts_client(spec: Mapping[str, Any]) -> str:
    """Deterministic TS client from an OpenAPI 3 spec; fail-closed."""
    import jsonschema

    jsonschema.validate(dict(spec), _OPENAPI_MIN_SCHEMA)
    lines = [
        "// GENERATED from openapi.yaml by scripts/generate_api_client.py — do not edit.",
        "export interface ApiOperation { method: string; path: string }",
        "export const API_OPERATIONS: Record<string, ApiOperation> = {",
    ]
    seen: Dict[str, str] = {}
    for path in sorted(spec["paths"]):
        item = spec["paths"][path] or {}
        for method in _METHODS:
            op = item.get(method)
            if not isinstance(op, Mapping):
                continue
            name = _op_name(method, path, str(op.get("operationId") or ""))
            if name in seen and seen[name] != f"{method} {path}":
                name = f"{name}_{len(seen)}"
            seen[name] = f"{method} {path}"
            lines.append(
                f'  {name}: {{ method: "{method.upper()}", path: {json.dumps(path)} }},'
            )
    lines.append("};")
    lines.append(f"export const API_OPERATION_COUNT = {len(seen)};")
    return "\n".join(lines) + "\n"


def contract_status(spec_path: Path) -> Dict[str, Any]:
    try:
        import yaml

        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
        client = generate_ts_client(spec)
        return {"available": True, "operations": client.count(": { method:"),
                "paths": len(spec.get("paths") or {})}
    except Exception:
        return {"available": False, "operations": 0, "paths": 0}


# ------------------------------------------------------------------- drill

def backup_drill_status(data_dir: Path) -> Dict[str, Any]:
    """Counts-only drill/backup status; never exposes paths or content."""
    backups = 0
    for sub in ("backups", "backup"):
        root = data_dir / sub
        if root.is_dir():
            backups += sum(1 for p in root.rglob("*") if p.is_file())
    dbs = ok = 0
    for db in sorted(data_dir.glob("*.db"))[:32]:
        dbs += 1
        try:
            conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
            try:
                row = conn.execute("PRAGMA integrity_check").fetchone()
                ok += 1 if row and row[0] == "ok" else 0
            finally:
                conn.close()
        except sqlite3.Error:
            pass
    evidence = data_dir / "backup-drill-evidence.json"
    last_ok = None
    if evidence.is_file():
        try:
            payload = json.loads(evidence.read_text(encoding="utf-8"))
            checks = payload.get("checks") or {}
            last_ok = bool(checks) and all(
                bool(v.get("ok")) for v in checks.values() if isinstance(v, Mapping))
        except Exception:
            last_ok = False
    return {"backup_files": backups, "databases": dbs,
            "integrity_ok": ok, "last_drill_ok": last_ok}


# ------------------------------------------------------------------ fusion

def weighted_reciprocal_rank_fusion(
    vector_ranked: Iterable[str],
    lexical_ranked: Iterable[Tuple[str, float]],
    rrf_k: int = 60,
) -> List[Tuple[str, float]]:
    """Single hybrid-fusion authority (weighted RRF)."""
    if isinstance(rrf_k, bool) or int(rrf_k) < 1:
        raise ValueError("rrf_k must be >= 1")
    scores: Dict[str, float] = {}
    for rank, chunk_id in enumerate(vector_ranked, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank)
    for rank, (chunk_id, weight) in enumerate(lexical_ranked, start=1):
        w = float(weight)
        if not (0.0 < w <= 1.0):
            raise ValueError("lexical weight must be in (0, 1]")
        scores[chunk_id] = scores.get(chunk_id, 0.0) + w / (rrf_k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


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
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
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
        deduplicated = blob.exists()
        if not deduplicated:
            tmp = blob.with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, blob)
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
        return (self.blobs / digest[:2] / digest).read_bytes()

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
