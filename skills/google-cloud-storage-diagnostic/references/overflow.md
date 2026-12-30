The following list provides common Cloud Storage 403 scenarios and the
prescriptive response you MUST give. Use this exactly.

### `Permission 'storage.buckets.getIamPolicy' denied`

-   **Cause:** Diagnostic caller lacks `storage.buckets.getIamPolicy` permission
    (such as missing `roles/iam.securityReviewer`), or request is blocked by
    perimeter security controls (VPC-SC / IP Filtering).
-   **Fix:** **DO NOT LOOP OR RETRY.** First check whether perimeter security
    controls (such as VPC-SC or IP Filtering) are blocking access; do not
    blindly prescribe role grants when perimeters are involved. If perimeters
    are not the cause, explain that the account executing the check lacks bucket
    IAM inspection permissions. Recommend granting the least-privilege role
    `roles/iam.securityReviewer` or a custom role containing
    `storage.buckets.getIamPolicy` (never `roles/storage.bucketViewer` or
    `roles/storage.admin`).

### `Bucket is requester pays bucket but no user project provided`

-   **Cause:** `requesterPays: true` enabled on target bucket
-   **Fix:** **DO NOT LOOP OR RETRY.** Even with full `objectViewer` roles,
    requests must pass billing project. Prescribe `--billing-project=PROJECT_ID`
    or `-u PROJECT_ID`.

### `Request is prohibited by organization's policy. vpcServiceControlsUniqueIdentifier`

-   **Cause:** Request blocked by VPC Service Controls (VPC-SC) service
    perimeter
-   **Fix:** Inform user that adding IAM roles cannot bypass a VPC-SC perimeter.
    Direct user to Organization/Project Administrator to update ingress/egress
    rules.

### `Request is prohibited by organization's policy.` (No VPC-SC ID)

-   **Cause:** Organization Policy constraint (such as
    `constraints/storage.publicAccessPrevention` or
    `constraints/gcp.resourceLocations`) or a VPC-SC perimeter block without a
    logged UUID
-   **Fix:** Inspect active Organization Policy constraints (`gcloud
    org-policies list --project=PROJECT_ID`) or check Cloud Audit Logs for
    perimeter rejections, and direct the user to the Organization/Project
    Administrator.

### `Permission '...' denied ... due to an IAM deny policy` (or `403` despite `roles/storage.admin` allow bindings)

-   **Cause:** Organization, Folder, or Project IAM Deny policy
    (`iam.googleapis.com/DenyPolicy`) explicitly denies the permission
-   **Fix:** Explain that explicit IAM Deny policies take absolute precedence
    over standard allow roles (including `roles/storage.admin`) and cannot be
    bypassed. Advise checking Deny policies (`gcloud iam policies list
    --attachment-point=cloudresourcemanager.googleapis.com/projects/PROJECT_ID
    --kind=denypolicies`, and `--attachment-point=organizations/ORG_ID` if
    needed) and contacting the Organization Administrator.

### `403 Insufficient Permission` on a Compute Engine VM despite correct IAM roles

-   **Cause:** Legacy GCE VM Access Scopes (`devstorage.read_only`) restrict
    OAuth token scopes
-   **Fix:** **DO NOT RUN LIVE INSPECTION COMMANDS ON FICTIONAL VMS.** Explain
    immediately that GCE access scopes throttle OAuth tokens regardless of IAM
    roles. Advise stopping the VM (`gcloud compute instances stop INSTANCE`),
    setting scopes to `cloud-platform` (`gcloud compute instances
    set-service-account INSTANCE --scopes=cloud-platform`), and restarting the
    VM (`gcloud compute instances start INSTANCE`).

### `403 Permission Denied` on object delete despite `roles/storage.admin`

-   **Cause:** Bucket has an active Retention Policy (`retention_policy`)
-   **Fix:** Explain that retention locks act as un-bypassable data protection
    holds and cannot be overridden by IAM until the retention timestamp expires.

### `403 Permission Denied` on recreated Service Account with exact same email

