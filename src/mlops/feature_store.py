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
        if feature_type is FeatureType.NUMERIC:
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

        if feature_type is FeatureType.CATEGORICAL:
            categories = mv.text_list(self.valid_categories)
            if not mv.identity(value) or (
                    categories and mv.identity(value) not in categories):
                errors.append("Value not in valid categories")
        elif feature_type is FeatureType.BOOLEAN:
            if type(value) is not bool:
                errors.append("Expected boolean")
        elif feature_type is FeatureType.TEXT:
            if not mv.text_ok(value):
                errors.append("Value is not judged text")
        elif feature_type is FeatureType.EMBEDDING:
            if not mv.embedding_ok(value):
                errors.append("Value is not a finite embedding")
            else:
                judged_shape = mv.shape_list(self.shape)
                if judged_shape and len(judged_shape) == 1 \
                        and judged_shape[0] > 0 \
                        and len(value) != judged_shape[0]:
                    errors.append("Embedding shape mismatch")
        elif feature_type is FeatureType.LIST:
            if type(value) not in (list, tuple) \
                    or not mv.clean_equal(value):
                errors.append("Value is not a judged list")
        elif feature_type is FeatureType.MAP:
            if type(value) is not dict or not mv.clean_equal(value):
                errors.append("Value is not a judged map")
        elif feature_type is FeatureType.DATETIME:
            if not mv.text_ok(value) or not value.strip():
                errors.append("Value is not an ISO datetime")
            else:
                try:
                    parse_iso_datetime(value.strip())
                except Exception:
                    errors.append("Value is not an ISO datetime")
        elif feature_type in (FeatureType.IMAGE, FeatureType.AUDIO):
            if not mv.identity(value):
                errors.append("Value is not a judged media reference")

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
        self._online_store: Dict[str, FeatureValue] = {}
        if type(online_store) is dict:
            for k, v in list(dict.items(online_store))[:10000]:
                if mv.identity(k) and type(v) is FeatureValue:
                    self._online_store[mv.identity(k)] = v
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
        if type(definition) is not FeatureDefinition:
            raise TypeError("definition must be a FeatureDefinition")
        if computer is not None and not callable(computer):
            raise TypeError("computer must be callable")
        input_features = mv.text_list(input_features)
        name = mv.identity(definition.feature_name)
        if not name:
            raise ValueError("feature name must be real text")
        if type(self._features) is not dict:
            self._features = {}
        existing = self._features.get(name)
        if type(existing) is FeatureDefinition:
            # Duplicate registration never silently retypes/replaces
            # a live definition (cached values keep their meaning).
            if computer:
                self._computers[name] = computer
            return
        self._features[name] = definition

        if computer:
            self._computers[name] = computer

        # Set up lineage
        lineage = FeatureLineage(
            feature_name=name,
            input_features=input_features,
            computed_by=getattr(computer, "__name__", "") if computer else "",
        )
        self._lineage[name] = lineage

        # Update parent lineages (add as output)
        if input_features:
            for parent_name in input_features:
                parent_lineage = self._lineage.get(parent_name)
                if type(parent_lineage) is not FeatureLineage:
                    parent_lineage = FeatureLineage(
                        feature_name=parent_name)
                    self._lineage[parent_name] = parent_lineage
                outputs = mv.text_list(parent_lineage.output_features)
                if name not in outputs and len(outputs) < 1000:
                    outputs.append(name)
                parent_lineage.output_features = outputs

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
        store = self._features if type(self._features) is dict else {}
        definition = store.get(key) if key else None
        return definition if type(definition) is FeatureDefinition \
            else None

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
        store = self._features if type(self._features) is dict else {}
        features = [f for f in list(store.values())[:10000]
                    if type(f) is FeatureDefinition]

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

        lineage = self._lineage.get(name) \
            if type(self._lineage) is dict else None
        if type(lineage) is FeatureLineage:
            try:
                lineage.computed_by = mv.identity(
                    getattr(computer, "__name__", ""))
            except Exception:
                lineage.computed_by = ""
            if input_features is not None:
                lineage.input_features = mv.text_list(input_features)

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
        store = self._features if type(self._features) is dict else {}
        definition = store.get(name) if name else None
        if type(definition) is not FeatureDefinition or not entity:
            return FeatureValue(
                feature_name=name,
                entity_key=entity,
                value=None,
                is_valid=False,
                validation_errors=["Feature not defined"],
                source="error",
            )
        feature_name, entity_key = name, entity

        computers = self._computers \
            if type(self._computers) is dict else {}
        computer = computers.get(feature_name)
        if not callable(computer):
            computer = None
        if not computer:
            # Use default value
            value = definition.default_value
            source = "default"
        else:
            try:
                value = computer(
                    entity_key,
                    mv.params_map(context)
                    if type(context) is dict else {})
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

        if type(self._online_store) is not dict:
            self._online_store = {}
        cached = self._online_store.get(cache_key)
        if cached is not None and (
                type(cached) is not FeatureValue
                or mv.identity(cached.feature_name) != feature_name
                or mv.identity(cached.entity_key) != entity_key
                or cached.is_valid is not True):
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
        views = self._views if type(self._views) is dict else {}
        view = views.get(key) if key else None
        if type(view) is not FeatureView:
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

        online = self._online_store \
            if type(self._online_store) is dict else {}
        for entity_key in mv.text_list(entity_keys):
            entity_results: Dict[str, Any] = {}
            for feature_name in mv.text_list(feature_names):
                cache_key = f"{entity_key}:{feature_name}"
                cached = online.get(cache_key)
                value = None
                if type(cached) is FeatureValue \
                        and cached.is_valid is True \
                        and mv.identity(cached.feature_name) \
                        == feature_name \
                        and mv.identity(cached.entity_key) == entity_key:
                    expired = False
                    if cached.expires_at:
                        try:
                            exp = parse_iso_datetime(cached.expires_at)
                        except Exception:
                            expired = True
                        else:
                            if exp.tzinfo is None:
                                exp = exp.replace(tzinfo=timezone.utc)
                            expired = datetime.now(timezone.utc) > exp
                    if not expired:
                        cleaned = mv.clean_value(cached.value)
                        value = None if cleaned is mv._DROP else cleaned
                entity_results[feature_name] = value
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
        if type(feature_data) is not dict:
            raise TypeError("feature_data must be a mapping")
        if len(feature_data) > 10000:
            raise ValueError("too many entities")
        if type(self._online_store) is not dict:
            self._online_store = {}
        if type(self._offline_store) is not dict:
            self._offline_store = {}
        count = 0

        for raw_entity, features in list(
                dict.items(feature_data))[:10000]:
            entity_key = mv.identity(raw_entity)
            if not entity_key or type(features) is not dict:
                continue
            for feature_name in mv.text_list(feature_names):
                if feature_name not in features:
                    continue

                store = self._features \
                    if type(self._features) is dict else {}
                definition = store.get(feature_name)
                if type(definition) is not FeatureDefinition:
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

                entities = self._offline_store.get(feature_name)
                if type(entities) is not set:
                    entities = set()
                    self._offline_store[feature_name] = entities
                if len(entities) < 10000:
                    entities.add(entity_key)

                count += 1

        self._evict_if_needed()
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
        judged_name = mv.identity_or_raise(view_name, "view name")
        if type(self._views) is not dict:
            self._views = {}
        existing = self._views.get(judged_name)
        if type(existing) is FeatureView:
            return existing
        view = FeatureView(
            view_name=judged_name,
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
        views = self._views if type(self._views) is dict else {}
        view = views.get(key) if key else None
        return view if type(view) is FeatureView else None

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
        if type(features) is not dict:
            raise TypeError("features must be a mapping")
        if len(features) > 1000:
            raise ValueError("too many features")
        results: Dict[str, Tuple[bool, List[str]]] = {}
        store = self._features if type(self._features) is dict else {}
        for raw_name, value in list(dict.items(features))[:1000]:
            name = mv.identity(raw_name)
            if not name:
                continue
            definition = store.get(name)
            if type(definition) is not FeatureDefinition:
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
        store = self._lineage if type(self._lineage) is dict else {}
        lineage = store.get(key) if key else None
        return lineage if type(lineage) is FeatureLineage else None

    def get_lineage_graph(self, feature_name: str) -> Dict[str, Any]:
        """Nested lineage graph, iterative and node-capped."""
        feature_name = mv.identity(feature_name)
        store = self._lineage if type(self._lineage) is dict else {}
        if not feature_name \
                or type(store.get(feature_name)) is not FeatureLineage:
            return {}

        def node_for(name):
            lineage = store.get(name)
            if type(lineage) is not FeatureLineage:
                return {"feature_name": name, "not_found": True,
                        "parents": [], "num_children": 0}
            return {
                "feature_name": name,
                "computed_by": mv.identity(lineage.computed_by),
                "parents": [],
                "num_children": len(
                    mv.text_list(lineage.output_features)),
            }

        root = node_for(feature_name)
        budget = [1000]
        stack = [(feature_name, root, frozenset({feature_name}))]
        while stack and budget[0] > 0:
            name, node, path = stack.pop()
            lineage = store.get(name)
            if type(lineage) is not FeatureLineage:
                continue
            for parent in mv.text_list(lineage.input_features):
                if budget[0] <= 0:
                    break
                budget[0] -= 1
                if parent in path:
                    node["parents"].append(
                        {"feature_name": parent, "circular": True})
                    continue
                parent_node = node_for(parent)
                node["parents"].append(parent_node)
                stack.append((parent, parent_node, path | {parent}))
        return root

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
        if type(self._online_store) is not dict:
            self._online_store = {}
            return
        sorted_items = sorted(
            [(k, v) for k, v in list(
                dict.items(self._online_store))[:100000]
             if mv.identity(k)],
            key=lambda x: mv.text(x[1].computed_at)
            if type(x[1]) is FeatureValue else "",
        )

        # Remove at least the excess (bulk offline writes can jump
        # far past the cap; 10% alone never returns under it).
        excess = len(self._online_store) - maximum
        to_remove = max(excess, len(sorted_items) // 10, 1)
        for key, _ in sorted_items[:to_remove]:
            self._online_store.pop(key, None)
        # Any remaining excess is unjudged keys: drop them too.
        while len(self._online_store) > maximum:
            self._online_store.pop(
                next(iter(self._online_store)), None)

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
        online = self._online_store \
            if type(self._online_store) is dict else {}
        keys_to_remove = [
            k for k in list(online.keys())[:100000]
            if mv.identity(k) and k.endswith(f":{name}")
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
        online = self._online_store \
            if type(self._online_store) is dict else {}
        keys_to_remove = [
            k for k in list(online.keys())[:100000]
            if mv.identity(k) and k.startswith(f"{entity}:")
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

        def exact_count(store, cls):
            if type(store) is not dict:
                return 0
            return sum(1 for v in list(store.values())[:10000]
                       if type(v) is cls)

        return {
            "features_defined": exact_count(
                self._features, FeatureDefinition),
            "feature_views": exact_count(self._views, FeatureView),
            "online_cache_size": exact_count(
                self._online_store, FeatureValue),
            "cache_hits": hits,
            "cache_misses": misses,
            "cache_hit_rate": hit_rate,
            "total_computations": mv.count_or(self._total_computations, 0),
            "validation_failures": mv.count_or(
                self._validation_failures, 0),
            "computers_registered": sum(
                1 for v in list(self._computers.values())[:10000]
                if callable(v))
            if type(self._computers) is dict else 0,
            "features_with_lineage": exact_count(
                self._lineage, FeatureLineage),
        }

    def __repr__(self) -> str:
        return (
            f"FeatureStore(features={len(self._features)}, "
            f"cached={len(self._online_store)})"
        )
