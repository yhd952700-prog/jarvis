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
    model_provider_or_none,
    model_status_or_active,
    model_status_or_none,
    model_version_or_default,
)
from src.common.atomic_value import strict_json_loads
from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from src.common.registry_value import (
    capability_verdict_or_none,
    merge_verdict_or_none,
    selected_verdict_or_none,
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
        # registry-check-g: direct construction judged like from_dict;
        # garbage identity refuses, other garbage normalises neutrally.
        judged_id = model_id_or_none(model_id)
        judged_provider = model_provider_or_none(provider)
        judged_name = model_label_or_none(model_name)
        if judged_id is None or judged_provider is None \
                or judged_name is None:
            raise ValueError("model identity shape invalid")
        self.model_id = judged_id
        self.provider = judged_provider
        self.model_name = judged_name
        self.version = model_version_or_default(version)
        self.capabilities = capabilities if isinstance(
            capabilities, GatewayProviderCapabilities) \
            else GatewayProviderCapabilities()
        self.status = model_status_or_active(status)
        self.owner = model_owner_or_none(owner)
        self.created_at = datetime.now(timezone.utc)
        self.last_seen = self.created_at

    def _cleaned(self) -> Optional[Dict[str, Any]]:
        """Judged row dict, or None for a tampered/invalid row."""
        model_id = model_id_or_none(getattr(self, "model_id", None))
        provider = model_provider_or_none(getattr(self, "provider", None))
        model_name = model_label_or_none(
            getattr(self, "model_name", None))
        if model_id is None or provider is None or model_name is None:
            return None
        caps = getattr(self, "capabilities", None)
        if not isinstance(caps, GatewayProviderCapabilities):
            caps = GatewayProviderCapabilities()
        else:
            # Re-judge tampered capability fields through the ctor.
            caps = GatewayProviderCapabilities(
                supports_streaming=getattr(caps, "supports_streaming", False),
                supports_structured_output=getattr(
                    caps, "supports_structured_output", False),
                supports_function_calling=getattr(
                    caps, "supports_function_calling", False),
                supports_vision=getattr(caps, "supports_vision", False),
                supports_embeddings=getattr(
                    caps, "supports_embeddings", False),
                max_context_tokens=getattr(caps, "max_context_tokens", 4096),
                max_output_tokens=getattr(caps, "max_output_tokens", 1024),
                rate_limit_rpm=getattr(caps, "rate_limit_rpm", 60),
                rate_limit_tpm=getattr(caps, "rate_limit_tpm", 10000),
            )
        created = getattr(self, "created_at", None)
        seen = getattr(self, "last_seen", None)
        if not isinstance(created, datetime) \
                or not isinstance(seen, datetime):
            return None
        # Tampered timestamps (model-check-h): future/ancient/
        # seen-before-created/naive stamps rode to_dict while
        # from_dict refused them; re-judge through the one
        # datetime authority.
        if created.tzinfo is None or seen.tzinfo is None:
            return None
        created = model_datetime_or_none(created.isoformat())
        seen = model_datetime_or_none(seen.isoformat())
        if created is None or seen is None or seen < created:
            return None
        return {
            "model_id": model_id,
            "provider": provider,
            "model_name": model_name,
            "version": model_version_or_default(
                getattr(self, "version", None)),
            "capabilities": {
                "supports_streaming": caps.supports_streaming,
                "supports_structured_output":
                    caps.supports_structured_output,
                "supports_function_calling":
                    caps.supports_function_calling,
                "supports_vision": caps.supports_vision,
                "supports_embeddings": caps.supports_embeddings,
                "max_context_tokens": caps.max_context_tokens,
                "max_output_tokens": caps.max_output_tokens,
                "rate_limit_rpm": caps.rate_limit_rpm,
                "rate_limit_tpm": caps.rate_limit_tpm,
            },
            "status": model_status_or_active(
                getattr(self, "status", None)),
            "owner": model_owner_or_none(getattr(self, "owner", None)),
            "created_at": created.isoformat(),
            "last_seen": seen.isoformat(),
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization (judged row)."""
        cleaned = self._cleaned()
        if cleaned is None:
            raise ValueError("model row shape invalid")
        return cleaned

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> GatewayRegisteredModel:
        """Create from dictionary; shapes judged (model-check)."""
        if not isinstance(data, dict):
            raise ValueError("model row shape invalid")
        model_id = model_id_or_none(data.get("model_id"))
        provider = model_provider_or_none(data.get("provider"))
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
        cleaned = self._cleaned()
        if cleaned is None:
            return "GatewayRegisteredModel(invalid)"
        return (f"GatewayRegisteredModel(model_id={cleaned['model_id']}, "
                f"provider={cleaned['provider']}, "
                f"status={cleaned['status']})")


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

    def _valid_models(self) -> List[GatewayRegisteredModel]:
        """Only judged rows whose key matches their identity."""
        if type(getattr(self, "_models", None)) is not dict:
            return []
        out = []
        for key, model in list(self._models.items())[:10000]:
            if not isinstance(model, GatewayRegisteredModel):
                continue
            cleaned = model._cleaned()
            if cleaned is not None and cleaned["model_id"] == key:
                out.append(model)
        return out

    def _drop_from_indexes(self, model_id: str) -> None:
        for index in (self._by_provider, self._by_status):
            if type(index) is not dict:
                continue
            for key in list(index):
                bucket = index.get(key)
                if isinstance(bucket, set):
                    bucket.discard(model_id)
                    if not bucket:
                        del index[key]

    def register(self, model: GatewayRegisteredModel) -> None:
        """Register a new model (re-register replaces indexes)."""
        if not isinstance(model, GatewayRegisteredModel) \
                or model._cleaned() is None:
            raise ValueError("model identity shape invalid")
        cleaned = model._cleaned()
        # Normalise tampered fields back onto the row.
        model.model_id = cleaned["model_id"]
        model.provider = cleaned["provider"]
        model.model_name = cleaned["model_name"]
        model.version = cleaned["version"]
        model.status = cleaned["status"]
        model.owner = cleaned["owner"]
        if model.model_id not in self._models \
                and len(self._valid_models()) >= 10000:
            raise ValueError("model registry full")
        self._drop_from_indexes(model.model_id)
        self._models[model.model_id] = model
        self._by_provider.setdefault(model.provider, set()).add(
            model.model_id)
        self._by_status.setdefault(model.status, set()).add(
            model.model_id)
        self._deleted_ids.discard(model.model_id)
        self._dirty = True

    def unregister(self, model_id: str) -> Optional[GatewayRegisteredModel]:
        """Unregister a model. Returns the model if found, None otherwise."""
        model_id = model_id_or_none(model_id)
        if model_id is None or model_id not in self._models:
            return None
        model = self._models.pop(model_id)
        self._drop_from_indexes(model_id)
        self._deleted_ids.add(model_id)
        self._dirty = True
        return model if isinstance(
            model, GatewayRegisteredModel) else None

    def get(self, model_id: str) -> Optional[GatewayRegisteredModel]:
        """Get a model by model_id."""
        judged = model_id_or_none(model_id)
        if not judged:
            return None
        model = self._models.get(judged) \
            if type(getattr(self, "_models", None)) is dict else None
        if not isinstance(model, GatewayRegisteredModel):
            return None
        cleaned = model._cleaned()
        return model if cleaned and cleaned["model_id"] == judged \
            else None

    def _select_index(self, model_ids):
        ordered = [mid for mid in list(model_ids)[:10000]
                   if model_id_or_none(mid) is not None] \
            if isinstance(model_ids, (set, list, tuple)) else []
        present = [self.get(mid) is not None for mid in ordered]
        verdict = _judge("select_index", {"present": present})
        selected = selected_verdict_or_none(verdict, present)
        if selected is None:
            raise TypeError("model registry verdict shape invalid")
        return [self._models[ordered[i]] for i in selected]

    def get_by_provider(
        self, provider: str
    ) -> List[GatewayRegisteredModel]:
        """Get all models from a specific provider."""
        judged = model_provider_or_none(provider)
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
        """List all registered models (judged rows only)."""
        return self._valid_models()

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
        models = self._valid_models()
        matches = [
            capability == name
            for name in _CAPABILITY_NAMES
        ]
        entries = []
        for model in models:
            cleaned_caps = model._cleaned()["capabilities"]
            context = cleaned_caps["max_context_tokens"]
            entry = {
                "supports": [
                    cleaned_caps[attr] is True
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
        judged = capability_verdict_or_none(verdict, len(models))
        if judged is None:
            raise TypeError("model registry verdict shape invalid")
        error_index = judged["compare_error_index"]
        if error_index >= 0:
            raise TypeError(
                "model registry context comparison "
                "could not be replayed")
        return [models[i] for i in judged["selected"]]

    def to_dict(self) -> Dict[str, Any]:
        """Convert registry to dictionary for serialization."""
        rows = [m._cleaned() for m in self._valid_models()]
        by_provider: Dict[str, List[str]] = {}
        by_status: Dict[str, List[str]] = {}
        for row in rows:
            by_provider.setdefault(row["provider"], []).append(
                row["model_id"])
            by_status.setdefault(row["status"], []).append(
                row["model_id"])
        return {
            "model_ids": [row["model_id"] for row in rows],
            "models": {row["model_id"]: row for row in rows},
            "by_provider": {
                provider: sorted(ids)
                for provider, ids in by_provider.items()
            },
            "by_status": {
                status: sorted(ids)
                for status, ids in by_status.items()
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
        if self._dirty is not True:
            return
        if type(self._storage_path) is not str \
                or not self._storage_path.strip() \
                or len(self._storage_path) > 4096 \
                or any(ord(c) < 0x20 for c in self._storage_path):
            if self._storage_path is None:
                return
            raise ValueError("model registry storage path invalid")
        path = self._storage_path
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
            ok, disk = strict_json_loads(
                read_text_with_retry(str(self._storage_path)))
            if not ok:
                raise ValueError(
                    "model registry disk snapshot invalid")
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
        verdict = merge_verdict_or_none(
            verdict, id_tokens=set(id_tokens.values()),
            label_tokens=set(label_tokens.values()),
            item_count=len(items))
        if verdict is None:
            raise TypeError("model registry verdict shape invalid")
        group_error = verdict["group_error_item"]
        if group_error >= 0:
            raise item_errors.get(
                group_error,
                TypeError("model registry merge item invalid"))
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
        """Load registry from disk (strict JSON, judged rows)."""
        ok, data = strict_json_loads(
            read_text_with_retry(storage_path))
        if not ok or type(data) is not dict:
            raise ValueError("model registry snapshot invalid")
        registry = cls.from_dict(data)
        registry._storage_path = storage_path \
            if type(storage_path) is str else None
        return registry

    def __len__(self) -> int:
        return len(self._valid_models())

    def __contains__(self, model_id: str) -> bool:
        return self.get(model_id) is not None

    def __repr__(self) -> str:
        return f"GatewayModelRegistry(num_models={len(self._models)}, active={len(self.get_active())})"

    def get_active(self) -> List[GatewayRegisteredModel]:
        """Convenience: get active models list."""
        return self.get_by_status("active")
