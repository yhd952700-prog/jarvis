- **Category A: workload resource bottlenecks (never cordon or replace nodes)**:
  - When the firing analyzer (`detectionState: "DETECTED"`) indicates a workload
    memory or host CPU capacity bottleneck (see the "HBM Capacity Analyzer",
    "Host Memory Utilization Analyzer", and "CPU Utilization Analyzer" sections
    of
    [Workload monitoring with ML Diagnostics](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)),
    route to
    [Path A: Workload resource bottlenecks](references/path-a-workload-bottlenecks.md)
    (workload optimization and profiling).
- **Category B: infrastructure and network fabric throttling (culprit nodes)**:
  - When the firing analyzer (`detectionState: "DETECTED"`) indicates an
    interconnect, thermal/power throttling, memory bandwidth, or Top-of-Rack
    (ToR) network fault on specific instances (see
    [Workload Monitoring and analyzers](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)),
    route to
    [Path B: Infrastructure or network fabric throttling](references/path-b-infrastructure-throttling.md)
    (map the culprit Compute Engine instance IDs to GKE nodes, handle node
    repair through GKE, and escalate to Google Cloud Support).
- **Category C: `PERFORMANCE_DEGRADATION` event fired, but no analyzer reports
  `detectionState: "DETECTED"`**:
  - When a `PERFORMANCE_DEGRADATION` event exists (as in the sample output in
    [List all monitored events](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md),
    where `analyzerReports` entries have `detectionState: "NOT_DETECTED"`),
    route to
    [Path C: Event fired with no DETECTED analyzer](references/path-c-no-detected-analyzer.md).

---

## Diagnostic workflow

### Step 0: Collect context and set the investigation window `[Low Risk]`

Collect the target parameters. By default, query a 60-minute window `[T - 30m, T
+ 30m]` around `{issue_time}`:

- `{project_id}`: Google Cloud project ID
- `{location}`: Google Cloud region where the ML run and GKE cluster reside (for
  example, `us-central1`)
- `{cluster_name}`: GKE cluster name
- `{workload_name}` / `{ml_run_id}`: JobSet / workload name or ML Diagnostics
  run ID
- `{issue_time}`: Timestamp when throughput degradation was observed (`T`,
  ISO-8601 UTC)
- `{start_time}`: `T - 30m`
- `{end_time}`: `T + 30m`

---

### Step 1: Query ML runs and `monitoredEvents` `[Low Risk]`

