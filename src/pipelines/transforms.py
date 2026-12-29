"""
Data transformation stages for Jarvis AI OS pipelines.

Provides functional-style transformation stages that operate on lists
of records (dicts). Each transform is a pipeline stage that takes
a list of records as input and returns a transformed list.

Transforms follow functional programming patterns:
- Pure functions (no side effects)
- Immutable data where possible
- Composable via pipeline chaining

Transforms:
    - FilterTransform: Filter rows by condition
    - MapTransform: Apply function to each row
    - ReduceTransform: Aggregate/group by
    - SortTransform: Sort by key
    - DeduplicateTransform: Remove duplicates
    - RenameTransform: Rename fields
    - TypeCastTransform: Type conversion
    - NormalizeTransform: Normalize values to 0-1 range
    - SplitTransform: Split field into multiple
    - JoinTransform: Join two datasets
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from src.common.transform_value import (
    TRANSFORM_JOIN_CAP,
    transform_agg_result_or_none,
    transform_aggregations_or_none,
    transform_bool_or_none,
    transform_callable_or_none,
    transform_computed_ok,
    transform_enum_or_none,
    transform_field_names_or_none,
    transform_field_or_none,
    transform_flag,
    transform_key_or_none,
    transform_mapping_or_none,
    transform_normalize_fields_or_none,
    transform_number_or_none,
    transform_records_or_none,
    transform_scalar_text_or_none,
    transform_type_map_or_none,
)

from .base import PipelineContext, PipelineError, PipelineStage

logger = logging.getLogger(__name__)

Record = Dict[str, Any]
Records = List[Record]
RecordFunc = Callable[[Record], Any]
RecordPredicate = Callable[[Record], bool]


@dataclass
class TransformStats:
    """Statistics for a transform operation.

    Attributes:
        input_count: Number of input records.
        output_count: Number of output records.
        skipped: Number of records skipped/filtered out.
        errors: Number of records that caused errors.
    """

    input_count: int = 0
    output_count: int = 0
    skipped: int = 0
    errors: int = 0


class BaseTransform(PipelineStage[Records, Records]):
    """Base class for all transformation stages.

    Provides common infrastructure and stats tracking.
    """

    def __init__(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name, description=description)
        self._stats = TransformStats()

    def process(self, data: Records, context: PipelineContext) -> Records:
        """Apply the transform to input records.

        Args:
            data: List of input records.
            context: Pipeline context.

        Returns:
            List of transformed records.
        """
        records = transform_records_or_none(data)
        if records is None:
            raise PipelineError(
                "Transform input must be a list of records",
                stage_name=self.name,
            )
        dropped = (len(data) if isinstance(data, (list, tuple)) else 0) \
            - len(records)
        self._stats = TransformStats(
            input_count=len(records) + dropped, errors=dropped)
        result = self.transform(records, context)
        judged = transform_records_or_none(result)
        if judged is None or len(judged) != len(result):
            raise PipelineError(
                "Transform output must be a list of records",
                stage_name=self.name,
            )
        self._stats.output_count = len(judged)
        context.set_variable(f"{self.name}_stats", self._stats)
        return judged

    @staticmethod
    def _warn(context: PipelineContext, label: str, error: Exception) -> None:
        # Type name only: exception text may carry secret values.
        context.add_warning(f"{label} error: {type(error).__name__}")

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Core transform logic. Override in subclasses.

        Args:
            records: Input records.
            context: Pipeline context.

        Returns:
            Transformed records.
        """
        raise NotImplementedError


