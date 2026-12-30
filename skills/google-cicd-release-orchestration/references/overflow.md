Deploy will monitor alert policies defined in Google Cloud Observability for any
incidents that were triggered after the application was deployed.

This feature can be used alongside automation to enable automatic rollbacks if
the application deployment triggers alert policies.

This section covers how to update the user's `DeliveryPipeline` to leverage this
feature.

### Constraints & Rules

A `DeliveryPipeline` MUST already be defined or being designed in the current
context.

### Step 0: Prerequisites

Cloud Deploy **requires** the Google Cloud Observability alerting policies to be
defined before they can be referenced in the `DeliveryPipeline`.

1.  Prompt the user whether they have existing alerting policies defined for the
    application. **DO NOT** assume that existing alerting policies are
    applicable to the application being deployed.
2.  If the user does not have alerting policies defined for the application,
    help the user generate them.
    -   **If Cloud Run**: Use
        [basic-cloudrun-alerts.md](references/basic-cloudrun-alerts.md) as a
        reference.

### Step 1: Update the pipeline definition

1.  Identify the duration for which the metrics analysis should run after the
    application is deployed (e.g., 30 minutes).
2.  Identify which alerting policies Cloud Deploy should monitor for incidents.
3.  Update the `DeliveryPipeline` definition in the `clouddeploy.yaml` file to
    include analysis configuration.
    -   Use [configure-pipelines.md](references/configure-pipelines.md) as a
        reference when updating the `DeliveryPipeline` definition.

### Step 2: Validate the clouddeploy.yaml file

Ensure that the `clouddeploy.yaml` file is valid. See
https://docs.cloud.google.com/deploy/docs/config-files.md for the schema.

### Step 3: Apply the pipeline changes

Run the following command to update the Cloud Deploy `DeliveryPipeline`:

```bash
gcloud deploy apply --file=clouddeploy.yaml --region=<REGION> --project=<PROJECT_ID>
```

### Step 4: Setup IAM permissions

Use [iam-permissions.md](references/iam-permissions.md) as a reference to set up
the necessary IAM permissions for analysis.

## Release Management

This section covers the various aspects of managing Cloud Deploy `Release`
resources.

### Constraints & Rules

In order to manage releases, a `DeliveryPipeline` MUST already be defined and
configured in Cloud Deploy. Determine whether a delivery pipeline is defined by
checking for a `clouddeploy.yaml` file and checking if the resources exist in
Cloud Deploy or ask the user directly.

**Required Context**:

-   **Project ID**: The Google Cloud project ID of the `DeliveryPipeline`.
-   **Region**: The region of the `DeliveryPipeline` (e.g., `us-central1`).
-   **Delivery Pipeline ID**: The `DeliveryPipeline` ID.

### Create a release

**Use case**: The user wants to deploy a new version of their application.

**Required Context**: Before creating a `Release`, you **MUST** know whether the
users runtime manifests are using a placeholder for the container image and the
value of the placeholder. This is **CRITICAL** for build artifact substitution
in Cloud Deploy. Check the users runtime manifests or ask the user directly. See
examples in
[basic-cloudrun-manifests.md](references/basic-cloudrun-manifests.md) and
[basic-k8s-manifests.md](references/basic-k8s-manifests.md).

Run the following command to create a `Release` for the `DeliveryPipeline`:

```bash
gcloud deploy releases create release-$DATE-$TIME --delivery-pipeline=<DELIVERY_PIPELINE_ID> --region=<REGION> --project=<PROJECT_ID>
```

If the user is leveraging build artifact substitution with a placeholder in the
image field of the runtime manifests then use the `--images` flag:

```bash
gcloud deploy releases create release-$DATE-$TIME --delivery-pipeline=<DELIVERY_PIPELINE_ID> --region=<REGION> --project=<PROJECT_ID> --images <IMAGE_PLACEHOLDER>=<IMAGE_URI>
```

**CRITICAL**: If the `skaffold.yaml` is not in the current directory, use the
`--source` flag to specify the directory where the `skaffold.yaml` file is
located.

Reference documentation for `gcloud deploy releases create`:
https://docs.cloud.google.com/sdk/gcloud/reference/deploy/releases/create.

### Promote a release

