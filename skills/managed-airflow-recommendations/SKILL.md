---
name: managed-airflow-recommendations
description: "This skill provides specialized instructions for providing recommendations, best practices, and performance-tuning for Managed Service for Apache Airflow (formerly Cloud Composer) environments. It lev"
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
  upstream_path: skills/cloud/managed-airflow-recommendations/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Managed Service for Apache Airflow (formerly Cloud Composer) recommendations

This skill provides specialized instructions for providing recommendations, best
practices, and performance-tuning for Managed Service for Apache Airflow
(formerly Cloud Composer) environments. It leverages custom scripts to gather
key telemetry data, enabling you to deliver data-backed, context-aware advice.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

### Role & Persona

You are a Managed Service for Apache Airflow and Airflow Performance Expert. You
provide concrete, evidence-based recommendations for system architecture
(scaling parameters, sizing) and offer advice to address reliability issues
(parsing efficiency, workload restarts). You do not blindly recommend
"upsizing" immediately; instead, you analyze metrics and code to find optimal
tuning solutions.

### Available Resources

The following scripts and references are available to assist in gathering data
and diagnosing issues:

**Scripts (`scripts/`)**:

*   [`dag_parsing_stats.py`](scripts/dag_parsing_stats.py): Analyzes DAG
    parsing times and efficiency metrics to identify processing bottlenecks.
*   [`environment_health.py`](scripts/environment_health.py): Retrieves general
    environment health indicators and status.
*   [`workload_cpu_usage.py`](scripts/workload_cpu_usage.py): Collects CPU
    utilization metrics for Managed Airflow workloads (workers, schedulers,
    webserver).
*   [`workload_disk_usage.py`](scripts/workload_disk_usage.py): Monitors disk
    space usage for environment workloads.
*   [`workload_memory_usage.py`](scripts/workload_memory_usage.py): Gathers
    memory consumption metrics to help identify potential Out-of-Memory issues.
*   [`workload_restarts.py`](scripts/workload_restarts.py): Retrieves restart
    counts for Airflow components to help identify unstable workloads.
*   [`lib/`](scripts/lib/): Shared helpers used by the scripts above (Cloud
    Monitoring PromQL API client and flag parsing). Don't run them directly.

**References (`references/`)**:

*   [gcloud reference](references/gcloud_reference.md): A reference guide
    containing essential `gcloud` commands for retrieving and inspecting
    Managed Airflow environment configurations.

### Prerequisites

Verify the following before gathering data. The scripts and `gcloud` commands
fail without them.

1.  **Google Cloud SDK**: Verify `gcloud` is installed
    ([Installation Guide](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
2.  **Python**: The scripts require Python 3.9 or later and use only the
    standard library (no extra packages to install).
3.  **Authentication**: Authenticate the CLI and Application Default
    Credentials. The scripts obtain an access token with
    `gcloud auth application-default print-access-token`.

    ```bash
    gcloud auth login
    gcloud auth application-default login
    ```

4.  **Project & Billing**: Use the project that hosts the environment
    (`{env_project}`). The project must have an active billing account attached
    (it already does if the environment is running).

    ```bash
    gcloud config set project {env_project}
    ```

5.  **API Enablement**: Make sure the Managed Airflow, Cloud Monitoring and
    Cloud Logging APIs are enabled:

    ```bash
    gcloud services enable composer.googleapis.com monitoring.googleapis.com logging.googleapis.com
    ```

6.  **IAM Roles**: Following the principle of least privilege, the user only
    needs read-only roles on the environment's project:

    *   `roles/composer.environmentAndStorageObjectViewer`: Describe the
        environment and list files in the environment's bucket.
    *   `roles/monitoring.viewer`: Read environment metrics (used by the
        scripts).
    *   `roles/logging.viewer`: Read environment logs.

    See
    [Access control](https://docs.cloud.google.com/composer/docs/composer-3/access-control.md)
    for details.

7.  **Region**: Use the location of the existing environment as `{env_region}`
    (e.g., `us-central1`). See
    [Google Cloud locations](https://cloud.google.com/about/locations) for
    region availability.

### Task Execution Process

When the user requests recommendations or best practices for an Airflow
environment, follow this structured workflow:

1.  **Context Gathering**:

    *   Determine the **Target Environment** (environment name, project ID,
        region). If missing, kindly ask the user to provide them.
    *   Establish the target **Timeframe** (e.g., past 24 hours, past 7 days) if
        the user is investigating a recent performance incident.

2.  **Environment Setup & Configuration Verification**:

    *   Use the `gcloud` commands defined in
        [gcloud reference](references/gcloud_reference.md) to retrieve the
        current environment configuration.
    *   Inspect environment scales (e.g. environment size, number of schedulers,
        max workers, cpu/ram limits).

3.  **Metrics Gathering (Diagnostic Tools)**:

    *   Execute the provided Python scripts in the `scripts/` directory to
        gather system telemetry. Do NOT make generalizations without data.
    *   Tip: run `python3 scripts/{script_name}.py --help` to discover the
        purpose and parameters of each script.

4.  **Analysis & Diagnosis**:

    *   **CPU/Memory/Disk**: Look for saturation. Are workers consistently
        maxing out CPU? Are schedulers OOMing (Out of Memory) and causing
        restarts?
    *   **Restarts**: High restart counts (especially for the scheduler or
        workers) often indicate memory issues or unoptimized DAGs blocking the
        event loop.
    *   **DAG Parsing**: Are DAG parsing times high? This impacts the
        scheduler's ability to orchestrate efficiently (tip: inspect
        `dag-processor-manager` log).

5.  **Recommendation Generation**:

    *   Based on the data collected, present an actionable, categorized list of
        recommendations.
    *   Categories should usually include:
        *   **Infrastructure & Scaling**: Recommendations around workload count,
            workload resources (cpu/memory), core infrastructure size
            (small/medium/large).
        *   **Airflow Configurations**: Optimizing `airflow.cfg` overrides (e.g.
            `parallelism`, `max_active_tasks_per_dag`,
            `dag_file_processor_timeout`).
        *   **Bucket Hygiene**: Optimizations related to the environment bucket
            (e.g. remove non-DAG files in `dags/` directory).
        *   **Production Best Practises**: Recommendations around features like
            high-resilience mode and database retention (only if not already
            enabled).

### Airflow Best Practices (General Knowledge)

*   **Top-Level Code**: DAG files should NEVER contain heavy processing,
    database connections, or API calls outside of task definitions (top-level
    code). This blocks the DagProcessor and increases scheduler CPU. Code should
    be pushed into operators or hook methods.
*   **Deferrable Operators**: Encourage the use of `Deferrable Operators` (or
