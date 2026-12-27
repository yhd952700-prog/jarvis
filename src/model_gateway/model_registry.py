"""Model Registry for Model Gateway

Tracks registered models with capabilities, versions, and status.

Spec items 181-182: Model Registry supports:
- Model registration with full metadata
- Capability tracking per model
- Version management
- Status monitoring (active/deprecated/disabled)
- Owner/permission tracking
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Set,
)

from src.common.model_value import (
    model_datetime_or_none,
    model_id_or_none,
    model_label_or_none,
    model_owner_or_none,
    model_status_or_active,
    model_status_or_none,
    model_version_or_default,
)
from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)

from .provider_adapter import GatewayProviderCapabilities

#: 同进程内多个 registry 实例（以及多 worker 进程）的写入串行锁。
_PROCESS_WRITE_LOCK = threading.Lock()

# --- dual-engine 292-A adapter probes ---
# Query / merge judgement lives ONLY in the TS
# core sidecar/src/model-registry-judgement.ts
# (IPC model.registry); below are old-order
# probes extracting typed facts. Model ids,
# provider, status and owner text never cross
# IPC; verdicts refill exact old values locally.
_CAPABILITY_NAMES = (
    "streaming", "structured_output",
    "function_calling", "vision", "embeddings",
)
_CAPABILITY_ATTRS = (
    "supports_streaming",
    "supports_structured_output",
    "supports_function_calling",
    "supports_vision",
    "supports_embeddings",
)


def _judge(method, params):
    from src.dual_engine.model_registry_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge(method, GLOBAL_SPACE, params)


def _num_fact(value):
    import math

    if isinstance(value, bool):
        return {"kind": "finite", "value": float(value)}
    if isinstance(value, int):
        return {"kind": "finite", "value": float(value)}
    if isinstance(value, float):
        if math.isnan(value):
            return {"kind": "nan"}
        if math.isinf(value):
            return {
                "kind": "inf",
                "sign": 1 if value > 0 else -1,
            }
        return {"kind": "finite", "value": value}
    return {"kind": "other"}


def _token(tokens, value):
    if value not in tokens:
        tokens[value] = len(tokens)
    return tokens[value]


class GatewayRegisteredModel:
    """A registered model in the Model Registry.

    Attributes:
        model_id: Unique model identifier
        provider: Provider type
        model_name: Human-readable model name
        version: Model version
        capabilities: Provider capabilities
        status: Registration status
        owner: Model owner/organization
        created_at: Registration timestamp
        last_seen: Last time model was used
    """

    def __init__(
        self,
        *,
        model_id: str,
        provider: str,
        model_name: str,
        version: str = "1.0.0",
        capabilities: Optional[GatewayProviderCapabilities] = None,
        status: str = "active",
        owner: Optional[str] = None,
    ):
        self.model_id = model_id
        self.provider = provider
        self.model_name = model_name
        self.version = version
        self.capabilities = capabilities or GatewayProviderCapabilities()
        self.status = status
        self.owner = owner
        self.created_at = datetime.now(timezone.utc)
        self.last_seen = self.created_at

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "model_id": self.model_id,
            "provider": self.provider,
            "model_name": self.model_name,
            "version": self.version,
            "capabilities": {
                "supports_streaming": self.capabilities.supports_streaming,
                "supports_structured_output": self.capabilities.supports_structured_output,
                "supports_function_calling": self.capabilities.supports_function_calling,
                "supports_vision": self.capabilities.supports_vision,
                "supports_embeddings": self.capabilities.supports_embeddings,
                "max_context_tokens": self.capabilities.max_context_tokens,
                "max_output_tokens": self.capabilities.max_output_tokens,
                "rate_limit_rpm": self.capabilities.rate_limit_rpm,
                "rate_limit_tpm": self.capabilities.rate_limit_tpm,
            },
            "status": self.status,
            "owner": self.owner,
            "created_at": self.created_at.isoformat(),
            "last_seen": self.last_seen.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> GatewayRegisteredModel:
        """Create from dictionary; shapes judged (model-check)."""
        if not isinstance(data, dict):
            raise ValueError("model row shape invalid")
        model_id = model_id_or_none(data.get("model_id"))
        provider = model_label_or_none(data.get("provider"))
        model_name = model_label_or_none(data.get("model_name"))
        if model_id is None or provider is None or model_name is None:
            raise ValueError("model identity shape invalid")
        caps_data = data.get("capabilities", {})
        if not isinstance(caps_data, dict):
            caps_data = {}
        from .provider_adapter import GatewayProviderCapabilities
        caps = GatewayProviderCapabilities(
            supports_streaming=caps_data.get("supports_streaming", False),
            supports_structured_output=caps_data.get("supports_structured_output", False),
            supports_function_calling=caps_data.get("supports_function_calling", False),
            supports_vision=caps_data.get("supports_vision", False),
            supports_embeddings=caps_data.get("supports_embeddings", False),
            max_context_tokens=caps_data.get("max_context_tokens", 4096),
            max_output_tokens=caps_data.get("max_output_tokens", 1024),
            rate_limit_rpm=caps_data.get("rate_limit_rpm", 60),
            rate_limit_tpm=caps_data.get("rate_limit_tpm", 10000),
        )
        created_at = model_datetime_or_none(data.get("created_at"))
        last_seen = model_datetime_or_none(data.get("last_seen"))
        if created_at is None or last_seen is None:
            raise ValueError("model timestamp shape invalid")
        model = cls(
            model_id=model_id, provider=provider, model_name=model_name,
            version=model_version_or_default(data.get("version")),
            capabilities=caps,
            status=model_status_or_active(data.get("status")),
            owner=model_owner_or_none(data.get("owner")))
        model.created_at = created_at
        model.last_seen = last_seen
        return model

    def __repr__(self) -> str:
        return f"GatewayRegisteredModel(model_id={self.model_id}, provider={self.provider}, status={self.status})"


class GatewayModelRegistry:
    """Registry for tracking all registered models.

    Supports:
    - Register new models
    - Lookup by model_id or provider+name
    - Update model status and last_seen
    - List models by status, provider, or capability
    - Deregister/Deprecate models
    - Track usage metrics
    """

    def __init__(self, storage_path: Optional[str] = None):
        self._models: Dict[str, GatewayRegisteredModel] = {}
        self._by_provider: Dict[str, Set[str]] = {}  # provider -> set of model_ids
        self._by_status: Dict[str, Set[str]] = {}  # status -> set of model_ids
        self._storage_path = storage_path
        self._dirty = False
        # 已删除但尚未落盘的 model_id：合并写回时必须排除，否则会被磁盘
        # 旧快照复活。
        self._deleted_ids: Set[str] = set()

    def register(self, model: GatewayRegisteredModel) -> None:
        """Register a new model."""
        if model_id_or_none(getattr(model, "model_id", None)) is None or model_label_or_none(getattr(model, "provider", None)) is None:
            raise ValueError("model identity shape invalid")
        model.status = model_status_or_active(getattr(model, "status", None))
        self._models[model.model_id] = model
        if model.provider not in self._by_provider:
            self._by_provider[model.provider] = set()
        self._by_provider[model.provider].add(model.model_id)
        if model.status not in self._by_status:
            self._by_status[model.status] = set()
        self._by_status[model.status].add(model.model_id)
        self._dirty = True

    def unregister(self, model_id: str) -> Optional[GatewayRegisteredModel]:
        """Unregister a model. Returns the model if found, None otherwise."""
        model_id = model_id_or_none(model_id)
        if model_id is None or model_id not in self._models:
            return None
        model = self._models.pop(model_id)
        self._by_provider[model.provider].discard(model_id)
        if not self._by_provider[model.provider]:
            del self._by_provider[model.provider]
        self._by_status[model.status].discard(model_id)
        if not self._by_status[model.status]:
            del self._by_status[model.status]
        self._deleted_ids.add(model_id)
        self._dirty = True
        return model

    def get(self, model_id: str) -> Optional[GatewayRegisteredModel]:
        """Get a model by model_id."""
        judged = model_id_or_none(model_id)
        return self._models.get(judged) if judged else None

    def _select_index(self, model_ids):
        ordered = list(model_ids)
        verdict = _judge("select_index", {
            "present": [
                mid in self._models for mid in ordered
            ],
        })
        return [
            self._models[ordered[i]]
            for i in verdict["selected"]
        ]

    def get_by_provider(
        self, provider: str
    ) -> List[GatewayRegisteredModel]:
        """Get all models from a specific provider."""
        judged = model_label_or_none(provider)
        model_ids = self._by_provider.get(judged, []) if judged else []
        return self._select_index(model_ids)

    def get_by_status(
        self, status: str
    ) -> List[GatewayRegisteredModel]:
        """Get all models with a specific status."""
        judged = model_status_or_none(status)
        model_ids = self._by_status.get(judged, set()) if judged else set()
        return self._select_index(model_ids)

    def list_all(self) -> List[GatewayRegisteredModel]:
        """List all registered models."""
        return list(self._models.values())

    def list_active(self) -> List[GatewayRegisteredModel]:
        """List all active models."""
        return self.get_by_status("active")

    def list_deprecated(self) -> List[GatewayRegisteredModel]:
        """List all deprecated models."""
        return self.get_by_status("deprecated")

    def list_disabled(self) -> List[GatewayRegisteredModel]:
        """List all disabled models."""
        return self.get_by_status("disabled")

    def update_status(
        self, model_id: str, status: str
    ) -> Optional[GatewayRegisteredModel]:
        """Update a model's status."""
        judged_status = model_status_or_none(status)
        if judged_status is None:
            return None
        model = self.get(model_id)
        if model is None:
            return None
        model.status = judged_status  # index quirk preserved (dual parity)
        model.last_seen = datetime.now(timezone.utc)
        self._dirty = True
        return model

    def update_last_seen(self, model_id: str) -> Optional[GatewayRegisteredModel]:
        """Update the last_seen timestamp for a model."""
        model = self.get(model_id)
        if model is None:
            return None
        model.last_seen = datetime.now(timezone.utc)
        self._dirty = True
        return model

    def find_by_capability(
        self,
        capability: str,
        min_context: Optional[int] = None,
        max_context: Optional[int] = None,
    ) -> List[GatewayRegisteredModel]:
        """Find models supporting a specific capability.

        Args:
            capability: One of "streaming", "structured_output", "function_calling", "vision", "embeddings"
            min_context: Minimum context window required (tokens)
            max_context: Maximum context window allowed (tokens)

        Returns:
            List of models matching the capability criteria
        """
        models = list(self._models.values())
        matches = [
            capability == name
            for name in _CAPABILITY_NAMES
        ]
        entries = []
        for model in models:
            caps = model.capabilities
            context = caps.max_context_tokens
            entry = {
                "supports": [
                    bool(getattr(caps, attr))
                    for attr in _CAPABILITY_ATTRS
                ],
                "context": _num_fact(context),
                "min_cmp": None,
                "max_cmp": None,
            }
            if min_context is not None and (
                    entry["context"]["kind"] == "other"
                    or _num_fact(min_context)["kind"]
                    == "other"):
                try:
                    entry["min_cmp"] = {
                        "lt": bool(context < min_context),
                        "error": False,
                    }
                except Exception:
                    entry["min_cmp"] = {
                        "lt": False, "error": True}
            if max_context is not None and (
                    entry["context"]["kind"] == "other"
                    or _num_fact(max_context)["kind"]
                    == "other"):
                try:
                    entry["max_cmp"] = {
                        "gt": bool(context > max_context),
                        "error": False,
                    }
                except Exception:
                    entry["max_cmp"] = {
                        "gt": False, "error": True}
            entries.append(entry)
        verdict = _judge("find_capability", {
            "matches": matches,
            "entries": entries,
            "min": (
                None if min_context is None
                else _num_fact(min_context)
            ),
            "max": (
                None if max_context is None
                else _num_fact(max_context)
            ),
        })
        error_index = verdict["compare_error_index"]
        if error_index >= 0:
            caps = models[error_index].capabilities
            if min_context is not None and \
                    caps.max_context_tokens < min_context:
                pass
            if max_context is not None and \
                    caps.max_context_tokens > max_context:
                pass
            raise TypeError(
                "model registry context comparison "
                "could not be replayed")
        return [models[i] for i in verdict["selected"]]

    def to_dict(self) -> Dict[str, Any]:
        """Convert registry to dictionary for serialization."""
        return {
            "model_ids": [m.model_id for m in self._models.values()],
            "models": {m.model_id: m.to_dict() for m in self._models.values()},
            # ``_by_provider`` / ``_by_status`` hold model-id strings, not
            # GatewayRegisteredModel objects (this used to raise AttributeError on
            # every persist() with a non-empty registry).
            "by_provider": {
                provider: sorted(model_ids)
                for provider, model_ids in self._by_provider.items()
            },
            "by_status": {
                (status.value if hasattr(status, "value") else status): sorted(model_ids)
                for status, model_ids in self._by_status.items()
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> GatewayModelRegistry:
        """Create registry from dictionary."""
        registry = GatewayModelRegistry()

        if not isinstance(data, dict):
            return registry
        raw_models = data.get("models") or {}
        if isinstance(raw_models, dict):
            raw_models = list(raw_models.values())
        if not isinstance(raw_models, (list, tuple)):
            return registry
        for md in list(raw_models)[:10000]:
            try:
                model = GatewayRegisteredModel.from_dict(md)
            except ValueError:
                continue  # bad stored row skipped, not rewritten
            registry._models[model.model_id] = model
            if model.provider not in registry._by_provider:
                registry._by_provider[model.provider] = set()
            registry._by_provider[model.provider].add(model.model_id)
            if model.status not in registry._by_status:
                registry._by_status[model.status] = set()
            registry._by_status[model.status].add(model.model_id)

        registry._dirty = False
        return registry

    def persist(self) -> None:
        """Persist registry to disk if storage_path is set.

        读-改-写事务：进程锁 → OS 文件锁 → 锁内重读磁盘 → 按 model_id 合并
        （同 id 以内存为准，磁盘上其它进程刚注册的模型保留）→ 原子替换。
        写成功后清除 ``_dirty``；失败向上抛，不谎报"已持久化"。
        """
        if not (self._storage_path and self._dirty):
            return
        path = str(self._storage_path)
        with _PROCESS_WRITE_LOCK:
            with exclusive_file_lock(f"{path}.lock", description="模型注册表"):
                payload = self.to_dict()
                merged = self._merge_disk_models(payload)
                atomic_write_text(path, json.dumps(merged, indent=2))
                self._deleted_ids.clear()
                self._dirty = False

    def _merge_disk_models(self, memory_payload: Dict[str, Any]) -> Dict[str, Any]:
        """锁内重读磁盘模型字典；同 model_id 以内存为准。"""
        id_tokens: Dict[Any, int] = {}
        label_tokens: Dict[Any, int] = {}
        items: List[Any] = []
        item_facts: List[Dict[str, Any]] = []
        item_errors: Dict[int, Exception] = {}

        def add_item(item):
            index = len(items)
            items.append(item)
            try:
                provider = item.get("provider")
                status = item.get("status")
            except Exception as exc:  # replayed per verdict
                item_errors[index] = exc
                item_facts.append({
                    "provider_token": None,
                    "provider_truthy": False,
                    "status_token": None,
                    "status_truthy": False,
                    "item_error": True,
                })
                return index
            item_facts.append({
                "provider_token": (
                    _token(label_tokens, provider)
                    if provider else None
                ),
                "provider_truthy": bool(provider),
                "status_token": (
                    _token(label_tokens, status)
                    if status else None
                ),
                "status_truthy": bool(status),
                "item_error": False,
            })
            return index

        disk_entries = []
        disk_mode = "none"
        if os.path.exists(str(self._storage_path)):
            disk = json.loads(
                read_text_with_retry(str(self._storage_path)))
            if isinstance(disk, dict):
                disk_models = disk.get("models") or {}
                if isinstance(disk_models, dict):
                    disk_mode = "dict"
                    for model_id, item in disk_models.items():
                        disk_entries.append({
                            "id_token": _token(
                                id_tokens, model_id),
                            "item_index": add_item(item),
                            "included": True,
                        })
                else:  # 兼容历史列表格式
                    disk_mode = "list"
                    for item in disk_models:
                        included = isinstance(item, dict) \
                            and bool(item.get("model_id"))
                        model_id = (
                            item["model_id"] if included
                            else None
                        )
                        disk_entries.append({
                            "id_token": _token(
                                id_tokens, model_id),
                            "item_index": add_item(item),
                            "included": included,
                        })
        deleted = [
            _token(id_tokens, model_id)
            for model_id in self._deleted_ids
        ]
        memory_entries = []
        for model_id, item in (
                memory_payload.get("models") or {}).items():
            memory_entries.append({
                "id_token": _token(id_tokens, model_id),
                "item_index": add_item(item),
                "included": True,
            })
        verdict = _judge("merge", {
            "disk_mode": disk_mode,
            "disk": disk_entries,
            "deleted": deleted,
            "memory": memory_entries,
            "items": item_facts,
        })
        group_error = verdict["group_error_item"]
        if group_error >= 0:
            raise item_errors[group_error]
        id_by_token = {
            token: value
            for value, token in id_tokens.items()
        }
        label_by_token = {
            token: value
            for value, token in label_tokens.items()
        }
        by_id: Dict[str, Any] = {}
        for entry in verdict["merged"]:
            by_id[id_by_token[entry["id_token"]]] = \
                items[entry["item_index"]]
        by_provider = {
            label_by_token[group["token"]]: [
                id_by_token[i] for i in group["ids"]
            ]
            for group in verdict["by_provider"]
        }
        by_status = {
            label_by_token[group["token"]]: [
                id_by_token[i] for i in group["ids"]
            ]
            for group in verdict["by_status"]
        }
        return dict(
            memory_payload,
            model_ids=list(by_id),
            models=by_id,
            by_provider=by_provider,
            by_status=by_status,
        )

    @classmethod
    def load(cls, storage_path: str) -> GatewayModelRegistry:
        """Load registry from disk."""
        data = json.loads(read_text_with_retry(storage_path))
        return cls.from_dict(data)

    def __len__(self) -> int:
        return len(self._models)

    def __contains__(self, model_id: str) -> bool:
        judged = model_id_or_none(model_id)
        return judged in self._models if judged else False

    def __repr__(self) -> str:
        return f"GatewayModelRegistry(num_models={len(self._models)}, active={len(self.get_active())})"

    def get_active(self) -> List[GatewayRegisteredModel]:
        """Convenience: get active models list."""
        return self.get_by_status("active")
