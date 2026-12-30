    the `projects/` prefix. Optional: policies default to a `{{PROJECT}}`
    placeholder.
-   `--quota_project` (Optional): Google Cloud Project ID to bill PolicyAssist
    API calls to. Defaults to the ADC quota project.
-   `--runtime` (Optional): The runtime the code is deployed to: `cloud_run`,
    `gke` or `agent_runtime` (formerly Agent Engine). Only has an effect if the
    response_type is set to `allow_policy`. If set, the policy also grants
    `--principal` other roles it needs to run on the runtime in some cases.
    Set only if you are certain of the deployment environment of the app, such
    as from the user prompt or IaC files in the user's codebase.
-   `--response_type`: Response type, either `allow_policy` (default) or
    `permissions`. Use `permissions` when the user specifically asks for
    permissions.
-   `--debug` (Optional): When set, gathers additional debugging output. Useful
    for troubleshooting any calls that may have been ignored. Optional - use
    only when specifically debugging an issue. When set, a path will be printed
    to a temporary JSON file containing details of scan results that were not
    resolved.

#### Unresolved Permissions

If the policy generator prints `Unresolved permissions`, no predefined role
grantable on a project grants them (e.g. organization-level or specially
delegated permissions), so the generated roles do not include them. Always list
them for the user and say they must be granted separately if the code needs
them.

#### Interpreting Debug File Results

-   `status` `NOT_FOUND` / `PARTIAL`: no or only some permissions are known for
    the scan result. Tell the user the permissions may be incomplete for those
    locations.
-   `principal_status` `UNKNOWN`: the principal could not be determined, e.g.
    OAuth user credentials, an explicit service account key or impersonation of
    a service account that is not a literal. These scan results are bound to a
    placeholder `principal` such as `{{UNKNOWN OAUTH USER}}` or
    `{{UNKNOWN SERVICE ACCOUNT}}`. Keep the placeholders in the policy, point
    them out to the user with their `reference`, and ask the user to replace
    them with the real principals. You may read the referenced source lines to
    help identify the principal, but do not re-derive permissions or roles. In
    some cases, if the unknown principals are actually multiple different
    principals, it might be valuable to split the scanner output with respect to
    the entry's reference in the status, and re-run the policy generator. This
    is to prevent assigning overly broad roles to a single placeholder once
    substituted for a real principal.
-   `principal_status` `UNSUPPORTED`: the credentials are not supported (e.g.
    domain-wide delegation). Their permissions are listed, but no policy
    bindings are generated for them. Tell the user.

### Step 3: Generate Responses

> [!IMPORTANT]
>
> Generated policies are **additive** policy fragments: they list only the
> bindings the code needs, not a complete policy for the resource. Present them
> as bindings to add (e.g. `gcloud projects add-iam-policy-binding` or Terraform
> `google_*_iam_member`). Never suggest applying them with `setIamPolicy`,
> `gcloud ... set-iam-policy`, or authoritative Terraform resources
> (`google_*_iam_policy` / `google_*_iam_binding`), since these replace existing
> bindings.
> **NEVER** make mutating gcloud, Terraform, or IAM API calls without explicit
> user confirmation after presenting the generated policy fragment.

Handle the user's prompt by mapping it to one of the following categories. In
each case, run the code scanner and then the policy generator first.

What the user asks for        | Format the output with
:---------------------------- | :---------------------
Permissions                   | [assets/permission_response.md](assets/permission_response.md)
Roles                         | [assets/role_response.md](assets/role_response.md)
A policy                      | [assets/policy_response.md](assets/policy_response.md)
Terraform (e.g. IAM bindings) | [assets/terraform_response.md](assets/terraform_response.md)

**Hint**: Do not repeat permissions or roles tables if that information was
already recently provided to the user as part of the same conversation. Use the
response templates judiciously to maintain a natural conversation flow.

## Troubleshooting

-   **Dependencies** are declared only in `scripts/python/pyproject.toml` and
    `scripts/policy/pyproject.toml` (`runtime` dependency group).
-   **Unresolved Scan Results**, `Any` / `[fallback]` entries or empty scan
    results usually mean `-p` flag is missing or wrong.
-   **File Scan Timeouts (`timeout: <path>` / `ScanTimeoutError`)**: If the scan
    output (on `stderr` or logs) indicates that some files timed out:

    1.  **Inform the User**: Let the user know which specific files timed out.
        Explain that partial results for those files might still be included,
        but some client calls might have been missed.
    2.  **Suggest Increasing Timeout**: Suggest that they can rerun the scan
        with a larger timeout limit using the `-t` or `--timeout` flag (e.g.,
        `-t 300` for 5 minutes).
-   **PolicyAssist API Errors**: If the user gets an error from PolicyAssist,
    ensure they have followed the prerequisites above by checking the status of
    their project.

    1.  **Check Gcloud is available**:
        `gcloud --version`

        To resolve, see the
        [installation docs](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt)
        and ask the user if they would like help with installation.

    2.  **Check PolicyAssist API enablement**:
        `gcloud services list --project={project_id}`

        To resolve, enable the PolicyAssist API with
        `gcloud services enable policyassist.googleapis.com --project={id}`.

    3.  **Check Billing**:
        `gcloud billing projects describe {project_id}`

        To resolve, ask the user to link a billing account to their project.

    4.  **Check quota project**:
        `gcloud config get-value project` and
        `gcloud auth application-default get-quota-project`

        To resolve, ask the user to set their quota project with
        `gcloud auth application-default set-quota-project {project_id}`.

    5. **Check Skill Version**:
       The PolicyAssist API is in public preview, and changes to the API may
       degrade old skill versions. Check for updates with `npx skills check`,
       and ask the user if they'd like to update using
       `npx skills update iam-helper-for-code-aware-access`.
