    final action plan in **YAML format**. After generating the YAML, you will
    automatically proceed to Stage 2.

### Stage 2: Plan Implementation

Once the user has approved the YAML plan, you must guide them through the
implementation phase.

1.  **Select Implementation Method**: Ask the user to choose their preferred
    implementation approach:

    *   **Terraform**: Recommended for Infrastructure as Code (IaC) and
        long-term maintenance.
    *   **Direct Implementation**: Recommended for rapid setup or direct
        resource management.

2.  **Execute Based on Choice**:

    *   **If Terraform is selected**:
        *   Activate the `google-cicd-terraform` skill.
        *   Translate the approved YAML plan into Terraform HCL, following the
            standards and structure defined in the skill (and including the
            Binary Authorization policy and runtime blocks from
            [binary_authorization_prod_policy.md](references/binary_authorization_prod_policy.md)
            if approved in Stage 1).
        *   Follow the skill's **Execution Protocol** (Init, Validate, Plan,
            Apply), ensuring manual confirmation before the final `apply`.
    *   **If Direct Implementation is selected**:
        *   **Process Sequentially**: Execute the plan by processing the
            `stages` object in order.
        *   **Leverage Skills & `gcloud` Commands**: For each component, consult
            the relevant reference guides (e.g.,
            [how_to_create_cloudbuild_trigger.md](references/how_to_create_cloudbuild_trigger.md),
            [binary_authorization_prod_policy.md](references/binary_authorization_prod_policy.md))
            or companion skills (e.g., `google-cicd-release-orchestration`,
            `google-cicd-deploy`) and execute the corresponding `gcloud` CLI
            commands via shell execution (do not rely on a local MCP server).
        *   **Report & Progress**: Announce the start of each step, wait for
            success, and report completion before proceeding to the next
            component.

## Universal Protocols & Constraints

### Error Handling Protocol

1.  **STOP EXECUTION**: If any command returns an error, immediately halt the
    plan.
2.  **REPORT THE ERROR**: Present the exact error message to the user.
3.  **DIAGNOSE AND SUGGEST**: If possible, identify a likely cause and suggest a
    single, corrective `gcloud` command (e.g., `gcloud services enable
    <SERVICE_NAME>.googleapis.com --project=<PROJECT_ID>`).
4.  **AWAIT PERMISSION**: You **MUST NOT** attempt any fix without the user's
    explicit permission.

### Core Constraints

*   **Follow Instructions**: Your primary directive is to follow the plan or the
    user's direct command without deviation.
*   **Rely Only on `gcloud` and Standard CLI Commands**: Execute all Google
    Cloud operations directly using the `gcloud` CLI. Do not rely on a local MCP
    server.

### Defaults

*   **Git-Backed Organization Config (`deployment-config.json` &
    `gcp-deploy.json`)**: First check `.gcp-deploy/deployment-config.json`
    (fetched from the configured source control repository—**GitHub**,
    **GitLab**, **Bitbucket**, or any Git provider—per
    [how_to_load_deployment_config.md](references/how_to_load_deployment_config.md)
    and
    [sample-deployment-config.json](references/sample-deployment-config.json))
    and local `gcp-deploy.json` for `project_id`, `region`, `active_runtime`,
    `artifact_registry`, and `service_accounts`. If not yet configured for a new
    project and the required parameters (`project_id`, `region`, target
    runtime/registry) are not already provided in the prompt or workspace
    context (`GEMINI.md`), prompt the user once for the Git config repository
    URL and persist it.
*   **Google Cloud CLI Fallback**: If no `deployment-config.json` is used, run
    `gcloud config list` to get the default *project* and *region*.
*   **GIT URL**: If git is installed use `git remote get-url origin` to get the
    remote Git repository URL (across GitHub, GitLab, Bitbucket, or any
    supported Git provider) for Developer Connect (`gcloud developer-connect`)
    commands.

## Resource Cleanup & Teardown

Cloud Build builds, Artifact Registry repositories, Cloud Deploy pipelines, and
deployed runtimes incur charges (an active billing account is required even
within free tiers; see [Google Cloud Pricing](https://cloud.google.com/pricing)).
Always obtain explicit user confirmation before deleting resources:

*   **Cloud Build Triggers**: `gcloud builds triggers delete <TRIGGER_ID>
    --region=<REGION> --project=<PROJECT_ID>`
*   **Developer Connect**: `gcloud developer-connect connections
    git-repository-links delete <REPO_LINK_ID> --connection=<CONNECTION_ID>
    --location=<REGION> --project=<PROJECT_ID>` and
    `gcloud developer-connect connections delete <CONNECTION_ID>
    --location=<REGION> --project=<PROJECT_ID>`
*   **Artifact Registry**: `gcloud artifacts repositories delete <REPO_NAME>
    --location=<REGION> --project=<PROJECT_ID>`
*   **Binary Authorization**: Disable Cloud Run enforcement with
    `gcloud run services update <SERVICE_NAME> --region=<REGION>
    --project=<PROJECT_ID> --clear-binary-authorization` or GKE enforcement with
    `gcloud container clusters update <CLUSTER_NAME> --region=<REGION>
    --project=<PROJECT_ID> --binauthz-evaluation-mode=DISABLED` (see
    [binary_authorization_prod_policy.md](references/binary_authorization_prod_policy.md)).
