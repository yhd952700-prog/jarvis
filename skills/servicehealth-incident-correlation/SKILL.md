---
name: servicehealth-incident-correlation
description: "Correlates [Personalized Service Health (PSH)](https://docs.cloud.google.com/service-health/docs/overview.md) events (`v1`) and resource-level impacts (`v1beta`, Preview) with observed workload sympto"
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
  upstream_path: skills/cloud/servicehealth-incident-correlation/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Personalized Service Health incident correlation

Correlates
[Personalized Service Health (PSH)](https://docs.cloud.google.com/service-health/docs/overview.md)
events (`v1`) and resource-level impacts (`v1beta`, Preview) with observed
workload symptoms (product, location, resource, time) to return a per-project
impact verdict. Read-only: relay published PSH symptoms and workarounds without
modifying resources or inventing incident data.

> [!IMPORTANT]
> **The costliest mistake is a false all-clear.** Telling a responder "not
> Google" during an active Google Cloud incident misdirects incident response.
> When a PSH events call fails or the customer's product is not covered by PSH,
> the verdict is `INCONCLUSIVE`, never `NO_IMPACT_IDENTIFIED`.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

*   **Target project:** Pass `{project_id}` explicitly on every call; never run
    `gcloud config set project`.
*   **Billing:** The project must have an active billing account attached.
*   **API enablement:** Requires `servicehealth.googleapis.com` on
    `{project_id}` (`gcloud services enable servicehealth.googleapis.com
    --project={project_id}`; ask before enabling). Resource-level impacts
    (Preview) require enablement at least **24 hours before** an incident
    starts.
*   **Authentication & IAM:** Authenticate via `gcloud auth login`,
    `gcloud auth application-default login`, or
    `GOOGLE_APPLICATION_CREDENTIALS` (install the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
    if `gcloud` is missing). Requires `roles/servicehealth.viewer` on
    `{project_id}` (`servicehealth.events.*` and `servicehealth.impacts.*`;
    custom roles may omit `impacts`), plus `roles/mcp.toolUser` for remote MCP.
*   **Transports:** Use the
    [PSH remote MCP server](https://docs.cloud.google.com/service-health/docs/use-service-health-mcp.md)
    (`https://servicehealth.googleapis.com/mcp`, scope
    `https://www.googleapis.com/auth/servicehealth.readonly`). Read
    [REST API and gcloud fallback](references/rest-fallback.md) only if the MCP
    server is unavailable.

## Workflow

### Step 1: Determine scope

1.  **Project ID.** Query only a project named in the prompt/conversation, an
    alert payload (`incident.resource.labels.project_id`, else
    `incident.scoping_project_id`), a resource path `projects/{project_id}/...`,
    or caller context. **Never fall back to the host's default `gcloud` project
    or `GOOGLE_CLOUD_PROJECT`**: querying the agent's own host project produces
    false signals for unrelated stacks.
2.  **Observed context.** Extract any product, location, named resource, and
    reference time (alert `incident.started_at` in Unix seconds, a user-given
    time with relative times such as "20 minutes ago" converted to UTC, or
    now).
3.  **Missing scope.**
    *   *Interactive:* Ask only when an essential identifier is missing (an
        unnamed workload project ID, or a question about a specific event
        without its event ID). When no workload project was named, ask solely
        for the Google Cloud project ID without issuing an impact verdict
        (`Status: ...`) or listing events from any environment, host, or quota
        project. Broad checks ("Are there any outages?") for a named project
        need no narrowing by service or region.
    *   *Headless (alert, notification, or automated caller):* Never wait for
        human input; when no workload project ID is present, return
        `INCONCLUSIVE` right away, naming the missing project ID, without
        substituting any environment or quota project.
4.  **PSH coverage.** Whenever web access is available, fetch the live
    [Supported products and locations](https://docs.cloud.google.com/service-health/docs/supported-products-locations.md)
    page first; otherwise use the [PSH coverage](references/coverage.md)
    snapshot. Both list onboarded products and mark emerging incident (`*`),
    `IMPACTED` relevance (`†`), and resource-level impact (`‡`, Preview)
    support.

### Step 2: Retrieve incidents (bounded)

All PSH resources use `parent` `projects/{project_id}/locations/global`. Pass
`pageSize: 100` and follow all `nextPageToken` pages (`list_project_events`
defaults to `pageSize=10` and orders results alphabetically by `event_id`, not
newest-first). Take event resource names verbatim from retrieved events or the
prompt.

MCP tools:

*   `list_project_events` (`parent`, `filter`, `pageSize`, `pageToken`): lists
    events without `updates`. Each `eventImpacts` entry carries the granular
    status of one product/location pair: `state` (`AFFECTED` or `RESOLVED`),
    `startTime`, and `endTime`. Filterable fields (space-joined AND):
    `category`, `state`, `update_time`, and
    `event_impacts.product.product_name` (repeated field: requires `:` for
    exact, case-sensitive element match; `=` fails with `invalid filter`).
    **`relevance`, location, `startTime`, and `endTime` are not filterable.**
*   `get_project_event` (`name`): fetches one event with `updates` (symptoms and
    workarounds).
*   `list_project_impacts` (`parent`, `filter`, `pageSize`, `pageToken`): lists
    resource-level impacts (Preview `Impact` resources); scope it per event as
    in Step 3.
*   `get_project_impact` (`name`): fetches one resource-level impact by ID.

**Always pass a bounded `filter` on `list_project_events`** (and `?filter=` or
`--filter=` on REST/`gcloud`) unless the user explicitly asks for the full
event history, since an unfiltered call returns the full historical archive:

| Situation | Event `filter` |
| :--- | :--- |
| Live/ongoing check with no symptom start time ("Is anything down right now?") | `state=ACTIVE` |
| Correlating a symptom or alert start time (`YYYY-MM-DD...`, Unix `started_at`, or a relative time such as "20 minutes ago" converted to UTC) | `state=ACTIVE OR update_time>="{reference_time_minus_24h}"` |
| Product known (exact, case-sensitive name from `coverage.md`; combine variants with `OR`, or omit only the product clause while keeping `state` or `update_time` and match `productName` client-side) | add `event_impacts.product.product_name:"{product_name}"` |
| Recently resolved check (only when asked) | `update_time>="{now_minus_n_hours}"` |

For example, correlating symptoms that started at 2026-10-16T14:05:00Z on
Compute Engine (attribution prefix from Usage Attribution omitted):

```bash
# MCP
list_project_events {"parent": "projects/{project_id}/locations/global",
  "filter": "state=ACTIVE OR update_time>=\"2026-10-15T14:05:00Z\"",
  "pageSize": 100}

# gcloud fallback: --filter is required here too
gcloud service-health events list --project={project_id} --location=global \
  --page-size=100 --format=json \
  --filter='state=ACTIVE OR update_time>="2026-10-15T14:05:00Z"'
```

Quote RFC 3339 timestamps (`update_time>="2026-09-01T00:00:00Z"`). Save large
responses to a temp file outside the repository rather than reading raw JSON
into context, and summarize large multi-event listings by product and location.

### Step 3: Correlate with what was observed

