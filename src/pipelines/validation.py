"""
Data validation stages for Jarvis AI OS pipelines.

Provides validation stages that check data quality and produce
validation reports with errors and warnings.

Validators:
    - SchemaValidator: Validate against a schema definition
    - RangeValidator: Numeric range checks
    - RegexValidator: Pattern matching
    - RequiredFieldsValidator: Check required fields
    - UniqueValidator: Uniqueness checks
    - TypeValidator: Type checking
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field as dataclass_field
from typing import Any, Dict, List, Optional, Pattern, Tuple, Union

from ..common.schema_value import (
    TYPE_MAP as _SCHEMA_TYPE_MAP, enum_contains, field_entries_or_none,
    finite_or_none, flag_or_none, pattern_or_none, range_pair_or_none,
    schema_fields_or_none, type_spec_or_none, unique_key,
    value_matches_type)
from ..common.pipeline_value import (
    pipeline_validation_counts, pipeline_validation_issue_or_none,
    pipeline_validation_list)
from .base import PipelineContext, PipelineError, PipelineStage

logger = logging.getLogger(__name__)

Record = Dict[str, Any]
Records = List[Record]


@dataclass
class ValidationIssue:
    """A single validation issue.

    Attributes:
        severity: 'error' or 'warning'.
        field: Name of the field with the issue.
        message: Human-readable description.
        record_index: Index of the record in the input list.
        value: The value that failed validation.
        validator: Name of the validator that found the issue.
    """

    severity: str
    field: str
    message: str
    record_index: int = -1
    value: Any = None
    validator: str = ""

    def __post_init__(self) -> None:
        # Raw issues rode secret message/value and giant
        # indexes into stored reports (pipeline-check-e);
        # judgement delegates to pipeline_value.
        judged = pipeline_validation_issue_or_none(
            self.severity, self.field, self.message,
            self.record_index, self.value, self.validator)
        if judged is None:
            judged = pipeline_validation_issue_or_none(
                "error", "field", "validation issue", -1,
                None, "")
        for key, item in judged.items():
            setattr(self, key, item)


@dataclass
class ValidationReport:
    """Report containing all validation findings.

    Attributes:
        errors: List of error-level issues.
        warnings: List of warning-level issues.
        total_records: Number of records validated.
        valid_count: Number of records with no errors.
    """

    errors: List[ValidationIssue] = dataclass_field(default_factory=list)
    warnings: List[ValidationIssue] = dataclass_field(default_factory=list)
    total_records: int = 0
    valid_count: int = 0

    def __post_init__(self) -> None:
        # Tampered lists read valid / crashed len(), fake and
        # giant counts rode summaries (pipeline-check-e).
        self.errors = self._judged(self.errors, "error")
        self.warnings = self._judged(self.warnings, "warning")
        self.total_records, self.valid_count = \
            pipeline_validation_counts(
                self.total_records, self.valid_count,
                [vars(issue) for issue in self.errors])

    @staticmethod
    def _judged(value, severity):
        raw = []
        if type(value) in (list, tuple):
            for item in value[:100000]:
                raw.append(vars(item) if isinstance(
                    item, ValidationIssue) else item)
        else:
            raw = value
        return [ValidationReport._issue(**item) for item in
                pipeline_validation_list(raw, severity)]

    @staticmethod
    def _issue(**fields):
        # Single ValidationIssue construction authority
        # (backend-five24): judged-list rebuild and add_*
        # both build here, never a second literal site.
        return ValidationIssue(**fields)

    @property
    def error_count(self) -> int:
        """Total errors, re-judged: tampering never reads 0."""
        return len(self._judged(self.errors, "error"))

    @property
    def warning_count(self) -> int:
        """Total warnings, re-judged."""
        return len(self._judged(self.warnings, "warning"))

    @property
    def is_valid(self) -> bool:
        """Whether validation passed (no errors)."""
        return self.error_count == 0

    def _add_issue(
        self,
        issues: List[ValidationIssue],
        severity: str,
        field: str,
        message: str,
        record_index: int = -1,
        value: Any = None,
        validator: str = "",
    ) -> None:
        """issue 入列唯一判定（backend-five24）；cap 10000。"""
        if type(issues) is not list:
            issues = []
            if severity == "error":
                self.errors = issues
            else:
                self.warnings = issues
        if len(issues) >= 10000:
            return
        issues.append(
            self._issue(
                severity=severity,
                field=field,
                message=message,
                record_index=record_index,
                value=value,
                validator=validator,
            )
        )

    def add_error(
        self,
        field: str,
        message: str,
        record_index: int = -1,
        value: Any = None,
        validator: str = "",
    ) -> None:
        """Add an error issue."""
        self._add_issue(
            self.errors, "error", field, message,
            record_index=record_index, value=value, validator=validator)

    def add_warning(
        self,
        field: str,
        message: str,
        record_index: int = -1,
        value: Any = None,
        validator: str = "",
    ) -> None:
        """Add a warning issue."""
        self._add_issue(
            self.warnings, "warning", field, message,
            record_index=record_index, value=value, validator=validator)

    def merge(self, other: "ValidationReport") -> None:
        """Merge another report into this one (judged, copied)."""
        if not isinstance(other, ValidationReport):
            raise ValueError("can only merge a ValidationReport")
        # Judged copies: merged report must not alias source
        # lists, issue objects or mutable values, and tampered
        # source lists fail closed instead of crashing vars().
        for issue in self._judged(other.errors, "error"):
            self._add_issue(self.errors, **vars(issue))
        for issue in self._judged(other.warnings, "warning"):
            self._add_issue(self.warnings, **vars(issue))
        self.errors = self._judged(self.errors, "error")
        self.warnings = self._judged(self.warnings, "warning")
        other_total, other_valid = pipeline_validation_counts(
            other.total_records, other.valid_count,
            [vars(issue) for issue in
             self._judged(other.errors, "error")])
        self_total, self_valid = pipeline_validation_counts(
            self.total_records, self.valid_count,
            [vars(issue) for issue in self.errors])
        total = max(self_total, other_total)
        if self_total and other_total:
            valid = min(self_valid, other_valid)
        else:
            valid = max(self_valid, other_valid)
        self.total_records, self.valid_count = \
            pipeline_validation_counts(
                total, valid,
                [vars(issue) for issue in self.errors])

    def summary(self) -> Dict[str, Any]:
        """Judged summary dict of the validation results."""
        errors = self._judged(self.errors, "error")
        total, valid = pipeline_validation_counts(
            self.total_records, self.valid_count,
            [vars(issue) for issue in errors])
        return {
            "total_records": total,
            "valid_count": valid,
            "error_count": len(errors),
            "warning_count": self.warning_count,
            "is_valid": len(errors) == 0,
        }


class BaseValidator(PipelineStage[Records, Records]):
    """Base class for all validation stages.

    Validators are pipeline stages that check data quality.
    They pass records through unchanged but accumulate validation
    issues in a ValidationReport stored in the context.
    """

    def __init__(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(name=name, description=description)
        judged = flag_or_none(fail_on_error, False)
        if judged is None:
            raise ValueError("fail_on_error must be a boolean")
        self.fail_on_error = judged
        self._report = ValidationReport()

    @property
    def report(self) -> ValidationReport:
        """The validation report from the last run."""
        return self._report

    def process(self, data: Records, context: PipelineContext) -> Records:
        """Validate records and pass them through.

        Args:
            data: Records to validate.
            context: Pipeline context.

        Returns:
            The same records (pass-through).

        Raises:
            PipelineError: If fail_on_error is True and errors are found.
        """
        if not isinstance(data, (list, tuple)):
            raise ValueError("records must be a list of mappings")
        self._report = ValidationReport()
        records = list(data)
        self._report.total_records = len(records)

        self.validate(records, self._report)

        # Count valid records (those with no errors)
        error_record_indices = {e.record_index for e in self._report.errors if e.record_index >= 0}
        self._report.valid_count = len(records) - len(error_record_indices)

        # Store report in context
        key = f"{self.name}_report"
        existing = context.get_variable(key)
        if existing and isinstance(existing, ValidationReport):
            existing.merge(self._report)
        else:
            context.set_variable(key, self._report)

        # Also maintain a combined report
        combined = context.get_variable("validation_report")
        if combined is None:
            combined = ValidationReport()
            context.set_variable("validation_report", combined)
        combined.merge(self._report)

        if self.fail_on_error and self._report.error_count > 0:
            raise PipelineError(
                f"Validation failed with {self._report.error_count} errors",
                stage_name=self.name,
            )

        return records

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Validate records and add issues to the report.

        Override this method in subclasses.

        Args:
            records: Records to validate.
            report: Report to add issues to.
        """
        raise NotImplementedError


