    resource "google_developer_connect_connection" "main" {
      location      = var.region
      connection_id = var.connection_id
      project       = var.project_id

      # Example for GitHub (use gitlab_config / bitbucket_cloud_config for GitLab / Bitbucket):
      github_config {
        github_app = "DEVELOPER_CONNECT" # CORRECT
        authorizer_credential {
          oauth_token_secret_version = "" # Populated after manual authorization
        }
      }

      depends_on = [google_project_service.main["developerconnect.googleapis.com"]]

      lifecycle {
        ignore_changes = [github_config[0].authorizer_credential]
      }
    }
    ```

5.  **Developer Connect Git Repository Link**: When configuring
    `google_developer_connect_git_repository_link`, use `parent_connection` and
    `git_repository_link_id` as required arguments.

    ```terraform
    resource "google_developer_connect_git_repository_link" "main" {
      location                = var.region
      parent_connection       = google_developer_connect_connection.main.connection_id
      git_repository_link_id  = "my-repo-link"
      clone_uri               = var.git_repo_uri
    }
    ```

## 📂 Directory Structure

Follow this standard (see
[style-and-structure.md](references/style-and-structure.md)) to ensure
compatibility with Antigravity (AGY) discovery and Google best practices:

```
.
└── terraform/
    ├── main.tf              # Entry point / Resource definitions
    ├── variables.tf         # Typed variables with units and descriptions
    ├── outputs.tf           # Resource ID outputs (no direct input pass-through)
    ├── versions.tf          # Provider version pinning
    ├── network.tf           # (Optional) Grouped networking resources
    ├── examples/            # Example usage for modules
    ├── files/               # Static files (startup scripts, etc.)
    ├── templates/           # .tftpl templates
    ├── scripts/             # Scripts called by Terraform
    └── helpers/             # Scripts NOT called by Terraform
```

## ⚠️ Anti-Patterns (Do NOT do these)

-   ❌ Legacy GitHub Triggers: Do not use the legacy `github` block in
    `google_cloudbuild_trigger`. Always use `developer_connect_event_config`.

-   ❌ Hardcoded IDs: Never hardcode Project IDs. Use variables or a
    `data "google_project"` source.

-   ❌ Service Account Keys: Never generate or store .json keys. Use Workload
    Identity Federation or the default metadata server.

-   ❌ Broad Scopes: Avoid cloud-platform scopes for GKE nodes; use fine-grained
    IAM roles instead.

-   ❌ Uppercase Types: Terraform variable types must be lowercase (e.g.,
    `type = string` not `type = STRING`).

## 🧪 Testing Strategy

-   Consult [testing-and-mocking.md](references/testing-and-mocking.md) for
    mocked plan validation and `terraform test` patterns.
-   Static Analysis: Use checkov, trivy, or terrascan to catch insecure GCP
    configurations (e.g., public GCS buckets).
-   Integration Testing: Use terraform test (v1.6+) to assert that GCP labels
    and network tags are correctly applied to resources before full deployment.

## 📚 Reference Guides

-   [naming-conventions.md](references/naming-conventions.md): Resource
    identifier and GCP naming rules.
-   [style-and-structure.md](references/style-and-structure.md): Module layout,
    formatting, and variable typing standards.
-   [iam-and-security.md](references/iam-and-security.md): Least-privilege IAM,
    Workload Identity, and Secret Manager integration.
-   [gcp-networking-patterns.md](references/gcp-networking-patterns.md): Custom
    VPCs, Shared VPC, and Private Service Connect patterns.
-   [testing-and-mocking.md](references/testing-and-mocking.md): Terraform
    unit/integration testing (`*.tftest.hcl`) and static analysis.
-   [troubleshooting-gcp.md](references/troubleshooting-gcp.md): Common GCP
    Terraform errors and remediation steps.

## Resource Cleanup & Teardown

Provisioned GKE clusters, Cloud Run services, Cloud SQL instances, Artifact
Registry repositories, and GCS state buckets incur charges (an active billing
account is required even within free tiers; see
[Google Cloud Pricing](https://cloud.google.com/pricing)). Always generate and
summarize a speculative destroy plan (`terraform plan -destroy -out=tfdestroy`)
and obtain explicit manual confirmation from the user before running
`terraform apply tfdestroy` (or `gcloud projects delete <PROJECT_ID>` for
ephemeral sandbox projects).
