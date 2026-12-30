Load [APIs, IAM, and Observability Analytics](references/iam-log-analytics.md)
for exact remediation commands, full role/API tables, and VPC-SC egress rules,
enforcing these guardrails on every missing item:

-   **APIs & VPC-SC:** Enable only missing required APIs (`hypercomputecluster`,
    `logging`, `storage`), **never** enable `agentcommunication.googleapis.com`
    on customer projects, and do **not** add `agentcommunication.googleapis.com`
    to VPC-SC restricted services (route it over Private Google Access
    `private.googleapis.com` instead).
-   **IAM & Artifact Registry:** Grant missing least-privilege roles
    (`roles/hypercomputecluster.editor`, `roles/logging.logWriter`,
    `roles/storage.objectUser`, `roles/storage.bucketViewer`, plus GKE WIF
    binding) to the workload GSA, and to the node SA only on Slurm, Compute
    Engine VMs, or GKE nodes running `hostNetwork: true` workload pods (never
    solely for `diagon-daemon`, which does not require these write roles); do
    **not** add custom Artifact Registry reader roles (use
    `--scopes=cloud-platform`).
-   **Cloud Logging `_Default` Observability Analytics (*Log Analytics*):**
    Warn the user before upgrading that `--enable-analytics` is
    **irreversible**, incurs no extra fee, and does **not** backfill historical
    runs.

### Step 4: Deploy the Orchestrator Runtime Daemon

Select the single branch matching the user's orchestrator:

| Orchestrator | Setup Reference | Key Infrastructure Path |
| :--- | :--- | :--- |
| **GKE Standard / Self-Managed K8s** | [GKE and Kubernetes Daemon Setup](references/gke-acs-daemon.md) | Automatic Workload Monitoring needs no cluster setup on GKE `1.36.4-gke.1247000+`. Deploy the Preview `Diagon DaemonSet` (`privileged: true`, `hostNetwork: true`), and enable `--enable-managed-mldiagnostics` (`create`/`update`, GKE `> 1.35.0-gke.3065000`) or manual Helm charts (`< 1.35.0-gke.3065000` / self-managed K8s). GKE Autopilot is unsupported. |
| **Slurm (Cluster Director / Self-Managed)** | [Slurm and Compute Engine Daemon Setup](references/slurm-and-custom-vms.md) | Configure cluster `Prolog=` with `PrologFlags=Alloc` (never `TaskProlog=`) installing `mldiagnostics-daemon` with `https://`, a metadata OAuth token, and a `signed-by` keyring. |
| **Compute Engine / Custom VMs** | [Slurm and Compute Engine Daemon Setup](references/slurm-and-custom-vms.md) | Default to a VM startup script with `--scopes=cloud-platform` (includes Container-Optimized OS fallback where `gcloud` is absent); OS Policy Assignment or 1-pod/node sidecar as escape hatches. |

**Strict scope boundary:** Do **not** edit Python training code,
`machinelearning_run(...)` SDK calls, or Kubernetes workload manifests
(`JobSet`, `LeaderWorkerSet`, `RayJob`) in this skill. When declining those
out-of-scope requests, explicitly state that `mldiagnostics-infra-setup` covers
only project APIs, IAM roles, Observability Analytics, cluster/VM daemon
deployment, and optional OpenTelemetry collector infrastructure, direct users to
the
[ML Diagnostics SDK documentation](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/sdk.md)
for application-side SDK parameters and framework instrumentation, and **never**
recommend the unused `DIAGON_ENABLE_OTEL` environment variable (the SDK runtime
ignores it; OTel routing is configured through `metrics_exporter_config`). For
post-onboarding workflows, transition directly to the matching sibling skill:
`mldiagnostics-mlrun-discovery` (locate or inspect runs),
`mldiagnostics-profile-capture` (live on-demand, continuous, or snapshot
captures), `mldiagnostics-byo-profile` (import existing `.xplane.pb` traces), or
`mldiagnostics-run-analysis` (diagnose failures, hangs, slowdowns, or monitored
events).