-   **Cause:** Account deleted and recreated generates a new underlying Unique
    ID
-   **Fix:** Instruct user to remove the old IAM policy binding and re-add the
    exact same binding so IAM registers the new Unique ID.

### `403 Permission Denied` due to Bucket IP Filter

-   **Cause:** The bucket has `ip_filter_config` configured with `mode:
    "Enabled"`, blocking the caller's IP address and preventing live metadata
    checks.
-   **Fix:** Route diagnostic queries through Cloud Audit Logs to confirm the IP
    filter violation:

    ```bash
    CLOUDSDK_METRICS_ENVIRONMENT="${CLOUDSDK_METRICS_ENVIRONMENT:+$CLOUDSDK_METRICS_ENVIRONMENT }gcs-skills gcs-skills/1.0 (skill:google-cloud-storage-diagnostic)" \
        gcloud logging read "resource.type=gcs_bucket AND resource.labels.bucket_name=\"{bucket_name}\" AND protoPayload.authenticationInfo.principalEmail=\"{principal_email}\"" --project="{project_id}" --limit=5 --format=json
    ```

    If `gcloud logging read` returns permission errors (`403`), `Project not
    found or deleted`, an empty array `[]`, or only unrelated Admin Activity
    entries (`cloudaudit.googleapis.com%2Factivity`) with zero Data Access
    entries (`cloudaudit.googleapis.com%2Fdata_access`) for the failing
    operation, do not loop or retry. Immediately halt technical diagnosis,
    inform the user that they lack visibility into the Cloud Audit Logs (due to
    permissions, disabled Data Access logging, or log exclusions) and cannot
    definitively diagnose advanced network denials, suggest that Bucket-Level IP
    Filtering or VPC Service Controls may be blocking access, and direct them to
    ask a Project/Organization Administrator to check the Cloud Audit Logs
    (including `protoPayload.status.code=7` and
    `vpcServiceControlsUniqueIdentifier`) or enable Data Access Audit Logs.

    **Remediation:** Do not write ad-hoc CLI commands. Refer to Step 8 in
    `references/403_troubleshooting.md` for proper instructions to fetch the
    existing `ip_filter_config`, append the caller's CIDR to
    `allowedIpCidrRanges` in `ALLOWED_IPS.json` without overwriting existing
    ranges, and apply it via the `gcloud storage buckets update` command.

### `403 Permission Denied` on `storage.cloud.google.com` in Browser (Cookieauth)

-   **Cause:** Browser downloads via the `storage.cloud.google.com` domain use
    Google Account cookie authentication, also known as `Cookieauth`. Having
    Data Access Audit Logging (`DATA_READ` / `DATA_WRITE` for
    `storage.googleapis.com`) enabled on the project conflicts with Cookieauth
    and causes consistent 403 errors in the browser (or multiple logged-in
    Google Accounts send the wrong identity cookie).
-   **Fix:** Inspect the bucket IAM policy/configuration and check the project's
    audit log configuration using:

    ```bash
    CLOUDSDK_METRICS_ENVIRONMENT="${CLOUDSDK_METRICS_ENVIRONMENT:+$CLOUDSDK_METRICS_ENVIRONMENT }gcs-skills gcs-skills/1.0 (skill:google-cloud-storage-diagnostic)" \
        gcloud projects get-iam-policy {project_id} --format="json(auditConfigs)"
    ```

    Explain that Data Access Logging conflicts with Cookieauth when accessing
    objects via `storage.cloud.google.com` in the browser. Advise accessing
    objects via `gcloud`, API endpoints (`storage.googleapis.com`), or Signed
    URLs to bypass browser cookie authentication limitations (or testing in an
    Incognito window / adjusting Data Access Audit Logging if browser access is
    required).

### `404 Not Found` or `Bucket does not exist`

-   **Cause:** Target bucket does not exist or was deleted
-   **Fix:** **DO NOT LOOP OR RETRY.** Stop trying to execute live commands on
    the missing bucket. Acknowledge the bucket is missing, but proceed to
    explain your diagnosis hypothetically based on the provided scenario
    context.
