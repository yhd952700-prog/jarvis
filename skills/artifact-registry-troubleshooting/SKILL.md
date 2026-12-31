---
name: artifact-registry-troubleshooting
description: "Diagnoses push, pull, authentication, permission, remote/virtual repository, and cleanup policy failures on Google Cloud Artifact Registry. Use when Docker or package manager calls (`docker`, `helm`, `pip`, `npm`, `mvn`, `apt`, `yum`)"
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
  upstream_path: skills/cloud/artifact-registry-troubleshooting/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Artifact Registry Troubleshooting

Use this skill to diagnose and resolve failures on Google Cloud Artifact
Registry repositories and artifacts. Work strictly from three sources of
evidence:

1.  Public Google Cloud documentation linked from this skill.
2.  The user's own project, inspected read-only with the user's own credentials.
3.  Error outputs, client configs, or cleanup policy JSON files that the user
    provides.

## Scope

This skill covers **Core Artifact Registry** repositories (`STANDARD`, `REMOTE`,
`VIRTUAL`, and Preview `CONNECTOR` repositories), authentication, IAM, VPC
Service Controls, CMEK, cleanup policies, and integrations with GKE, Cloud Run,
Cloud Build, Compute Engine, and package managers.

Out of scope (do not run Artifact Registry triage steps; point the user to the
documented destination instead):

-   **Artifact Analysis (vulnerability scanning, On-Demand Scanning, SBOM
    generation):** See
    [Artifact Analysis overview](https://docs.cloud.google.com/artifact-analysis/docs/artifact-analysis.md),
    [Automatic scanning](https://docs.cloud.google.com/artifact-analysis/docs/enable-automatic-scanning.md),
    and
    [On-Demand Scanning](https://docs.cloud.google.com/artifact-analysis/docs/enable-ods.md).
-   **Cloud Build build steps, triggers, or worker pools** unrelated to
    Artifact Registry push/pull: see
    [Cloud Build troubleshooting](https://docs.cloud.google.com/build/docs/troubleshooting.md)
    (or use `cloud-build-basics` for basic trigger setup).
-   **GKE Pod runtime crashes (`CrashLoopBackOff`, `OOMKilled`)** after an
    image pull succeeds: use `gke-workload-troubleshooting`.
-   **End-to-end CI/CD pipeline design:** use `google-cicd-pipeline-design`.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Ground rules

| Rule | Why |
| :--- | :--- |
| Stay read-only until the user approves a change. Run only `list`, `describe`, `get-iam-policy`, `list-cleanup-policies`, `vpcsc-config describe`, bounded `logging read`, and read-only `curl -I` / `Secret`-redacted `docker-credential-gcloud get` checks (always pipe `docker-credential-gcloud get` through the `Secret`-redacting filter in [auth-iam-and-integrations.md](references/auth-iam-and-integrations.md#docker-and-helm-credential-helpers) so the OAuth2 access token is never printed). | Repositories serve production workloads and CI/CD pipelines; unintended IAM or cleanup changes can expose artifacts or delete images. |
| Before any change, show the exact command, the resource it changes, its impact, and how to undo it, then wait for explicit user confirmation. | The user owns the project and production state. |
| Never fix `401` or `403` by granting `allUsers`, `allAuthenticatedUsers`, `roles/editor`, or `roles/owner`. | Grant the narrowest predefined role (`roles/artifactregistry.reader` or `writer`) to the exact principal instead. |
| Keep every `gcloud logging read` bounded with `--freshness` or a UTC timestamp window and `--limit`. | Unbounded log reads are slow and pull excessive data. |
| Redact access tokens, Docker credentials, Secret Manager values, and service account keys before showing outputs or commands. | Logs, `docker login` commands, and credential helpers can expose live secrets. |
| Never auto-install software or modify host files (`~/.docker/config.json`, `.mvn/extensions.xml`) without explicit user approval. | Host and credential config changes must be approved by the user. |
| Base every limit, quota, and error meaning on a linked public doc or verified project output. | Guessing undocumented behavior leads to wrong fixes. |
| For Preview features (Connector repositories, Apt/Yum remote and virtual repositories), check [Artifact Registry release notes](https://docs.cloud.google.com/artifact-registry/docs/release-notes.md) before answering. | Preview capabilities and flags change between releases. |

## Prerequisites

1.  **Google Cloud CLI (`gcloud`).** Verified with version `595.0.0`; see
    [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md).
    If `gcloud` is not installed or the user prefers not to execute commands,
    work in *evidence mode*: give the user the exact read-only commands to run
    and diagnose from the pasted output.
2.  **Authentication.** For local CLI use, authenticate via `gcloud auth login`
    (and `gcloud auth application-default login` for SDKs or the standalone
    `docker-credential-gcr` helper, or set `GOOGLE_APPLICATION_CREDENTIALS` for
    a service account key); never ask the user to paste secrets or key files.
3.  **Project selection & billing.** Ask for the repository's `{project_id}` and
    pass `--project={project_id}` on every command (do not run
    `gcloud config set` on the user's workstation). Verify an active **billing
    account** is attached to the project (even within the free tier); see
    [Artifact Registry pricing](https://cloud.google.com/artifact-registry/pricing).
4.  **API enablement.** Artifact Registry requires
    `artifactregistry.googleapis.com`. Check with
    `gcloud services list --enabled --project={project_id}` (enabling an API via
    `gcloud services enable artifactregistry.googleapis.com` requires user
    approval).
5.  **IAM roles for diagnosis (read-only):** `roles/artifactregistry.reader`,
    `roles/logging.viewer` (plus `roles/logging.privateLogViewer` to read Data
    Access audit logs), `roles/serviceusage.serviceUsageViewer`, and
    `roles/accesscontextmanager.policyReader` (for `vpcsc-config describe`).
6.  **IAM roles for fixes (only after approval):**
    `roles/artifactregistry.writer` (read and push/upload artifacts; prefer
    this over `repoAdmin` unless deletion is needed),
    `roles/artifactregistry.repoAdmin` (`writer` plus ability to delete
    artifacts/tags; use only when deletion is needed),
    `roles/artifactregistry.admin` (repositories, cleanup policies, VPC-SC),
    `roles/resourcemanager.projectIamAdmin` (project IAM bindings),
    `roles/secretmanager.admin` (remote upstream Secret Manager access),
    `roles/accesscontextmanager.policyEditor` (remote `vpcsc-config`
    allow/deny), and `roles/cloudkms.admin` (CMEK KMS bindings).
7.  **Locations.** Repositories are regional or multi-regional (`us`, `europe`,
    `asia`). Always target the repository's actual location—or, when creating
    examples or when no repository exists yet, prefer the user's local or
    configured region (for example via `gcloud config get-value
    artifacts/location` or `compute/region`, falling back to `us-central1`
    only if no local region is known). Verify available locations with
    `gcloud artifacts locations list`; see
    [Repository locations](https://docs.cloud.google.com/artifact-registry/docs/repositories/repo-locations.md)
    and [Cloud locations](https://cloud.google.com/about/locations).

## Workflow

Copy this checklist into your notes and tick it off as you go:

```text
- [ ] 1. Context collected (project, location, repo, exact error, caller identity)
- [ ] 2. Repository format, mode, and project settings inspected
- [ ] 3. Expected or transient states ruled out
- [ ] 4. Bounded Cloud Audit Logs inspected
- [ ] 5. One branch chosen from the classification table
- [ ] 6. Root cause stated with redacted evidence and a public doc link

> 其余上游内容见 references/overflow.md。
