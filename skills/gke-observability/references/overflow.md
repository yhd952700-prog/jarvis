> **CLI flag vs. API enum spelling (mixing them fails the command):**
>
> Component      | `gcloud --monitoring=` | `monitoringConfig` API enum
> -------------- | ---------------------- | ---------------------------
> System         | `SYSTEM`               | `SYSTEM_COMPONENTS`
> API server     | `API_SERVER`           | `APISERVER`
> Controller mgr | `CONTROLLER_MANAGER`   | `CONTROLLER_MANAGER`

```bash
# Enable golden path monitoring and control-plane logging suite
gcloud container clusters update {cluster_name} --region {region} \
  --monitoring=SYSTEM,API_SERVER,SCHEDULER,CONTROLLER_MANAGER,STORAGE,POD,DEPLOYMENT,STATEFULSET,DAEMONSET,HPA,JOBSET,CADVISOR,KUBELET,DCGM \
  --logging=SYSTEM,WORKLOAD,API_SERVER,SCHEDULER,CONTROLLER_MANAGER \
  --quiet

# Enable Managed Prometheus and Dataplane V2 flow/policy observability
gcloud container clusters update {cluster_name} --region {region} \
  --enable-managed-prometheus \
  --enable-dataplane-v2-flow-observability \
  --quiet
```

## Core GKE Metrics & Alerting Baseline

Explicitly name **Google Cloud Monitoring** when proposing dashboards and
alerts, and cover cluster/node CPU and memory capacity, pod restarts
(`CrashLoopBackOff`), volume space exhaustion, and API server latency
(`apiserver_request_duration_seconds`). Direct control-plane VM CPU/RAM metrics
are not publicly exposed — read
[Control-Plane Metrics, Storage, Webhooks & Capacity](references/control-plane-metrics-and-storage.md)
whenever asked about control-plane VM CPU/memory or deep control-plane metrics.

Metric                                           | Source             | Use / Alert Threshold
------------------------------------------------ | ------------------ | ---------------------
`apiserver_request_duration_seconds`             | API Server (GMP)   | Control-plane latency (Alert: P99 > 5s)
`scheduler_scheduling_attempt_duration_seconds`  | Scheduler (GMP)    | Current GKE scheduling latency (`scheduler_schedule_attempts_total{result="error"} > 0`)
`container_cpu_usage_seconds_total`              | cAdvisor (Node)    | Worker-node container CPU usage
`container_memory_working_set_bytes`             | cAdvisor (Node)    | Worker-node container memory usage
`kubernetes.io/node/cpu/core_usage_time`         | Cloud Monitoring   | Node CPU usage (`kubernetes.io/node/memory/used_bytes` for memory)
`kube_pod_status_phase`                          | kube-state-metrics | Pod lifecycle phase (requires deploying GMP or self-managed kube-state-metrics)
`kube_pod_container_status_restarts_total`       | kube-state-metrics | Pod crash loops (Alert: > 5 in 10m; requires kube-state-metrics)
`kube_node_status_condition`                     | kube-state-metrics | Node readiness (`condition="Ready", status!="True"`; or `kubernetes.io/node/status_condition`)
`kubelet_volume_stats_used_bytes / capacity`     | Kubelet            | PVC capacity utilization (Alert: > 85%)
`DCGM_FI_DEV_GPU_UTIL`                           | DCGM (GMP)         | GPU utilization (Alert: > 95% sustained)

## Live Resource Usage & Cloud Logging Queries

Use `kubectl top` for live usage (no MCP or `gcloud` equivalent):

```bash
kubectl top pods --all-namespaces --sort-by=cpu
kubectl top nodes
kubectl top pods --containers -n {namespace}
```

Use `gcloud logging read` (or Cloud Logging Log Explorer) with LQL filters:

```bash
# Control-plane component logs (requires API_SERVER / SCHEDULER / CONTROLLER_MANAGER enabled)
gcloud logging read 'resource.type="k8s_control_plane_component" AND resource.labels.cluster_name="{cluster_name}"' --project {project_id} --limit 50 --quiet

# Container errors: resource.type="k8s_container" AND resource.labels.container_name="{container_name}" AND severity>=ERROR
# OOMKilled events: resource.type="k8s_event" AND jsonPayload.reason="OOMKilling"
# FailedScheduling: resource.type="k8s_event" AND jsonPayload.reason="FailedScheduling"
# Cloud Audit Logs: resource.type="k8s_cluster" AND logName:"cloudaudit.googleapis.com"
# Dataplane V2 network policy / packet drop logs: logName:"policy_action" AND jsonPayload.disposition="DENY"
```

## Distributed Tracing, Profiling & Recent Additions

-   **Cloud Trace & OpenTelemetry**: Deploy the OpenTelemetry Collector
    (`googlecloud` exporter with Workload Identity) or enable **Managed
    OpenTelemetry for GKE (Preview)** on GKE 1.34.1-gke.2178000+ (`gcloud beta
    container clusters update {cluster_name} --region {region}
    --managed-otel-scope=COLLECTION_AND_INSTRUMENTATION_COMPONENTS`).
-   **Cloud Profiler**: Continuous low-overhead production CPU/memory profiling.
-   **PSI (Pressure Stall Information) metrics**: cAdvisor
    `container_pressure_{cpu,memory,io}_{waiting,stalled}_seconds_total` via GMP
    `ClusterNodeMonitoring` (GKE 1.35+).

## Supporting Links

-   [GKE System Metrics](https://docs.cloud.google.com/monitoring/api/metrics_kubernetes)
-   [GKE Control-Plane Metrics](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/control-plane-metrics)
-   [GKE Control-Plane Logs](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/view-logs#control_plane_logs)
-   [Google Cloud Managed Service for Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus)
-   [Troubleshoot Google Cloud Managed Service for Prometheus](https://docs.cloud.google.com/stackdriver/docs/managed-prometheus/troubleshooting.md)
-   [Rule Evaluation (Rules / ClusterRules / GlobalRules)](https://docs.cloud.google.com/stackdriver/docs/managed-prometheus/rules-managed.md)
-   [Cloud Logging Query Language (LQL)](https://cloud.google.com/logging/docs/view/logging-query-language)
-   [Google Cloud Monitoring Alerts](https://cloud.google.com/monitoring/alerts)
