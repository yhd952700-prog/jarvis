---
name: bigquery-migration-metadata-extractor
description: "Extracts database catalog metadata and query logs from data warehouses by running the DWH migration extractor locally or on a temporary Google Cloud VM through the BigQuery Migration Cloud Extractor (credentials held in Secret"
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
  upstream_path: skills/cloud/bigquery-migration-metadata-extractor/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# BigQuery Migration Metadata Extraction

Extraction runs the DWH migration extractor (`dwh-migration-dumper`) through two
gcloud commands to collect catalog DDL and query history—not table row data. If
the user wants to migrate table rows (such as Snowflake `COPY INTO` unloads),
ask whether they prefer the [BigQuery Data Transfer Service][bq_dts] (including
the [Snowflake connector][snowflake_dts]) or exporting to Cloud Storage and
loading with `bq load`. Both extract commands are in the **alpha** release
track:

Command                                        | Use for
:--------------------------------------------- | :------
`gcloud alpha bq migration metadata extract`   | Catalog metadata (metadata connectors)
`gcloud alpha bq migration query-logs extract` | Query history (`*-logs` connectors)

Both take the same arguments. gcloud flags come first; the extractor's own flags
come after `--` and are passed to the extractor unchanged:

```text
gcloud alpha bq migration {metadata|query-logs} extract \
    --connector=CONNECTOR --output=gs://BUCKET/PATH/ \
    [--run-mode=local|cloud] [cloud flags] \
    -- [EXTRACTOR FLAGS] [PASSWORD]
```

*   `--connector` and `--output` are required gcloud flags. `--output` is a
    Cloud Storage path (`gs://...`); local mode also accepts a local file or
    directory path. This skill uses Cloud Storage in both run modes.
*   `--run-mode=local` (the default) runs the extractor on this machine.
    `--run-mode=cloud` runs it on a temporary Compute Engine VM (the **BigQuery
    Migration Cloud Extractor**).
*   Database flags (`--host`, `--port`, `--user`, `--database`, `--schema`,
    `--warehouse`, `--role`, `--driver`, `--assessment`, `--query-log-*`, ...)
    go after `--`. Putting them before `--` is an error.
*   How the password is passed depends on the run mode (Section 4): an extractor
    response file (`@FILE`) in local mode, and `--password` read from a file in
    cloud mode. Never type a literal password.

> [!IMPORTANT]
> The commands are in the alpha track. If gcloud reports an invalid choice or
> unknown command, ask the user before updating the Google Cloud CLI, then
> retry. Update it with `gcloud components update`, or, if gcloud was installed
> with a system package manager such as `apt` or `yum` (which disables the
> component manager), upgrade the `google-cloud-cli` package with that package
> manager.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Before you begin

1.  **Google Cloud CLI, authentication, project, region, and zone**: Ensure the
    [Google Cloud CLI][gcloud_install] is installed, verify that the Google
    Cloud project has an active Cloud Billing account, authenticate with user
    and Application Default Credentials, and configure the target project, a
    default region such as `us-central1` (check regional service availability at
    [Google Cloud locations][cloud_locations]), and a zone in that region. Cloud
    mode takes the VM's zone from `--zone`, then `compute/zone`, then
    `us-central1-a`; it does not read `compute/region`:

    ```bash
    gcloud auth login
    gcloud auth application-default login
    gcloud config set project {project_id}
    gcloud config set compute/region {region}
    gcloud config set compute/zone {zone}
    ```

2.  **Output bucket**: This skill writes the ZIP archives to a Cloud Storage
    bucket (`--output`) that the project owns and that is not public, in both
    run modes. In both modes the command checks the bucket before it starts
    the extractor, so the caller needs `storage.buckets.list` on the bucket's
    project and `storage.buckets.getIamPolicy` on the bucket unless public
    access prevention is enforced on it. In local mode the Application Default
    Credentials also need to create objects in the bucket.

3.  **Run-mode prerequisites** (ask the user before installing software or
    enabling APIs):

    *   **Local mode (`--run-mode=local`)**: Java 11 or later (JRE 11+) on
        `PATH`, the `bqms` gcloud component, vendor JDBC driver JARs
        (`--driver`) when required, and local network access to the database;
        see the [local extraction guide](references/local_extraction.md).
        Without a terminal the extract command cannot prompt to install
        `bqms` and fails, so once the user agrees, install it first with
        `gcloud components install bqms --quiet` (for a gcloud installed with
        `apt` or `yum`, install the `google-cloud-cli-bqms` package instead).
    *   **Cloud mode (`--run-mode=cloud`)**:
        *   **APIs**: Compute Engine (`compute.googleapis.com`), Secret Manager
            (`secretmanager.googleapis.com`), Cloud Storage
            (`storage.googleapis.com`), and Cloud Logging
            (`logging.googleapis.com`).
        *   **Network and subnet**: A VPC `--network` and `--subnet` (default
            `default`) with routing to the database, and the VM's egress IP
            range allowlisted by the database. The VM also needs internet
            access to download the extractor and reach Google APIs: keep the
            default external IP, or with `--no-address` add Cloud NAT in the
            VM's region. A Cloud VPN or Cloud Interconnect route to the
            database does not replace it.
        *   **IAM permissions**: The caller needs roles to create the VM and
            the secret, for example Compute Admin (`roles/compute.admin`) and
            Secret Manager Admin (`roles/secretmanager.admin`), plus the
            bucket permissions in item 2. With a prepared
            `--gce-service-account`, the caller also needs Service Account User
            (`roles/iam.serviceAccountUser`) on that account, and the account
            itself needs the roles listed in the
            [cloud extraction guide](references/cloud_extraction.md).
        *   **Default service account**: Without `--gce-service-account`, every
            run creates or reuses
            `bqms-cloud-extractor@{project_id}.iam.gserviceaccount.com` and
            grants it nine project roles, including `roles/editor`,
            `roles/compute.admin`, and `roles/cloudkms.cryptoKeyDecrypter`.
            This needs Service Account Admin (`roles/iam.serviceAccountAdmin`)
            and Project IAM Admin (`roles/resourcemanager.projectIamAdmin`).
            Without a terminal, gcloud accepts its own "create it?" prompt, so
            get the user's explicit approval before you omit
            `--gce-service-account`; see the
            [cloud extraction guide](references/cloud_extraction.md).

4.  **Cost and cleanup**: Review
    [Google Cloud Pricing](https://cloud.google.com/pricing) for Compute Engine,
    Secret Manager, and Cloud Storage. After a cloud run, delete the run's
    Secret Manager secret (Section 5).

## 1. Choose the Run Mode

&nbsp;                   | `--run-mode=local` (default)                             | `--run-mode=cloud` (Cloud Extractor)
:----------------------- | :------------------------------------------------------- | :-----------------------------------
Where the extractor runs | This machine (needs a Java runtime)                      | Temporary Compute Engine VM
Network path to the DB   | This machine's network (VPN, on-prem, bastion)           | The VM's VPC; the DB must accept connections from it

> 其余上游内容见 references/overflow.md。
