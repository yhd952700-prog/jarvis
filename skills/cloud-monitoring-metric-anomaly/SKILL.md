---
name: cloud-monitoring-metric-anomaly
description: "Use this skill to find anomalies in a time series, either fetched from Cloud Monitoring or provided by the user as a file (for example, JSON or CSV). The bundled `scripts/detect_anomalies.py` script f"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/cloud-monitoring-metric-anomaly/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cloud Monitoring Metric Anomaly Detection

Use this skill to find anomalies in a time series, either fetched from Cloud
Monitoring or provided by the user as a file (for example, JSON or CSV). The
bundled `scripts/detect_anomalies.py` script forecasts the expected range of the
time series with the TimesFM 2.5 model and reports the time ranges where the
observed values fall outside it.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or Model Context
Protocol (MCP) command, you MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Workflow

Keep the files of each run, such as saved responses and detector input files, in
a new directory for that run (for example, one made with `mktemp -d`), not in
the skill directory. Otherwise, sessions that run at the same time overwrite
each other's files. `<run_dir>` below stands for that directory.

If the user provides the data as a file, skip to
[Prepare the Input File](#prepare-the-input-file). Otherwise, fetch it from
Cloud Monitoring as described in the next section.

### Fetch Cloud Monitoring Data

If the user asks about a Cloud Monitoring metric and doesn't provide the data,
fetch it with the Cloud Monitoring remote MCP server (MCP server endpoint:
`https://monitoring.googleapis.com/mcp`). Use the `query_range` tool if the user
provides a Prometheus Query Language (PromQL) query or asks for PromQL, and the
`list_timeseries` tool otherwise.

The metric data is stored in a Google Cloud project, so you need its project ID
and access to it:

*   **Project**: Use the project that the user names, and ask for it if the user
    doesn't name one. The project needs an active billing account. Pass the
    project in each request. If a `gcloud` command needs a default project, ask
    the user before you run `gcloud config set project <project_id>`, because
    it changes the default project for later commands.
*   **API**: The Cloud Monitoring API is enabled by default on new projects. If
    a request fails because the API is disabled, ask the user before you run
    `gcloud services enable monitoring.googleapis.com`.
*   **Access**: The user must be signed in with `gcloud auth login` and
    `gcloud auth application-default login`, or with
    `GOOGLE_APPLICATION_CREDENTIALS`. To call the REST API, the user needs the
    Monitoring Viewer role (`roles/monitoring.viewer`) or a custom role with
    the `monitoring.timeSeries.list` permission. To use the MCP tools, the user
    needs the MCP Tool User role (`roles/mcp.toolUser`) and the Monitoring Admin
    role (`roles/monitoring.admin`), as listed in
    [Use the Cloud Monitoring MCP server](https://docs.cloud.google.com/monitoring/docs/use-monitoring-mcp.md#required-roles).
*   **Google Cloud CLI**: The MCP tools don't need the Google Cloud CLI
    (`gcloud`). You need `gcloud` only to sign in, enable the API, or call the
    REST API. If you need it and it isn't installed, tell the user, link to the
    [Google Cloud CLI installation guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md),
    and ask whether they want to install it. Do not install it without the
    user's explicit approval.

If the `list_timeseries` and `query_range` tools aren't available, ask the user
whether to configure the Cloud Monitoring MCP server; the
`cloud-monitoring-metric-selection` skill describes how. If the user declines,
the configuration fails, you can't ask the user, or an MCP tool call fails with
a permission error, call the Cloud Monitoring REST API directly: the
[`projects.timeSeries.list`](https://docs.cloud.google.com/monitoring/api/ref_v3/rest/v3/projects.timeSeries/list.md)
method instead of `list_timeseries`, or the PromQL `query_range` endpoint
instead of `query_range`:

```
https://monitoring.googleapis.com/v1/projects/<project_id>/location/global/prometheus/api/v1/query_range
```

Follow [Usage Attribution](references/attribution.md) for these requests.

1.  **Prepare the Request**: If the user provides a ListTimeSeries request, use
    it as is. Otherwise, build one with the
    `cloud-monitoring-list-time-series-request` skill. If you do not know the
    metric type, use the `cloud-monitoring-metric-selection` skill to find it
    first. When you build the request, make sure that it specifies the
    following fields:

    *   `interval`: `endTime` at the end of the range to check, and `startTime`
        early enough for the history (see the next sections): 14 days or twice
        the length of that range before its start, whichever is longer. For the
        default 24-hour investigation window, that is the last 15 days: 14 days
        of history plus the 24 hours. For a 7-day window, it is the last 21
        days, and for a 14-day window, the last 42 days.
    *   `aggregation`: A `perSeriesAligner` that gives one number per point,
        such as `ALIGN_MEAN` for a `GAUGE` metric, or `ALIGN_RATE` for a `DELTA`
        or `CUMULATIVE` metric with `INT64` or `DOUBLE` values. Set
        `alignmentPeriod` to the alignment period from
        [Choose the Alignment Period](#choose-the-alignment-period) (for example
        `"300s"`).
    *   `view`: `FULL`.

    For PromQL, if the user provides a complete QueryRange request, use it as
    is. Otherwise, use the query that the user provides, or build one with the
    `cloud-monitoring-promql-query` skill, and call `query_range` with the
    following parameters:

    *   `name`: `projects/<project_id>`.
    *   `query`: A query that gives one number per point and has a
        `monitored_resource` label matcher with the metric's monitored resource
        type, `{monitored_resource="<resource_type>"}`. If the step is longer
        than 5 minutes, average over the step so that each point is not a single
        sample: wrap a bare metric selector in
        `avg_over_time(<selector>[<step>])`, or for an aggregated or function
        expression (such as `sum(rate(...))` or `histogram_quantile(...)`),
        widen the inner range window to `[<step>]` or use subquery syntax
        `avg_over_time((<query>)[<step>:])`.
    *   `start`, `end`: The same time range as `interval` above, as RFC 3339
        timestamps.
    *   `step`: The alignment period from
        [Choose the Alignment Period](#choose-the-alignment-period) (for example
        `"5m"`).

2.  **Fetch the Data**: Call the MCP tool or send the REST API request, then
    handle the result:

> 其余上游内容见 references/overflow.md。
