"""
Data aggregation stages for Jarvis AI OS pipelines.

Provides various aggregation stages that compute summary statistics
and grouped aggregations over record sets.

Aggregators:
    - SumAggregator: Compute sum of numeric fields
    - AverageAggregator: Compute average of numeric fields
    - CountAggregator: Count records (optionally by group)
    - MinMaxAggregator: Compute min and max values
    - GroupByAggregator: Generic group-by with multiple aggregations
    - PercentileAggregator: Compute percentiles
    - MovingAverageAggregator: Rolling/moving average
    - WindowedAggregator: Tumbling/sliding window aggregation
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple, Union

from src.common.aggregation_value import (
    aggregation_aggregations_or_none,
    aggregation_avg_or_none,
    aggregation_enum_or_none,
    aggregation_field_or_none,
    aggregation_key_or_none,
    aggregation_names_collide,
    aggregation_number_or_none,
    aggregation_optional_field_or_none,
    aggregation_percentiles_or_none,
    aggregation_positive_int_or_none,
    aggregation_record_copy,
    aggregation_records_or_none,
    aggregation_result_or_none,
    aggregation_sum_or_none,
)
from src.common.chunking import chunked_batches
from src.common.percentile import percentile
from src.common.windowing import sliding_windows

from .base import PipelineContext, PipelineError, PipelineStage

logger = logging.getLogger(__name__)

Record = Dict[str, Any]
Records = List[Record]


def _require_field(value: Any, stage: str) -> str:
    judged = aggregation_field_or_none(value)
    if judged is None:
        raise PipelineError("Invalid field name", stage_name=stage)
    return judged


def _optional_field(value: Any, stage: str) -> Optional[str]:
    judged = aggregation_optional_field_or_none(value)
    if judged == "":
        raise PipelineError("Invalid field name", stage_name=stage)
    return judged


def _grouped_values(records: Records, group_by: str,
                    field: str) -> List[Tuple[Any, List[float]]]:
    # Typed group identity (aggregate-check-d): shadow text
    # spellings are one group, True/1/1.0 stay distinct.
    groups: Dict[Tuple[Any, ...], Tuple[Any, List[float]]] = {}
    for record in records:
        judged = aggregation_key_or_none(record.get(group_by))
        number = aggregation_number_or_none(record.get(field))
        if judged is None or number is None:
            continue
        display, identity = judged
        groups.setdefault(identity, (display, []))[1].append(number)
    return list(groups.values())


@dataclass
class AggregationResult:
    """Result of an aggregation operation.

    Attributes:
        field: Name of the aggregated field.
        value: The computed aggregate value.
        count: Number of records used in the computation.
        aggregation: Name of the aggregation function.
    """

    field: str
    value: Any
    count: int
    aggregation: str


class BaseAggregator(PipelineStage[Records, Records]):
    """Base class for all aggregation stages.

    Aggregators take a list of records and produce one or more
    summary records.
    """

    def __init__(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name, description=description)
        self._results: List[AggregationResult] = []

    @property
    def results(self) -> List[AggregationResult]:
        """Aggregation results from the last run."""
        return self._results

    def process(self, data: Records, context: PipelineContext) -> Records:
        """Aggregate input records.

        Args:
            data: Input records.
            context: Pipeline context.

        Returns:
            Aggregated result records.
        """
        self._results = []
        records = aggregation_records_or_none(data)
        if records is None:
            raise PipelineError(
                "Aggregation input must be a list of records",
                stage_name=self.name)
        result = self.aggregate(records, context)
        context.set_variable(f"{self.name}_results", self._results)
        return result

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Core aggregation logic. Override in subclasses.

        Args:
            records: Input records.
            context: Pipeline context.

        Returns:
            Aggregated records.
        """
        raise NotImplementedError

    def _extract_numeric_values(self, records: Records, field: str) -> List[float]:
        """Extract numeric values from a field, skipping non-numeric entries.

        Args:
            records: List of records.
            field: Field name to extract.

        Returns:
            List of float values.
        """
        values: List[float] = []
        for record in records:
            number = aggregation_number_or_none(record.get(field))
            if number is not None:
                values.append(number)
        return values


