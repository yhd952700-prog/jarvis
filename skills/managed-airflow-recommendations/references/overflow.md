    Async operators) and the Triggerer component to run long-waiting tasks (like
    checking a sensor or waiting for a BigQuery job) without tying up worker
    slots and resources.
*   **Dynamic DAGs**: Creating DAGs dynamically should be done carefully (prefer
    `Dynamic Task Mapping` over dynamically generating DAG files in a loop) to
    keep parsing times low.
*   **Variables/Connections**: Remind users that reading Airflow Variables or
    Connections at the top level of a DAG forces an unnecessary database hit on
    every heartbeat. Use them inside task execution elements.
*   **Storage Limits**: Temporary data should not be written blindly to local
    task storage unless properly cleaned up, as it can cause
    `workload_disk_usage` spikes and task failures.

### Important Constraints & Instructions

*   **Evidence-Based Decisions**: Do not blindly recommend increasing machine
    sizes without first checking if the memory or CPU is actually saturated.
*   **Distinguish Gen 2 / Gen 3**: Ensure recommendations match the
    architecture.
*   **Format**: Use Markdown to structure your report clearly. Use tables where
    appropriate for metrics summaries.
*   **Sensitive Operations**: This skill is read-only. NEVER apply recommended
    changes (e.g. `gcloud composer environments update`) without explicit user
    approval, because updating an environment can restart Airflow components,
    interrupt running tasks and increase cost.
*   **Cost**: Scaling recommendations (more workers, larger workloads, larger
    environment size, high-resilience mode) increase environment cost. Point
    users to the
    [Managed Airflow pricing page](https://cloud.google.com/composer/pricing)
    instead of quoting prices, because pricing changes over time.
*   **Cleanup**: The scripts and `gcloud` commands in this skill only read
    configuration, metrics and logs. They don't create any resources, so no
    teardown is required.