class FilterTransform(BaseTransform):
    """Filter records by a predicate function.

    Only records for which the predicate returns True are kept.

    Attributes:
        predicate: Function that takes a record and returns bool.
        field: Optional field name to filter on (used with value/operator).
        value: Value to compare against (used with field/operator).
        operator: Comparison operator ('eq', 'ne', 'gt', 'ge', 'lt', 'le', 'contains', 'in').
    """

    def __init__(
        self,
        predicate: Optional[RecordPredicate] = None,
        field: Optional[str] = None,
        value: Any = None,
        operator: str = "eq",
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "FilterTransform", description=description)
        if predicate is not None and transform_callable_or_none(predicate) is None:
            raise ValueError("FilterTransform predicate must be callable")
        if field is not None and transform_field_or_none(field) is None:
            raise ValueError("FilterTransform field must be a field name")
        judged_op = transform_enum_or_none(operator, (
            "eq", "ne", "gt", "ge", "lt", "le", "contains", "in",
            "not_in", "is_none", "is_not_none", "startswith", "endswith"))
        if judged_op is None:
            raise ValueError("FilterTransform operator is not supported")
        self.predicate = predicate
        self.field = transform_field_or_none(field) if field else None
        self.value = value
        self.operator = judged_op

        if predicate is None and field is None:
            raise ValueError("FilterTransform requires either predicate or field parameter")

    def _evaluate(self, record: Record) -> bool:
        """Evaluate the filter condition for a single record."""
        if self.predicate is not None:
            return transform_bool_or_none(self.predicate(record)) is True

        assert self.field is not None
        field_value = record.get(self.field)
        value = self.value
        # Typed comparison only: an evil __eq__ value fabricated
        # a match and True equalled 1 (transform-check-c).
        left_key = transform_key_or_none(field_value)
        right_key = transform_key_or_none(value)
        try:
            if self.operator == "eq":
                return left_key is not None and left_key == right_key
            if self.operator == "ne":
                return left_key is not None and right_key is not None \
                    and left_key != right_key
            if self.operator in ("gt", "ge", "lt", "le"):
                left_num = transform_number_or_none(field_value)
                right_num = transform_number_or_none(value)
                if left_num is None or right_num is None:
                    if type(field_value) is str and type(value) is str:
                        left_num, right_num = field_value, value  # type: ignore[assignment]
                    else:
                        return False
                return {"gt": left_num > right_num,
                        "ge": left_num >= right_num,
                        "lt": left_num < right_num,
                        "le": left_num <= right_num}[self.operator]
            if self.operator == "contains":
                if type(field_value) is str and type(value) is str:
                    return value in field_value
                if type(field_value) in (list, tuple):
                    return right_key is not None and any(
                        transform_key_or_none(item) == right_key
                        for item in field_value)
                return False
            if self.operator in ("in", "not_in"):
                if type(value) not in (list, tuple, set, frozenset) \
                        or left_key is None:
                    return False
                found = any(transform_key_or_none(item) == left_key
                            for item in value)
                return found if self.operator == "in" else not found
            if self.operator == "is_none":
                return field_value is None
            if self.operator == "is_not_none":
                return field_value is not None
            if self.operator == "startswith":
                return type(field_value) is str and type(value) is str \
                    and field_value.startswith(value)
            if self.operator == "endswith":
                return type(field_value) is str and type(value) is str \
                    and field_value.endswith(value)
        except Exception:
            return False
        raise PipelineError(
            "Unknown filter operator", stage_name=self.name)

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Filter records."""
        # Tampered config silently emptied the output
        # (transform-check-c); re-judge before any record.
        if self.predicate is not None:
            if transform_callable_or_none(self.predicate) is None:
                raise PipelineError(
                    "FilterTransform predicate must be callable",
                    stage_name=self.name)
        elif transform_field_or_none(self.field) is None \
                or transform_enum_or_none(self.operator, (
                    "eq", "ne", "gt", "ge", "lt", "le", "contains",
                    "in", "not_in", "is_none", "is_not_none",
                    "startswith", "endswith")) is None:
            raise PipelineError(
                "FilterTransform configuration is not supported",
                stage_name=self.name)
        result: Records = []
        for record in records:
            try:
                if self._evaluate(record):
                    result.append(record)
                else:
                    self._stats.skipped += 1
            except Exception as e:
                self._stats.errors += 1
                self._warn(context, "Filter", e)
        return result


class MapTransform(BaseTransform):
    """Apply a function to each record.

    The mapping function receives a record and should return a
    (possibly modified) record.

    Attributes:
        mapper: Function that transforms a single record.
        add_field: Optional field name to add (with value from value_func).
        value_func: Function to compute the new field value.
    """

    def __init__(
        self,
        mapper: Optional[Callable[[Record], Record]] = None,
        add_field: Optional[str] = None,
        value_func: Optional[Callable[[Record], Any]] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MapTransform", description=description)
        if mapper is not None and transform_callable_or_none(mapper) is None:
            raise ValueError("MapTransform mapper must be callable")
        if value_func is not None and transform_callable_or_none(value_func) is None:
            raise ValueError("MapTransform value_func must be callable")
        if add_field is not None and transform_field_or_none(add_field) is None:
            raise ValueError("MapTransform add_field must be a field name")
        self.mapper = mapper
        self.add_field = transform_field_or_none(add_field) if add_field else None
        self.value_func = value_func

        if mapper is None and (add_field is None or value_func is None):
            raise ValueError(
                "MapTransform requires either mapper or both add_field and value_func"
            )

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Apply mapping to each record."""
        if self.mapper is not None:
            if transform_callable_or_none(self.mapper) is None:
                raise PipelineError(
                    "MapTransform mapper must be callable",
                    stage_name=self.name)
        elif transform_field_or_none(self.add_field) is None \
                or transform_callable_or_none(self.value_func) is None:
            raise PipelineError(
                "MapTransform configuration is not supported",
                stage_name=self.name)
        result: Records = []
        for record in records:
            try:
                if self.mapper:
                    mapped = self.mapper(record)
                    if type(mapped) is not dict:
                        raise TypeError("mapper must return a record")
                    result.append(mapped)
                else:
                    assert self.add_field is not None
                    assert self.value_func is not None
                    computed = self.value_func(record)
                    if not transform_computed_ok(computed):
                        raise TypeError("computed value is not judged")
                    new_record = dict(record)
                    new_record[self.add_field] = computed
                    result.append(new_record)
            except Exception as e:
                self._stats.errors += 1
                self._warn(context, "MapTransform", e)
                result.append(record)  # Pass through unchanged on error
        return result


