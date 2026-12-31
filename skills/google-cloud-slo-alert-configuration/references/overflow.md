    Otherwise, if the user only says "availability" or "latency" without
    specifying the **EXACT** metric name, you may infer the name from the
    service type provided a metric for that type is defined in the references.
    If the user provides a custom metric and a threshold, assume it is a
    Distribution metric and do not ask for further metric details.

    -   You **MUST** output valid metrics defined in
        `references/service_metrics.md`. If the exact resource type and metric
        is not listed, check the public documentation in
        `references/service_metrics.md` to find the exact metric. If you still
        cannot find it, you **MUST** stop and ask the user to provide the custom
        metric.

2.  **Prompt**: Ask the user what specific metric they want to use. You **MUST**
    suggest the inferred standard metric as the recommended best practice. When
    interpreting incomplete requests, you **MUST** explicitly propose the
    specific metric string and describe the ratio-based or window-based
    definition to the user for confirmation before proceeding.

3.  **Metric Mapping**: Consult `references/service_metrics.md` to find the
    exact PromQL metric string for the Resource Type identified in Step 1
    section 3. If the requested metric type does not exist for the resource in
    the references or the primary public documentation, you **MUST** explicitly
    inform the user that there is no default metric and ask them to provide the
    specific custom metric name. You **MUST** provide guidance on how a custom
    latency metric might be structured.

    -   **CRITICAL:** If the primary documentation does not list a default
        metric, you **MUST NOT** try to piece together advanced metrics. Ask the
        user to provide the custom metric.

4.  **Evaluation Method**: Default the `EvaluationType` to `REQUEST_BASED`
    unless the user specifically describes a `window-based` requirement,
    typically denoted by "good minutes" or "bad minutes".

    *   **Window-Based Lookback Period**: If the user indicates a window-based
        evaluation, you need to know the duration of the lookback windows and
        the evaluation interval for each window. You **MUST** ask the user to
        specify both the lookback duration and the evaluation interval if they
        have not already provided them. You **CANNOT** generate an alerting
        policy without this configuration.

5.  **SRE Best Practice Suggestion**: SRE Best Practice recommends starting with
    two SLIs:

    -   **Availability**: a `Ratio SLI` comparing successful requests typically
        defined as `non-5XX` responses, to total requests evaluated as
        `REQUEST_BASED`.
    -   **Latency**: a `Distribution SLI` evaluated as `WINDOW_BASED` such as
        99% of 5-minute windows must meet a 300ms threshold.

### Step 4: Define Alerting Policy

1.  **Check Context**: Has the user specified burn rates? If yes, proceed to the
    next step. Otherwise, ask the user to specify a burn rate strategy and
    provide a best practice suggestion.

2.  **SRE Best Practice Suggestion**: SRE Best Practice recommends both a
    multi-window fast burn and multi-window slow burn.

    -   **Multi-Window Fast Burn**: Factor 14.4 over 1h and 5m windows, catching
        severe outages quickly without false positives.

    -   **Multi-Window Slow Burn**: Factor 1 over 3d and 6h windows, catching
        system degradation.

### Step 5: Generate Configuration

1.  Look up the corresponding PromQL template from
    `references/promql_templates.md` based on the user's choices. Use a
    `Window-Based` template for window-based SLOs.
2.  Populate the template with the `ServiceScope` labels, `ServiceLevel`
    targets, and `ServiceLevelIndicator` metrics.
3.  Wrap it in Terraform (`google_monitoring_alert_policy`), ensuring the
    `user_labels` block includes `created-with-google-skill =
    "google-cloud-slo-alert-configuration"`.
4.  Present the `.tf` block with a plain English explanation of the math.
5.  In the final summary, inform the user that the alert policies have been
    tagged with the `created-with-google-skill =
    "google-cloud-slo-alert-configuration"` user label to track policies created
    by this skill.
6.  **CRITICAL:** Explicitly warn the user in the final summary if no
    notification channels are configured. Inform them that you can assist with
    setting those up if they would like.

--------------------------------------------------------------------------------

## Supporting Links

*   [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
*   [Google Cloud Operations: SLO Monitoring](https://docs.cloud.google.com/stackdriver/docs/solutions/slo-monitoring.md)
*   [Prometheus: PromQL Basics](https://prometheus.io/docs/prometheus/latest/querying/basics/)

## Reporting Issues

Report bugs or improvements for this skill at
[Google Skills Issues](https://github.com/google/skills/issues).