class RequiredFieldsValidator(BaseValidator):
    """Validate that required fields are present and not null.

    Attributes:
        required_fields: List of field names that must be present.
        allow_empty_string: Whether empty strings count as valid.
    """

    def __init__(
        self,
        required_fields: List[str],
        allow_empty_string: bool = False,
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "RequiredFieldsValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        judged_fields = field_entries_or_none(required_fields)
        judged_allow = flag_or_none(allow_empty_string, False)
        if judged_fields is None or judged_allow is None:
            raise ValueError("required_fields/allow_empty_string shape")
        self.required_fields = judged_fields
        self.allow_empty_string = judged_allow

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Check that all required fields exist in each record."""
        for idx, record in enumerate(records):
            if not isinstance(record, dict):
                report.add_error(field="", message="Record is not a mapping",
                                 record_index=idx, validator=self.name)
                continue
            for field in self.required_fields:
                if field not in record:
                    report.add_error(
                        field=field,
                        message=f"Required field '{field}' is missing",
                        record_index=idx,
                        validator=self.name,
                    )
                elif record[field] is None:
                    report.add_error(
                        field=field,
                        message=f"Required field '{field}' is null",
                        record_index=idx,
                        value=None,
                        validator=self.name,
                    )
                elif isinstance(record[field], str) and not record[field].strip():
                    if not self.allow_empty_string:
                        report.add_warning(
                            field=field,
                            message=f"Field '{field}' is empty",
                            record_index=idx,
                            value="",
                            validator=self.name,
                        )


class TypeValidator(BaseValidator):
    """Validate that fields have the expected type.

    Attributes:
        type_map: Dict mapping field names to expected types.
        allow_null: Whether null values are acceptable.
    """

    def __init__(
        self,
        type_map: Dict[str, Union[type, Tuple[type, ...]]],
        allow_null: bool = True,
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "TypeValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        if not isinstance(type_map, dict) or not type_map:
            raise ValueError("type_map must be a non-empty mapping")
        judged_map = {}
        for field, spec in type_map.items():
            entries = field_entries_or_none(field)
            judged_spec = type_spec_or_none(spec)
            if entries is None or judged_spec is None:
                raise ValueError("type_map entry shape")
            judged_map[entries[0]] = judged_spec
        judged_null = flag_or_none(allow_null, True)
        if judged_null is None:
            raise ValueError("allow_null must be a boolean")
        self.type_map = judged_map
        self.allow_null = judged_null

    def _type_name(self, t: Union[type, Tuple[type, ...]]) -> str:
        """Get a human-readable type name."""
        if isinstance(t, tuple):
            return " or ".join(x.__name__ for x in t)
        return t.__name__

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Check field types in each record."""
        for idx, record in enumerate(records):
            for field, expected_type in self.type_map.items():
                if field not in record:
                    continue  # Missing fields handled by RequiredFieldsValidator

                value = record[field]

                if value is None:
                    if not self.allow_null:
                        report.add_error(
                            field=field,
                            message=f"Field '{field}' is null but null not allowed",
                            record_index=idx,
                            value=None,
                            validator=self.name,
                        )
                    continue

                if not value_matches_type(value, expected_type):
                    report.add_error(
                        field=field,
                        message=(
                            f"Field '{field}' has type {type(value).__name__}, "
                            f"expected {self._type_name(expected_type)}"
                        ),
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )


class RangeValidator(BaseValidator):
    """Validate that numeric fields fall within a specified range.

    Attributes:
        ranges: Dict mapping field names to (min, max) tuples.
        inclusive_min: Whether the minimum is inclusive.
        inclusive_max: Whether the maximum is inclusive.
    """

    def __init__(
        self,
        ranges: Dict[str, Tuple[Optional[float], Optional[float]]],
        inclusive_min: bool = True,
        inclusive_max: bool = True,
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "RangeValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        if not isinstance(ranges, dict) or not ranges:
            raise ValueError("ranges must be a non-empty mapping")
        judged_ranges = {}
        for field, pair in ranges.items():
            entries = field_entries_or_none(field)
            judged_pair = range_pair_or_none(pair)
            if entries is None or judged_pair is None:
                raise ValueError("ranges entry shape")
            judged_ranges[entries[0]] = judged_pair
        judged_min = flag_or_none(inclusive_min, True)
        judged_max = flag_or_none(inclusive_max, True)
        if judged_min is None or judged_max is None:
            raise ValueError("inclusive flags must be booleans")
        self.ranges = judged_ranges
        self.inclusive_min = judged_min
        self.inclusive_max = judged_max

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Check numeric ranges for each record."""
        for idx, record in enumerate(records):
            for field, (min_val, max_val) in self.ranges.items():
                if field not in record or record[field] is None:
                    continue

                value = record[field]
                num_value = finite_or_none(value)
                if num_value is None:
                    report.add_error(
                        field=field,
                        message=f"Field '{field}' is not a finite number",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                    continue

                if min_val is not None:
                    if self.inclusive_min and num_value < min_val:
                        report.add_error(
                            field=field,
                            message=f"Field '{field}' = {num_value} is below minimum {min_val}",
                            record_index=idx,
                            value=num_value,
                            validator=self.name,
                        )
                    elif not self.inclusive_min and num_value <= min_val:
                        report.add_error(
                            field=field,
                            message=(
                                f"Field '{field}' = {num_value} must be greater than {min_val}"
                            ),
                            record_index=idx,
                            value=num_value,
                            validator=self.name,
                        )

                if max_val is not None:
                    if self.inclusive_max and num_value > max_val:
                        report.add_error(
                            field=field,
                            message=f"Field '{field}' = {num_value} exceeds maximum {max_val}",
                            record_index=idx,
                            value=num_value,
                            validator=self.name,
                        )
                    elif not self.inclusive_max and num_value >= max_val:
                        report.add_error(
                            field=field,
                            message=(
                                f"Field '{field}' = {num_value} must be less than {max_val}"
                            ),
                            record_index=idx,
                            value=num_value,
                            validator=self.name,
                        )


class RegexValidator(BaseValidator):
    """Validate that string fields match a regex pattern.

    Attributes:
        patterns: Dict mapping field names to regex patterns.
        match_type: 'fullmatch' (entire string) or 'search' (contains).
    """

    def __init__(
        self,
        patterns: Dict[str, Union[str, Pattern[str]]],
        match_type: str = "fullmatch",
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "RegexValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        if not isinstance(patterns, dict) or not patterns:
            raise ValueError("patterns must be a non-empty mapping")
        judged_patterns = {}
        for field, pat in patterns.items():
            entries = field_entries_or_none(field)
            judged_pat = pattern_or_none(pat)
            if entries is None or judged_pat is None:
                raise ValueError("patterns entry shape")
            judged_patterns[entries[0]] = judged_pat
        self.patterns = judged_patterns
        self.match_type = match_type

        if match_type not in ("fullmatch", "search", "match"):
            raise ValueError("match_type must be 'fullmatch', 'search', or 'match'")

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Check regex patterns for each record."""
        for idx, record in enumerate(records):
            for field, pattern in self.patterns.items():
                if field not in record or record[field] is None:
                    continue

                value = record[field]
                if not isinstance(value, str):
                    report.add_warning(
                        field=field,
                        message=f"Field '{field}' is not a string: {type(value).__name__}",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                    continue

                if self.match_type == "fullmatch":
                    matched = pattern.fullmatch(value)
                elif self.match_type == "match":
                    matched = pattern.match(value)
                else:  # search
                    matched = pattern.search(value)

                if not matched:
                    report.add_error(
                        field=field,
                        message=(
                            f"Field '{field}' does not match pattern '{pattern.pattern}'"
                        ),
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )


class UniqueValidator(BaseValidator):
    """Validate that values in a field (or combination) are unique.

    Attributes:
        fields: Field name or list of field names to check for uniqueness.
    """

    def __init__(
        self,
        fields: Union[str, List[str]],
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "UniqueValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        judged_fields = field_entries_or_none(fields)
        if judged_fields is None:
            raise ValueError("fields shape")
        self.fields = judged_fields

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Check for duplicate values across all records."""
        seen: Dict[Tuple[Any, ...], int] = {}

        for idx, record in enumerate(records):
            if not isinstance(record, dict) or any(
                    f not in record for f in self.fields):
                continue  # missing is RequiredFields' error, not a dup
            key = tuple(unique_key(record.get(f)) for f in self.fields)

            if key in seen:
                first_idx = seen[key]
                field_str = ", ".join(self.fields)
                report.add_error(
                    field=field_str,
                    message=(
                        f"Duplicate value for [{field_str}] "
                        f"(first seen at index {first_idx})"
                    ),
                    record_index=idx,
                    value=key,
                    validator=self.name,
                )
            else:
                seen[key] = idx


class SchemaValidator(BaseValidator):
    """Validate records against a schema definition.

    Combines multiple validation rules in a single schema definition.

    Schema format:
        {
            "fields": {
                "name": {
                    "type": "str",
                    "required": True,
                    "pattern": "^[A-Za-z ]+$",
                    "min_length": 1,
                    "max_length": 100,
                },
                "age": {
                    "type": "int",
                    "required": True,
                    "min": 0,
                    "max": 150,
                },
                "email": {
                    "type": "str",
                    "required": False,
                    "pattern": "^[\\w.-]+@[\\w.-]+\\.\\w+$",
                },
            }
        }

    Attributes:
        schema: Schema definition dict.
    """

    TYPE_MAP = _SCHEMA_TYPE_MAP

    def __init__(
        self,
        schema: Dict[str, Any],
        name: Optional[str] = None,
        description: Optional[str] = None,
        fail_on_error: bool = False,
    ) -> None:
        super().__init__(
            name=name or "SchemaValidator",
            description=description,
            fail_on_error=fail_on_error,
        )
        judged = schema_fields_or_none(schema)
        if judged is None:
            raise ValueError("schema shape")
        # Judged copy: later mutation of the caller's dict cannot
        # rewrite the rules this validator enforces.
        self._fields_schema = judged
        self.schema = {"fields": {
            field: {k: (v.pattern if k == "pattern" else
                        list(v) if k == "enum" else v)
                    for k, v in rules.items()}
            for field, rules in judged.items()}}

    def validate(self, records: Records, report: ValidationReport) -> None:
        """Validate all records against the schema."""
        for idx, record in enumerate(records):
            self._validate_record(record, idx, report)

    def _validate_record(
        self, record: Record, idx: int, report: ValidationReport
    ) -> None:
        """Validate a single record."""
        if not isinstance(record, dict):
            report.add_error(field="", message="Record is not a mapping",
                             record_index=idx, validator=self.name)
            return
        for field, rules in self._fields_schema.items():
            value = record.get(field)
            is_present = field in record

            # Required check
            if rules.get("required", False):
                if not is_present or value is None:
                    report.add_error(
                        field=field,
                        message=f"Required field '{field}' is missing or null",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                    continue

            if not is_present or value is None:
                continue

            # Type check
            type_name = rules.get("type")
            if type_name:
                expected_type = self.TYPE_MAP[type_name]
                if not value_matches_type(value, expected_type):
                    report.add_error(
                        field=field,
                        message=(
                            f"Field '{field}' has type {type(value).__name__}, "
                            f"expected {type_name}"
                        ),
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                    continue

            # String-specific checks
            if isinstance(value, str):
                min_length = rules.get("min_length")
                max_length = rules.get("max_length")
                if min_length is not None and len(value) < min_length:
                    report.add_error(
                        field=field,
                        message=(
                            f"Field '{field}' length {len(value)} < minimum {min_length}"
                        ),
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                if max_length is not None and len(value) > max_length:
                    report.add_error(
                        field=field,
                        message=(
                            f"Field '{field}' length {len(value)} > maximum {max_length}"
                        ),
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )

                # Pattern check (judged/compiled at construction)
                pattern = rules.get("pattern")
                if pattern is not None and not pattern.fullmatch(value):
                    report.add_error(
                        field=field,
                        message=f"Field '{field}' does not match pattern",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )

            # Numeric checks: NaN/Inf/huge never slip past min/max.
            if isinstance(value, (int, float)) and not isinstance(value, bool) \
                    and finite_or_none(value) is None:
                report.add_error(
                    field=field,
                    message=f"Field '{field}' is not a finite number",
                    record_index=idx, value=value, validator=self.name)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                min_val = rules.get("min")
                max_val = rules.get("max")
                if min_val is not None and value < min_val:
                    report.add_error(
                        field=field,
                        message=f"Field '{field}' = {value} is below minimum {min_val}",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )
                if max_val is not None and value > max_val:
                    report.add_error(
                        field=field,
                        message=f"Field '{field}' = {value} exceeds maximum {max_val}",
                        record_index=idx,
                        value=value,
                        validator=self.name,
                    )

            # Enum check
            enum_values = rules.get("enum")
            if enum_values and not enum_contains(enum_values, value):
                report.add_error(
                    field=field,
                    message=f"Field '{field}' is not in allowed values",
                    record_index=idx,
                    value=value,
                    validator=self.name,
                )