class ReduceTransform(BaseTransform):
    """Aggregate or group records by a key function.

    When grouping, returns a list of group records, each containing
    the group key and aggregated values.

    Attributes:
        group_by: Field name or function to group by. If None, reduces to a single record.
        aggregations: Dict mapping output field name to (field, agg_func) tuples.
    """

    def __init__(
        self,
        group_by: Optional[Union[str, Callable[[Record], Any]]] = None,
        aggregations: Optional[Dict[str, Tuple[str, Callable[[List[Any]], Any]]]] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "ReduceTransform", description=description)
        if group_by is not None and not callable(group_by) \
                and transform_field_or_none(group_by) is None:
            raise ValueError("ReduceTransform group_by is not supported")
        judged_aggs = transform_aggregations_or_none(aggregations)
        if judged_aggs is None:
            raise ValueError("ReduceTransform aggregations are not supported")
        self.group_by = group_by if callable(group_by) else (
            transform_field_or_none(group_by) if group_by else None)
        group_field = self.group_by if isinstance(
            self.group_by, str) else (
                "group_key" if callable(self.group_by) else None)
        if any(out == "count" or out == group_field
               for out in judged_aggs):
            # Aggregation output overwrote the real count / group
            # field in the result record (stage-check); a
            # callable group_by writes group_key, which the
            # old check never compared (transform-check-d).
            raise ValueError(
                "ReduceTransform aggregation overwrites count/group")
        self.aggregations = judged_aggs

    def _get_group_key(self, record: Record) -> Any:
        """Extract the group key from a record."""
        if self.group_by is None:
            return "__all__"
        if callable(self.group_by):
            return self.group_by(record)
        return record.get(self.group_by)

    def _aggregate(self, values: List[Any],
                   context: Optional[PipelineContext] = None) -> Dict[str, Any]:
        """Compute all aggregations for a list of records."""
        result: Dict[str, Any] = {}
        for out_field, (src_field, agg_func) in self.aggregations.items():
            field_values = [v.get(src_field) for v in values
                            if isinstance(v, dict) and src_field in v]
            try:
                judged_result = transform_agg_result_or_none(
                    agg_func(field_values))
                if judged_result is None:
                    self._stats.errors += 1
                result[out_field] = judged_result
            except Exception as e:
                self._stats.errors += 1
                if context is not None:
                    self._warn(context, "ReduceTransform aggregation", e)
        return result

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Group and aggregate records."""
        # Tampered aggregations overwrote count again
        # (transform-check-c); re-judge the whole config.
        judged_aggs = transform_aggregations_or_none(self.aggregations)
        group_ok = self.group_by is None \
            or transform_callable_or_none(self.group_by) is not None \
            or transform_field_or_none(self.group_by) is not None
        group_field = self.group_by if isinstance(
            self.group_by, str) else (
                "group_key" if callable(self.group_by) else None)
        if judged_aggs is None or not group_ok or any(
                out == "count" or out == group_field
                for out in judged_aggs):
            raise PipelineError(
                "ReduceTransform configuration is not supported",
                stage_name=self.name)
        self.aggregations = judged_aggs
        groups: Dict[Any, List[Record]] = {}

        for record in records:
            try:
                if not isinstance(record, dict):
                    raise TypeError("record must be a mapping")
                judged_key = transform_key_or_none(
                    self._get_group_key(record))
                if judged_key is None:
                    raise TypeError("group key must be a scalar")
                if judged_key not in groups:
                    groups[judged_key] = []
                groups[judged_key].append(record)
            except Exception as e:
                self._stats.errors += 1
                self._warn(context, "ReduceTransform grouping", e)

        result: Records = []
        for judged_key, group_records in groups.items():
            key = judged_key[1]
            agg_values = self._aggregate(group_records, context)
            group_record: Record = {"count": len(group_records)}
            if self.group_by is not None:
                key_field = self.group_by if isinstance(self.group_by, str) else "group_key"
                group_record[key_field] = key
            group_record.update(agg_values)
            result.append(group_record)

        return result


class SortTransform(BaseTransform):
    """Sort records by one or more keys.

    Attributes:
        key: Field name or list of field names to sort by.
        reverse: Whether to sort in descending order.
        key_func: Optional custom key extraction function.
    """

    def __init__(
        self,
        key: Optional[Union[str, List[str]]] = None,
        reverse: bool = False,
        key_func: Optional[Callable[[Record], Any]] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "SortTransform", description=description)
        if key_func is not None and transform_callable_or_none(key_func) is None:
            raise ValueError("SortTransform key_func must be callable")
        if isinstance(key, str):
            if transform_field_or_none(key) is None:
                raise ValueError("SortTransform key must be a field name")
            key = transform_field_or_none(key)
        elif key is not None:
            judged_keys = transform_field_names_or_none(key)
            if not judged_keys:
                raise ValueError("SortTransform key must be field names")
            key = judged_keys
        self.key = key
        self.reverse = transform_flag(reverse)
        self.key_func = key_func

        if key is None and key_func is None:
            raise ValueError("SortTransform requires either key or key_func")

    def _make_key_func(self) -> Callable[[Record], Any]:
        """Create the sort key function (judged typed keys)."""
        if self.key_func:
            key_func = self.key_func

            def judged_func(r: Record) -> Any:
                judged = transform_key_or_none(key_func(r))
                if judged is None:
                    raise PipelineError(
                        "SortTransform key is not a scalar",
                        stage_name=self.name)
                return (judged[0] == "none", judged)

            return judged_func

        assert self.key is not None
        fields = [self.key] if isinstance(self.key, str) else list(self.key)

        def multi_key(r: Record) -> Tuple[Any, ...]:
            parts = []
            for field_name in fields:
                judged = transform_key_or_none(r.get(field_name))
                if judged is None:
                    raise PipelineError(
                        "SortTransform key is not a scalar",
                        stage_name=self.name)
                parts.append((judged[0] == "none", judged))
            return tuple(parts)

        return multi_key

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Sort records."""
        # Tampered/mixed/NaN keys returned the input unsorted
        # as success (transform-check-c); re-judge and fail
        # closed instead. Typed keys order mixed scalars
        # deterministically.
        if self.key_func is not None:
            if transform_callable_or_none(self.key_func) is None:
                raise PipelineError(
                    "SortTransform key_func must be callable",
                    stage_name=self.name)
        elif isinstance(self.key, str):
            if transform_field_or_none(self.key) is None:
                raise PipelineError(
                    "SortTransform key must be a field name",
                    stage_name=self.name)
        elif not transform_field_names_or_none(self.key):
            raise PipelineError(
                "SortTransform key must be field names",
                stage_name=self.name)
        return sorted(records, key=self._make_key_func(),
                      reverse=transform_flag(self.reverse))