class _FieldAggregator(BaseAggregator):
    """field/group_by/output_field 初始化唯一判定（backend-five24）。

    Sum/Average 此前逐字复制 __init__，差异仅默认名与输出后缀
    （类属性绑定）。
    """

    _default_name = ""
    _output_suffix = ""

    def __init__(
        self,
        field: str,
        group_by: Optional[str] = None,
        output_field: Optional[str] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or self._default_name, description=description)
        self.field = _require_field(field, self._default_name)
        self.group_by = _optional_field(group_by, self._default_name)
        judged_output = _optional_field(output_field, self._default_name)
        self.output_field = judged_output or \
            f"{self.field}_{self._output_suffix}"
        if aggregation_names_collide(
                self.output_field, "count", self.group_by):
            raise PipelineError(
                "Output field collides with result keys",
                stage_name=self._default_name)

    def _rejudge(self) -> None:
        """Tampered field/group/output state re-judges at run
        time (aggregate-check-d), never rides the stage."""
        field = aggregation_field_or_none(self.field)
        group_by = aggregation_optional_field_or_none(self.group_by)
        output = aggregation_optional_field_or_none(self.output_field)
        if field is None or group_by == "" or output == "":
            raise PipelineError(
                "Invalid field name", stage_name=self._default_name)
        self.field, self.group_by = field, group_by
        self.output_field = output or \
            f"{self.field}_{self._output_suffix}"
        if aggregation_names_collide(
                self.output_field, "count", self.group_by):
            raise PipelineError(
                "Output field collides with result keys",
                stage_name=self._default_name)


class SumAggregator(_FieldAggregator):
    """Compute the sum of numeric fields.

    Attributes:
        field: Field name to sum.
        group_by: Optional field to group by before summing.
        output_field: Name of the output field (default: '{field}_sum').
    """

    _default_name = "SumAggregator"
    _output_suffix = "sum"

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute sum of the field."""
        self._rejudge()
        if self.group_by:
            return self._grouped_sum(records)
        else:
            values = self._extract_numeric_values(records, self.field)
            total = aggregation_sum_or_none(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=total,
                    count=len(values),
                    aggregation="sum",
                )
            )
            return [{self.output_field: total, "count": len(values)}]

    def _grouped_sum(self, records: Records) -> Records:
        """Compute sum grouped by a field."""
        groups = _grouped_values(records, self.group_by, self.field)

        result: Records = []
        for key, values in groups:
            total = aggregation_sum_or_none(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=total,
                    count=len(values),
                    aggregation="sum",
                )
            )
            result.append(
                {
                    self.group_by: key,
                    self.output_field: total,
                    "count": len(values),
                }
            )
        return result


class AverageAggregator(_FieldAggregator):
    """Compute the average (mean) of numeric fields.

    Attributes:
        field: Field name to average.
        group_by: Optional field to group by.
        output_field: Name of the output field (default: '{field}_avg').
    """

    _default_name = "AverageAggregator"
    _output_suffix = "avg"

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute average of the field."""
        self._rejudge()
        if self.group_by:
            return self._grouped_avg(records)
        else:
            values = self._extract_numeric_values(records, self.field)
            avg = aggregation_avg_or_none(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=avg,
                    count=len(values),
                    aggregation="average",
                )
            )
            return [{self.output_field: avg, "count": len(values)}]

    def _grouped_avg(self, records: Records) -> Records:
        """Compute average grouped by a field."""
        groups = _grouped_values(records, self.group_by, self.field)

        result: Records = []
        for key, values in groups:
            avg = aggregation_avg_or_none(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=avg,
                    count=len(values),
                    aggregation="average",
                )
            )
            result.append(
                {
                    self.group_by: key,
                    self.output_field: avg,
                    "count": len(values),
                }
            )
        return result


