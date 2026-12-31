*   **Case A: API Syntax Error**: Examine the error message, correct the filter
    syntax, and retry.
*   **Case B: Timeout / Rate Limits**: Retry the call once with a smaller page
    size (such as `pageSize: 20`).
*   **Case C: Unrecoverable Failure / Empty List**:
    1.  Verify if the target service is enabled in the project.
    2.  Search Google Cloud public documentation to verify standard metrics for
        the service.

### Step 5: Output Selected Metrics

For each service domain, return only the 5-15 key metrics directly relevant to
the user's intent.

You MUST report the selected metrics in clean Markdown tables, grouped by
service (that is, one table per service prefix). The table MUST include the
following columns: "Metric Type", "Display Name", "Description", "Metric Kind",
"Value Type", "Unit", and "Monitored Resource Types". Map the fields from the
Cloud Monitoring `list_metric_descriptors` tool call response objects
directly to the table columns:

*   **Metric Type**: Map to the `type` field (for example,
    `spanner.googleapis.com/instance/cpu/utilization`).
*   **Display Name**: Map to the `displayName` field.
*   **Description**: Map to the `description` field.
*   **Metric Kind**: Map to the `metricKind` field (for example, `GAUGE`,
    `DELTA`, `CUMULATIVE`).
*   **Value Type**: Map to the `valueType` field (for example, `INT64`,
    `DOUBLE`, `DISTRIBUTION`, `BOOL`).
*   **Unit**: Map to the `unit` field (for example, `1`, `By`, `s`, `ms`).
*   **Monitored Resource Types**: Map to the `monitoredResourceTypes` list field
    (for example, `["spanner_instance"]`).

*Example Output Table:*

Metric Type                                       | Display Name             | Description                                 | Metric Kind | Value Type | Unit | Monitored Resource Types
:------------------------------------------------ | :----------------------- | :------------------------------------------ | :---------- | :--------- | :--- | :-----------------------
`spanner.googleapis.com/instance/cpu/utilization` | Instance CPU Utilization | Fraction of allocated CPU currently in use. | GAUGE       | DOUBLE     | 1    | `["spanner_instance"]`

## Reference Documentation & Links

*   **Cloud Monitoring Metric List**:
    [GCP Metrics Documentation](https://cloud.google.com/monitoring/api/metrics_gcp)
*   **MetricDescriptor MCP Tool Reference**:
    [MCP Tools Reference: monitoring.googleapis.com](https://docs.cloud.google.com/monitoring/api/ref_v3_mcp/mcp/tools_list/list_metric_descriptors)
*   **Monitoring Filter Syntax Guide**:
    [Monitoring Filters](https://cloud.google.com/monitoring/api/v3/filters)
