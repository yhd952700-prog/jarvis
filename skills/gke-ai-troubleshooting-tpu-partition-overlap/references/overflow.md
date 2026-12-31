- Verify that the nodes exist and carry each ID in `{partition_ids}`.
- On the nodes that carry `{partition_ids}`, record **every** partition ID of
  **every** shape (`4x4x4`, `2x4x4`, `2x2x4`, `2x2x2`, and `2x2x1`) from the
  `cloud.google.com/gke-tpu-partition-.*-id` labels. Per
  [Dynamic slicing configurations](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/dynamic-slicing.md),
  dynamic sub-slicing partitions a `4x4x4` sub-block into smaller topologies on
  the same physical node pool, so partitions of different shapes share the same
  nodes.
- Read each partition's `cloud.google.com/gke-tpu-partition-.*-state` label. Per
  [Verify the status of the nodes and the partitions](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
  and
  [Define the partition health selection](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md),
  count `HEALTHY` partitions and `DEGRADED` `4x4x4` partitions ("still usable
  for dynamic slice formation"; "Smaller topologies don't have a degraded
  state") as available. Partitions in `UNHEALTHY` ("can't be used to form a
  slice"), `UNSET`, or `INCOMPLETE` aren't available. If a requested partition
  is in `UNHEALTHY`, `UNSET`, or `INCOMPLETE`, suggest an available partition
  whose nodes no other slice uses (Step 4, item 2), hand off to
  `gke-ai-troubleshooting-tpu-dynamic-slices-monitoring`, or escalate to Cloud
  Customer Care (Step 4, item 4).

---

### Step 3: Find the slice that uses the same nodes `[Low Risk]`

Per
[Create a Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
slice creation fails with `SliceCreationFailed` when any nodes on the custom
resource are used by another slice. Because partitions of different shapes on
the same sub-block share nodes (see
[Dynamic slicing configurations](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/dynamic-slicing.md)),
another slice conflicts with `{slice_name}` if it lists **any** of the partition
IDs (of any shape) recorded on `{slice_name}`'s nodes in Step 2.

1. List the `Slice` custom resources in the cluster (as shown in
   [Delete the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md))
   and describe each one following
   [Monitor the status of the Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   to read `Spec` > `Partition Ids`, `Metadata` > `Labels`, and `Status` >
   `Conditions` (`Ready` reason):
   - Treat any slice other than `{slice_name}` whose `Spec` > `Partition Ids`
     includes **any** partition ID recorded on `{slice_name}`'s nodes in Step 2
     (whether the exact ID in `{partition_ids}` or another shape's partition ID
     on the same nodes) as conflicting. Record its name, its `Ready` reason
     (such as `ACTIVE`), and whether Kueue manages it (Step 4, item 1).
2. To check partition-to-slice associations in Cloud Monitoring (including
   around `{issue_time}`), query the `kubernetes.io/accelerator/partition/state`
   metric listed in
   [Monitor the metrics of the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md).
   Per
   [Kubernetes metrics](https://docs.cloud.google.com/monitoring/api/metrics_kubernetes.md),
   this metric "is 1 if the partition state is detected, 0 otherwise", and its
   labels include `partition_id`, `slice_id` ("ID of the associated slice"),
   and `state` ("Health of the partition (e.g., HEALTHY, UNHEALTHY)"). Run the
   query for each `{partition_id}` recorded on `{slice_name}`'s nodes in Step 2:

```promql
kubernetes_io:accelerator_partition_state{
  monitored_resource="k8s_node_pool",
  cluster_name="{cluster_name}",
  partition_id="{partition_id}"
}
```

   - Read only time series whose value is `1` (where `state="HEALTHY"` means the
     partition is healthy and functional, per
     [Verify the status of the nodes and the partitions](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)).
   - Because
     [Kubernetes metrics](https://docs.cloud.google.com/monitoring/api/metrics_kubernetes.md)
     defines `slice_id` only as "ID of the associated slice", always confirm the
     conflicting slice from the `Slice` custom resources in the cluster rather
     than from `slice_id` alone: list the `Slice` custom resources as shown in
     [Delete the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
     describe each one following
     [Monitor the status of the Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
     and check which slice's `Spec` > `Partition Ids` includes the partition ID
     (or any other partition ID of any shape on the same nodes from Step 2).
3. **Next steps based on Step 3 results**:
   - **Another slice uses the nodes now**: Proceed to Step 4.
   - **No other slice uses the nodes now, but the metric (value `1`) showed an
     associated `slice_id` around `{issue_time}`**: The conflict may already be
     over. Proceed to Step 4, item 1 (to re-create or retry `{slice_name}`) and
     then Step 4, item 4.
   - **Neither the current `Slice` custom resources nor the metric around
     `{issue_time}` shows another slice**: Node overlap isn't confirmed. Hand
     off to `gke-ai-troubleshooting-tpu-dynamic-slices-monitoring` or escalate
     to Cloud Customer Care (Step 4, item 4).

---

### Step 4: Resolution `[High Risk]`

> **Guardrails**:
> - **Never** delete or change the other slice, or stop its workload, to free
>   the nodes. Deleting a `Slice` custom resource starts dismantling that slice
>   (`DEACTIVATING`, see
>   [Monitor the status of the Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)).
>   The owner of that slice decides when to release it.
> - **Never** manually modify or delete `Slice` custom resources created by
>   Kueue. Per
>   [Target your node pool to belong to a block or a sub-block](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
>   "Avoid manually modifying Slice custom resources created by Kueue."
> - **Never** change GKE-managed instance groups or VMs directly through Compute
>   Engine, and never delete node pools to free a partition. Manage node pools
>   and slices through GKE.

First, check whether Kueue manages `{slice_name}` or the conflicting slice:

- Per
  [Monitor the status of the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md),
  when a slice is created or actively used by a workload, the slice controller
  attaches the `kueue.gke.io/tpu-slice-used-by-namespace` and
  `kueue.gke.io/tpu-slice-used-by-workload` labels.
- Per
  [Optimize workload scheduling with slice reuse](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md)
  and
  [Enable Slice reuse](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md),
  when slice reuse is enabled, "Kueue marks the slice as idle at the end of a
  job instead of deleting it", and "Reusable slices are named dynamically with
  an `s-<topology>` prefix, decoupling them from specific workload names."

Then apply the matching option:

1. **Wait for the conflicting slice to release the nodes and retry**:
   - **If Kueue manages the conflicting slice** (it has the `kueue.gke.io/...`
     labels or an `s-<topology>` name prefix): Do not suggest deleting the
     `Slice` custom resource directly. Point the workload owner to
     [Clean up](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md)
     (deleting the `JobSet` triggers Kueue to delete the associated `Slice`
     custom resources) and, if slice reuse keeps an idle `s-<topology>` slice
     allocated after a job ends, to
     [Enforce slice deletion per workload](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md)
     (`kueue.gke.io/tpu-enforce-slice-deletion: "true"`).
   - **If a custom scheduler or user created the conflicting slice directly**:
     Its owner can delete it when finished, as described in
     [Delete the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md).
   - **How `{slice_name}` retries**: Check whether `{slice_name}` already has
     `slice.gke.io/retry-on-failure: "true"` in `Metadata` > `Annotations`. Per
     [Create a Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
     when a `Slice` custom resource is created with this annotation, "If the
     slice isn't created because of the `SliceCreationFailed` status reason, the
     controller will retry until the slice is successfully formed." Because the
     documentation only shows configuring
     `slice.gke.io/retry-on-failure: "true"` in the `Slice` manifest when
     creating a `Slice` custom resource (and doesn't state that adding the
     annotation to an existing slice already in `SliceCreationFailed` starts a
     retry), if `{slice_name}` wasn't created by Kueue and lacks the annotation,
     tell the user to delete `{slice_name}` following
     [Delete the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
     and re-create it with `slice.gke.io/retry-on-failure: "true"` in its
     manifest following
     [Create a Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md).
2. **Use available partitions whose nodes no other slice uses**: If the user
   manages `Slice` custom resources directly (not through Kueue) and can't wait,
   direct them to
   [Verify the status of the nodes and the partitions](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   and
   [Create a Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   so they can pick available partitions (`HEALTHY` partitions, or `DEGRADED`
   `4x4x4` partitions) whose nodes aren't used by any other slice (across all
   partition shapes on those nodes) and create the `Slice` custom resource with
   them.
3. **Schedule dynamic slices with Kueue and TAS instead of creating `Slice`
   custom resources directly**: Per
   [Target your node pool to belong to a block or a sub-block](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md)
   and
   [Create a dynamic slice with Kueue and TAS](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md),
   instead of creating `Slice` custom resources directly, teams can schedule
   GKE workloads with Kueue and Topology Aware Scheduling (TAS), where "Kueue
   automatically handles the creation and deletion of Slice custom resources"
   and admits a workload after its slice becomes active.
4. **Verify or escalate**: Repeat Step 1 following
   [Monitor the status of the Slice custom resource](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md):
   - **`ACTIVE`**: The slice is fully formed, healthy, and ready to execute
     workloads.
   - **`ACTIVE_DEGRADED`**: The slice is formed, and workloads can run, but
     performance might be impacted.
   - **Still `SliceCreationFailed` after no other slice uses the nodes, or
     `FAILED`**: Hand off to
     `gke-ai-troubleshooting-tpu-dynamic-slices-monitoring`, or advise the user
     to contact Cloud Customer Care following
     [Before you contact support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md)
     and
     [Recommendations for efficient support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md).