1. **List active or recent ML runs**: Give the user `gcloud alpha mldiagnostics
   machine-learning-run list` with a link to
   [List machine learning runs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
   in the ML Diagnostics CLI reference, and locate `{ml_run_id}` matching
   `{workload_name}`.
2. **List performance degradation events**: Give the user `gcloud alpha
   mldiagnostics monitored-events list` with a link to
   [Monitored-events commands](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md),
   or the `hypercomputecluster.googleapis.com/v1alpha` API with a link to
   [Access Workload Monitoring information through the API](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md),
   to check for `PERFORMANCE_DEGRADATION` events during `[{start_time},
   {end_time}]`.
3. **Describe the `MonitoredEvent`**: Give the user `gcloud alpha mldiagnostics
   monitored-events describe` with a link to the same
   [Monitored-events commands](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
   section, and inspect the `analyzerReports` array (`analyzer`,
   `detectionState`, `details`, and `recommendedActions`).
   - If a `PERFORMANCE_DEGRADATION` event fired, run Step 2 to corroborate with
     the 1-minute system metrics; if none of its `analyzerReports` entries has
     `detectionState: "DETECTED"`, follow
     [Path C: Event fired with no DETECTED analyzer](references/path-c-no-detected-analyzer.md).
   - If no `PERFORMANCE_DEGRADATION` event exists, still run Step 2 (and run
     Step 3 only for instances whose `core_throttling_indicator` is non-zero
     during the window): if Step 2 shows a TPU duty-cycle drop of 15% or more
     (see the "Workload monitoring analyzers" section of
     [Workload monitoring with ML Diagnostics](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)),
     follow
     [Path C: Event fired with no DETECTED analyzer](references/path-c-no-detected-analyzer.md);
     otherwise, **rule out** TPU performance degradation by following
     [Path D: Healthy telemetry](references/path-d-healthy-telemetry.md).

---

### Step 2: Correlate with 1-minute Cloud Monitoring system metrics `[Low Risk]`

Consult the
[System Metrics](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)
section in the Workload Monitoring documentation for the 1-minute Cloud
Monitoring metrics exported for TPU and host devices, and run read-only PromQL
queries over `[{start_time}, {end_time}]` to corroborate the analyzer report.
Follow the "TPU metrics" and "Beta" sections of
[Monitor TPU VMs](https://docs.cloud.google.com/tpu/docs/monitor-tpu.md) for
the `gce_instance` TPU power metrics (`power_draw`, `hbm_power_draw`,
`tray_power`) and `core_throttling_indicator`, and follow the "compute" section
of
[Google Cloud metrics: API prefix is C](https://docs.cloud.google.com/monitoring/api/metrics_gcp_c.md)
for the `core_throttling_indicator` `reason` label.
Queries 4 and 5 scope to `{cluster_name}` via the `goog-k8s-cluster-name` VM
label using the `metadata_user_` prefix — follow the "Automatically applied
labels" section of
[Create and manage cluster and node pool labels](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/creating-managing-labels.md)
and the "Querying Cloud Monitoring metrics by using PromQL" section of
[PromQL for Cloud Monitoring](https://docs.cloud.google.com/monitoring/promql.md).
For the TPU Throttling Analyzer's 1-minute / 10% criterion (which uses a
separate internal TPU chip counter metric), see the "TPU Throttling Analyzer"
section of
[Workload monitoring with ML Diagnostics](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md):

```promql
# 1. Node TPU duty cycle (look for the drop on the affected nodes)
kubernetes_io:node_accelerator_duty_cycle{
  monitored_resource="k8s_node",
  project_id="{project_id}",
  cluster_name="{cluster_name}"
}

# 2. HBM utilization ratio by node (around 0.90 is approaching the limit)
sum by (node_name) (
  kubernetes_io:node_accelerator_memory_used{
    monitored_resource="k8s_node",
    project_id="{project_id}",
    cluster_name="{cluster_name}"
  }
)
/
sum by (node_name) (
  kubernetes_io:node_accelerator_memory_total{
    monitored_resource="k8s_node",
    project_id="{project_id}",
    cluster_name="{cluster_name}"
  }
)

# 3. Host memory and CPU allocatable utilization
kubernetes_io:node_memory_allocatable_utilization{
  monitored_resource="k8s_node",
  project_id="{project_id}",
  cluster_name="{cluster_name}"
}

kubernetes_io:node_cpu_allocatable_utilization{
  monitored_resource="k8s_node",
  project_id="{project_id}",
  cluster_name="{cluster_name}"
}

# 4. TPU power metrics in watts (Beta, gce_instance)
# Uses 5m avg_over_time over [T - 30m, T + 30m]. If these Beta metrics return
# no time series at all for the cluster across the window, don't treat that
# absence as a fault; rely on Step 1 analyzer reports and k8s_node metrics.
# Optional: add instance_id="{instance_id}" to inspect a single instance. For a
# very large cluster, wrap Query 5 (core_throttling_indicator) in topk(20, ...)
# first, then filter Query 4's power queries to those instance_id values.
avg by (instance_id, zone, accelerator_id) (
  avg_over_time(
    {
      "compute.googleapis.com/instance/tpu/accelerator/power_draw",
      monitored_resource="gce_instance",
      project_id="{project_id}",
      zone=~"{location}(-.*)?",
      "metadata_user_goog-k8s-cluster-name"="{cluster_name}"
    }[5m]
  )
)

avg by (instance_id, zone, accelerator_id) (
  avg_over_time(
    {
      "compute.googleapis.com/instance/tpu/accelerator/hbm_power_draw",
      monitored_resource="gce_instance",
      project_id="{project_id}",
      zone=~"{location}(-.*)?",
      "metadata_user_goog-k8s-cluster-name"="{cluster_name}"
    }[5m]
  )
)

avg by (instance_id, zone) (
  avg_over_time(
    {
      "compute.googleapis.com/instance/tpu/accelerator/tray_power",
      monitored_resource="gce_instance",
      project_id="{project_id}",
      zone=~"{location}(-.*)?",
      "metadata_user_goog-k8s-cluster-name"="{cluster_name}"
    }[5m]
  )
)

# 5. TPU core throttling indicator (Beta, gce_instance)
# Separately, the TPU Throttling Analyzer reports a chip when more than 10%
# of its clock cycles are skipped over 1 minute (using an internal TPU chip
# counter metric). Optional: add reason to by(...) to inspect the reported
# throttling cause.
max by (instance_id, zone, accelerator_id) (
  {
    "compute.googleapis.com/instance/tpu/accelerator/core_throttling_indicator",
    monitored_resource="gce_instance",
    project_id="{project_id}",
    zone=~"{location}(-.*)?",
    "metadata_user_goog-k8s-cluster-name"="{cluster_name}"
  }
)
```

---

### Step 3: Map culprit instance IDs to GKE nodes and topology `[Low Risk]`

When an infrastructure analyzer reports culprit numeric Compute Engine instance
IDs in `details` or `recommendedActions`, map those numeric instance IDs to GKE
`Node` names and physical topology blocks using this read-only `kubectl` query
inspecting `container.googleapis.com/instance_id`. Also run this lookup against
`{cluster_name}` when all analyzers are `NOT_DETECTED` (or no
`PERFORMANCE_DEGRADATION` event fired) for any instance whose
`core_throttling_indicator` is non-zero during the window (or an `instance_id`
provided by the user), to verify cluster membership and resolve `node_name` and
topology labels:

```bash
kubectl get nodes -l cloud.google.com/gke-tpu-accelerator \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\tinstance_id="}{.metadata.annotations.container\.googleapis\.com/instance_id}{"\tblock="}{.metadata.labels.cloud\.google\.com/gce-topology-block}{"\tsubblock="}{.metadata.labels.cloud\.google\.com/gce-topology-subblock}{"\thost="}{.metadata.labels.cloud\.google\.com/gce-topology-host}{"\n"}{end}'
```

---

### Step 4: Remediation by analyzer category

Load and follow only the reference file that matches the Step 1 analyzer
category and Step 2 metric findings:

- **Path A (workload resource bottlenecks — HBM, host memory, or host CPU
  utilization)**: Read
  [Path A: Workload resource bottlenecks](references/path-a-workload-bottlenecks.md).
- **Path B (infrastructure, thermal, ICI, memory bandwidth, or network fabric
  throttling)**: Read
  [Path B: Infrastructure or network fabric throttling](references/path-b-infrastructure-throttling.md).
- **Path C (`PERFORMANCE_DEGRADATION` event fired with all analyzers
  `NOT_DETECTED`, or no event fired while Step 2 shows a TPU duty-cycle drop of
  15% or more)**: Read
  [Path C: Event fired with no DETECTED analyzer](references/path-c-no-detected-analyzer.md).
- **Path D (no `PERFORMANCE_DEGRADATION` events and steady telemetry)**: Read
  [Path D: Healthy telemetry](references/path-d-healthy-telemetry.md).

---

## Guardrails

1. **Never change GKE-managed instance groups or VMs through Compute Engine**:
   Don't run `gcloud compute instance-groups managed` commands, such as
   `delete`, on a node pool's managed instance group. Handle nodes through GKE,
   as described in
   [Path B: Infrastructure or network fabric throttling](references/path-b-infrastructure-throttling.md).
2. **Never cordon nodes for workload resource saturation**: If only the HBM
   capacity, host memory, or host CPU utilization analyzers detected an issue,
   don't cordon or replace nodes.
