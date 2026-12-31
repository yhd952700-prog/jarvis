
  *(Supported `RestrictionType` values: `ALLOW_COMPLIANT_RESOURCES`, `APPEND_COMPLIANT_RESOURCES`, or `ALLOW_ALL_GCP_RESOURCES`).*

## Workflow 2: List & Describe Assured Workloads workloads (`gcloud`)


1. **List Workloads (`ListWorkloads`):**
   ```bash
   gcloud assured workloads list --organization={org_id} --location={location} \
     [--filter="{filter_expression}"] [--limit={limit}] [--page-size={page_size}] --format=json
   ```
2. **Describe a Specific Workload (`GetWorkload`):**
   ```bash
   gcloud assured workloads describe {workload_id} --organization={org_id} --location={location} --format=json
   ```
   *(Or pass the full resource name `organizations/{org_id}/locations/{location}/workloads/{workload_id}`).*
   * **Key `describe` Output Fields:** `name`, `displayName`, `complianceRegime`, `partner`, `resources` (provisioned `CONSUMER_FOLDER` folder ID, `CONSUMER_PROJECT`, `ENCRYPTION_KEYS_PROJECT`, and `KEYRING`), `etag` (optimistic concurrency token required for `update`/`delete`), `compliantButDisallowedServices`, `kajEnrollmentState`, `saaEnrollmentResponse`, `violationNotificationsEnabled`, and `labels`.

## Workflow 3: Delete an Assured Workloads workload (`DeleteWorkload`)

An Assured Workloads workload **cannot** be deleted while its provisioned Cloud Resource Manager folder (`folders/{folder_id}`) or child projects still exist (`FAILED_PRECONDITION: Workload is not empty` / `ERROR_CODE_WORKLOAD_NOT_EMPTY`). Never run `gcloud assured workloads delete` before deleting the provisioned folder and its child projects.