**Use case**: The user wants to promote the application to the next target
environment in the `DeliveryPipeline` progression sequence.

Run the following command to promote a `Release` to the next target in the
`DeliveryPipeline` progression sequence:

```bash
gcloud deploy promote --release=<RELEASE_ID> --delivery-pipeline=<DELIVERY_PIPELINE_ID> --region=<REGION> --project=<PROJECT_ID>
```

**TIP**: Use a short <RELEASE_ID> since the command will auto-generate a
`Rollout` ID (with a 63 character limit) in the format:
`<RELEASE_ID>-to-<TARGET_ID>`.

Reference documentation for `gcloud deploy releases promote`:
https://docs.cloud.google.com/sdk/gcloud/reference/deploy/releases/promote.

### Monitor a release

**Use case**: Monitor the status of a release across a `DeliveryPipeline`.

Monitoring a release across a `DeliveryPipeline` consists of checking the status
of both the `Release` resource and its child `Rollout` resource(s). Always
ensure that the `Release` has completed successfully before checking the status
of the `Rollout`.

### Troubleshoot

#### Release failed

Get the release to determine which of the target renders failed and inspect the
failure message and failure cause. Additionally the target renders contain a
Cloud Build reference where the target render was executed. Retrieve the build
logs to determine the root cause of the failure.

#### Rollout failed

Get the rollout to determine which of the jobs failed and inspect the failure
message and failure cause. Additionally the `Rollout` contains a Cloud Build
reference where the failed job was executed. Retrieve the build logs to
determine the root cause of the failure.

*   **Binary Authorization (`BinAuthz`) Failure Interpretation on Promotion to
    Production**: If a rollout or promotion to `prod` fails because Binary
    Authorization blocked the image (e.g., Cloud Run
    `BinaryAuthorizationCheckFailed` or GKE
    `imagepolicywebhook.image-policy.k8s.io` admission denial), automatically
    inspect and interpret the Binary Authorization evaluation results for the
    user:

    1.  Check Cloud Audit Logs for the exact BinAuthz denial reason:

        ```bash
        gcloud logging read 'logName:"cloudaudit.googleapis.com%2Fpolicy" OR protoPayload.serviceName="binaryauthorization.googleapis.com" OR protoPayload.status.message:"Binary Authorization"' \
          --project=<PROJECT_ID> --limit=10 --format=json --quiet
        ```
    2.  Inspect the active Binary Authorization policy and platform policies
        (`gcloud container binauthz policy export --project=<PROJECT_ID>` and
        `gcloud beta container binauthz policy list --platform=<cloudRun|gke>
        --project=<PROJECT_ID>`), and if a platform policy is used, evaluate it
        against the image digest (`gcloud beta container binauthz policy
        evaluate <POLICY_ID> --platform=<cloudRun|gke> --project=<PROJECT_ID>
        --image=<DIGEST_URI>`).
    3.  Cross-check existing attestations (`gcloud container binauthz
        attestations list --artifact-url="https://<DIGEST_URI>"
        --project=<PROJECT_ID>`) and Artifact Analysis provenance/vulnerability
        findings (`gcloud artifacts docker images describe <DIGEST_URI>
        --show-provenance --show-package-vulnerability --project=<PROJECT_ID>`).
    4.  Clearly explain which policy rule, missing attestation
        (`<ATTESTOR_NAME>`), provenance check, or CVE severity threshold blocked
        the promotion and provide actionable remediation steps.

## Resource Cleanup & Teardown

Cloud Deploy pipelines, staging Cloud Storage buckets, Cloud Build executions,
and target Cloud Run / GKE runtimes incur charges (an active billing account is
required even within free tiers; see
[Google Cloud Pricing](https://cloud.google.com/pricing)). Always obtain
explicit user confirmation before deleting resources:

*   **Delivery Pipeline & Targets**: `gcloud deploy delete
    --file=clouddeploy.yaml --force --region=<REGION> --project=<PROJECT_ID>`
    (or `gcloud deploy delivery-pipelines delete <DELIVERY_PIPELINE_ID> --force
    --region=<REGION> --project=<PROJECT_ID>`)
*   **Alerting Policies**: `gcloud alpha monitoring policies delete <POLICY_ID>
    --project=<PROJECT_ID>`
