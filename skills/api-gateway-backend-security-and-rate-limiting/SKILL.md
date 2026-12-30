---
name: api-gateway-backend-security-and-rate-limiting
description: "Secures and rate limits backend services behind Google Cloud API Gateway across OpenAPI 2.0 and OpenAPI 3.x API configurations, including MCP-enabled gateways. Use when configuring API key or JWT authentication, locking down"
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
  upstream_path: skills/cloud/api-gateway-backend-security-and-rate-limiting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# API Gateway Backend Security and Rate Limiting

This skill configures client authentication, gateway-to-backend authentication, and per-project rate limits (quotas) for Google Cloud API Gateway across OpenAPI 2.0 (`swagger: "2.0"`) and OpenAPI 3.x (3.0.x and 3.1.x, such as `openapi: 3.0.4`), including gateways with Model Context Protocol (MCP) enabled (Public Preview).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

1. **Install the Google Cloud CLI and Python 3.10+ YAML parser:**
   - If `gcloud` is not installed, give the user the [Google Cloud CLI install guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md). Do not install it yourself. Until it is installed, give the user the commands to run, and continue from the output that they paste.
   - If the gcloud CLI is old, ask the user before you run `gcloud components update`. An old gcloud CLI can fail when it uploads an OpenAPI 3.x spec.
   - Install `PyYAML` for the quota metric validation script. Ask the user before you install it:
     ```bash
     pip install "PyYAML>=6.0,<7.0"
     ```
2. **Authenticate your environment:**
   - Local CLI session: `gcloud auth login`
   - Application Default Credentials (SDKs): `gcloud auth application-default login`
   - Service account key file (if required by CI): set `GOOGLE_APPLICATION_CREDENTIALS={key_file_path}`
3. **Select or create a project, verify billing, and pick a supported gateway location:**
   - Ask the user which project to use, and use that ID as `{project_id}`. Pass `--project={project_id}` on every command. Do not run `gcloud config set project`, because it changes the default project for all other work of the user. If no project exists, create one with `gcloud projects create {project_id}` as an escape hatch.
   - Verify that an active billing account is linked to `{project_id}` (required even when staying within the [API Gateway pricing free tier](https://cloud.google.com/api-gateway/pricing)).
   - Use `us-central1` as the default `--location` for API Gateway commands. For the other supported regions, see [API Gateway deployment model](https://docs.cloud.google.com/api-gateway/docs/deployment-model.md).
4. **Enable required Google Cloud APIs:**
   ```bash
   gcloud services enable \
     apigateway.googleapis.com \
     servicemanagement.googleapis.com \
     servicecontrol.googleapis.com \
     iam.googleapis.com \
     apikeys.googleapis.com \
     --project={project_id}
   ```
   API Gateway does not need the Cloud Run API. If the backend runs on Cloud Run, that API is already enabled in the backend's project.
5. **Verify required IAM roles:**
   - To manage API Gateway resources and enable services: `roles/apigateway.admin` and `roles/serviceusage.serviceUsageAdmin`
   - To create the gateway service account and attach it to an API config: `roles/iam.serviceAccountAdmin` and `roles/iam.serviceAccountUser`
   - To manage API keys in consumer projects: `roles/serviceusage.apiKeysAdmin`
   - To change the IAM policy of the Cloud Run backend (grant the invoker role, remove `allUsers`, and turn on the invoker IAM check): `roles/run.admin`, or another role with `run.services.get`, `run.services.getIamPolicy`, `run.services.setIamPolicy`, and `run.services.update`. For a 1st gen function backend: `roles/cloudfunctions.admin`
   - For the gateway service account to invoke the backend: `roles/run.invoker` (Cloud Run or 2nd gen functions) or `roles/cloudfunctions.invoker` (1st gen functions)

## Decision Matrix: Client Authentication, Backend Security, and Quotas

Select the layer that matches the security requirement:

| Goal | Mechanism to Configure | Key Constraint | Detailed Reference |
| --- | --- | --- | --- |
| Identify the calling consumer project for quotas and billing | API key in the `x-api-key` header (use the `key` or `api_key` query parameter only as an escape hatch) | NEVER rely on an API key alone to authenticate end-user identity. **Rationale:** API keys identify a Google Cloud project rather than a user, and clients can extract them. API Gateway ignores an API key scheme with any other name or location, with no error, and the operation then accepts calls with no key. | [Client Authentication](references/client-authentication.md) |
| Authenticate end users or calling services | JWT (`oauth2` scheme with `x-google-issuer` / `x-google-jwks_uri` in OAS 2.0, or `x-google-auth` in OAS 3.x) | Operation-level `security` overrides root `security`. Include `api_key: []` and the JWT scheme in the same security requirement object when an endpoint needs both user identity and quotas. | [Client Authentication](references/client-authentication.md) |
| Block direct calls to the backend service | Dedicated gateway service account (`--backend-auth-service-account`) + `roles/run.invoker` + remove public invoker bindings from the backend and turn on its invoker IAM check | Every gateway of the API MUST serve a config with `--backend-auth-service-account` BEFORE you remove `allUsers` from a live backend. Otherwise those gateways get `403` errors. | [Backend Security](references/backend-security.md) |
| Rate limit requests per consumer project (`1/min/{project}`) | `x-google-management` (OAS 2.0) or `x-google-api-management` (OAS 3.x) + `x-google-quota` | Require the API key in every security alternative of a quota operation. NEVER rename or remove a quota metric when creating a new API config while any gateway of the API runs an older config referencing that metric. **Rationale:** Creating the config immediately overwrites API-wide quotas and causes `HTTP 500 Failed to call Service Control Quota` on older gateways. | [Quotas and Rate Limiting](references/quotas-and-rate-limiting.md) |
| Secure MCP `tools/list` and `tools/call` on `/mcp` (Public Preview) | `x-google-api-management.mcp.tools-list.security` (exactly one JWT or API key scheme) + operation `security` and `x-google-mcp-tool: false` | `x-google-mcp-tool: false` hides an operation from MCP only; the underlying REST route remains live unless secured or removed. An empty `tools-list.security` map leaves `tools/list` open. | [MCP Traffic Security](references/mcp-traffic-security.md) |

## Execution Workflow and Validation Loop

Follow this zero-downtime sequence when authoring or updating an API Gateway security or quota configuration:

1. **Create the gateway service account and grant backend invoker permissions:**
   - Follow Steps 1–3 of [Backend Security](references/backend-security.md) to create `{gateway_sa_name}` and request human approval before granting `roles/run.invoker` on `{backend_service}`.
   - If operations authenticate a JWT, update backend handler code to decode verified user claims from `X-Apigateway-Api-Userinfo` (`base64url`-encoded JSON) instead of `Authorization`. API Gateway sends this header only for operations with JWT auth.
2. **Author the OpenAPI authentication and quota definitions:**
   - To write a whole spec, or to migrate a spec from OpenAPI 2.0 to 3.x, use the `api-gateway-openapi-spec-authoring` skill. If it is not installed, continue with this skill.
   - Use the OpenAPI 2.0 or OpenAPI 3.x templates and provider tables in [Client Authentication](references/client-authentication.md) and [Quotas and Rate Limiting](references/quotas-and-rate-limiting.md).

> 其余上游内容见 references/overflow.md。