### Step 5: Configure Optional OpenTelemetry Collector Routing

Only if the user requests dual-routing telemetry to Prometheus, Loki, Grafana,
or a custom OpenTelemetry Collector, then load
[OpenTelemetry Collector Setup](references/otel-collector-setup.md) for collector
prerequisites, optional `[otel]` extra installation, OTLP runtime environment
variables, and the Google Cloud exporter `default_log_name` requirement.

### Step 6: Validate, Fix, and Repeat

After user-approved changes complete, run this verification loop until every
item passes:

-   [ ] Re-run `bash scripts/verify_mldiagnostics_prereqs.sh --project {project_id} --orchestrator {orchestrator} [--gsa {gsa_email}]` and confirm exit `0` (`READY`).
-   [ ] Confirm daemon rollout,
    `-channel=hypercomputecluster.googleapis.com/diagnostics`,
    all three registration signatures (`Stream established.`,
    `Received successful DaemonRegistrationResponse from backend`, and
    `Sending DaemonHeartbeatRequest`), and recurring timestamped heartbeat
    entries using the verification commands in
    [GKE and Kubernetes Daemon Setup](references/gke-acs-daemon.md) (Section 3)
    or [Slurm and Compute Engine Daemon Setup](references/slurm-and-custom-vms.md)
    (Sections 1 and 2).
-   [ ] If registration fails or heartbeats stop, then confirm
    `metadata.google.internal` reachability, `--scopes=cloud-platform`, HTTPS
    egress to `{region}-agentcommunication.googleapis.com:443`, and VPC-SC
    audit logs using the diagnostic probes in
    [APIs, IAM, and Observability Analytics](references/iam-log-analytics.md)
    (Section 2).

## Cost Awareness and Teardown

Point users to official pricing pages rather than hardcoding rates:
-   [Cloud Storage pricing](https://cloud.google.com/storage/pricing)
-   [Cloud Observability pricing](https://cloud.google.com/stackdriver/pricing)
-   [VM Manager pricing](https://cloud.google.com/compute/vm-manager/pricing) (applies only if using Compute Engine OS Policy Assignment instead of a startup script)

Request explicit user confirmation before executing teardown commands:
-   **GKE DaemonSet:** `kubectl delete -f diagon-daemonset.yaml` (and optionally
    `kubectl delete namespace diagon` if dedicated).
-   **GKE Managed ML Diagnostics:** `gcloud beta container clusters update {cluster} --no-enable-managed-mldiagnostics --location={cluster_location} --project={project_id}` (accepts region or zone).
-   **Slurm / Compute Engine daemon:** Follow the teardown section in
    [Slurm and Compute Engine Daemon Setup](references/slurm-and-custom-vms.md)
    (remove `Prolog=` / `scontrol reconfigure` or startup script / OS Policy
    Assignment, stop the service or container, and purge
    `mldiagnostics-daemon`).
-   **Cloud Logging `_Default` Observability Analytics:** Cannot be reverted
    once enabled.

## Official Documentation

-   [Google Cloud CLI installation](https://docs.cloud.google.com/sdk/docs/install-sdk.md)
-   [ML Diagnostics overview](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/overview.md)
-   [Configure GKE or self-managed Kubernetes](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/gke.md)
-   [Configure Slurm clusters](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/slurm)
-   [Configure Compute Engine VMs](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/gce)
-   [ML Diagnostics CLI reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/cli.md)
-   [ML Diagnostics SDK reference](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/sdk.md)
-   [GKE Workload Monitoring](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/workload-monitoring.md)
-   [Managed profiling with XProf](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/xprof.md)
-   [Monitor workload framework metrics](https://docs.cloud.google.com/tpu/docs/ml-diagnostics/metrics)
