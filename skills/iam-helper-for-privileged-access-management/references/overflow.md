    already exists. Would you like to view its details or update it instead?
    (View / Update / Exit)"*
*   **If NOT_FOUND:** Load the template
    [assets/entitlement_template.yaml](assets/entitlement_template.yaml).
    Generate IDs in lowercase using hyphen separators derived from the role name
    (e.g., `compute-admin` for `roles/compute.admin`). **Note:**
    *   You may specify multiple IAM roles under `roleBindings`.
    *   You may also include an optional IAM `conditionExpression` for each role binding.
    *   Legacy basic roles (e.g., `roles/viewer`, `roles/editor`, `roles/owner`)
        are NOT supported. Instead, use the basic roles (`roles/reader`,
        `roles/writer`, `roles/admin`). Ensure you select a valid predefined,
        custom, or basic role.
*   Set `maxRequestDuration` based on user specification (e.g. `"28800s"` for 8
    hours, `"3600s"` for 1 hour). If unspecified by the user, default to
    `"14400s"` (4 hours). If manual approval is specified by policy or requested
    by the user, configure the `approvalWorkflow` block in `entitlement.yaml`.
    Preserve `requesterJustificationConfig: {unstructured: {}}`.
*   Prompt: *"You are about to create the PAM Entitlement `ENTITLEMENT_ID`. Do
    you approve this creation? (Yes/No)"*
*   Deploy:

```bash
gcloud pam entitlements create ENTITLEMENT_ID \
    --location=global \
    --entitlement-file=entitlement.yaml \
    --project=PROJECT_ID
```

### 2. Read Entitlements

Run these read operations autonomously:

List all entitlements at a single scope:

```bash
gcloud pam entitlements list \
    --location=global \
    --project=PROJECT_ID
```

To list all entitlements defined across the entire resource hierarchy (project, ancestor folders, and organization), use the hierarchy listing script:

```bash
bash scripts/list_entitlements_hierarchy.sh --project=PROJECT_ID
```
*(Or pass `--folder=FOLDER_ID` or `--organization=ORGANIZATION_ID`).*

Describe target entitlement:

```bash
gcloud pam entitlements describe ENTITLEMENT_ID \
    --location=global \
    --project=PROJECT_ID
```

### 3. Update Entitlement

1.  Run the `export` command to generate the current config (which includes the `etag`):

    ```bash
    gcloud pam entitlements export ENTITLEMENT_ID \
        --location=global \
        --project=PROJECT_ID > {scratch}/updated_entitlement.yaml
    ```

    If missing, offer to run `list` or exit.

2.  Edit the exported `{scratch}/updated_entitlement.yaml` file to apply the requested changes (e.g., updating
    `maxRequestDuration`, `approvalWorkflow`, or `eligibleUsers`). Do not alter the `etag`.

3.  Prompt: *"You are about to update the PAM Entitlement `ENTITLEMENT_ID`. Do
    you approve this update? (Yes/No)"*

4.  Execute:

```bash
gcloud pam entitlements update ENTITLEMENT_ID \
    --location=global \
    --entitlement-file={scratch}/updated_entitlement.yaml \
    --project=PROJECT_ID
```

### 4. Delete Entitlement

1.  Verify existence using `describe`. If missing, offer list/exit.
2.  **Safety Check:** An entitlement cannot be deleted if there are open grants.
    Before deleting, search for any `ACTIVE` or `SCHEDULED` grants:

    ```bash
    gcloud pam grants list \
        --entitlement=ENTITLEMENT_ID \
        --location=global \
        --project=PROJECT_ID \
        --filter="state:(ACTIVE, SCHEDULED)"
    ```

    If any open grants are found, prompt the user for permission to revoke them: *"There are active or scheduled grants on this entitlement. Do you authorize me to revoke them so the entitlement can be deleted? (Yes/No)"*

    If Yes, revoke them:

    ```bash
    gcloud pam grants revoke GRANT_ID \
        --entitlement=ENTITLEMENT_ID \
        --location=global \
        --project=PROJECT_ID \
        --reason="Revoking to delete entitlement"
    ```

3.  Prompt: *"You are about to permanently delete the PAM Entitlement
    `ENTITLEMENT_ID`. Do you approve this deletion? (Yes/No)"*

4.  Execute:

```bash
gcloud pam entitlements delete ENTITLEMENT_ID \
    --location=global \
    --project=PROJECT_ID
```

--------------------------------------------------------------------------------

## Mode 3: Approver Workflow {#mode-3}

When an Approver needs to review, approve, or reject pending grant requests,
load and follow the detailed instructions in
[`references/approver.md`](references/approver.md).

--------------------------------------------------------------------------------

## Supporting Links & Resources {#supporting-links}

For further information on working with Privileged Access Manager, refer to:

*   [Google Cloud Privileged Access Manager Overview][pam-overview]
*   [Setting up PAM Entitlements][pam-create]
*   [Requesting and auditing PAM Grants][pam-grants]
*   [gcloud SDK pam Reference Guide][pam-gcloud]

[pam-overview]: https://cloud.google.com/iam/docs/pam-overview
[pam-create]: https://cloud.google.com/iam/docs/pam-create-entitlements
[pam-grants]: https://cloud.google.com/iam/docs/pam-request-temporary-elevated-access
[pam-gcloud]: https://cloud.google.com/sdk/gcloud/reference/pam