class DeduplicateTransform(BaseTransform):
    """Remove duplicate records.

    Attributes:
        key: Field name or list of field names to use for deduplication.
             If None, uses the entire record (hash of all fields).
        keep: Which duplicate to keep ('first' or 'last').
    """

    def __init__(
        self,
        key: Optional[Union[str, List[str]]] = None,
        keep: str = "first",
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "DeduplicateTransform", description=description)
        if isinstance(key, str):
            if transform_field_or_none(key) is None:
                raise ValueError("DeduplicateTransform key must be a field name")
            key = transform_field_or_none(key)
        elif key is not None:
            judged_keys = transform_field_names_or_none(key)
            if not judged_keys:
                raise ValueError("DeduplicateTransform key must be field names")
            key = judged_keys
        judged_keep = transform_enum_or_none(keep, ("first", "last"))
        if judged_keep is None:
            raise ValueError("keep must be 'first' or 'last'")
        self.key = key
        self.keep = judged_keep

    def _dedup_key(self, record: Record) -> Any:
        """Generate a hashable dedup key from a record."""
        if self.key is None:
            items = []
            for field_name in sorted(record, key=str):
                judged = transform_key_or_none(record[field_name])
                if judged is None or transform_field_or_none(field_name) is None:
                    return None
                items.append((field_name, judged))
            return (tuple(items),)
        if isinstance(self.key, str):
            return transform_key_or_none(record.get(self.key))
        return transform_key_or_none(
            tuple(record.get(k) for k in self.key))

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Remove duplicates."""
        if transform_enum_or_none(self.keep, ("first", "last")) is None \
                or (self.key is not None
                    and transform_field_or_none(self.key) is None
                    and not transform_field_names_or_none(self.key)):
            raise PipelineError(
                "DeduplicateTransform configuration is not supported",
                stage_name=self.name)
        seen: Dict[Any, Record] = {}

        for record in records:
            try:
                if not isinstance(record, dict):
                    raise TypeError("record must be a mapping")
                dedup_key = self._dedup_key(record)
                if dedup_key is None:
                    raise TypeError("dedup key must be a scalar")
                if dedup_key in seen:
                    self._stats.skipped += 1
                    if self.keep == "last":
                        seen[dedup_key] = record
                else:
                    seen[dedup_key] = record
            except Exception as e:
                self._stats.errors += 1
                self._warn(context, "DeduplicateTransform", e)

        if self.keep == "first":
            return list(seen.values())
        else:
            # For "last", we need to preserve original order with last occurrences
            last_seen: Dict[Any, int] = {}
            for i, record in enumerate(records):
                if not isinstance(record, dict):
                    continue
                dedup_key = self._dedup_key(record)
                if dedup_key is not None:
                    last_seen[dedup_key] = i

            result: Records = []
            seen_keys: set = set()
            for i, record in enumerate(records):
                if not isinstance(record, dict):
                    continue
                dedup_key = self._dedup_key(record)
                if dedup_key is not None \
                        and last_seen.get(dedup_key) == i \
                        and dedup_key not in seen_keys:
                    result.append(record)
                    seen_keys.add(dedup_key)
            return result


class RenameTransform(BaseTransform):
    """Rename fields in records.

    Attributes:
        mapping: Dict mapping old field names to new field names.
        keep_original: Whether to keep the original fields alongside renamed ones.
    """

    def __init__(
        self,
        mapping: Dict[str, str],
        keep_original: bool = False,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "RenameTransform", description=description)
        judged_mapping = transform_mapping_or_none(mapping)
        if judged_mapping is None or (
                transform_flag(keep_original) and any(
                    dst in judged_mapping and dst != src
                    for src, dst in judged_mapping.items())):
            # keep_original chain/swap overwrote the originals
            # it promised to keep (transform-check-d).
            raise ValueError("RenameTransform mapping is not supported")
        self.mapping = judged_mapping
        self.keep_original = transform_flag(keep_original)

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Rename fields in each record."""
        mapping = transform_mapping_or_none(self.mapping)
        keep_original = transform_flag(self.keep_original)
        if mapping is None or (keep_original and any(
                dst in mapping and dst != src
                for src, dst in mapping.items())):
            raise PipelineError(
                "RenameTransform mapping is not supported",
                stage_name=self.name)
        result: Records = []
        for record in records:
            if not isinstance(record, dict):
                self._stats.errors += 1
                continue
            # Renaming onto an existing unrenamed field silently
            # lost the renamed value (transform-check-c).
            for src, dst in mapping.items():
                if src in record and dst != src and dst in record \
                        and dst not in mapping:
                    raise PipelineError(
                        "RenameTransform target collides with an "
                        "existing field", stage_name=self.name)
            new_record = dict(record) if keep_original else {}
            for key, value in record.items():
                new_key = mapping.get(key, key)
                if keep_original:
                    new_record[new_key] = value
                else:
                    new_record[new_key] = value
            result.append(new_record)
        return result