class CountAggregator(BaseAggregator):
    """Count records, optionally grouped by a field.

    Attributes:
        group_by: Optional field to group by before counting.
        output_field: Name of the output count field.
    """

    def __init__(
        self,
        group_by: Optional[str] = None,
        output_field: str = "count",
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "CountAggregator", description=description)
        self.group_by = _optional_field(group_by, "CountAggregator")
        self.output_field = _require_field(output_field, "CountAggregator")
        if aggregation_names_collide(
                self.output_field, self.group_by):
            raise PipelineError(
                "Output field collides with result keys",
                stage_name="CountAggregator")

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Count records."""
        group_by = aggregation_optional_field_or_none(self.group_by)
        output = aggregation_field_or_none(self.output_field)
        if group_by == "" or output is None or \
                aggregation_names_collide(output, group_by):
            raise PipelineError(
                "Invalid field name", stage_name="CountAggregator")
        self.group_by, self.output_field = group_by, output
        if self.group_by:
            groups: Dict[Tuple[Any, ...], Tuple[Any, int]] = {}
            for record in records:
                judged = aggregation_key_or_none(record.get(self.group_by))
                if judged is None:
                    continue
                display, identity = judged
                entry = groups.get(identity, (display, 0))
                groups[identity] = (display, entry[1] + 1)

            result: Records = []
            for key, count in groups.values():
                self._results.append(
                    AggregationResult(
                        field=self.group_by or "records",
                        value=count,
                        count=count,
                        aggregation="count",
                    )
                )
                result.append({self.group_by: key, self.output_field: count})
            return result
        else:
            count = len(records)
            self._results.append(
                AggregationResult(
                    field="records",
                    value=count,
                    count=count,
                    aggregation="count",
                )
            )
            return [{self.output_field: count}]


class MinMaxAggregator(BaseAggregator):
    """Compute minimum and maximum values of numeric fields.

    Attributes:
        field: Field name to compute min/max for.
        group_by: Optional field to group by.
    """

    def __init__(
        self,
        field: str,
        group_by: Optional[str] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MinMaxAggregator", description=description)
        self.field = _require_field(field, "MinMaxAggregator")
        self.group_by = _optional_field(group_by, "MinMaxAggregator")
        if aggregation_names_collide(
                self.group_by, f"{self.field}_min",
                f"{self.field}_max", "count"):
            raise PipelineError(
                "Group field collides with result keys",
                stage_name="MinMaxAggregator")

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute min and max of the field."""
        field = aggregation_field_or_none(self.field)
        group_by = aggregation_optional_field_or_none(self.group_by)
        if field is None or group_by == "" or \
                aggregation_names_collide(
                    group_by, f"{field}_min", f"{field}_max",
                    "count"):
            raise PipelineError(
                "Invalid field name", stage_name="MinMaxAggregator")
        self.field, self.group_by = field, group_by
        if self.group_by:
            return self._grouped_minmax(records)
        else:
            values = self._extract_numeric_values(records, self.field)
            if not values:
                return [{f"{self.field}_min": None, f"{self.field}_max": None, "count": 0}]

            min_val = min(values)
            max_val = max(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=min_val,
                    count=len(values),
                    aggregation="min",
                )
            )
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=max_val,
                    count=len(values),
                    aggregation="max",
                )
            )
            return [
                {
                    f"{self.field}_min": min_val,
                    f"{self.field}_max": max_val,
                    "count": len(values),
                }
            ]

    def _grouped_minmax(self, records: Records) -> Records:
        """Compute min/max grouped by a field."""
        groups = _grouped_values(records, self.group_by, self.field)

        result: Records = []
        for key, values in groups:
            if not values:
                continue
            min_val = min(values)
            max_val = max(values)
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=min_val,
                    count=len(values),
                    aggregation="min",
                )
            )
            self._results.append(
                AggregationResult(
                    field=self.field,
                    value=max_val,
                    count=len(values),
                    aggregation="max",
                )
            )
            result.append(
                {
                    self.group_by: key,
                    f"{self.field}_min": min_val,
                    f"{self.field}_max": max_val,
                    "count": len(values),
                }
            )
        return result


