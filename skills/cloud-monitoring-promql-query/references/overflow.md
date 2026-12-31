1.  **Consult the Reference**: Consult the
    [Cloud Monitoring to PromQL Basic Aggregations Reference](references/basic_aggregations.md)
    as the single source of truth to map Cloud Monitoring properties (Metric
    Kind, Value Type, Aligner, Reducer) to their PromQL structures.
2.  **SRE Aggregation & Visualization Rules**:
    *   **Do NOT sum or average ratio/percentage utilization metrics** (like CPU
        % or Memory limit utilization) across resource instances. Instead, keep
        them unaggregated (raw metric), group by instance, or wrap in `topk(30,
        avg_over_time(...))`.
    *   **State Label Filtering (CRITICAL)**: Always filter
        `agent.googleapis.com/memory/percent_used` and
        `agent.googleapis.com/disk/percent_used` on the `state` label so
        individual states are not mixed together:
        *   For `agent.googleapis.com/memory/percent_used` (states: `buffered`,
            `cached`, `free`, `slab`, `used`), filter with `{state="used"}` to
            measure active non-cache process memory and avoid false-positive
            alerts from reclaimable Linux page cache (`buffered`, `cached`,
            `slab`), which is routinely 90–99% on healthy VMs. Do NOT use
            `{state!="free"}` for Linux memory utilization.
        *   For `agent.googleapis.com/disk/percent_used` (states: `free`,
            `used`, `reserved`, where `used` is
            `used / (free + used + reserved)`), filter with `{state="used"}` for
            active disk utilization, or `{state="free"}` (or
            `sum(...) by (instance_id, device)` over `{state!="free"}`) to
            measure available headroom or combined `used` + `reserved` space.

### Format & Validate Query

Before presenting any PromQL queries, validate them using the linter:

#### Python Dependencies

Before executing the validation script (`scripts/validate_promql.py`), install
the required Python dependencies:

```bash
python3 -c "import promql_parser" || pip install promql-parser
```

#### Validation Procedure

1.  **Format Constraints**:
    *   **Metric Name Normalization**: Convert Cloud Monitoring metric types to
        PromQL metric names using this recipe:
        1.  **Split Domain and Path**: Split the Cloud Monitoring metric type by
            the first slash (`/`) to separate the domain from the path.
            *   **Example**:
                `storage.googleapis.com/network/received_bytes_count` -> domain
                `storage.googleapis.com`, path `network/received_bytes_count`
        2.  **Normalize Domain**: Replace all periods (`.`) in the domain with
            underscores (`_`).
            *   **Example**: `storage.googleapis.com` ->
                `storage_googleapis_com`
        3.  **Normalize Path**: Replace all periods (`.`) and slashes (`/`) in
            the path with underscores (`_`).
            *   **Example**: `network/received_bytes_count` ->
                `network_received_bytes_count`
        4.  **Join with Colon**: Join the normalized domain and normalized path
            with a colon (`:`).
            *   **Example**:
                `storage_googleapis_com:network_received_bytes_count`
        5.  **Native Prometheus Metrics**: If the metric type has no slash, keep
            it as-is.
            *   **Example**: `up` -> `up`, `http_requests_total` ->
                `http_requests_total`
        6.  **Distribution Suffix**: If the metric's `valueType` is
            `DISTRIBUTION`, append `_bucket` to the end of the normalized name.
            *   **Example**:
                `cloudfunctions.googleapis.com/function/execution_times` ->
                `cloudfunctions_googleapis_com:function_execution_times_bucket`
    *   Ensure the final query is a **single line with no comments** (no `#` or
        `//`). Cloud Monitoring query translation collapses whitespace and can
        cause code trailing a comment to be ignored or throw parsing errors.
    *   **Grouping Clause Syntax**: Ensure grouping clauses (such as `by
        (label)`) only follow aggregation operators (such as `sum`, `avg`,
        `min`, `max`, or `count`). Never place a grouping clause directly after
        a metric selector.
        *   **Incorrect**: `metric{...} by (label)`
        *   **Correct**: `sum(rate(metric{...}[5m])) by (label)`
    *   **Fenced Output Code Block**: ALWAYS wrap the final verified PromQL
        query in a fenced `promql` code block in your final response.
2.  **Linter Verification**:
    *   Validate all generated queries in a single batch: `python3
        <path_to_skill>/scripts/validate_promql.py --query '<q1>' '<q2>'`
    *   If validation fails, read
        [PromQL Error Recovery Guide](references/promql_error_recovery.md) to
        diagnose and fix common type mismatches and syntax errors before
        repeating the loop.

## References

*   [Cloud Monitoring PromQL Basic Aggregations Reference](references/basic_aggregations.md)
*   [Cloud Monitoring PromQL Error Recovery Guide](references/promql_error_recovery.md)
*   [Cloud Monitoring PromQL Documentation](https://docs.cloud.google.com/monitoring/promql.md)
*   [Cloud Monitoring Monitored Resource Types Reference](https://docs.cloud.google.com/monitoring/api/resources.md)