class TypeCastTransform(BaseTransform):
    """Cast field values to specified types.

    Attributes:
        type_map: Dict mapping field names to target types (int, float, str, bool).
        strict: If True, raise errors on failed casts. If False, skip bad values.
    """

    CAST_FUNCTIONS: Dict[str, Callable[[Any], Any]] = {}  # judged below

    def __init__(
        self,
        type_map: Dict[str, Union[str, type, Callable[[Any], Any]]],
        strict: bool = False,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "TypeCastTransform", description=description)
        judged_map = transform_type_map_or_none(type_map)
        if judged_map is None:
            raise ValueError("TypeCastTransform type_map is not supported")
        self.type_map = judged_map
        self.strict = transform_flag(strict)

    def _cast_value(self, value: Any, target: Union[str, type, Callable[[Any], Any]]) -> Any:
        """Cast a single value to the target type."""
        if value is None:
            return None

        if callable(target) and not isinstance(target, type):
            computed = target(value)
            if not transform_computed_ok(computed):
                raise ValueError("computed value is not judged")
            return computed

        target_str = target.__name__ if isinstance(target, type) else target
        if target_str == "bool":
            judged_bool = transform_bool_or_none(value)
            if judged_bool is None:
                raise ValueError("value is not a boolean")
            return judged_bool
        if target_str == "int":
            if type(value) is int:
                return value
            if type(value) is float:
                number = transform_number_or_none(value)
                if number is None or number != int(number) \
                        or abs(number) > 2 ** 53:
                    raise ValueError("value is not an integer")
                return int(number)
            if type(value) is str and len(value) <= 64:
                # Exponent/underscore text fabricated an
                # imprecise integer (1e30, transform-check-d);
                # only canonical integer text casts, exactly.
                import unicodedata
                text = unicodedata.normalize(
                    "NFKC", value).strip(" \t")
                digits = text[1:] if text[:1] in ("+", "-") \
                    else text
                if digits and digits.isascii() \
                        and digits.isdigit():
                    return int(text)
            raise ValueError("value is not an integer")
        if target_str == "float":
            number = transform_number_or_none(value)
            if number is None:
                raise ValueError("value is not a finite number")
            return number
        if target_str == "str":
            text = transform_scalar_text_or_none(value)
            if text is None:
                raise ValueError("value is not scalar text")
            return text
        if isinstance(target, type):
            return target(value)
        raise ValueError("Unsupported target type")

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Cast field types."""
        judged_map = transform_type_map_or_none(self.type_map)
        if judged_map is None:
            raise PipelineError(
                "TypeCastTransform type_map is not supported",
                stage_name=self.name)
        self.type_map = judged_map
        strict = transform_flag(self.strict)
        result: Records = []
        for record in records:
            if not isinstance(record, dict):
                self._stats.errors += 1
                continue
            new_record = dict(record)
            for field, target_type in self.type_map.items():
                if field in new_record:
                    try:
                        new_record[field] = self._cast_value(new_record[field], target_type)
                    except Exception as e:
                        self._stats.errors += 1
                        if strict:
                            raise PipelineError(
                                f"Type cast failed for field '{field}'",
                                stage_name=self.name,
                            ) from None
                        self._warn(
                            context,
                            f"TypeCastTransform field '{field}'", e)
            result.append(new_record)
        return result


class NormalizeTransform(BaseTransform):
    """Normalize numeric field values to a 0-1 range.

    Uses min-max normalization: normalized = (value - min) / (max - min)

    Attributes:
        fields: List of field names to normalize, or dict of field -> (min, max).
        min_max: Optional dict of field -> (min_val, max_val). If None, computed from data.
    """

    def __init__(
        self,
        fields: Union[List[str], Dict[str, Tuple[float, float]]],
        min_max: Optional[Dict[str, Tuple[float, float]]] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "NormalizeTransform", description=description)
        judged = transform_normalize_fields_or_none(fields, min_max)
        if judged is None:
            raise ValueError("NormalizeTransform fields are not supported")
        self.fields, self.min_max = judged

    def _compute_min_max(self, records: Records, field: str) -> Tuple[float, float]:
        """Compute min and max values for a field."""
        values = [
            number for r in records if isinstance(r, dict)
            and field in r
            for number in [transform_number_or_none(r[field])]
            if number is not None
        ]
        if not values:
            return (0.0, 1.0)
        return (min(values), max(values))

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Normalize specified fields."""
        judged = transform_normalize_fields_or_none(
            self.fields, self.min_max)
        if judged is None:
            raise PipelineError(
                "NormalizeTransform fields are not supported",
                stage_name=self.name)
        self.fields, self.min_max = judged
        result: Records = []

        # Determine which fields and their ranges
        if isinstance(self.fields, dict):
            field_ranges = dict(self.fields)
        else:
            field_ranges = {}
            for f in self.fields:
                if self.min_max and f in self.min_max:
                    field_ranges[f] = self.min_max[f]
                else:
                    field_ranges[f] = self._compute_min_max(records, f)

        for record in records:
            if not isinstance(record, dict):
                self._stats.errors += 1
                continue
            new_record = dict(record)
            for field, (min_val, max_val) in field_ranges.items():
                if field in new_record and new_record[field] is not None:
                    val = transform_number_or_none(new_record[field])
                    if val is None:
                        self._stats.errors += 1
                        continue
                    if max_val == min_val:
                        new_record[f"{field}_norm"] = 0.0
                    else:
                        new_record[f"{field}_norm"] = \
                            (val - min_val) / (max_val - min_val)
            result.append(new_record)

        return result


