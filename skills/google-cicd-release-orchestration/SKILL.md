---
name: google-cicd-release-orchestration
description: "**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md)."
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
  upstream_path: skills/cloud/google-cicd-release-orchestration/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cloud Deploy Pipelines

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Overview

This skill encompasses the entire lifecycle of Cloud Deploy for a user, from
designing and creating delivery pipelines to managing releases and debugging
release failures.

**All** Workflows require the `clouddeploy.googleapis.com` API to be enabled.

## Prerequisites

Ensure the following prerequisites are satisfied before executing live commands
(auto-populated values from `deployment-config.json` take precedence):

*   **CLI & Billing**: Install the
    [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
    (`gcloud`, `skaffold`, plus `kubectl` for GKE) and attach an active
    **billing account** to the target project.
*   **Authentication & Project**: Authenticate via `gcloud auth login` and
    `gcloud auth application-default login` (or set
    `GOOGLE_APPLICATION_CREDENTIALS`), then set the project and region (e.g.,
    `us-central1`; see
    [Cloud Locations](https://cloud.google.com/about/locations)):
    `gcloud config set project <PROJECT_ID>` and
    `gcloud config set compute/region <REGION>`.
*   **API Enablement & IAM**: Enable required APIs (with user confirmation) via
    `gcloud services enable clouddeploy.googleapis.com cloudbuild.googleapis.com
    artifactregistry.googleapis.com run.googleapis.com container.googleapis.com
    monitoring.googleapis.com`, and verify target IAM roles per
    [iam-permissions.md](references/iam-permissions.md).

## Workflow: Designing a Pipeline

This workflow provides steps for designing a Cloud Deploy `DeliveryPipeline`.

### Constraints & Rules

1.  **NO PLACEHOLDERS**: Never generate YAML with placeholders like
    `<PROJECT_ID>`. Ask the user for values first.
2.  **Context First**: Always check existing files and conversation context
    before asking.
3.  **Step-by-Step**: Perform the steps one at a time. The goal is to guide the
    user through designing a delivery pipeline.

### Step 0: Prerequisites

**Required Context**: Before generating ANY configuration for this workflow,
first check `.gcp-deploy/deployment-config.json` (pulled from the organization's
source control config repository—**GitHub**, **GitLab**, **Bitbucket**, or any
Git provider—per
[how_to_load_deployment_config.md](references/how_to_load_deployment_config.md)
and [sample-deployment-config.json](references/sample-deployment-config.json))
and local `gcp-deploy.json` to automatically populate the values below. Ask the
user strictly for any information still missing:

-   **Project ID**: The Google Cloud project ID for the Cloud Deploy resources.
-   **Region**: The region for the Cloud Deploy resources (e.g., `us-central1`).
-   **Application Name**: The name of the application that will be deployed. Use
    the application name to generate the names of the Cloud Deploy resources,
    such as `DeliveryPipeline` and `Target` resources.
-   **Runtime**: Either Cloud Run or Google Kubernetes Engine (GKE).
    -   **If Cloud Run**: The Cloud Run project and location.
    -   **If GKE**: The GKE cluster name.

### Step 1: Define the target environments

1.  Identify the number of deployment environments (e.g., dev, staging,
    production).
2.  Identify if promotions should require user approval.
3.  Define each of the deployment environments as Cloud Deploy `Target`
    resources in a `clouddeploy.yaml` file.
    -   Use [configure-targets.md](references/configure-targets.md) as a
        reference when generating the resource YAML.
    -   Always prefix target IDs with the application name provided by the user
        (e.g., `[app-name]-[env]`) to prevent resource name collisions when
        multiple applications are deployed to different environments. For
        example, if the user wants to deploy an application named "hello-world"
        to test and prod environments, then use "hello-world-test" and
        "hello-world-prod" as the `Target` IDs.

### Step 2: Define the delivery pipeline

1.  Identify whether the user wants to use a canary deployment strategy for any
    of the target environments.
2.  Define the Cloud Deploy `DeliveryPipeline` in the `clouddeploy.yaml` file.
    -   Use [configure-pipelines.md](references/configure-pipelines.md) as a
        reference when generating the resource YAML.
    -   Use application name as the `DeliveryPipeline` ID.

### Step 3: Define automations

1.  Identify whether the user wants to automatically rollback if any failures
    occur during the rollout.
2.  **If the user specified multiple deployment environments in the previous
    step**
    -   Identify if they want automatic promotions between deployment
        environments.
3.  **If the user specified a canary deployment strategy in the previous step**
    -   Identify if they want to automatically advance the rollout through the
        phases after a wait period.
4.  Define the Cloud Deploy `Automation` resources in the `clouddeploy.yaml`
    file.
    -   Use [configure-automations.md](references/configure-automations.md) as a
        reference when generating the resource YAML.

### Step 4: Validate the clouddeploy.yaml file

Ensure that the `clouddeploy.yaml` file is valid. See
https://docs.cloud.google.com/deploy/docs/config-files.md for the schema.

### Step 5: Create the delivery pipeline

Run the following command to create the Cloud Deploy `DeliveryPipeline` and
associated resources, using the values collected in Step 0:

```bash
gcloud deploy apply --file=clouddeploy.yaml --region=<REGION> --project=<PROJECT_ID>
```

### Step 6: Create a skaffold.yaml file and runtime manifests

**Required Context**: Before generating a `skaffold.yaml` file, you **MUST**
know if the user has manifests for the runtime they are deploying to.

1.  **If the user does not have runtime manifests**: Generate some basic ones
    based on the runtime.
    -   **If Cloud Run**: Generate a Cloud Run manifest. Use
        [basic-cloudrun-manifests.md](references/basic-cloudrun-manifests.md) as
        a reference.
    -   **If GKE**: Generate a Kubernetes `Deployment` and `Service` manifest.
        Use [basic-k8s-manifests.md](references/basic-k8s-manifests.md) as a
        reference.
2.  Create a `skaffold.yaml` file required to create a Cloud Deploy `Release`
    for the `DeliveryPipeline`.
    -   Use [configure-skaffold.md](references/configure-skaffold.md) as a
        reference when generating the `skaffold.yaml` file.
    -   **For multi-environment pipelines**: You must define a Skaffold profile
        for each Cloud Deploy target environment, named to match the target ID
        exactly. Do NOT use generic names like 'staging' or 'prod' for profile
        names unless they match the target IDs.

### Step 7: Setup IAM permissions

Use [iam-permissions.md](references/iam-permissions.md) as a reference to set up
the necessary IAM permissions based on the `DeliveryPipeline` defined.

## Workflow: Add Google Observability Alert Policy Analysis to a Pipeline

Cloud Deploy integrates with Google Cloud Observability to provide metrics
analysis when deploying an application. When the application is deployed, Cloud