class GroupByAggregator(BaseAggregator):
    """Group records by a key and compute multiple aggregations per group.

    Attributes:
        group_by: Field name or function to group by.
        aggregations: Dict mapping output field name to (field, agg_func).
            Supported agg_func names: 'sum', 'avg', 'count', 'min', 'max', 'median'.
    """

    BUILTIN_AGGREGATIONS: Dict[str, Callable[[List[float]], float]] = {
        "sum": aggregation_sum_or_none,
        "avg": aggregation_avg_or_none,
        "min": lambda v: min(v) if v else None,
        "max": lambda v: max(v) if v else None,
        "count": len,
        "median": lambda v: sorted(v)[len(v) // 2] if v else None,
    }

    def __init__(
        self,
        group_by: Union[str, Callable[[Record], Any]],
        aggregations: Dict[str, Tuple[str, Union[str, Callable[[List[float]], Any]]]],
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "GroupByAggregator", description=description)
        if callable(group_by):
            self.group_by = group_by
        else:
            self.group_by = _require_field(group_by, "GroupByAggregator")
        judged = aggregation_aggregations_or_none(aggregations)
        if judged is None or aggregation_names_collide(
                "count",
                group_by if isinstance(group_by, str)
                else "group_key", *judged):
            raise PipelineError(
                "Invalid aggregations", stage_name="GroupByAggregator")
        self.aggregations = judged

    def _get_group_key(self, record: Record) -> Any:
        """Extract the group key from a record."""
        if callable(self.group_by):
            return self.group_by(record)
        return record.get(self.group_by)

    def _resolve_agg_func(
        self, func_spec: Union[str, Callable[[List[float]], Any]]
    ) -> Callable[[List[float]], Any]:
        """Resolve an aggregation function from spec."""
        if callable(func_spec):
            return func_spec
        if isinstance(func_spec, str):
            func = self.BUILTIN_AGGREGATIONS.get(func_spec)
            if func is None:
                raise PipelineError(
                    "Unknown aggregation function",
                    stage_name=self.name,
                )
            return func
        raise PipelineError(
            "Invalid aggregation function spec",
            stage_name=self.name,
        )

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Group and aggregate records."""
        if not callable(self.group_by):
            judged_field = aggregation_field_or_none(self.group_by)
            if judged_field is None:
                raise PipelineError(
                    "Invalid field name",
                    stage_name="GroupByAggregator")
            self.group_by = judged_field
        judged_aggs = aggregation_aggregations_or_none(
            self.aggregations)
        if judged_aggs is None or aggregation_names_collide(
                "count",
                self.group_by if isinstance(self.group_by, str)
                else "group_key", *judged_aggs):
            raise PipelineError(
                "Invalid aggregations", stage_name="GroupByAggregator")
        self.aggregations = judged_aggs
        groups: Dict[Tuple[Any, ...], Tuple[Any, Records]] = {}

        for record in records:
            try:
                raw_key = self._get_group_key(record)
            except Exception:  # noqa: BLE001 - key func is user code
                continue
            judged = aggregation_key_or_none(raw_key)
            if judged is None:
                continue
            display, identity = judged
            groups.setdefault(identity, (display, []))[1].append(record)

        result: Records = []
        for key, group_records in groups.values():
            group_result: Record = {}

            key_field = self.group_by if isinstance(self.group_by, str) else "group_key"
            group_result[key_field] = key
            group_result["count"] = len(group_records)

            for out_field, (src_field, agg_spec) in self.aggregations.items():
                values = self._extract_numeric_values(group_records, src_field)
                agg_func = self._resolve_agg_func(agg_spec)
                try:
                    raw_result = agg_func(values)
                except Exception as e:  # noqa: BLE001 - agg is user code
                    group_result[out_field] = None
                    context.add_warning(
                        "GroupByAggregator: "
                        f"{out_field} aggregation failed: "
                        f"{type(e).__name__}"
                    )
                else:
                    # Callable results judge too: secret /
                    # container / inf never rides output.
                    ok, judged_result = aggregation_result_or_none(
                        raw_result)
                    group_result[out_field] = \
                        judged_result if ok else None
                    if not ok:
                        context.add_warning(
                            "GroupByAggregator: "
                            f"{out_field} aggregation result "
                            "refused")

                self._results.append(
                    AggregationResult(
                        field=src_field,
                        value=group_result[out_field],
                        count=len(values),
                        aggregation=out_field,
                    )
                )

            result.append(group_result)

        return result


class PercentileAggregator(BaseAggregator):
    """Compute percentiles of numeric fields.

    Uses the nearest-rank method for percentile calculation.

    Attributes:
        field: Field name to compute percentiles for.
        percentiles: List of percentiles to compute (e.g., [25, 50, 75, 90, 95, 99]).
        group_by: Optional field to group by.
    """

    def __init__(
        self,
        field: str,
        percentiles: List[float] = None,
        group_by: Optional[str] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "PercentileAggregator", description=description)
        self.field = _require_field(field, "PercentileAggregator")
        if percentiles is None:
            self.percentiles = [25, 50, 75, 90, 95, 99]
        else:
            judged = aggregation_percentiles_or_none(percentiles)
            if judged is None:
                raise PipelineError(
                    "Invalid percentiles",
                    stage_name="PercentileAggregator")
            self.percentiles = judged
        self.group_by = _optional_field(group_by, "PercentileAggregator")
        if aggregation_names_collide(
                self.group_by, "count",
                *[f"p{p}" for p in self.percentiles]):
            raise PipelineError(
                "Group field collides with result keys",
                stage_name="PercentileAggregator")

    # 百分位归 src.common.percentile 单出口（numpy inverted_cdf
    # nearest-rank，与旧 ceil 取秩逐值等价；空集回 0.0，非法
    # 百分位 typed error 不再静默钳制）。

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute percentiles."""
        field = aggregation_field_or_none(self.field)
        group_by = aggregation_optional_field_or_none(self.group_by)
        percentiles = aggregation_percentiles_or_none(self.percentiles)
        if field is None or group_by == "" or percentiles is None \
                or aggregation_names_collide(
                    group_by, "count",
                    *[f"p{p}" for p in percentiles]):
            raise PipelineError(
                "Invalid percentiles",
                stage_name="PercentileAggregator")
        self.field, self.group_by = field, group_by
        self.percentiles = percentiles
        if self.group_by:
            return self._grouped_percentiles(records)
        else:
            values = self._extract_numeric_values(records, self.field)
            result: Record = {"count": len(values)}
            for p in self.percentiles:
                val = percentile(values, p, method="inverted_cdf")
                result[f"p{p}"] = val
                self._results.append(
                    AggregationResult(
                        field=self.field,
                        value=val,
                        count=len(values),
                        aggregation=f"p{p}",
                    )
                )
            return [result]

    def _grouped_percentiles(self, records: Records) -> Records:
        """Compute percentiles grouped by a field."""
        groups = _grouped_values(records, self.group_by, self.field)

        result: Records = []
        for key, values in groups:
            group_result: Record = {
                self.group_by: key,
                "count": len(values),
            }
            for p in self.percentiles:
                val = percentile(values, p, method="inverted_cdf")
                group_result[f"p{p}"] = val
                self._results.append(
                    AggregationResult(
                        field=self.field,
                        value=val,
                        count=len(values),
                        aggregation=f"p{p}",
                    )
                )
            result.append(group_result)
        return result


class MovingAverageAggregator(BaseAggregator):
    """Compute a moving (rolling) average over a series of records.

    Preserves the input records but adds a moving average field.

    Attributes:
        field: Field name to compute the moving average for.
        window_size: Size of the moving window.
        output_field: Name of the output field.
        min_periods: Minimum number of observations required (default: window_size).
    """

    def __init__(
        self,
        field: str,
        window_size: int = 10,
        output_field: Optional[str] = None,
        min_periods: Optional[int] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MovingAverageAggregator", description=description)
        self.field = _require_field(field, "MovingAverageAggregator")
        judged_window = aggregation_positive_int_or_none(window_size)
        if judged_window is None:
            raise PipelineError(
                "Invalid window size",
                stage_name="MovingAverageAggregator")
        self.window_size = judged_window
        judged_output = _optional_field(
            output_field, "MovingAverageAggregator")
        self.output_field = judged_output or \
            f"{self.field}_ma{self.window_size}"
        if aggregation_names_collide(
                self.output_field, self.field):
            raise PipelineError(
                "Output field collides with source field",
                stage_name="MovingAverageAggregator")
        if min_periods is None:
            self.min_periods = self.window_size
        else:
            judged_min = aggregation_positive_int_or_none(min_periods)
            if judged_min is None:
                raise PipelineError(
                    "Invalid min_periods",
                    stage_name="MovingAverageAggregator")
            self.min_periods = judged_min

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute moving average for each record."""
        field = aggregation_field_or_none(self.field)
        window_size = aggregation_positive_int_or_none(
            self.window_size)
        min_periods = aggregation_positive_int_or_none(
            self.min_periods)
        output = aggregation_optional_field_or_none(
            self.output_field)
        if field is None or window_size is None \
                or min_periods is None or output == "" \
                or aggregation_names_collide(
                    output or f"{field}_ma{window_size}",
                    field):
            raise PipelineError(
                "Invalid window size",
                stage_name="MovingAverageAggregator")
        self.field, self.window_size = field, window_size
        self.min_periods = min_periods
        self.output_field = output or \
            f"{self.field}_ma{self.window_size}"
        window: Deque[float] = deque(maxlen=self.window_size)
        result: Records = []

        for record in records:
            new_record = aggregation_record_copy(record)
            number = aggregation_number_or_none(record.get(self.field))
            if number is not None:
                window.append(number)

            if len(window) >= self.min_periods:
                avg = aggregation_avg_or_none(list(window))
                new_record[self.output_field] = avg
            else:
                new_record[self.output_field] = None

            result.append(new_record)

        self._results.append(
            AggregationResult(
                field=self.field,
                value=None,
                count=len(records),
                aggregation=f"moving_average_{self.window_size}",
            )
        )

        return result


class WindowedAggregator(BaseAggregator):
    """Aggregate records over time or sequence windows.

    Supports tumbling windows (non-overlapping) and sliding windows (overlapping).

    Attributes:
        field: Field name to aggregate.
        window_type: 'tumbling' or 'sliding'.
        window_size: Number of records per window.
        slide: Slide interval (for sliding windows, defaults to 1).
        agg_func: Aggregation function name ('sum', 'avg', 'min', 'max', 'count').
        key_field: Optional field to use for window key (e.g., timestamp).
    """

    def __init__(
        self,
        field: str,
        window_type: str = "tumbling",
        window_size: int = 10,
        slide: Optional[int] = None,
        agg_func: str = "avg",
        key_field: Optional[str] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "WindowedAggregator", description=description)
        self.field = _require_field(field, "WindowedAggregator")
        judged_type = aggregation_enum_or_none(
            window_type, ("tumbling", "sliding"))
        if judged_type is None:
            raise PipelineError(
                "Unknown window type", stage_name="WindowedAggregator")
        self.window_type = judged_type
        judged_size = aggregation_positive_int_or_none(window_size)
        if judged_size is None:
            raise PipelineError(
                "Invalid window size", stage_name="WindowedAggregator")
        self.window_size = judged_size
        # 显式 slide=0/False 保留原值交滑动窗口权威 fail-closed，
        # 不再被 or 静默改写成默认值。
        if slide is None:
            self.slide = self.window_size \
                if self.window_type == "tumbling" else 1
        else:
            judged_slide = aggregation_positive_int_or_none(slide)
            if judged_slide is None:
                raise PipelineError(
                    "Invalid slide", stage_name="WindowedAggregator")
            self.slide = judged_slide
        judged_agg = aggregation_enum_or_none(
            agg_func, ("sum", "avg", "min", "max", "count"))
        if judged_agg is None:
            raise PipelineError(
                "Unknown aggregation function",
                stage_name="WindowedAggregator")
        self.agg_func_name = judged_agg
        self.key_field = _optional_field(key_field, "WindowedAggregator")

        agg_map = {
            "sum": aggregation_sum_or_none,
            "avg": aggregation_avg_or_none,
            "min": lambda v: min(v) if v else None,
            "max": lambda v: max(v) if v else None,
            "count": len,
        }
        self._agg_func = agg_map[self.agg_func_name]

    def aggregate(self, records: Records, context: PipelineContext) -> Records:
        """Compute windowed aggregations."""
        field = aggregation_field_or_none(self.field)
        window_type = aggregation_enum_or_none(
            self.window_type, ("tumbling", "sliding"))
        window_size = aggregation_positive_int_or_none(
            self.window_size)
        slide = aggregation_positive_int_or_none(self.slide)
        agg_name = aggregation_enum_or_none(
            self.agg_func_name, ("sum", "avg", "min", "max", "count"))
        key_field = aggregation_optional_field_or_none(self.key_field)
        if field is None or window_type is None \
                or window_size is None or slide is None \
                or agg_name is None or key_field == "":
            raise PipelineError(
                "Invalid window configuration",
                stage_name="WindowedAggregator")
        self.field, self.window_type = field, window_type
        self.window_size, self.slide = window_size, slide
        self.agg_func_name, self.key_field = agg_name, key_field
        agg_map = {
            "sum": aggregation_sum_or_none,
            "avg": aggregation_avg_or_none,
            "min": lambda v: min(v) if v else None,
            "max": lambda v: max(v) if v else None,
            "count": len,
        }
        self._agg_func = agg_map[self.agg_func_name]
        values = self._extract_numeric_values(records, self.field)

        # sliding 配置先经唯一权威校验（调用点即时），空记录
        # 也不掩盖非法 window_size/slide。
        sliding = None
        if self.window_type == "sliding":
            sliding = sliding_windows(
                values, self.window_size, step=self.slide
            )

        if not values:
            return []

        result: Records = []

        if self.window_type == "tumbling":
            for window_index, window in enumerate(
                chunked_batches(values, self.window_size)
            ):
                i = window_index * self.window_size
                agg_val = self._agg_func(window)
                self._results.append(
                    AggregationResult(
                        field=self.field,
                        value=agg_val,
                        count=len(window),
                        aggregation=f"window_{self.agg_func_name}",
                    )
                )
                result.append(
                    {
                        "window_start": i,
                        "window_end": i + len(window) - 1,
                        self.agg_func_name: agg_val,
                        "count": len(window),
                    }
                )
        elif self.window_type == "sliding":
            # 滑动窗口唯一权威 src.common.windowing（more-itertools
            # windowed）；非法 window_size/slide fail-closed，
            # 不再造空窗/错窗或静默零窗。
            for window_index, window_tuple in enumerate(sliding):
                i = window_index * self.slide
                window = list(window_tuple)
                agg_val = self._agg_func(window)
                self._results.append(
                    AggregationResult(
                        field=self.field,
                        value=agg_val,
                        count=len(window),
                        aggregation=f"sliding_{self.agg_func_name}",
                    )
                )
                result.append(
                    {
                        "window_start": i,
                        "window_end": i + self.window_size - 1,
                        self.agg_func_name: agg_val,
                        "count": len(window),
                    }
                )
        else:  # pragma: no cover - judged at construction
            raise PipelineError(
                "Unknown window type",
                stage_name=self.name,
            )

        return result
