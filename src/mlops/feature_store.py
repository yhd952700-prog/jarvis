"""Feature Store for MLOps.

Provides feature store interface with:
- Feature definition
- Feature computation
- Feature caching
- Feature versioning
- Feature serving (online/offline)
- Feature validation
- Feature lineage
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from src.common.iso_time import parse_iso_datetime
from src.common import mlops_value as mv


class FeatureType(str, Enum):
    """Types of features."""

    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    TEXT = "text"
    EMBEDDING = "embedding"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    LIST = "list"
    MAP = "map"
    IMAGE = "image"
    AUDIO = "audio"


class FeatureSource(str, Enum):
    """Sources of features."""

    RAW = "raw"
    DERIVED = "derived"
    AGGREGATED = "aggregated"
    EXTERNAL = "external"
    MODEL_OUTPUT = "model_output"


class ServingMode(str, Enum):
    """Feature serving modes."""

    ONLINE = "online"
    OFFLINE = "offline"
    BOTH = "both"


@dataclass
class FeatureDefinition:
    """Definition of a feature.

    Attributes:
        feature_name: Unique feature name
        feature_type: Type of feature
        source: Feature source type
        description: Feature description
        dtype: Data type (e.g., "float32", "int64", "string")
        shape: Tensor shape (for array features)
        default_value: Default value when feature is missing
        valid_range: Valid value range [min, max] for numeric
        valid_categories: Valid categories for categorical
        tags: Categorization tags
        version: Feature version
        created_at: Creation timestamp
        updated_at: Last update timestamp
        owners: List of feature owners
        serving_mode: Serving mode (online/offline/both)
        ttl_seconds: Cache TTL in seconds
        entity_keys: Entity keys this feature is associated with
    """

    feature_name: str
    feature_type: FeatureType = FeatureType.NUMERIC
    source: FeatureSource = FeatureSource.RAW
    description: str = ""
    dtype: str = "float32"
    shape: Optional[List[int]] = None
    default_value: Any = None
    valid_range: Optional[Tuple[float, float]] = None
    valid_categories: Optional[List[str]] = None
    tags: List[str] = field(default_factory=list)
    version: str = "1.0.0"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    owners: List[str] = field(default_factory=list)
    serving_mode: ServingMode = ServingMode.BOTH
    ttl_seconds: int = 3600
    entity_keys: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.feature_name = mv.identity_or_raise(
            self.feature_name, "feature name")
        self.feature_type = mv.enum_or(
            self.feature_type, FeatureType, FeatureType.NUMERIC)
        self.source = mv.enum_or(
            self.source, FeatureSource, FeatureSource.RAW)
        self.description = mv.text(self.description)
        self.dtype = mv.identity(self.dtype) or "float32"
        self.shape = mv.shape_list(self.shape)
        cleaned = mv.clean_value(self.default_value)
        self.default_value = None if cleaned is mv._DROP else cleaned
        self.valid_range = mv.valid_range(self.valid_range)
        categories = mv.text_list(self.valid_categories)
        self.valid_categories = categories or None
        self.tags = mv.text_list(self.tags)
        self.version = mv.identity(self.version) or "1.0.0"
        now = datetime.now(timezone.utc).isoformat()
        self.created_at = mv.text(self.created_at, now)
        self.updated_at = mv.text(self.updated_at, now)
        self.owners = mv.text_list(self.owners)
        self.serving_mode = mv.enum_or(
            self.serving_mode, ServingMode, ServingMode.BOTH)
        self.ttl_seconds = mv.count_or(
            self.ttl_seconds, 3600, maximum=10 * 366 * 86400)
        self.entity_keys = mv.text_list(self.entity_keys)

    def validate(self, value: Any) -> Tuple[bool, List[str]]:
        """Validate a feature value.

        Args:
            value: Value to validate

        Returns:
            Tuple of (is_valid, list of errors)
        """
        errors: List[str] = []

        # Check None vs default
        if value is None:
            if self.default_value is not None:
                return True, []
            errors.append("Value is None and no default")
            return False, errors

        feature_type = mv.enum_or(
            self.feature_type, FeatureType, FeatureType.NUMERIC)
        if feature_type == FeatureType.NUMERIC:
            val = mv.finite_or_none(value)
            if val is None:
                errors.append("Value is not a finite number")
            else:
                judged_range = mv.valid_range(self.valid_range)
                if judged_range and not (
                        judged_range[0] <= val <= judged_range[1]):
                    errors.append(
                        f"Value {val} outside valid range "
                        f"[{judged_range[0]}, {judged_range[1]}]")

        if feature_type == FeatureType.CATEGORICAL:
            categories = mv.text_list(self.valid_categories)
            if categories and mv.identity(value) not in categories:
                errors.append("Value not in valid categories")

        # Type check
        if feature_type == FeatureType.BOOLEAN:
            if not isinstance(value, bool):
                errors.append(f"Expected boolean, got {type(value).__name__}")

        return len(errors) == 0, errors


@dataclass
class FeatureValue:
    """A computed feature value.

    Attributes:
        feature_name: Feature name
        entity_key: Entity identifier
        value: Feature value
        version: Feature version
        computed_at: Computation timestamp
        expires_at: Expiration timestamp
        source: How this value was obtained (computed/cached/external)
        is_valid: Whether the value passed validation
        validation_errors: List of validation errors
    """

    feature_name: str
    entity_key: str
    value: Any
    version: str = "1.0.0"
    computed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: Optional[str] = None
    source: str = "computed"
    is_valid: bool = True
    validation_errors: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.feature_name = mv.identity(self.feature_name)
        self.entity_key = mv.identity(self.entity_key)
        cleaned = mv.clean_value(self.value)
        self.value = None if cleaned is mv._DROP else cleaned
        self.version = mv.identity(self.version) or "1.0.0"
        self.computed_at = mv.text(
            self.computed_at, datetime.now(timezone.utc).isoformat())
        self.expires_at = mv.text(self.expires_at) or (
            "1970-01-01T00:00:00+00:00"
            if self.expires_at is not None else None)
        self.source = mv.identity(self.source) or "computed"
        self.is_valid = self.is_valid is True
        self.validation_errors = mv.text_list(self.validation_errors)


@dataclass
class FeatureView:
    """A logical view of related features.

    Attributes:
        view_name: View name
        feature_names: List of feature names in this view
        entity_key: Primary entity key
        description: View description
        tags: Categorization tags
        created_at: Creation timestamp
    """

    view_name: str
    feature_names: List[str] = field(default_factory=list)
    entity_key: str = ""
    description: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        self.view_name = mv.identity(self.view_name)
        self.feature_names = mv.text_list(self.feature_names)
        self.entity_key = mv.identity(self.entity_key)
        self.description = mv.text(self.description)
        self.tags = mv.text_list(self.tags)
        self.created_at = mv.text(
            self.created_at, datetime.now(timezone.utc).isoformat())


@dataclass
class FeatureLineage:
    """Feature lineage information.

    Attributes:
        feature_name: Feature name
        input_features: Features used to compute this feature
        output_features: Features that depend on this feature
        data_sources: Data sources used
        transformations: Transformations applied
        computed_by: Function/process that computes this feature
    """

    feature_name: str = ""
    input_features: List[str] = field(default_factory=list)
    output_features: List[str] = field(default_factory=list)
    data_sources: List[str] = field(default_factory=list)
    transformations: List[str] = field(default_factory=list)
    computed_by: str = ""

    def __post_init__(self):
        self.feature_name = mv.identity(self.feature_name)
        self.input_features = mv.text_list(self.input_features)
        self.output_features = mv.text_list(self.output_features)
        self.data_sources = mv.text_list(self.data_sources)
        self.transformations = mv.text_list(self.transformations)
        self.computed_by = mv.identity(self.computed_by)


class FeatureStore:
    """Feature store interface.

    Manages feature definitions, computation, caching, validation,
    and serving.

    Usage:
        store = FeatureStore()
        store.register_feature(FeatureDefinition("user_age", FeatureType.NUMERIC))
        value = store.get_feature("user_age", "user_123")
    """

    def __init__(
        self,
        *,
        cache_max_entries: int = 10000,
        online_store: Optional[Dict[str, FeatureValue]] = None,
    ) -> None:
        """Initialize the feature store.

        Args:
            cache_max_entries: Maximum number of cached feature values
            online_store: Optional pre-populated online store
        """
        self._features: Dict[str, FeatureDefinition] = {}
        self._views: Dict[str, FeatureView] = {}
        self._lineage: Dict[str, FeatureLineage] = {}
        self._computers: Dict[str, Callable[[str, Dict[str, Any]], Any]] = {}

        # Online store (entity_key:feature_name -> FeatureValue)
        self._online_store: Dict[str, FeatureValue] = {
            k: v for k, v in online_store.items()
            if isinstance(k, str) and isinstance(v, FeatureValue)
        } if isinstance(online_store, dict) else {}
        self._cache_max_entries = mv.count_or(
            cache_max_entries, 10000, maximum=10 ** 7)

        # Offline store metadata (just tracks what's available)
        self._offline_store: Dict[str, Set[str]] = {}  # feature_name -> set of entity_keys

        # Statistics
        self._cache_hits: int = 0
        self._cache_misses: int = 0
        self._total_computations: int = 0
        self._validation_failures: int = 0

    # ------------------------------------------------------------------
    # Feature definition
    # ------------------------------------------------------------------

    def register_feature(
        self,
        definition: FeatureDefinition,
        *,
        computer: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
        input_features: Optional[List[str]] = None,
    ) -> None:
        """Register a feature definition.

        Args:
            definition: Feature definition
            computer: Function to compute the feature (entity_key, context) -> value
            input_features: Features this one depends on (for lineage)
        """
        if not isinstance(definition, FeatureDefinition):
            raise TypeError("definition must be a FeatureDefinition")
        if computer is not None and not callable(computer):
            raise TypeError("computer must be callable")
        input_features = mv.text_list(input_features)
        self._features[definition.feature_name] = definition

        if computer:
            self._computers[definition.feature_name] = computer

        # Set up lineage
        lineage = FeatureLineage(
            feature_name=definition.feature_name,
            input_features=input_features,
            computed_by=getattr(computer, "__name__", "") if computer else "",
        )
        self._lineage[definition.feature_name] = lineage

        # Update parent lineages (add as output)
        if input_features:
            for parent_name in input_features:
                if parent_name not in self._lineage:
                    self._lineage[parent_name] = FeatureLineage(
                        feature_name=parent_name
                    )
                if definition.feature_name not in self._lineage[parent_name].output_features:
                    self._lineage[parent_name].output_features.append(
                        definition.feature_name
                    )

    def get_feature_definition(
        self, feature_name: str
    ) -> Optional[FeatureDefinition]:
        """Get a feature definition.

        Args:
            feature_name: Feature name

        Returns:
            Feature definition if found, None otherwise
        """
        key = mv.lookup_key(feature_name)
        return self._features.get(key) if key else None

    def list_features(
        self,
        *,
        feature_type: Optional[FeatureType] = None,
        tags: Optional[List[str]] = None,
    ) -> List[FeatureDefinition]:
        """List features with optional filters.

        Args:
            feature_type: Filter by type
            tags: Filter by tags

        Returns:
            List of matching feature definitions
        """
        features = list(self._features.values())

        if feature_type is not None:
            judged_type = mv.enum_or(feature_type, FeatureType, None)
            features = [f for f in features if judged_type is not None
                        and mv.enum_or(f.feature_type, FeatureType, None)
                        is judged_type]

        judged_tags = mv.text_list(tags)
        if tags and not judged_tags:
            return []
        if judged_tags:
            features = [f for f in features if all(
                t in mv.text_list(f.tags) for t in judged_tags)]

        return features

    # ------------------------------------------------------------------
    # Feature computation
    # ------------------------------------------------------------------

    def set_computer(
        self,
        feature_name: str,
        computer: Callable[[str, Dict[str, Any]], Any],
        *,
        input_features: Optional[List[str]] = None,
    ) -> None:
        """Set the computation function for a feature.

        Args:
            feature_name: Feature name
            computer: Computation function (entity_key, context) -> value
            input_features: Dependencies
        """
        name = mv.identity_or_raise(feature_name, "feature name")
        if not callable(computer):
            raise TypeError("computer must be callable")
        self._computers[name] = computer

        if name in self._lineage:
            self._lineage[name].computed_by = getattr(
                computer, "__name__", "")
            if input_features is not None:
                self._lineage[name].input_features = mv.text_list(
                    input_features)

    def compute_feature(
        self,
        feature_name: str,
        entity_key: str,
        *,
        context: Optional[Dict[str, Any]] = None,
    ) -> FeatureValue:
        """Compute a feature value.

        Args:
            feature_name: Feature name
            entity_key: Entity identifier
            context: Additional computation context

        Returns:
            Computed feature value
        """
        name = mv.identity(feature_name)
        entity = mv.identity(entity_key)
        definition = self._features.get(name) if name else None
        if not definition or not entity:
            return FeatureValue(
                feature_name=name,
                entity_key=entity,
                value=None,
                is_valid=False,
                validation_errors=["Feature not defined"],
                source="error",
            )
        feature_name, entity_key = name, entity

        computer = self._computers.get(feature_name)
        if not computer:
            # Use default value
            value = definition.default_value
            source = "default"
        else:
            try:
                value = computer(
                    entity_key,
                    context if isinstance(context, dict) else {})
                source = "computed"
                self._total_computations += 1
            except Exception as e:
                value = definition.default_value
                source = "computation_failed"
                return FeatureValue(
                    feature_name=feature_name,
                    entity_key=entity_key,
                    value=value,
                    version=definition.version,
                    source=source,
                    is_valid=False,
                    validation_errors=[
                        f"Computation failed: {type(e).__name__}"],
                )

        # Validate
        is_valid, errors = definition.validate(value)
        if not is_valid:
            self._validation_failures += 1

        # Compute expiration
        expires_at = None
        ttl = mv.count_or(definition.ttl_seconds, 0,
                          maximum=10 * 366 * 86400)
        if ttl > 0:
            exp_time = time.time() + ttl
            expires_at = datetime.fromtimestamp(exp_time, tz=timezone.utc).isoformat()

        feature_value = FeatureValue(
            feature_name=feature_name,
            entity_key=entity_key,
            value=value,
            version=definition.version,
            source=source,
            is_valid=is_valid,
            validation_errors=errors,
            expires_at=expires_at,
        )

        return feature_value

    # ------------------------------------------------------------------
    # Feature serving (online)
    # ------------------------------------------------------------------

    def get_feature(
        self,
        feature_name: str,
        entity_key: str,
        *,
        context: Optional[Dict[str, Any]] = None,
        compute_if_missing: bool = True,
    ) -> Optional[FeatureValue]:
        """Get a feature value from the online store.

        Args:
            feature_name: Feature name
            entity_key: Entity identifier
            context: Context for computation if needed
            compute_if_missing: Whether to compute if not in cache

        Returns:
            Feature value, or None if not available
        """
        name = mv.identity(feature_name)
        entity = mv.identity(entity_key)
        if not name or not entity:
            return None
        feature_name, entity_key = name, entity
        cache_key = f"{entity_key}:{feature_name}"

        cached = self._online_store.get(cache_key)
        if cached is not None and not isinstance(cached, FeatureValue):
            del self._online_store[cache_key]
            cached = None
        if cached:
            expired = False
            if cached.expires_at:
                try:
                    exp_time = parse_iso_datetime(cached.expires_at)
                except Exception:
                    expired = True
                else:
                    if exp_time.tzinfo is None:
                        exp_time = exp_time.replace(tzinfo=timezone.utc)
                    expired = datetime.now(timezone.utc) > exp_time
            if expired:
                del self._online_store[cache_key]
            else:
                self._cache_hits = mv.count_or(self._cache_hits, 0) + 1
                return cached

        self._cache_misses = mv.count_or(self._cache_misses, 0) + 1

        if compute_if_missing is not True:
            return None

        # Compute the feature
        value = self.compute_feature(feature_name, entity_key, context=context)

        # Store in cache
        if value.is_valid:
            self._online_store[cache_key] = value
            self._evict_if_needed()

        return value

    def get_features(
        self,
        feature_names: List[str],
        entity_key: str,
        *,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Optional[FeatureValue]]:
        """Get multiple feature values.

        Args:
            feature_names: List of feature names
            entity_key: Entity identifier
            context: Computation context

        Returns:
            Dictionary of feature_name -> FeatureValue
        """
        results: Dict[str, Optional[FeatureValue]] = {}
        for name in mv.text_list(feature_names):
            results[name] = self.get_feature(
                name, entity_key, context=context
            )
        return results

    def get_view(
        self,
        view_name: str,
        entity_key: str,
        *,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Optional[FeatureValue]]:
        """Get all features in a feature view.

        Args:
            view_name: Feature view name
            entity_key: Entity identifier
            context: Computation context

        Returns:
            Dictionary of feature_name -> FeatureValue
        """
        key = mv.lookup_key(view_name)
        view = self._views.get(key) if key else None
        if not view:
            return {}

        return self.get_features(view.feature_names, entity_key, context=context)

    # ------------------------------------------------------------------
    # Feature serving (offline)
    # ------------------------------------------------------------------

    def get_offline_features(
        self,
        feature_names: List[str],
        entity_keys: List[str],
        *,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Get offline features for batch entities.

        Args:
            feature_names: List of feature names
            entity_keys: List of entity keys
            timestamp: Point-in-time timestamp

        Returns:
            Dictionary of entity_key -> {feature_name: value}
        """
        results: Dict[str, Dict[str, Any]] = {}

        for entity_key in mv.text_list(entity_keys):
            entity_results: Dict[str, Any] = {}
            for feature_name in mv.text_list(feature_names):
                cache_key = f"{entity_key}:{feature_name}"
                cached = self._online_store.get(cache_key)
                if isinstance(cached, FeatureValue):
                    entity_results[feature_name] = cached.value
                else:
                    entity_results[feature_name] = None
            results[entity_key] = entity_results

        return results

    def write_offline_features(
        self,
        feature_data: Dict[str, Dict[str, Any]],
        feature_names: List[str],
    ) -> int:
        """Write features to the offline store.

        Args:
            feature_data: Dictionary of entity_key -> {feature_name: value}
            feature_names: List of feature names being written

        Returns:
            Number of features written
        """
        if not isinstance(feature_data, dict):
            raise TypeError("feature_data must be a mapping")
        count = 0

        for raw_entity, features in feature_data.items():
            entity_key = mv.identity(raw_entity)
            if not entity_key or not isinstance(features, dict):
                continue
            for feature_name in mv.text_list(feature_names):
                if feature_name not in features:
                    continue

                definition = self._features.get(feature_name)
                if not definition:
                    continue

                value = features[feature_name]
                is_valid, _ = definition.validate(value)
                if not is_valid:
                    continue

                cache_key = f"{entity_key}:{feature_name}"
                self._online_store[cache_key] = FeatureValue(
                    feature_name=feature_name,
                    entity_key=entity_key,
                    value=value,
                    version=definition.version,
                    source="offline_import",
                    is_valid=is_valid,
                )

                if feature_name not in self._offline_store:
                    self._offline_store[feature_name] = set()
                self._offline_store[feature_name].add(entity_key)

                count += 1

        return count

    # ------------------------------------------------------------------
    # Feature view management
    # ------------------------------------------------------------------

    def create_view(
        self,
        view_name: str,
        feature_names: List[str],
        *,
        entity_key: str = "",
        description: str = "",
        tags: Optional[List[str]] = None,
    ) -> FeatureView:
        """Create a feature view.

        Args:
            view_name: View name
            feature_names: Features to include
            entity_key: Primary entity key
            description: View description
            tags: View tags

        Returns:
            Created feature view
        """
        view = FeatureView(
            view_name=mv.identity_or_raise(view_name, "view name"),
            feature_names=mv.text_list(feature_names),
            entity_key=mv.identity(entity_key),
            description=mv.text(description),
            tags=mv.text_list(tags),
        )
        self._views[view.view_name] = view
        return view

    def get_feature_view(self, view_name: str) -> Optional[FeatureView]:
        """Get a feature view.

        Args:
            view_name: View name

        Returns:
            Feature view if found, None otherwise
        """
        key = mv.lookup_key(view_name)
        return self._views.get(key) if key else None

    # ------------------------------------------------------------------
    # Feature validation
    # ------------------------------------------------------------------

    def validate_features(
        self,
        features: Dict[str, Any],
    ) -> Dict[str, Tuple[bool, List[str]]]:
        """Validate a set of feature values.

        Args:
            features: Dictionary of feature_name -> value

        Returns:
            Dictionary of feature_name -> (is_valid, errors)
        """
        if not isinstance(features, dict):
            raise TypeError("features must be a mapping")
        results: Dict[str, Tuple[bool, List[str]]] = {}

        for raw_name, value in features.items():
            name = mv.identity(raw_name)
            if not name:
                continue
            definition = self._features.get(name)
            if not definition:
                results[name] = (False, ["Feature not defined"])
                continue

            is_valid, errors = definition.validate(value)
            results[name] = (is_valid, errors)

        return results

    # ------------------------------------------------------------------
    # Feature lineage
    # ------------------------------------------------------------------

    def get_lineage(self, feature_name: str) -> Optional[FeatureLineage]:
        """Get lineage for a feature.

        Args:
            feature_name: Feature name

        Returns:
            Lineage information, or None if not found
        """
        key = mv.lookup_key(feature_name)
        return self._lineage.get(key) if key else None

    def get_lineage_graph(self, feature_name: str) -> Dict[str, Any]:
        """Get full lineage graph for a feature.

        Args:
            feature_name: Feature name

        Returns:
            Nested lineage graph
        """
        feature_name = mv.identity(feature_name)
        if not feature_name or feature_name not in self._lineage:
            return {}

        def build_graph(name: str, visited: Set[str]) -> Dict[str, Any]:
            if name in visited:
                return {"feature_name": name, "circular": True}
            visited.add(name)

            lineage = self._lineage.get(name)
            if not lineage:
                return {"feature_name": name, "not_found": True}

            parents = []
            for parent in mv.text_list(lineage.input_features):
                parents.append(build_graph(parent, visited.copy()))

            return {
                "feature_name": name,
                "computed_by": mv.identity(lineage.computed_by),
                "parents": parents,
                "num_children": len(mv.text_list(lineage.output_features)),
            }

        return build_graph(feature_name, set())

    # ------------------------------------------------------------------
    # Cache management
    # ------------------------------------------------------------------

    def _evict_if_needed(self) -> None:
        """Evict oldest entries if cache is full."""
        maximum = mv.count_or(self._cache_max_entries, 10000,
                              maximum=10 ** 7)
        if len(self._online_store) <= maximum:
            return

        # Simple eviction: remove oldest entries
        # Sort by computed_at and remove oldest 10%
        sorted_items = sorted(
            self._online_store.items(),
            key=lambda x: mv.text(getattr(x[1], "computed_at", "")),
        )

        to_remove = max(1, len(sorted_items) // 10)
        for key, _ in sorted_items[:to_remove]:
            del self._online_store[key]

    def clear_cache(self) -> None:
        """Clear the feature cache."""
        self._online_store.clear()

    def invalidate_feature(self, feature_name: str) -> int:
        """Invalidate all cached values for a feature.

        Args:
            feature_name: Feature name

        Returns:
            Number of entries invalidated
        """
        name = mv.identity(feature_name)
        if not name:
            return 0
        keys_to_remove = [
            k for k in self._online_store
            if isinstance(k, str) and k.endswith(f":{name}")
        ]
        for key in keys_to_remove:
            del self._online_store[key]
        return len(keys_to_remove)

    def invalidate_entity(self, entity_key: str) -> int:
        """Invalidate all cached features for an entity.

        Args:
            entity_key: Entity identifier

        Returns:
            Number of entries invalidated
        """
        entity = mv.identity(entity_key)
        if not entity:
            return 0
        keys_to_remove = [
            k for k in self._online_store
            if isinstance(k, str) and k.startswith(f"{entity}:")
        ]
        for key in keys_to_remove:
            del self._online_store[key]
        return len(keys_to_remove)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get feature store statistics.

        Returns:
            Dictionary of statistics
        """
        hits = mv.count_or(self._cache_hits, 0)
        misses = mv.count_or(self._cache_misses, 0)
        total_requests = hits + misses
        hit_rate = hits / total_requests if total_requests > 0 else 0.0

        return {
            "features_defined": len(self._features),
            "feature_views": len(self._views),
            "online_cache_size": len(self._online_store),
            "cache_hits": hits,
            "cache_misses": misses,
            "cache_hit_rate": hit_rate,
            "total_computations": mv.count_or(self._total_computations, 0),
            "validation_failures": mv.count_or(
                self._validation_failures, 0),
            "computers_registered": len(self._computers),
            "features_with_lineage": len(self._lineage),
        }

    def __repr__(self) -> str:
        return (
            f"FeatureStore(features={len(self._features)}, "
            f"cached={len(self._online_store)})"
        )
