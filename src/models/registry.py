"""
Model Registry for Jarvis AI OS

Provides MLflow-style model version management with:
- Model version tracking and URI addressing
- Version lifecycle management (create/register/archived)
- Model metadata and provenance tracking
- Compatibility and capability checking
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, List

import json
import os
import threading
import time
import logging
from pathlib import Path

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from src.common.reload_value import clean_model_row

logger = logging.getLogger(__name__)

# registry-check-h: bounded strict-JSON reads; row judgement stays with
# clean_model_row (reload authority), write faces reject garbage
# instead of silently defaulting it.
_MAX_FILE_BYTES = 16 * 1024 * 1024
_MAX_ROWS = 100000
_REGISTER_FIELDS = {
    "author", "license", "max_tokens", "temperature", "capabilities",
    "source", "training_data_hash", "created_at", "created_by",
    "parent_version", "derivative_of", "status", "tags",
    "eval_metrics", "baseline_metrics", "estimated_latency_ms",
    "estimated_cost_per_1k",
}


def _strict_json_file(path):
    """(ok, data): bounded strict JSON (dup keys/NaN reject whole)."""
    try:
        if path.is_symlink() or not path.is_file():
            return False, None
        if path.stat().st_size > _MAX_FILE_BYTES:
            return False, None
        text = read_text_with_retry(path)
    except Exception:
        return False, None
    if type(text) is not str or len(text) > _MAX_FILE_BYTES:
        return False, None
    from src.common.atomic_value import strict_json_loads
    return strict_json_loads(text)


def _state_json_file(path):
    """State file: duplicate keys reject whole; legacy NaN/Infinity
    values survive parsing only to be cleaned per row (reload
    contract), never re-persisted."""
    try:
        if path.is_symlink() or not path.is_file():
            return False, None
        if path.stat().st_size > _MAX_FILE_BYTES:
            return False, None
        text = read_text_with_retry(path)
    except Exception:
        return False, None
    if type(text) is not str or len(text) > _MAX_FILE_BYTES:
        return False, None

    def no_dups(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    try:
        return True, json.loads(text, object_pairs_hook=no_dups)
    except Exception:
        return False, None


def _judged_copy(metadata):
    """Exact-type tamper-checked copy, or None for a garbage row."""
    if type(metadata) is not ModelMetadata:
        return None
    raw = vars(metadata)
    if type(raw) is not dict:
        return None
    cleaned = clean_model_row(dict(raw))
    return ModelMetadata(**cleaned) if cleaned is not None else None


#: 同进程内多个 registry 实例（以及多 worker 进程）的写入串行锁。
_PROCESS_WRITE_LOCK = threading.Lock()

# Repository root, resolved from this file (src/models/registry.py -> parents[2]).
# Used to make every default path below *portable*: the historical hard-coded
# absolute development-machine path does not exist inside the Linux release
# bundle (``deploy/cloud/``), which is why model prices never reached production.
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: Override for the registry's persistent state file.
MODEL_REGISTRY_FILE_ENV = "JARVIS_MODEL_REGISTRY_FILE"

#: Override for the version-controlled model pricing file.
#: Pricing lives under ``config/`` (which the release bundle copies) and **not**
#: under ``data/`` -- ``data/`` is gitignored, so prices placed there would
#: never be committed and never ship.
MODEL_PRICING_FILE_ENV = "JARVIS_MODEL_PRICING_FILE"

DEFAULT_MODEL_REGISTRY_FILE = _REPO_ROOT / "data" / "model_registry.json"
DEFAULT_MODEL_PRICING_FILE = _REPO_ROOT / "config" / "model_pricing.json"


class ModelStatus:
    """Model version status values."""
    REGISTERED = "registered"
    ACTIVE = "active"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"


class ModelType:
    """Supported model types."""
    LLM = "llm"
    EMBEDDING = "embedding"
    CLASSIFIER = "classifier"
    REGRESSOR = "regressor"
    CUSTOM = "custom"


@dataclass
class ModelMetadata:
    """Metadata for a model version."""
    model_id: str           # Unique model identifier (name + version)
    version: str            # Model version string
    model_type: str         # Type of model (llm, embedding, etc)
    name: str               # Human-readable model name
    description: str = ""
    author: str = ""
    license: str = ""

    # Capabilities
    max_tokens: int = 4096
    temperature: float = 0.0
    capabilities: List[str] = field(default_factory=list)

    # Provenance
    source: str = "local"   # local, s3, gcs, remote_api
    training_data_hash: str = ""
    created_at: float = field(default_factory=time.time)
    created_by: str = ""

    # Version tracking
    parent_version: Optional[str] = None
    derivative_of: Optional[str] = None

    # Status
    status: str = ModelStatus.REGISTERED
    tags: List[str] = field(default_factory=list)

    # Performance metrics
    eval_metrics: Dict[str, float] = field(default_factory=dict)
    baseline_metrics: Optional[Dict[str, float]] = None

    # Resource requirements
    estimated_latency_ms: int = 1000
    estimated_cost_per_1k: float = 0.01


class ModelRegistry:
    """
    Model version registry for LiuHua AI OS.

    Provides:
    - Model version creation and registration
    - Version retrieval and lookup
    - Lifecycle management (activate, archive, deprecate)
    - Metadata and provenance tracking
    - Compatibility checking
    """

    def __init__(
        self,
        storage_path: Optional[str] = None,
        pricing_path: Optional[str] = None,
    ):
        """
        Initialize Model Registry.

        Args:
            storage_path: Path to model metadata storage file. Falls back to
                ``$JARVIS_MODEL_REGISTRY_FILE``, then to a path relative to the
                repository root (portable -- the previous hard-coded Windows
                path does not exist inside the Linux release bundle).
            pricing_path: Path to the version-controlled pricing file. Falls
                back to ``$JARVIS_MODEL_PRICING_FILE``, then to
                ``config/model_pricing.json``.
        """
        from src.common.data_paths import resolve_store_path

        for _path in (storage_path, pricing_path):
            if _path is not None and type(_path) is not str \
                    and not isinstance(_path, os.PathLike):
                raise ValueError("registry path is invalid")
        self.storage_path = Path(
            storage_path
            or resolve_store_path(
                "model_registry.json",
                DEFAULT_MODEL_REGISTRY_FILE,
                env_var=MODEL_REGISTRY_FILE_ENV,
            )
        )
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.pricing_path = Path(
            pricing_path
            or os.environ.get(MODEL_PRICING_FILE_ENV)
            or DEFAULT_MODEL_PRICING_FILE
        )

        # In-memory registry
        self._models: Dict[str, ModelMetadata] = {}
        self._version_index: Dict[str, List[str]] = {}  # version -> [model_id]
        self._name_index: Dict[str, List[str]] = {}  # name -> [model_id]

        # Load existing state
        self._load_state()
        # Pricing is *configuration*, not persisted state: applied on top so a
        # model can be priced without ever being registered as a model.
        self._apply_pricing_config()

    def _apply_pricing_config(self) -> None:
        """Overlay ``config/model_pricing.json`` onto the registry.

        A model only needs a price to make the cost guard work -- it does not
        have to be a registered model. So an unknown id gets a minimal entry;
        a known one has its ``estimated_cost_per_1k`` overridden.

        Semantics, deliberately:
        * the file is **optional** -- absent means "no prices configured",
          which the guard already reports honestly as an unresolved operand;
        * a malformed file is warned about and skipped, never fatal: pricing
          must not be able to take the whole process down at start-up;
        * nothing is written back -- config is not state.
        """
        if not self.pricing_path.exists():
            logger.info(
                "model pricing file %s not present; no model prices are "
                "configured (the cost guard will report the cost as unknown)",
                self.pricing_path,
            )
            return
        _ok, data = _strict_json_file(self.pricing_path)
        if not _ok:
            logger.warning(
                "model pricing file %s could not be read; ignoring it",
                self.pricing_path,
            )
            return

        if not isinstance(data, dict):
            logger.warning(
                "model pricing file %s is not an object; ignoring it",
                self.pricing_path,
            )
            return

        applied = 0
        for model_id, price in list(data.items())[:10000]:
            # ``_``-prefixed keys carry documentation, not prices.
            if model_id.startswith("_"):
                continue
            if type(price) not in (int, float):
                logger.warning(
                    "model pricing: price for %r is not a number (%r); skipping",
                    model_id,
                    price,
                )
                continue
            from src.common.money_amount import finite_nonnegative
            if finite_nonnegative(price) is None:
                logger.warning(
                    "model pricing: price for %r is not finite "
                    "non-negative (%r); skipping",
                    model_id,
                    price,
                )
                continue
            self._set_price(model_id, float(price))
            applied += 1

        if applied:
            logger.info(
                "model pricing: applied %d price(s) from %s",
                applied,
                self.pricing_path,
            )

    def _set_price(self, model_id: str, price: float) -> None:
        """Set the per-1k-token price of ``model_id``, creating a minimal entry."""
        probe = clean_model_row({
            "model_id": model_id, "version": "pricing",
            "model_type": ModelType.LLM, "name": model_id})
        if probe is None or probe["model_id"] != model_id:
            logger.warning("model pricing: invalid model id; skipping")
            return
        existing = self._models.get(model_id)
        if existing is not None and _judged_copy(existing) is None:
            existing = None
        if existing is not None:
            existing.estimated_cost_per_1k = price
            return
        self._models[model_id] = ModelMetadata(
            model_id=model_id,
            version="pricing",
            model_type=ModelType.LLM,
            name=model_id,
            description="Priced via config/model_pricing.json (not a registered model).",
            status=ModelStatus.ACTIVE,
            estimated_cost_per_1k=price,
        )

    def _load_state(self) -> None:
        """Load registry state from persistent storage.

        Reload replaces (reload-check): fresh dicts built from judged
        rows and swapped in, so deleted models leave and indexes
        never duplicate; a corrupt/non-dict file keeps last-known
        state; a missing file clears. Bad rows are skipped, never
        abort the rest.
        """
        if not self.storage_path.exists():
            self._models, self._version_index, self._name_index = {}, {}, {}
            return
        _ok, data = _state_json_file(self.storage_path)
        if not _ok:
            logger.error("Failed to load model registry: strict json")
            return
        rows = data.get("models") if type(data) is dict else None
        if type(rows) is not list or len(rows) > _MAX_ROWS:
            logger.error("Failed to load model registry: not a models list")
            return
        models: Dict[str, ModelMetadata] = {}
        for row in rows:
            cleaned = clean_model_row(row)
            if cleaned is not None:
                models[cleaned["model_id"]] = ModelMetadata(**cleaned)
        version_index: Dict[str, List[str]] = {}
        name_index: Dict[str, List[str]] = {}
        for metadata in models.values():
            version_index.setdefault(metadata.version, []).append(metadata.model_id)
            name_index.setdefault(metadata.name, []).append(metadata.model_id)
        self._models, self._version_index, self._name_index = (
            models, version_index, name_index)

    def _save_state(self) -> None:
        """Save registry state to persistent storage.

        读-改-写事务：进程锁 → OS 文件锁 → 锁内重读磁盘 → 按 model_id 合并
        （同 id 以内存为准，磁盘上其它进程刚注册的模型保留）→ 原子替换。
        """
        rows = []
        models = self._models if type(self._models) is dict else {}
        for metadata in list(models.values())[:_MAX_ROWS]:
            judged = _judged_copy(metadata)
            if judged is not None:
                rows.append(asdict(judged))
        payload = {
            "version": 1,
            "saved_at": time.time(),
            "models": rows,
        }
        with _PROCESS_WRITE_LOCK:
            with exclusive_file_lock(
                f"{self.storage_path}.lock", description="模型注册表"
            ):
                merged = self._merge_disk_models(payload["models"])
                merged_payload = dict(payload, models=merged)
                atomic_write_text(
                    str(self.storage_path),
                    json.dumps(merged_payload, indent=2, allow_nan=False),
                )

    def _merge_disk_models(self, memory_models: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """锁内重读磁盘模型列表；同 id 以内存为准，磁盘独有模型保留。"""
        by_id: Dict[str, Dict[str, Any]] = {}
        if self.storage_path.exists():
            _ok, disk = _state_json_file(self.storage_path)
            if not _ok or type(disk) is not dict:
                raise ValueError("model registry state is corrupt")
            disk_rows = disk.get("models", [])
            if type(disk_rows) is not list or len(disk_rows) > _MAX_ROWS:
                raise ValueError("model registry state is corrupt")
            for item in disk_rows:
                cleaned = clean_model_row(item)
                if cleaned is not None:
                    by_id[cleaned["model_id"]] = cleaned
        for item in memory_models:
            by_id[item["model_id"]] = item
        return list(by_id.values())

    # ==================== Model Registration ====================

    def register_model(
        self,
        name: str,
        model_type: str,
        version: Optional[str] = None,
        description: str = "",
        **kwargs,
    ) -> ModelMetadata:
        """
        Register a new model version.

        Args:
            name: Human-readable model name
            model_type: Type of model (llm, embedding, classifier, etc)
            version: Version string (auto-generated if None)
            description: Model description
            **kwargs: Additional ModelMetadata fields

        Returns:
            ModelMetadata object for the registered model
        """
        if type(name) is not str or type(model_type) is not str \
                or type(description) is not str \
                or (version is not None and type(version) is not str) \
                or not set(kwargs) <= _REGISTER_FIELDS:
            raise ValueError("model registration is invalid")
        if version is None:
            version = f"v{int(time.time())}"
        model_id = f"{name.strip().lower().replace(' ', '-')}-{version}"
        raw = {
            "model_id": model_id, "version": version,
            "model_type": model_type, "name": name,
            "description": description, **kwargs,
        }
        cleaned = clean_model_row(raw)
        # Write face: garbage is rejected, never silently defaulted,
        # clamped, truncated or stripped into a different row.
        if cleaned is None or cleaned["model_id"] != model_id \
                or cleaned["status"] not in (
                    ModelStatus.REGISTERED, ModelStatus.ACTIVE) \
                or any(cleaned[key] != value
                       for key, value in raw.items()
                       if key not in ("created_at",)) \
                or ("created_at" in raw
                    and cleaned["created_at"] != raw["created_at"]):
            raise ValueError("model registration is invalid")
        metadata = ModelMetadata(**cleaned)
        old = self._models.get(model_id)
        if old is not None and type(old) is ModelMetadata:
            for index, key in ((self._version_index, old.version),
                               (self._name_index, old.name)):
                ids = index.get(key) if type(index) is dict else None
                if type(ids) is list and model_id in ids:
                    ids.remove(model_id)
        self._models[model_id] = metadata
        for index, key in ((self._version_index, version),
                           (self._name_index, name)):
            ids = index.setdefault(key, [])
            if model_id not in ids:
                ids.append(model_id)

        # Persist
        self._save_state()

        logger.info(f"Model registered: {model_id} v{version}")
        return metadata

    # ==================== Model Retrieval ====================

    def get_model(self, model_id: str) -> Optional[ModelMetadata]:
        """Get model metadata by model_id (judged copy, never live)."""
        if type(model_id) is not str or type(self._models) is not dict:
            return None
        return _judged_copy(self._models.get(model_id))

    def get_model_by_name(self, name: str) -> List[ModelMetadata]:
        """Get all models with the given name (for version history)."""
        if type(name) is not str:
            return []
        model_ids = self._name_index.get(name, [])
        if type(model_ids) is not list:
            return []
        out = []
        for mid in model_ids[:_MAX_ROWS]:
            judged = self.get_model(mid) if type(mid) is str else None
            if judged is not None and judged.name == name \
                    and judged not in out:
                out.append(judged)
        return out

    def get_model_by_version(self, version: str) -> List[ModelMetadata]:
        """Get all models with the given version string."""
        if type(version) is not str:
            return []
        model_ids = self._version_index.get(version, [])
        if type(model_ids) is not list:
            return []
        out = []
        for mid in model_ids[:_MAX_ROWS]:
            judged = self.get_model(mid) if type(mid) is str else None
            if judged is not None and judged.version == version \
                    and judged not in out:
                out.append(judged)
        return out

    def list_models(
        self,
        model_type: Optional[str] = None,
        status: Optional[str] = None,
        name: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[ModelMetadata]:
        """List models with optional filtering."""
        for value in (model_type, status, name):
            if value is not None and type(value) is not str:
                return []
        if tags is not None and (type(tags) is not list
                                 or len(tags) > 256
                                 or any(type(t) is not str for t in tags)):
            return []
        models = []
        source = self._models if type(self._models) is dict else {}
        for metadata in list(source.values())[:_MAX_ROWS]:
            judged = _judged_copy(metadata)
            if judged is not None:
                models.append(judged)
        if model_type:
            models = [m for m in models if m.model_type == model_type]
        if status:
            models = [m for m in models if m.status == status]
        if name:
            models = [m for m in models if m.name == name]
        if tags:
            models = [m for m in models
                      if any(t in m.tags for t in tags)]
        return models

    # ==================== Lifecycle Management ====================

    def activate_model(self, model_id: str) -> bool:
        """Activate a model version (deactivate others with same name).

        Archived/deprecated are terminal: never revived by activate.
        """
        target = self.get_model(model_id)
        if target is None or target.status not in (
                ModelStatus.REGISTERED, ModelStatus.ACTIVE):
            return False
        for other in self.get_model_by_name(target.name):
            if other.model_id != model_id and other.status in (
                    ModelStatus.REGISTERED, ModelStatus.ACTIVE):
                self._models[other.model_id].status = ModelStatus.ARCHIVED
        self._models[model_id].status = ModelStatus.ACTIVE

        self._save_state()
        logger.info(f"Model activated: {model_id}")
        return True

    def archive_model(self, model_id: str) -> bool:
        """Archive a model version."""
        if self.get_model(model_id) is None:
            return False
        self._models[model_id].status = ModelStatus.ARCHIVED
        self._save_state()
        logger.info(f"Model archived: {model_id}")
        return True

    def deprecate_model(self, model_id: str) -> bool:
        """Deprecate a model version."""
        if self.get_model(model_id) is None:
            return False
        self._models[model_id].status = ModelStatus.DEPRECATED
        self._save_state()
        logger.info(f"Model deprecated: {model_id}")
        return True

    # ==================== Provenance & Comparison ====================

    def get_model_lineage(self, model_id: str) -> List[ModelMetadata]:
        """Get model version lineage (parent/child relationships)."""
        lineage = []
        visited = set()

        current = model_id if type(model_id) is str else None
        while current and len(lineage) <= _MAX_ROWS:
            if current in visited:
                break
            visited.add(current)
            metadata = self.get_model(current)
            if metadata is None:
                break
            lineage.append(metadata)
            current = metadata.parent_version

        return lineage

    def compare_models(self, model_id_1: str, model_id_2: str) -> Dict[str, Any]:
        """Compare two model versions."""
        m1 = self.get_model(model_id_1)
        m2 = self.get_model(model_id_2)

        if not m1 or not m2:
            return {"error": "One or both models not found"}

        comparison = {
            "model_1": {"id": m1.model_id, "version": m1.version, "status": m1.status},
            "model_2": {"id": m2.model_id, "version": m2.version, "status": m2.status},
            "differences": {},
            "metrics_comparison": {},
        }

        # Compare metrics
        if m1.eval_metrics and m2.eval_metrics:
            comparison["metrics_comparison"] = {}
            for key in set(list(m1.eval_metrics.keys()) + list(m2.eval_metrics.keys())):
                v1 = m1.eval_metrics.get(key)
                v2 = m2.eval_metrics.get(key)
                if v1 is not None and v2 is not None:
                    comparison["metrics_comparison"][key] = {
                        "v1": v1,
                        "v2": v2,
                        "change": v2 - v1,  # judged finite metrics only
                    }

        # Compare basic metadata
        comparison["differences"] = {
            "name": ("same" if m1.name == m2.name else "different"),
            "model_type": ("same" if m1.model_type == m2.model_type else "different"),
            "status": ("same" if m1.status == m2.status else "different"),
            "created_at": (m1.created_at, m2.created_at),
        }

        return comparison

    # ==================== Persistence ====================

    def reload(self) -> None:
        """Reload registry state from disk (pricing overlay reapplied)."""
        self._load_state()
        self._apply_pricing_config()

    def export_registry(self, path: Optional[str] = None) -> str:
        """Export registry to JSON file path.

        Export face judged (export-check-f): tampered rows are
        cleaned through clean_model_row (the import authority),
        garbage rows skipped, secrets/NaN never reach the file,
        container paths rejected neutrally, write is atomic.
        """
        from src.common.export_value import judged_export_path_or_none

        judged = judged_export_path_or_none(
            path if path is not None else self.storage_path)
        if judged is None:
            raise ValueError("export path is invalid")
        export_path = Path(judged)
        models = self._models if isinstance(self._models, dict) else {}
        rows = []
        for model in list(models.values())[:100000]:
            if type(model) is not ModelMetadata:
                continue
            raw = vars(model)
            if not isinstance(raw, dict):
                continue
            cleaned = clean_model_row(dict(raw))
            if cleaned is not None:
                rows.append(cleaned)
        data = {
            "version": 1,
            "exported_at": time.time(),
            "models": rows,
        }
        atomic_write_text(
            export_path,
            json.dumps(data, indent=2, allow_nan=False))
        return str(export_path)

    def import_registry(self, path: str) -> int:
        """Import registry from JSON file. Returns number of models imported."""
        try:
            if type(path) is not str and not isinstance(path, os.PathLike):
                return 0
            _ok, data = _strict_json_file(Path(path))
            if not _ok:
                return 0
            rows = data.get("models") if type(data) is dict else None
            if type(rows) is not list or len(rows) > _MAX_ROWS:
                return 0
            count = 0
            for row in rows:
                cleaned = clean_model_row(row)
                if cleaned is None:
                    continue
                metadata = ModelMetadata(**cleaned)
                self._models[metadata.model_id] = metadata
                for index, key in ((self._version_index, metadata.version),
                                   (self._name_index, metadata.name)):
                    ids = index.setdefault(key, [])
                    if metadata.model_id not in ids:
                        ids.append(metadata.model_id)
                count += 1
            self._save_state()
            return count
        except Exception as e:
            logger.error("Failed to import registry: %s", type(e).__name__)
            return 0


# Module-level convenience
_default_registry: Optional[ModelRegistry] = None


def get_model_registry() -> ModelRegistry:
    """Get the default Model Registry instance."""
    global _default_registry

    if _default_registry is None:
        _default_registry = ModelRegistry()

    return _default_registry


def registry_price_per_1k(model_name: Optional[str]) -> Optional[float]:
    """模型注册表里的每 1K token 估算价（唯一权威，backend-five10 D）。

    此前 ai.auto_pick 与 ai.model_router 各写一份 _registry_price。
    未定价/注册表不可用返回 None——调用方必须按「价格未知」处理，
    绝不拿 0 元当便宜。
    """
    if type(model_name) is not str or not model_name:
        return None
    try:
        metadata = get_model_registry().get_model(model_name)
        if metadata is None:
            return None
        from src.common.money_amount import finite_nonnegative
        return finite_nonnegative(metadata.estimated_cost_per_1k)
    except Exception:  # noqa: BLE001 - 注册表故障按未定价处理
        return None


def register_model(name: str, model_type: str, **kwargs) -> ModelMetadata:
    """Convenience function to register a model."""
    return get_model_registry().register_model(name, model_type, **kwargs)


def get_model(model_id: str) -> Optional[ModelMetadata]:
    """Convenience function to get a model by ID."""
    return get_model_registry().get_model(model_id)


def list_models(**filters) -> List[ModelMetadata]:
    """Convenience function to list models with filters."""
    registry = get_model_registry()
    return registry.list_models(**filters)
