"""
Plugin Sandbox Store for Jarvis AI OS

Provides:
- Sandbox execution context persistence
- Result storage
- Status tracking
- Integrity verification
"""

from pathlib import Path
import json
import time
from datetime import datetime
from src.common.hash_chain import DEFAULT_HASH_ALG, HashChainStoreMixin
from src.common.atomic_write import atomic_write_text
from typing import Dict, List, Optional, Any

from .models import SandboxExecutionContext, SandboxResult


class PluginSandboxStore(HashChainStoreMixin):
    """
    Plugin sandbox execution store with integrity verification.

    Features:
    - JSON-based persistent storage
    - Hash chain for tamper evidence
    - Execution context and result tracking
    - Status management
    """

    _hash_chain_records_attr = "_contexts"

    def __init__(self, storage_path: str = "data/plugins/sandbox/executions.json"):
        # Garbage path shape is refused, never str()-ified and
        # never read as cwd (empty string) -- plugin-check-c.
        if isinstance(storage_path, Path):
            storage_path = str(storage_path)
        if not isinstance(storage_path, str) \
                or not storage_path.strip() \
                or len(storage_path) > 4096 \
                or "\x00" in storage_path:
            raise ValueError("sandbox store path shape invalid")
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._contexts: Dict[str, SandboxExecutionContext] = {}
        self._results: Dict[str, SandboxResult] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._load()

    def _load(self) -> None:
        """Load existing executions from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    data = {}
                # One bad stored row must not wipe the whole store
                # (sandbox-check): skip non-dict rows, keep good ones.
                raw_contexts = data.get("contexts")
                self._contexts = {
                    k: SandboxExecutionContext.from_dict(v)
                    for k, v in (raw_contexts.items()
                                 if isinstance(raw_contexts, dict) else [])
                    if isinstance(k, str) and isinstance(v, dict)
                }
                raw_results = data.get("results")
                self._results = {
                    k: SandboxResult.from_dict(v)
                    for k, v in (raw_results.items()
                                 if isinstance(raw_results, dict) else [])
                    if isinstance(k, str) and isinstance(v, dict)
                }
                raw_chain = data.get("hash_chain")
                self._hash_chain = (
                    raw_chain if isinstance(raw_chain, list)
                    and all(isinstance(item, str) for item in raw_chain)
                    else None)
                # P0-8c: NO default fallback. An envelope that declares
                # no algorithm is UNVERIFIED, never silently read as sha256.
                self._hash_alg = data.get("hash_alg")
                if self._hash_alg and (
                    not self._hash_chain or len(self._hash_chain) != len(self._contexts)
                ):
                    self._hash_chain = None
                    self._build_hash_chain()

            except Exception as e:
                print(f"Warning: Failed to load sandbox store: {e}")
                self._contexts = {}
                self._results = {}
                self._hash_chain = None
        else:
            self._contexts = {}
            self._results = {}
            self._hash_chain = None

    def _save(self) -> None:
        """Persist contexts and results to storage."""
        if self._hash_alg and self._hash_chain is None:
            self._build_hash_chain()

        data = {
            "version": 1,
            "saved_at": time.time(),
            "hash_alg": self._hash_alg,
            "hash_chain": self._hash_chain,
            "contexts": {k: v.to_dict() for k, v in self._contexts.items()},
            "results": {k: v.to_dict() for k, v in self._results.items()},
        }
        atomic_write_text(self.storage_path, json.dumps(data, indent=2))

    # ==================== Context Operations ====================

    def _store_context(self, context: SandboxExecutionContext) -> str:
        """context 落盘唯一判定（backend-five24）：create/update 同为 upsert。"""
        if not isinstance(context, SandboxExecutionContext):
            raise ValueError("sandbox context shape invalid")
        eid = context.execution_id
        self._contexts[eid] = context
        self._save()
        return eid

    def create_context(self, context: SandboxExecutionContext) -> str:
        """Create (store) a sandbox execution context; returns execution ID."""
        return self._store_context(context)

    def get_context(self, execution_id: str) -> Optional[SandboxExecutionContext]:
        """Get a context by execution ID."""
        if not isinstance(execution_id, str):
            return None
        return self._contexts.get(execution_id)

    def list_contexts(self, filters: Optional[Dict[str, Any]] = None) -> List[SandboxExecutionContext]:
        """List contexts with optional filters."""
        contexts = list(self._contexts.values())

        if not isinstance(filters, dict) or not filters:
            return contexts

        result = []
        for ctx in contexts:
            match = True
            for key, value in filters.items():
                if isinstance(key, str) and hasattr(ctx, key):
                    ctx_val = getattr(ctx, key, None)
                    if ctx_val != value:
                        match = False
                        break
                else:
                    match = False
                    break
            if match:
                result.append(ctx)
        return result

    def update_context(self, context: SandboxExecutionContext) -> str:
        """Update an existing context."""
        return self._store_context(context)

    # ==================== Result Operations ====================

    def store_result(self, result: SandboxResult) -> str:
        """
        Store a sandbox execution result.

        Args:
            result: The result to store

        Returns:
            The execution ID
        """
        if not isinstance(result, SandboxResult):
            raise ValueError("sandbox result shape invalid")
        eid = result.execution_id
        self._results[eid] = result
        # Reflect the outcome onto the associated context (both share the
        # execution_id as their key).
        if eid in self._contexts:
            ctx = self._contexts[eid]
            ctx.status = result.status
            ctx.exit_code = result.exit_code
            ctx.error_message = result.stderr
            ctx.output = result.stdout
            ctx.end_time = datetime.now()
        self._save()
        return eid

    def get_result(self, execution_id: str) -> Optional[SandboxResult]:
        """Get a result by execution ID."""
        if not isinstance(execution_id, str):
            return None
        return self._results.get(execution_id)

    # ==================== Integrity ====================

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get sandbox statistics."""
        contexts = list(self._contexts.values())
        results = list(self._results.values())

        status_counts: Dict[str, int] = {}
        for ctx in contexts:
            status = ctx.status
            key = status.value if hasattr(status, "value") else (
                status if isinstance(status, str) else "unknown")
            status_counts[key] = status_counts.get(key, 0) + 1

        success_count = sum(1 for r in results if r.success)
        failure_count = sum(1 for r in results if not r.success)

        return {
            "total_executions": len(contexts),
            "by_status": status_counts,
            "total_results": len(results),
            "successful": success_count,
            "failed": failure_count,
        }


# Module-level convenience functions
_default_store: Optional[PluginSandboxStore] = None


def get_sandbox_store() -> PluginSandboxStore:
    """Get the default sandbox store instance."""
    global _default_store
    if _default_store is None:
        _default_store = PluginSandboxStore()
    return _default_store


def create_context(context: SandboxExecutionContext) -> str:
    """Create a sandbox execution context using the default store."""
    return get_sandbox_store().create_context(context)


def store_result(result: SandboxResult) -> str:
    """Store a sandbox result using the default store."""
    return get_sandbox_store().store_result(result)