2. **Confirm & Execute Ordered Deletion Sequence:** Obtain explicit user confirmation, then run in strict bottom-up order:
   ```bash
   # Step 1: Delete child projects inside the workload folder first
   gcloud projects delete {project_id} --quiet

   # Step 2: Delete the provisioned Assured Workloads folder
   gcloud resource-manager folders delete {folder_id}

   # Step 3: Delete the Assured Workloads workload after folder deletion propagates
   gcloud assured workloads delete {workload_id} --organization={org_id} --location={location} --quiet
   ```
   * **Propagation Delay & `--etag` Note:** Folder deletion state (`DELETE_REQUESTED`) can take a brief propagation delay (15–60s) before Assured Workloads recognizes the folder as deleted. If `ERROR_CODE_WORKLOAD_NOT_EMPTY` transiently persists after deleting the folder, wait 15–20 seconds and retry `gcloud assured workloads delete` **without** a stale `--etag` (as deleting underlying resources changes the workload's concurrency token).

## Workflow 4: Update an Assured Workloads workload (`UpdateWorkload` & Compliance Updates)

### 4A. Update Workload Metadata & Notifications (`gcloud assured workloads update`)

* **Updatable Fields (at least one required):**
  * `--display-name="{new_display_name}"`: 4–30 characters (`[a-zA-Z0-9 -]`, no trailing spaces).
  * `--labels=key1=val1,key2=val2`: Replaces the workload's label map (include existing labels to preserve them).
  * `--violation-notifications-enabled=true|false`: Enables or disables email notifications for organization policy compliance violations to Essential Contacts (Legal category).
  * `--etag={etag}`: Current concurrency token from `describe`/`list`.
* **Immutable Fields (Cannot Be Modified After Creation):** `complianceRegime`, `location`, `billingAccount`, and `partner` are immutable. `gcloud assured workloads update` **cannot** change a workload's `complianceRegime` or `location` in-place; changing regimes requires creating a new Assured Workloads workload.
  ```bash
  gcloud assured workloads update {workload_id} --organization={org_id} --location={location} \
    [--display-name="{new_display_name}"] [--labels=key1=val1,key2=val2] \
    [--violation-notifications-enabled=true|false] [--etag={etag}] --format=json
  ```

### 4B. List & Apply Compliance Posture Updates (`updates.list` & `updates.apply`)


* **`AVAILABLE` vs. `WITHDRAWN` Update States:**
  * **`AVAILABLE` (One Update Per Constraint):** Each `AVAILABLE` update record corresponds to an individual organization policy constraint update (`details.orgPolicyUpdate.suggestedPolicy.constraint`). If multiple updates are `AVAILABLE`, each corresponds to a different constraint and must be applied individually (or sequentially via `--update-id=ALL`)—applying the newest update does **not** apply older `AVAILABLE` updates for other constraints.
  * **`WITHDRAWN` (Superseded):** When a newer policy update supersedes an older unapplied update for the same constraint, Assured Workloads marks the older update `WITHDRAWN`. Filter for state `AVAILABLE` and never apply `WITHDRAWN` updates.
* **Python Discovery API Pattern (`updates.list`, `updates.apply`, & LRO Polling):**
  ```python
  import time
  from google.api_core.client_options import ClientOptions
  from googleapiclient import discovery

  service = discovery.build(
      "assuredworkloads",
      "v1",
      client_options=ClientOptions(
          api_endpoint=f"https://{location}-assuredworkloads.googleapis.com"
      ),
  )
  parent = f"organizations/{org_id}/locations/{location}/workloads/{workload_id}"

  # 1. List updates and filter for AVAILABLE state
  resp = (
      service.organizations()
      .locations()
      .workloads()
      .updates()
      .list(parent=parent)
      .execute()
  )
  available = [u for u in resp.get("updates", []) if u.get("state") == "AVAILABLE"]

  # 2. Apply each AVAILABLE update and poll the returned Long-Running Operation (LRO)
  for update in available:
    op = (
        service.organizations()
        .locations()
        .workloads()
        .updates()
        .apply(name=update["name"], body={})
        .execute()
    )
    while not op.get("done", False):
      time.sleep(3)
      op = (
          service.organizations()
          .locations()
          .operations()
          .get(name=op["name"])
          .execute()
      )
  ```



### Troubleshooting `Folder creation was unsuccessful. Please try again.` (LRO Inspection)

When `gcloud assured workloads create` fails with the generic message `Folder creation was unsuccessful. Please try again.`, do **not** blindly retry. Inspect the failed Long-Running Operation (LRO) in the same organization and location to retrieve the specific `ErrorInfo.reason`:
```bash
gcloud assured operations list --organization={org_id} --location={location} --format=json
gcloud assured operations describe {operation_id} --organization={org_id} --location={location} --format=json
```

**Common Folder Creation Preconditions to Check in the LRO Error:**
* **Duplicate sibling folder display name (`ERROR_CODE_FOLDER_NAME_UNIQUENESS`):** A sibling folder with the same `--display-name` already exists under the target parent (`organizations/{org_id}` or `folders/{parent_folder_id}`). Choose a unique `--display-name` or a different `--provisioned-resources-parent`.
* **Nesting inside an existing Assured Workloads folder (`ERROR_CODE_INVALID_PROVISIONED_RESOURCES_PARENT`):** Assured Workloads folders cannot be nested inside another Assured Workloads folder. Specify a standard non-workload parent folder or omit `--provisioned-resources-parent`.
* **Folder quota or nesting depth limit (`ERROR_CODE_FOLDER_CREATION_PRECONDITION_FAILED`):** The target parent reached the Cloud Resource Manager 300 direct child-folder quota or the 10-level folder nesting depth limit.

## Reference Documentation

* **[references/regimes.md](references/regimes.md):** Complete table of all 45 Assured Workloads V1 compliance regimes, modern `DATA_BOUNDARY_FOR_*` enums, legacy aliases, partner enums, and supported regional/multi-regional locations.
* **Official Google Cloud Documentation:** [Assured Workloads Overview](https://docs.cloud.google.com/assured-workloads/docs/overview.md), [Supported Locations & Data Boundaries](https://docs.cloud.google.com/assured-workloads/docs/locations.md), [Assured Workloads Pricing](https://cloud.google.com/assured-workloads/pricing), [Apply Workload Updates](https://docs.cloud.google.com/assured-workloads/docs/apply-updates.md), [Sovereign Controls by Partners Overview](https://cloud.google.com/sovereign-controls-by-partners/docs/overview), [Sovereign Controls by Partners Locations](https://cloud.google.com/sovereign-controls-by-partners/docs/locations).
