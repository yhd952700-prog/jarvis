---
name: cloud-run-basics
description: "Cloud Run is a fully managed application platform for running your code, function, or container on top of Google's highly scalable infrastructure. It abstracts away infrastructure management, providin"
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
  upstream_path: skills/cloud/cloud-run-basics/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Cloud Run Basics

Cloud Run is a fully managed application platform for running your code,
function, or container on top of Google's highly scalable infrastructure. It
abstracts away infrastructure management, providing four resource types:

1.  **Services:** Responds to HTTP requests sent to a unique and stable
    endpoint, using stateless instances that autoscale based on traffic, events,
    or functions.
2.  **Jobs:** Executes parallelizable tasks that run manually or on a schedule
    to completion.
3.  **Worker pools:** Handles continuous, non-HTTP, pull-based background
    workloads (for example, Kafka, Pub/Sub pull, or RabbitMQ consumers).
4.  **Instances:** Runs individually addressable, long-lived singleton
    containers (`gcloud beta run instances`).

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites

1.  **Authenticate and select a project & default region** (an active billing
    account must be linked to the project, even when using the Cloud Run free
    tier; see [Cloud Locations](https://cloud.google.com/about/locations)):

    ```bash
    gcloud auth login
    gcloud auth application-default login   # Required for Google Cloud client libraries
    gcloud config set project my-project
    gcloud config set run/region europe-west1
    ```

    *Note: As of December 2026, Cloud Run instances are not available in
    `europe-west1`, `us-central1`, or `us-east1`; pass a supported region
    such as `europe-west4` for `gcloud beta run instances` commands.*

2.  **Enable required APIs** (Cloud Run Admin API and Cloud Build API):

    ```bash
    gcloud services enable run.googleapis.com cloudbuild.googleapis.com --quiet
    ```

3.  **Public access under Domain Restricted Sharing:** Use
    `--no-invoker-iam-check` (recommended) to expose a public service without
    adding an `allUsers` IAM binding. For private services, keep
    `--invoker-iam-check` (default) and see
    [Testing private services](https://docs.cloud.google.com/run/docs/triggering/https-request.md).

### Required roles

To deploy and manage Cloud Run resources, grant the deploying principal:

*   **Image deployments:** Cloud Run Developer (`roles/run.developer`) for
    standard deployments, or Cloud Run Admin (`roles/run.admin`, which includes
    `run.services.setIamPolicy`) whenever setting or changing
    `--[no-]invoker-iam-check`, `invoker_iam_disabled`, or `--iap`. Also grant
    Service Account User (`roles/iam.serviceAccountUser`) on the runtime
    service identity (including the default Compute Engine service account),
    Service Usage Consumer (`roles/serviceusage.serviceUsageConsumer`),
    Artifact Registry Reader (`roles/artifactregistry.reader`), and Logs Viewer
    (`roles/logging.viewer`).
*   **Source deployments (`--source`):** Also grant Cloud Run Source Developer
    (`roles/run.sourceDeveloper`) to the deploying principal and Cloud Run
    Builder (`roles/run.builder`) to the Cloud Build service account (by
    default, the Compute Engine default service account):

```bash
gcloud projects add-iam-policy-binding my-project \
    --member=serviceAccount:SERVICE_ACCOUNT_EMAIL_ADDRESS \
    --role=roles/run.builder \
    --quiet
```

Replace `my-project` with your Google Cloud project ID and
`SERVICE_ACCOUNT_EMAIL_ADDRESS` with the Cloud Build service account email.

## Deploy a Cloud Run service

You can deploy your service to Cloud Run by using a container image or deploy
directly from source code using a single Google Cloud CLI command.

> **CRITICAL RULE:** Any deployed code MUST listen on 0.0.0.0 (not 127.0.0.1)
> and use the injected $PORT environment variable (defaults to 8080), or it will
> crash on boot.

### Deploy a container image to Cloud Run

Cloud Run imports your container image during deployment. Cloud Run keeps this
copy of the container image as long as it is used by a serving revision.
Container images are not pulled from their container repository when a new Cloud
Run instance is started.

### Supported container images

You can directly use container images stored in
[Artifact Registry](https://docs.cloud.google.com/artifact-registry/docs/overview.md),
[Docker Hub](https://hub.docker.com/), or public
[GitHub Container Registry (`ghcr.io`)](https://ghcr.io/) repositories. Google
recommends Artifact Registry because Docker Hub and public `ghcr.io` images are
[cached](https://docs.cloud.google.com/artifact-registry/docs/pull-cached-dockerhub-images.md)
for up to one hour.

For private `ghcr.io` repositories or other registries (such as JFrog
Artifactory or Nexus), set up an
[Artifact Registry remote repository](https://docs.cloud.google.com/artifact-registry/docs/repositories/remote-repo.md).

Only consider Docker Hub for popular container images such as
[Docker Official Images](https://docs.docker.com/docker-hub/official_images/)
or [Docker Sponsored OSS images](https://docs.docker.com/docker-hub/dsos-program/).
For higher availability, deploy Docker Hub images through an Artifact Registry
remote repository.

To deploy a container image, run:

```bash
gcloud run deploy SERVICE_NAME \
    --image IMAGE_URL \
    --region europe-west1 \
    --no-invoker-iam-check \
    --quiet
```

Replace the following:

*   `SERVICE_NAME`: Name of the service (49 characters or less, unique per
    region and project). Created automatically if it does not exist. Always
    supply `SERVICE_NAME` and `--region` (or set `gcloud config set run/region`)
    when using `--quiet`.
*   `IMAGE_URL`: Reference to the container image, for example,
    `us-docker.pkg.dev/cloudrun/container/hello:latest`. For Artifact Registry,
    the repository `REPO_NAME` must already exist
    (`LOCATION-docker.pkg.dev/PROJECT_ID/REPO_NAME/PATH:TAG`). If you omit
    `--image`, `gcloud run deploy` deploys from source code.

### Deploy from source code

There are two ways to deploy your service from source:

*   **Deploy from source with build (default):** Uses Google Cloud buildpacks
    and Cloud Build to build container images from source without requiring
    Docker locally.

    *   With automatic base image updates enabled (requires
        [Google Cloud buildpacks base images](https://docs.cloud.google.com/docs/buildpacks/base-images.md)):

        ```bash
        gcloud run deploy SERVICE_NAME \
            --source . \
            --base-image BASE_IMAGE \
            --automatic-updates \
            --region europe-west1 \
            --quiet
        ```

    *   Using a `Dockerfile` (Cloud Build builds the `Dockerfile` in the cloud
        and deploys the resulting image):

        ```bash
        gcloud run deploy SERVICE_NAME \
            --source . \
            --region europe-west1 \
            --quiet
        ```

*   **Deploy from source without build (Preview):** Deploys artifacts directly
    to Cloud Run, bypassing Cloud Build for faster iteration:

> 其余上游内容见 references/overflow.md。
