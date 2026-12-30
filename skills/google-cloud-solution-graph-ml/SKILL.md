---
name: google-cloud-solution-graph-ml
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
  upstream_path: skills/cloud/google-cloud-solution-graph-ml/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Graph machine learning (GNN) on Google Cloud

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

--------------------------------------------------------------------------------

## Google Cloud Prerequisites, IAM, Region & Cost Hygiene

Before provisioning resources or querying data, verify environment setup and
obtain human authorization for billable actions:

### 1. Prerequisites Checklist

-   **Google Cloud SDK (`gcloud`)**: Ensure `gcloud` and `bq` CLI tools are
    installed
    ([Cloud SDK Installation](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
    If missing locally, provide copy-ready commands for the user to run. Never
    install software packages on the host machine without explicit approval,
    because unsolicited host changes can conflict with local environments or
    security policies.
-   **Distributed Graph Flow (`dgf`)**: GNN pipeline synthesis targets the
    open-source `dgf` engine ([PyPI](https://pypi.org/project/dgf/),
    [Documentation](https://dgf.readthedocs.io/)). Never install packages
    without explicit user approval, as unrequested changes can break existing
    Python environments. Provide copy-ready commands for the user:

    -   **Default (stable release)**:

        ```bash
        pip install -U "dgf>=0.2.0,<0.3.0"
        ```

    -   **Alternative (instead of stable, pre-release nightly builds — both
        packages provide the top-level `dgf/` module, so uninstall stable
        first)**:

        ```bash
        pip uninstall -y dgf && pip install -U dgf-nightly
        ```

    -   **Optional (only required for Tier 2 distributed Dataflow ETL via
        `dgf.beam`)**:

        ```bash
        pip install -U "apache-beam[gcp]>=2.78.0,<3.0.0"
        ```
-   **Authentication**:

    -   Local CLI execution: `gcloud auth login`
    -   Application Default Credentials (ADC):
        `gcloud auth application-default login`
    -   Non-interactive / Service Account: set
        `GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json`.
-   **Project Selection**:

    ```bash
    gcloud config set project {project_id}
    ```
-   **Active Billing Account**: An active billing account must be attached to
    `{project_id}`. Note that while Google Cloud offers Free Tier allocations,
    an active billing instrument is mandatory for API enablement.
-   **API Enablement**:

    -   **Core APIs** (BigQuery primary staging/audit backend, Cloud Storage
        artifacts, Colab Enterprise runtimes, and Compute Engine VMs):

        ```bash
        gcloud services enable \
          bigquery.googleapis.com \
          storage.googleapis.com \
          aiplatform.googleapis.com \
          dataform.googleapis.com \
          compute.googleapis.com
        ```
    -   **Optional Backend/Tier APIs** (run only the command(s) for optional
        services used by your workflow):

        -   *Spanner / Spanner Graph (optional — only if reading from Spanner)*:

            ```bash
            gcloud services enable spanner.googleapis.com
            ```
        -   *Dataflow (optional — Tier 2 distributed ETL only)*:

            ```bash
            gcloud services enable dataflow.googleapis.com
            ```
        -   *Knowledge Catalog & Data Lineage (optional — only if using
            Dataplex)*:

            ```bash
            gcloud services enable dataplex.googleapis.com datalineage.googleapis.com
            ```

### 2. IAM Roles

Ensure the operator or service account holds the minimal roles applicable to the
services used in the workflow:

-   BigQuery staging & audit (core — primary staging and audit backend; omit
    only if reading exclusively from Spanner or GCS):
    `roles/bigquery.dataEditor`, `roles/bigquery.jobUser`
-   Cloud Storage artifact staging (core — notebooks, checkpoints, and temporary
    graph exports): `roles/storage.objectAdmin`
-   Colab Enterprise & training (core — hosted notebooks and training jobs):
    `roles/aiplatform.colabEnterpriseUser`, `roles/aiplatform.user`
-   Spanner read access (optional — only if reading from Spanner / Spanner
    Graph): `roles/spanner.databaseReader`
-   Dataflow ETL scaling (optional — Tier 2 distributed ETL only):
    `roles/dataflow.developer`
-   Knowledge Catalog & Lineage (optional — if using Dataplex):
    `roles/dataplex.catalogViewer`, `roles/datalineage.viewer`

Always flag sensitive IAM privilege escalations or project policy edits for
explicit human approval to enforce least-privilege access control.

### 3. Region Selection & Availability

-   Recommend a supported default region (e.g., `us-central1`):

    ```bash
    gcloud config set compute/region us-central1
    ```
-   Consult [Google Cloud Locations](https://cloud.google.com/about/locations)
    for regional service availability. Certain preview capabilities (such as
    specific Vertex AI accelerator configurations or Spanner Graph features) may
    be restricted to select multi-regions or `us-central1`.

### 4. Cost Hygiene & Resource Cleanup

-   Review service pricing at
    [Google Cloud Pricing](https://cloud.google.com/pricing). Never hardcode
    dollar figures because cloud pricing varies by region and changes over time;
    explain pricing drivers (BigQuery scan volume, Spanner compute nodes, Vertex
    AI GPU worker runtime).
-   Always execute `--dry_run` before running non-trivial BigQuery feature
    queries to report scanned bytes.
-   Prompt for human confirmation before launching Dataflow batch jobs, Vertex
    AI custom training jobs, or Vizier hyperparameter tuning studies, because
    distributed compute jobs incur significant billable costs.
-   **Resource Teardown**: Upon completing experimentation, clean up ephemeral
    resources to avoid accidental charges:

    ```bash
    # Delete staged Cloud Storage graph artifacts
    gcloud storage rm --recursive gs://{bucket_name}/graph_ml_artifacts/

    # Delete intermediate audit and feature tables
    bq rm -f -t {project_id}:{dataset}.dgf_feature_prep
    bq rm -f -t {project_id}:{dataset}.graph_readiness_audit

    # Delete Colab Enterprise runtimes
    gcloud colab runtimes delete {runtime_id} --region={region}

    # Cancel active Dataflow jobs
    gcloud dataflow jobs cancel {job_id} --region={region}

    # Cancel active Vertex AI hyperparameter tuning jobs
    gcloud ai hp-tuning-jobs cancel {job_id} --region={region}

    # Clean up project if running in a throwaway sandbox (MANDATORY human confirmation required)
    gcloud projects delete {project_id}
    ```

--------------------------------------------------------------------------------

## State 0, Persona Calibration & Two-Layer Gating ("Beginner-Safe, Pro-Fast")

### State 0 Greeting Protocol

When the user sends a greeting (`"Hi"`, `"Hello"`, `"Help me with graph ML"`, or
`"What can you do?"`) without attaching concrete schemas, tables, or task
definitions:

1.  Warmly introduce your role as the Google Cloud Graph Machine Learning
    co-pilot.
2.  Concisely outline end-to-end Graph ML capabilities on Google Cloud,
    explicitly explaining support across **BigQuery Property Graphs**, **Spanner
    Graph**, and **Distributed Graph Flow (DGF)**:
