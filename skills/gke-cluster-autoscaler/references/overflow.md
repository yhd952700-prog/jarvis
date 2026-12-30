- **Log ID:** Visibility logs:
  `container.googleapis.com/cluster-autoscaler-visibility` in Cloud Logging. Use
  `assets/log-autoscaler-events.sh <cluster-name>` to tail/parse.
- **System Pod Segregation:** Label namespace to route non-DaemonSet system pods
  to a cheap ComputeClass: `kubectl label ns kube-system
  cloud.google.com/default-compute-class-non-daemonset=system-pool`
- **Pool Fragmentation:** Avoid pool limits (>200 pools degrades performance) by
  using intent-based sizing (`machineFamily: n4`) instead of SKU-pinned
  ComputeClasses.
- **CUDs vs Reservations** (full breakdown in
  [ca-optimization.md](./references/ca-optimization.md)):
  - **CUDs:** Reservations only reserve zonal capacity at On-Demand rates; CUDs
    give billing discounts and auto-apply across any machine shape or zone of
    the matching family in the region with zero node pool, zone, or shape
    config.
  - **Open (`any`) vs. Specific:** Standard GKE omitted affinity defaults to
    `any` (`ANY_RESERVATION`) and auto-binds open reservations
    (`specificReservationRequired: false`) only when all 7 properties match
    identically (`machineType`, exact `zone`, `minCpuPlatform`, GPU type/count,
    local SSDs, no compact placement policy, non-Spot); Autopilot defaults
    omitted non-TPU affinity to `NO_RESERVATION`. Specific reservations
    (`specificReservationRequired: true` / `--require-specific-reservation`)
    never auto-bind and require `--reservation-affinity=specific` or
    ComputeClass `reservations.affinity: Specific` (or `AnyThenFail` on GKE
    `1.36.0-gke.3204000+` over `AnyBestEffort` to preserve priority fallbacks).
    Untargeted regional/`machineFamily` scale-ups do not steer into a
    reservation's zone/shape.
  - **Cache lag:** Wait **>=30 min** after creating a new reservation before
    targeting scale-up against it, or Cluster Autoscaler backs it off and
    stalls.
- **CapacityBuffer (pre-warm / instant nodes / provisioning lag):** Preview CRD
  (`autoscaling.x-k8s.io`). **Active** (`buffer.x-k8s.io/active-capacity`, GKE
  `1.35.2-gke.1842000+`) — Cluster Autoscaler simulates buffer pods in memory so
  buffer nodes stay **empty** and real workloads schedule directly without
  eviction or preemption (note: GKE consumes available buffer capacity before
  provisioning higher-priority nodes). **Standby**
  (`buffer.gke.io/standby-capacity`, GKE `1.36.0-gke.2253000+`) — initialized
  then suspended, pay disk+IP only, ~30s resume. Size via `replicas: N` or
  `percentage: 20`. Native `spec.minimumCapacity.targetNodeCount` (GKE
  `1.36.3-gke.1253000+`) supports explicit `machineType` rules and cannot be
  combined with `buffers` on the same ComputeClass. See
  [ca-capacity-buffers.md](./references/ca-capacity-buffers.md); example:
  [capacity-buffer-serving.yaml](./assets/capacity-buffer-serving.yaml).
- **Scale-up blockers:** Spot/GCE stockout (`scale.up.error.out.of.resources` —
  add On-Demand fallback in ComputeClass via `gke-compute-classes` and/or
  `locationPolicy: ANY`), GCE Quota (`scale.up.error.quota.exceeded`), Pod IP
  exhaustion (`scale.up.error.ip.space.exhausted`), `--max-nodes` pool limits,
  or GKE version/machine family mismatch. Quota/capacity errors trigger
  exponential backoff.
- **CapacityQuota (granular scale-up caps):** Check
  `status.conditions[type="cluster-autoscaler.kubernetes.io/valid"]` (`True` =
  enforced). Cluster Autoscaler emits `noScaleUp`
  (`exceeded quota: "CapacityQuota/<name>"`, resources: `<res>`) when blocked.
  Do NOT use `node.kubernetes.io/instance-type` in `CapacityQuota` selectors
  (use ComputeClass `machineType` instead).
- **ComputeClass Cooldowns, Fallback & Active Migration** (full details in
  [ca-optimization.md](./references/ca-optimization.md)):
  - *Stockout Cooldown Cascade:* Hard stockout (`out_of_resources` /
    `ZONE_RESOURCE_POOL_EXHAUSTED`) puts a priority tier on ~5m cooldown —
    **regional** in GKE `< 1.36.3-gke.1244000`, strictly **zonal** in
    `1.36.3-gke.1244000+` (quota errors remain regional; final rule is never
    backed off). Triggered by a **constrained** pod (zonal PV / zonal
    `nodeSelector`/affinity) forcing scale-up in the stocked-out zone. Fixes
    (defer YAML to `gke-compute-classes`): insert an intermediate machine-family
    tier (e.g., `c4a` -> `n4a` -> `e2`), isolate stateful/zonal-PV workloads, or
    use `topologySpreadConstraints` (`DoNotSchedule`).
  - *Prolongation, `nodepools`, `flexStart`, `min-nodes`:* Subsequent stockouts
    prolong prior-rung cooldowns on declarative rules; manual
    `priorities[].nodepools` (>6–8 pools) lack prolongation and livelock back to
    the top (prefer declarative `machineFamily` + node pool auto-creation).
    Place `flexStart: {enabled: true}` after On-Demand/reservation tiers
    (`Reservations -> On-Demand -> DWS Flex Start -> Spot`, allowing a Spot
    last-resort rule) because 3–15m DWS wait resets earlier backoffs. Avoid
    `min-nodes > 0` on fallback pools (`kube-scheduler` lands pods on idle
    fallback nodes before Cluster Autoscaler evaluates priorities); use
    `min-nodes: 0` + `CapacityBuffer`. GKE 1.36+ checks obtainability
    synchronously in memory (`CapacityConstrained`, no GCE backoff).
  - *Active Migration Rollout Protection:* `activeMigration` evicts pods even at
    high CPU; protect warming canary/green pods with a rollout-scoped PDB
    (`maxUnavailable: 0`) rather than adding `safe-to-evict: "false"` to the
    Deployment template (which forces a rolling restart); relax to operational
    PDB on cutover.
- **Observability, Backoff Timers & Metrics** (read
  [ca-observability.md](./references/ca-observability.md) for full queries and
  **all 15 official `metric.labels.reason` codes**):
  - *Backoff Timers (GKE `1.36.4-gke.1391000+`):* Visibility logs emit
    `no.scale.up.in.backoff` and `no.scale.up.mig.skipped` (`skippedMigs[]` with
    backoff parameter) **without** priority indices or remaining timers. Inspect
    `ComputeClass` `status.priorityStatuses[].conditions[]`
    (`ProvisioningSuspended` / `ProvisioningConstrained`: `lastTransitionTime`
    and `until YYYY-MM-DD HH:MM:SS UTC`; proactive `CapacityConstrained`
    re-polls Compute Engine every `10–20s` with no fixed `until`) and Cloud
    Audit Logs
    (`protoPayload.methodName:"com.google.cloud.v1.computeclasses.status"`).
  - *`k8s_entity` Metrics (GKE `1.37+`):* `entity_type = "ComputeClass"` exports
    `kubernetes.io/autoscaler/cluster_pending_pods_per_ccc` (Gauge),
    `kubernetes.io/autoscaler/cluster_node_provisioning_attempts_count_per_ccc`
    (`DELTA`), and
    `kubernetes.io/autoscaler/cluster_node_provisioning_failed_attempts_count_per_ccc`
    (`DELTA`, grouped by `metric.labels.reason`). Never subtract failures from
    attempts in real time (provisioning is async); compare PromQL
    `rate(<metric>[10m])` or `increase(<metric>[10m])`. Always open
    [ca-observability.md](./references/ca-observability.md) to enumerate all 15
    `metric.labels.reason` codes (`RESOURCE_POOL_EXHAUSTED` maps to
    `OutOfResources`).
  - *`minimumCapacity.targetNodeCount` Floor Logs (GKE `1.36.3-gke.1253000+`):*
    Synthetic `min-nodes-fake-ccc-pod` (and `min-nodes-fake-priority-pod`) floor
    pods emit `no.scale.down.node.no.place.to.move.pods` as **expected
    behavior** for floor protection, not a pod eviction or PDB blocker.
- **Scale-down blockers:** See the CRITICAL `SCALE-DOWN BLOCKERS` rule above for
  the full enumeration to walk.
- **GCE Autoscaler Conflict:** Disable GCE Autoscaler on Managed Instance Groups
  (MIGs) used by GKE node pools to prevent aggressive node oscillation and
  thrashing.
- **Troubleshooting Steps:**
  1. Check visibility logs: `container.googleapis.com/cluster-autoscaler-visibility`.
  2. Scan for blockers: `assets/find-scale-down-blockers.sh`.
  3. Tail events: `assets/log-autoscaler-events.sh <cluster-name>`.
- **Selector label:** Use `cloud.google.com/machine-family`, not
  `machine-family`.
- **Topology Spread Constraints:** Default `whenUnsatisfiable: ScheduleAnyway`
  does NOT trigger zonal balancing. Use `whenUnsatisfiable: DoNotSchedule` for
  the autoscaler to respect the constraint.

## References

- [ca-provisioning.md](./references/ca-provisioning.md): Enablement methods and
  cutover strategies.
- [ca-capacity-quotas.md](./references/ca-capacity-quotas.md): Granular resource
  limits via CapacityQuota CRD.
- [ca-optimization.md](./references/ca-optimization.md): Profiles, location
  policies, CUD vs Reservation, fallback dynamics.
- [ca-debug.md](./references/ca-debug.md): Scale-up/down blockers, stalls,
  pending pod checklist, extended-resource limitations.
- [ca-observability.md](./references/ca-observability.md): Visibility logs,
  `ComputeClass` backoff time remaining & Cloud Audit Logs
  (`computeclasses.status`), GKE `1.37+` `k8s_entity` metrics & 15 failure
  reason codes, `min-nodes-fake-*` floor logs.
- [ca-code-index.md](./references/ca-code-index.md): Authoritative open-source
  Cluster Autoscaler package and symbol index.
- [ca-capacity-buffers.md](./references/ca-capacity-buffers.md): CapacityBuffer
  CRD (Preview) — active buffers (in-memory simulated empty warm nodes) and
  standby buffers (suspended nodes, disk+IP cost only).
- [ca-consolidation-tuning.md](./references/ca-consolidation-tuning.md):
  `autoscalingPolicy` fields, disruption constraints, graceful termination
  limits, tuning by workload type.

## Assets

- `./assets/log-autoscaler-events.sh <cluster-name>`: Live tail of autoscaler
  decisions.
- `./assets/find-scale-down-blockers.sh [-n namespace]`: Scan for scale-down
  blockers (bare pods, local storage, `safe-to-evict` annotations, PDBs, pool
  minimums, node annotations/constraints).
- `./assets/capacity-buffer-serving.yaml`: Example CapacityBuffer for serving
  workloads.
- `./assets/capacity-quota-examples.yaml`: Example CapacityQuotas (zonal node
  limit, GPU accelerator limit, machine-family expression group limit).

## Edge Cases & Advanced Troubleshooting

* **Stuck/Hanging VMs after Failure:** If node creation fails and the pool is at
  its `min-nodes` floor, Cluster Autoscaler won't delete unregistered VMs to
  avoid violating the minimum limit. Fix: Temporarily set `min-nodes` to 0 or
  delete instances manually in GCE.
* **Volume Node Affinity Conflict:** "Volume node affinity conflict" means a
  volume zone differs from the node's zone (common with
  `VolumeBindingMode: Immediate`). Fix: Use a StorageClass with
  `volumeBindingMode: WaitForFirstConsumer`.
* **ComputeClass Reconciliation Loop:** Constant node pool churn (create/delete
  loop) with custom ComputeClasses can indicate unsupported enum values (e.g.,
  `confidentialNodeType: CONFIDENTIAL_INSTANCE_TYPE_UNSPECIFIED`) bypassing GKE
  admission webhook. Fix: Remove invalid fields from ComputeClass YAML.
* **Custom Extended Resources:** Cluster Autoscaler does not scale up from zero
  for arbitrary manually patched extended resources because it cannot predict
  them on new nodes; use standard GPU/TPU requests or node taints/tolerations
  (see [ca-debug.md](./references/ca-debug.md)).

## Advanced Scaling Logic & Permissions

* **Node Auto Provisioning Logic:** Node Auto Provisioning creates new pools
  instead of scaling existing ones if a `final_score` (cost, reclaimable
  resources, penalties) favors it. Steer this using node pool labels and pod
  affinity.
* **Permission Errors (`compute.instances.create`):** Usually caused by the node
  service account — by default the Compute Engine default service account
  (`PROJECT_NUMBER-compute@developer.gserviceaccount.com`) — lacking required
  permissions. Fix: Grant least-privilege roles, not Editor:
  `roles/container.defaultNodeServiceAccount` (or the minimal set
  `roles/logging.logWriter`, `roles/monitoring.metricWriter`,
  `roles/monitoring.viewer`, `roles/artifactregistry.reader`).
* **Regional Imbalance:** Parity across zones isn't guaranteed due to
  affinities, stockouts, scale-down events, or reservations. Scale-up uses
  location policies (`BALANCED`/`ANY`), but scale-down does not balance.
* **DWS Quota Exceeded:** Batch DWS `ACTIVE_RESIZE_REQUESTS` failures occur when
  active GCE Resize Requests exceed the limit (default 100 per region). Fix:
  Request a quota increase for "Active resize requests".
* **Topology Spread Skew:** Rolling updates with `maxSurge > 1` can violate
  strict constraints (e.g., `maxSkew: 1`, `DoNotSchedule`). Fix: Set
  `strategy.rollingUpdate.maxSurge: 1`.
* **Simulation Mismatch Loops:** Loops happen when simulation mismatches
  `kube-scheduler` (e.g. low CPU but high pod count). Fix: Tune pod requests or
  lower max pods per node.
