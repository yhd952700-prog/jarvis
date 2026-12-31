---
name: api-gateway-troubleshooting
description: "Diagnoses failing requests and deployment errors on Google Cloud API Gateway. Use when calls through a gateway return 4xx or 5xx errors, including 429 and other quota errors, time out, or fail a CORS preflight; when"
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
  upstream_path: skills/cloud/api-gateway-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# API Gateway Troubleshooting

Use this skill to find out why requests to a deployed Google Cloud API Gateway
fail and how to fix them. Work only from three sources of evidence:

1.  Public Google Cloud documentation, linked from this skill.
2.  The user's own project, read with the user's own credentials.
3.  Files and output that the user provides, such as an OpenAPI document, an
    error response, or a pasted log entry.

## Scope

This skill covers only Google Cloud API Gateway. If the question is about
Apigee, Cloud Endpoints, or GKE Gateway API, reply that this skill covers only
Google Cloud API Gateway, and don't run its steps or commands.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Ground rules

| Rule | Why |
| :--- | :--- |
| Stay read-only until the user approves a change. While you diagnose, run only `list`, `describe`, `get-iam-policy`, and `logging read` commands, plus `nslookup` and `curl` `GET` requests to a path that's safe to call. | Gateways serve production traffic, and the quota metrics and limits of the most recently created API config apply to every gateway of the API. |
| Before any change, show the exact command, what it changes, and how to undo it, then wait for an explicit yes. Changes include IAM grants, `api-configs create`, `gateways update`, Cloud Run ingress changes, and `gcloud services enable`. | The user owns the project and the change. |
| Never fix a `401` or `403` by making a backend public (`--allow-unauthenticated`, `--no-invoker-iam-check`, `allUsers`) or by granting a basic role such as Editor. | Grant the gateway's service account the invoker role on the one backend instead, which keeps least privilege. |
| Keep every log read bounded: filter on the gateway, set `--freshness` or a timestamp window, and set `--limit`. | Unbounded reads are slow and pull in caller data that the diagnosis doesn't need. |
| Redact API keys, bearer tokens, and JWTs before you show log entries, commands, or files. | Request logs and pasted output can contain credentials. |
| Base every limit, default, and error meaning on a linked public doc or on output from the user's project. If neither explains the problem, say so and escalate. | Guessing about undocumented behavior leads to wrong fixes. |
| Use the user's existing `gcloud` login. Never ask for passwords, API key values, or service account key files. | Credentials don't belong in a chat transcript. |
| For Preview features (streaming, MCP, model routing), check the [release notes](https://docs.cloud.google.com/api-gateway/docs/release-notes.md) before answering. | Preview behavior changes between releases. |

## Prerequisites

1.  **Google Cloud CLI.** Use a recent `gcloud` (the commands here were
    checked with version 591.0.0); see
    [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
    Don't install or update software without the user's approval. If
    `gcloud` isn't available or the user says not to run commands, work in
    *evidence mode*: give the user the read-only commands to run, and diagnose
    from the output, response bodies, and log entries they paste.
2.  **Authentication.** Use the user's existing `gcloud auth login` session;
    this skill doesn't need application-default credentials.
3.  **Project.** Ask which project hosts the gateway and pass
    `--project={project_id}` on every command. Don't run `gcloud config set`,
    because it changes the user's environment. This skill troubleshoots
    existing gateways and never creates projects.
4.  **Billing.** The project needs an active billing account even when usage
    stays in the free tier; see
    [API Gateway pricing](https://cloud.google.com/api-gateway/pricing).
5.  **APIs.** API Gateway requires `apigateway.googleapis.com`,
    `servicemanagement.googleapis.com`, and `servicecontrol.googleapis.com`. A
    gateway can keep responding while one of them is missing, and its logs then
    stay empty, so check with
    `gcloud services list --enabled --project={project_id}`. Enabling a missing
    API is a change that needs approval.
6.  **IAM roles for diagnosis (read-only):** `roles/apigateway.viewer`,
    `roles/logging.viewer`, `roles/serviceusage.serviceUsageViewer`, and
    `roles/iam.serviceAccountViewer` (to check the gateway's service account).
    For Cloud Run backends, add `roles/run.viewer`; to trace a custom domain
    through its load balancer, add `roles/compute.viewer`; to check an API key's
    project, `roles/serviceusage.serviceUsageViewer` is also needed there.
7.  **IAM roles for fixes (only after approval):** `roles/apigateway.admin`;
    `roles/iam.serviceAccountUser` on the gateway's service account, because
    creating or updating an API config or a gateway requires
    `iam.serviceAccounts.actAs`;
    `roles/run.admin` to change a Cloud Run service's IAM policy or ingress;
    `roles/serviceusage.serviceUsageAdmin` to enable an API or a managed
    service, plus `roles/servicemanagement.serviceConsumer` on the API's
    managed service to enable it in another project; and
    `roles/iam.serviceAccountAdmin` to re-enable a disabled service account.
8.  **Region.** Gateways are regional. Use the region that
    `gateways list` reports. When a fix needs a new gateway, create it in the
    original gateway's region, or in `us-central1` if the user has no
    preference; see
    [API Gateway deployment model](https://docs.cloud.google.com/api-gateway/docs/deployment-model.md)
    and [Cloud locations](https://cloud.google.com/about/locations).

## Workflow

Copy this checklist into your notes and tick it off as you go:

```
- [ ] 1. Context collected
- [ ] 2. Gateway identified by defaultHostname
- [ ] 3. Expected or transient states ruled out
- [ ] 4. Gateway log entry read (bounded query)
- [ ] 5. One branch chosen from the classification table
- [ ] 6. Root cause stated with redacted evidence and a doc link
- [ ] 7. Fix proposed, approved, and applied (or handed to the user)
- [ ] 8. Fix verified
- [ ] 9. Escalated, if the evidence points to Google Cloud
```

### 1. Collect context

Extract these from the conversation first, and ask only for what's missing:

| Needed | Why |
| :--- | :--- |
| `{project_id}` of the gateway | Every command is scoped to it. |
| Failing URL (host and path) or `{gateway_id}` and `{region}` | Identifies the gateway. |
| HTTP method, status code, and response body | Separates gateway errors from backend errors. |
| Approximate time of the failure, in UTC | Bounds the log query. |
| What changed recently (new API config, IAM, backend deploy, DNS) | Recent changes are the first place to look. |
| Authentication used by the caller (API key, JWT, none) | Selects the auth branch. |

If the project or the host is unknown, stop and ask before you run any
`gcloud` command. Don't guess project IDs, and don't use the active `gcloud`
project instead.

### 2. Identify the gateway

List the project's gateways:

```bash
gcloud api-gateway gateways list --project={project_id} \
  --format="table(name.basename():label=GATEWAY,name.segment(3):label=REGION,defaultHostname,state,apiConfig)"
```

Match the request host against `defaultHostname`. Don't decide from the URL
suffix: a gateway's hostname can use either of two `gateway.dev` formats or,

> 其余上游内容见 references/overflow.md。
