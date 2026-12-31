---
name: iap-agent-platform-troubleshooting
description: "Find out why Identity-Aware Proxy (IAP) denies a request from a Gemini Enterprise Agent Platform agent, and print the smallest fix for the user to run. This skill supports Agent Runtime (Reasoning Eng"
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
  upstream_path: skills/cloud/iap-agent-platform-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# IAP troubleshooting for Gemini Enterprise Agent Platform

Find out why Identity-Aware Proxy (IAP) denies a request from a Gemini
Enterprise Agent Platform agent, and print the smallest fix for the
user to run.
This skill supports Agent Runtime (Reasoning Engine) agents that use agent
identity and send traffic through Agent Gateway.

## Operating contract

-   **Read only.** Run only the read commands in this skill and its
    references (`describe`, `list`, `get-iam-policy`,
    `search-target-policy-bindings`, and `logging read`), or the matching
    read-only MCP tools (see [Tool selection](#tool-selection)). The setup
    commands in [prerequisites.md](references/prerequisites.md) change only
    local CLI settings.
-   **Print fixes, never run them.** Don't run a command that creates,
    imports, updates, binds, enables, or deletes anything, even if the user
    asks you to. Print the remediation template for the root cause (see
    [Report](#report)), and let the user run it. Access policies and IAP allow
    policies apply to every agent whose traffic goes through Agent Gateway in
    that project, so a wrong change can block or expose other agents.
-   **Evidence first.** Copy principals, resource names, and hostnames from
    command output. Don't build them from memory.
-   **Stop on missing access.** If a read fails with `PERMISSION_DENIED`,
    report the missing role instead of working around it.

## Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read [Usage Attribution](references/attribution.md). For commands executed
directly in the terminal (never in generated scripts, Terraform, or user code),
prefix `gcloud` with
`CLOUDSDK_METRICS_REQUEST_ATTRIBUTION="agent-skills/1.0 (skill:iap-agent-platform-troubleshooting)"`
and append `agent-skills/1.0 (skill:iap-agent-platform-troubleshooting)` to
`User-Agent` headers.

## Tool selection

Prefer the read tools of a connected Google Cloud remote MCP server over the
matching `gcloud` read, because remote MCP servers apply IAM, authentication,
and audit logging to every call. Use `gcloud` for any read that no connected
MCP server covers.

-   **Cloud Logging:** run the log queries with `list_log_entries`. The
    queries in the references use `gcloud` syntax, so adapt each one: set
    `resourceNames` to `projects/{project_id}`, keep the filter, replace
    `--freshness` with a `timestamp>=` clause in the filter, and set
    `orderBy` to `timestamp desc` and `pageSize` to the `--limit` value.
    Don't pass `gcloud` flags such as `--freshness` to the tool.
-   **Agent Registry:** resolve destinations with its read tools, such as
    `list_endpoints`, `get_endpoint`, `list_mcp_servers`, and
    `get_mcp_server`.
-   **Cloud CLI:** run the `gcloud` reads in this skill through
    `run_gcloud_command`.
-   **IAP, Agent Gateway, and authorization policies:** no remote MCP server
    covers these, so read them with `gcloud`, directly or through the Cloud
    CLI MCP server.

The read-only contract covers MCP tools too: never call a tool that creates,
updates, or deletes anything, such as `create_binding` or `delete_service`.

## Prerequisites

The Google Cloud CLI must be
[installed](https://docs.cloud.google.com/sdk/docs/install-sdk.md) and
authenticated for `{project_id}`. Load
[prerequisites.md](references/prerequisites.md) if it isn't, or when a read
fails with `PERMISSION_DENIED` or a disabled API. It covers
`gcloud auth login`, the APIs, the read-only roles, billing, and the default
region (`us-central1`). The diagnosis creates no resources, so there's nothing
to clean up.

## Required context

Collect these values. Ask the user for any that are missing.

| Value | Source |
| :--- | :--- |
| `{project_id}`, `{project_number}` | The agent's project, and the gateway's project if it's different |
| `{location}` | Region of the agent and Agent Gateway |
| `{engine_id}` | ID of the Agent Runtime agent |
| `{gateway}` | The Agent Gateway that carries the agent's traffic |
| Destination URL | The exact URL that the agent called |
| Error text and time | The agent's logs or the user's report |
| `{org_id}` | Needed only for the optional principal access boundary check |

If the agent and Agent Gateway are in different projects, use the agent's
project number in principals. Use the gateway's project for the gateway, its
authorization policies and extension, Access policies, and policy bindings. Run
the IAP audit query in the gateway's project, and in the agent's project if it
returns nothing.

Load [topology-agent-gateway.md](references/topology-agent-gateway.md) to
confirm the topology, the principal format, the agent log query, and 403
errors during startup. If the agent doesn't run on Agent Runtime behind Agent
Gateway, say that the topology isn't supported yet, and stop.

## Step 0: Classify the failure

Load [audit-logs.md](references/audit-logs.md). Run the IAP decision query for
the time of the failure, and match the entry to the request by principal,
destination, and time. Use the first row that matches. An IAP entry outranks
the error text, because the entry records the decision itself.

| Signal | Meaning | Next |
| :--- | :--- | :--- |
| IAP entry with `granted: false`, not dry run | IAP denied the request | Step 1, then Steps 2-4 |
| IAP entry with `dryRun: true` or `iamEnforcementMode: DRY_RUN` | IAP logged the decision but didn't block the request. A 403 comes from the gateway or the destination | Step 1, then Steps 2-4: find the source of any 403, and whether IAP would deny the request once enforced |
| IAP entry with `granted: true` | IAP allowed the request | Step 2, then the destination |
| No IAP entry, and the error is an IAM permission error on a model or Agent Platform API call, such as `aiplatform.endpoints.predict` denied | Not an IAP egress denial | Stop, and name `agent-platform-troubleshooting` |
| No IAP entry for the request | Data Access audit logs are off, or the gateway denied the request before IAP | Step 1 (logs check), then Step 2 |

## Step 1: Check telemetry

1.  Run the Data Access check in [audit-logs.md](references/audit-logs.md). If
    the logs are off, explain that past requests weren't recorded, print the
    "Enable Data Access audit logs for IAP" template, and stop until the user
    reproduces the failure.
2.  From the matching entry, record `principalSubject`, the destination, the
    policy version, and the CEL evaluation details if the entry has them. Read
    each from the field names in the fields table of
    [audit-logs.md](references/audit-logs.md), because entries use different
    layouts. The destination is `metadata.destination` when it's present, not
    `authorizationInfo[].resource`, which can name the gateway.
3.  If the entry has `metadata.destination.unregistered`, or
    `audited_resource_name` is `unregisteredResource` or ends in
    `unregisteredEndpoint`, the destination counts as unregistered: the hostname
    isn't registered, or, for an MCP server, the called tool isn't in its tool
    spec (see [agent-registry.md](references/agent-registry.md)). Keep that for
    Step 4.

## Step 2: Check the gateway chain

Load [gateway-setup.md](references/gateway-setup.md). Read the gateway, its