class SplitTransform(BaseTransform):
    """Split a field value into multiple new fields.

    Attributes:
        source_field: Name of the field to split.
        target_fields: List of names for the resulting fields.
        delimiter: Delimiter string to split on.
        maxsplit: Maximum number of splits.
        keep_source: Whether to keep the original source field.
    """

    def __init__(
        self,
        source_field: str,
        target_fields: List[str],
        delimiter: str = ",",
        maxsplit: int = -1,
        keep_source: bool = False,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "SplitTransform", description=description)
        judged_source = transform_field_or_none(source_field)
        judged_targets = transform_field_names_or_none(target_fields)
        if judged_source is None or not judged_targets \
                or judged_source in judged_targets \
                or type(target_fields) in (list, tuple) \
                and len(judged_targets) != len(target_fields):
            # A target equal to the source was written then
            # deleted with the source field (stage-check);
            # duplicate targets silently shrank the field list
            # (transform-check-d).
            raise ValueError("SplitTransform fields are not supported")
        if type(delimiter) is not str or not delimiter \
                or len(delimiter) > 32:
            raise ValueError("SplitTransform delimiter is not supported")
        if type(maxsplit) is not int \
                or not -1 <= maxsplit <= 10000:
            raise ValueError("SplitTransform maxsplit is not supported")
        self.source_field = judged_source
        self.target_fields = judged_targets
        self.delimiter = delimiter
        self.maxsplit = maxsplit
        self.keep_source = transform_flag(keep_source)

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Split fields in each record."""
        judged_source = transform_field_or_none(self.source_field)
        judged_targets = transform_field_names_or_none(self.target_fields)
        if judged_source is None or not judged_targets \
                or judged_source in judged_targets \
                or type(self.target_fields) in (list, tuple) \
                and len(judged_targets) != len(self.target_fields):
            raise PipelineError(
                "SplitTransform fields are not supported",
                stage_name=self.name)
        self.source_field = judged_source
        self.target_fields = judged_targets
        if type(self.delimiter) is not str or not self.delimiter \
                or len(self.delimiter) > 32 \
                or type(self.maxsplit) is not int \
                or not -1 <= self.maxsplit <= 10000:
            raise PipelineError(
                "SplitTransform delimiter/maxsplit is not supported",
                stage_name=self.name)
        keep_source = transform_flag(self.keep_source)
        result: Records = []
        for record in records:
            if not isinstance(record, dict):
                self._stats.errors += 1
                continue
            new_record = dict(record)
            source_value = new_record.get(self.source_field, "")

            if source_value is None:
                parts = []
            elif type(source_value) is str:
                # Bounded split: materializing every part of a
                # huge source for two targets wasted memory
                # (transform-check-d). Segment boundaries for
                # the wanted targets are exact.
                parts = []
                start = 0
                splits = 0
                while len(parts) < len(self.target_fields):
                    if 0 <= self.maxsplit <= splits:
                        break
                    idx = source_value.find(
                        self.delimiter, start)
                    if idx < 0:
                        break
                    parts.append(source_value[start:idx])
                    start = idx + len(self.delimiter)
                    splits += 1
                if len(parts) < len(self.target_fields):
                    parts.append(source_value[start:])
            else:
                text = transform_scalar_text_or_none(source_value)
                parts = [text] if text is not None else []

            for i, target in enumerate(self.target_fields):
                new_record[target] = parts[i] if i < len(parts) else None

            if not keep_source and self.source_field in new_record:
                del new_record[self.source_field]

            result.append(new_record)

        return result


class JoinTransform(BaseTransform):
    """Join two datasets on a common key.

    Works with the DAG pipeline pattern where two branches merge.
    The input should be a dict with keys 'left' and 'right' (or the
    two predecessor node IDs).

    Attributes:
        left_key: Field name for the left side join key.
        right_key: Field name for the right side join key.
        join_type: Type of join ('inner', 'left', 'right', 'outer').
        left_label: Label for the left dataset (default 'left').
        right_label: Label for the right dataset (default 'right').
    """

    def __init__(
        self,
        left_key: str,
        right_key: Optional[str] = None,
        join_type: str = "inner",
        left_label: str = "left",
        right_label: str = "right",
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "JoinTransform", description=description)
        judged_left = transform_field_or_none(left_key)
        judged_right = transform_field_or_none(right_key) \
            if right_key is not None else judged_left
        judged_type = transform_enum_or_none(
            join_type, ("inner", "left", "right", "outer"))
        judged_left_label = transform_field_or_none(left_label)
        judged_right_label = transform_field_or_none(right_label)
        if judged_left is None or judged_right is None \
                or judged_type is None or judged_left_label is None \
                or judged_right_label is None \
                or judged_left_label == judged_right_label:
            # Equal labels prefixed both sides onto the same
            # keys and the right value overwrote the left
            # (stage-check).
            raise ValueError("JoinTransform configuration is not supported")
        self.left_key = judged_left
        self.right_key = judged_right
        self.join_type = judged_type
        self.left_label = judged_left_label
        self.right_label = judged_right_label

    def process(self, data: Any, context: PipelineContext) -> Records:
        """Join two datasets.

        Args:
            data: Dict with two keys (the two predecessor outputs), each a list of records.
            context: Pipeline context.

        Returns:
            Joined list of records.
        """
        self._stats = TransformStats()

        if not isinstance(data, dict) or len(data) != 2:
            # Extra datasets were silently dropped (stage-check).
            raise PipelineError(
                "JoinTransform requires two input datasets (dict with 2 keys)",
                stage_name=self.name,
            )
        if transform_enum_or_none(
                self.join_type,
                ("inner", "left", "right", "outer")) is None \
                or transform_field_or_none(self.left_key) is None \
                or transform_field_or_none(self.right_key) is None \
                or transform_field_or_none(self.left_label) is None \
                or transform_field_or_none(self.right_label) is None \
                or self.left_label == self.right_label:
            raise PipelineError(
                "JoinTransform configuration is not supported",
                stage_name=self.name)

        keys = list(data.keys())
        left_records = transform_records_or_none(data[keys[0]])
        right_records = transform_records_or_none(data[keys[1]])
        if left_records is None or right_records is None:
            raise PipelineError(
                "JoinTransform inputs must be lists of records",
                stage_name=self.name,
            )

        self._stats.input_count = len(left_records) + len(right_records)
        result = self._join(left_records, right_records, context)
        self._stats.output_count = len(result)
        context.set_variable(f"{self.name}_stats", self._stats)
        return result

    def _join(self, left: Records, right: Records, context: PipelineContext) -> Records:
        """Perform the actual join."""
        # Build index on right side
        right_index: Dict[Any, List[Record]] = {}
        for r in right:
            if not isinstance(r, dict):
                self._stats.errors += 1
                continue
            key = transform_key_or_none(r.get(self.right_key))
            if key is None:
                self._stats.errors += 1
                continue
            if key[0] == "none":
                # Missing join keys matched each other and
                # fabricated joined records (transform-check-c).
                continue
            if key not in right_index:
                right_index[key] = []
            right_index[key].append(r)

        result: Records = []
        matched_right_keys: set = set()
        # Outer-fill field unions were recomputed per unmatched
        # record (quadratic, transform-check-d).
        right_fields = set().union(
            *(r.keys() for r in right
              if isinstance(r, dict))) if right else set()
        left_fields = set().union(
            *(r.keys() for r in left
              if isinstance(r, dict))) if left else set()

        for left_rec in left:
            if not isinstance(left_rec, dict):
                self._stats.errors += 1
                continue
            key = transform_key_or_none(left_rec.get(self.left_key))
            if key is None:
                self._stats.errors += 1
                continue
            matches = [] if key[0] == "none" \
                else right_index.get(key, [])

            if matches:
                matched_right_keys.add(key)
                for right_rec in matches:
                    merged = {}
                    # Prefix left fields; a prefixed name
                    # colliding with an existing field silently
                    # overwrote it (transform-check-d).
                    for k, v in left_rec.items():
                        merged_key = f"{self.left_label}_{k}" \
                            if k in right_rec else k
                        if merged_key in merged:
                            raise PipelineError(
                                "JoinTransform field collision",
                                stage_name=self.name)
                        merged[merged_key] = v
                    # Add right fields
                    for k, v in right_rec.items():
                        merged_key = f"{self.right_label}_{k}" \
                            if k in left_rec else k
                        if merged_key in merged:
                            raise PipelineError(
                                "JoinTransform field collision",
                                stage_name=self.name)
                        merged[merged_key] = v
                    if len(result) >= TRANSFORM_JOIN_CAP:
                        # Same-key join exploded unbounded
                        # (stage-check).
                        raise PipelineError(
                            "JoinTransform result exceeds cap",
                            stage_name=self.name)
                    result.append(merged)
            elif self.join_type in ("left", "outer"):
                # Left join: include left record with null right fields
                merged = dict(left_rec)
                for k in right_fields:
                    if k not in merged:
                        merged[k] = None
                if len(result) >= TRANSFORM_JOIN_CAP:
                    # Same-key join exploded unbounded
                    # (stage-check).
                    raise PipelineError(
                        "JoinTransform result exceeds cap",
                        stage_name=self.name)
                result.append(merged)

        # Right/outer join: include unmatched right records
        if self.join_type in ("right", "outer"):
            for r in right:
                if not isinstance(r, dict):
                    continue
                key = transform_key_or_none(r.get(self.right_key))
                if key is not None and key not in matched_right_keys:
                    merged = dict(r)
                    for k in left_fields:
                        if k not in merged:
                            merged[k] = None
                    if len(result) >= TRANSFORM_JOIN_CAP:
                        # Same-key join exploded unbounded
                        # (stage-check).
                        raise PipelineError(
                            "JoinTransform result exceeds cap",
                            stage_name=self.name)
                    result.append(merged)

        return result

    def transform(self, records: Records, context: PipelineContext) -> Records:
        """Not used for JoinTransform (uses process instead)."""
        return records
