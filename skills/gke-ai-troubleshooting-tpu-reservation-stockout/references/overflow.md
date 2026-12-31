1. **Check Cloud Audit Logs and GKE operations for stockout or capacity
   errors**:
   - Run the query in
     [Issue: Node pool creation fails due to insufficient resources](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/node-pools.md)
     across `[{start_time}, {end_time}]` and look for the documented error
     messages, such as `ZONE_RESOURCE_POOL_EXHAUSTED` or
     `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS`.
   - Per
     [Insufficient TPU resources to satisfy the TPU request](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md),
     TPU errors can also contain `GCE_STOCKOUT`.
   - Per
     [How GKE handles capacity issues](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md),
     GKE sometimes queues a TPU node pool creation request instead of failing it
     immediately, surfacing a `... cannot be created ... due to lack of
     capacity` message instead of `GCE_STOCKOUT`. List the node pool creation
     operation with `gcloud container operations list`
     (`--filter="operationType=CREATE_NODE_POOL"`).
2. **Check Compute Engine reservation utilization**:
   - Per
     [Limitations](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md),
     query shared reservations in the owner project where they were created
     (`{reservation_project_id}`).
   - Follow the
     [View reservations](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md)
     section to run `gcloud compute reservations describe {reservation_name}
     --zone={zone} --project={reservation_project_id}` or `gcloud compute
     reservations list --project={reservation_project_id}`, and compare
     `specificReservation.inUseCount` against `specificReservation.count`.

#### Interpret the results
- Don't suggest deleting any node pool until you have identified which existing
  VMs and node pools hold the reserved capacity (Step 2).
- **Stockout confirmed**: Per
  [Ensure reservation availability](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/tpus.md)
  and
  [Multi-host TPU slice node pools](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/tpus.md),
  if GKE can't deploy one node in a multi-host slice, no nodes in the slice are
  deployed. If a stockout or lack-of-capacity message is present and the free
  slots (`specificReservation.count - specificReservation.inUseCount`; see
  [Consumable instances in a reservation](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md))
  are fewer than the number of nodes that `{failing_nodepool_name}` needs,
  proceed to Step 2.

---

### Step 2: Find which VMs and node pools hold the reservation `[Low Risk]`

1. **Check which VMs are consuming `{reservation_name}`**:
   - Per
     [How reservations work](https://docs.cloud.google.com/compute/docs/instances/reservations-overview.md),
     a specifically targeted reservation can be used by VMs in the reservation's
     project (`{reservation_project_id}`) or, for a shared reservation, in any
     project that it's shared with.
   - Follow
     [View a list of instances that are consuming a reservation](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md)
     to list the VMs that use `{reservation_name}`.
   - Follow
     [View labels](https://docs.cloud.google.com/compute/docs/labeling-resources.md)
     to view each VM's labels, and check the GKE labels in
     [Automatically applied labels](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/creating-managing-labels.md)
     (`goog-k8s-cluster-name`, `goog-k8s-cluster-location`, and
     `goog-k8s-node-pool-name`) to find each VM's cluster and node pool.
2. **Check node readiness in `{cluster_name}`**:
   - Query the Cloud Monitoring metric `kubernetes_io:node_status_condition`
     (`monitored_resource="k8s_node"`, `cluster_name="{cluster_name}"`,
     `condition="Ready"`) described in
     [Monitor health metrics for TPU nodes and node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/tpus.md).
     The `status` label value is `True`, `False`, or `Unknown` (capitalized);
     use `status!="True"` to find nodes whose `Ready` condition is `False` or
     `Unknown`.
   - List TPU nodes and their node pool labels with `kubectl get nodes -l
     cloud.google.com/gke-tpu-accelerator -L cloud.google.com/gke-nodepool`.
3. **Exclude the failing node pool**: Leave `{failing_nodepool_name}` out of the
   unhealthy list. It's the node pool that couldn't get capacity, not the one
   holding it.

#### Interpret the results
- **VMs outside `{cluster_name}`**: If some of the VMs consuming
  `{reservation_name}` aren't nodes in `{cluster_name}` (for example, their
  labels show another GKE cluster or they are Compute Engine VMs without GKE
  labels), tell the user which VMs or other clusters hold those reservation
  slots.
- **Fewer listed VMs than `specificReservation.inUseCount`**: Per
  [View a list of instances that are consuming a reservation](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md),
  the list only includes VMs in one project. If the list has fewer VMs than
  `specificReservation.inUseCount`, tell the user that VMs in other projects
  that share `{reservation_name}` are consuming the remaining slots.
- **Unhealthy node pool in `{cluster_name}` (`{leaking_nodepool_name}`)**: If
  the VMs consuming `{reservation_name}` belong to an existing `NotReady` node
  pool in `{cluster_name}` (`{leaking_nodepool_name}`), proceed to Step 3.
- **Healthy reservation (rule out a leak)**: If the reserved slots are held by
  healthy, in-use node pools, there is no leak. Explain that healthy node pools
  hold the reserved slots, so too few slots are free for
  `{failing_nodepool_name}`. Tell the user not to delete or restart those
  healthy node pools, and point the user to the consumption options in
  [Insufficient TPU resources to satisfy the TPU request](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md).

---

### Step 3: Verify node auto-repair on the leaking node pool `[Low Risk]`

Follow
[Verify node auto-repair is enabled for a Standard node pool](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md)
for `{leaking_nodepool_name}`:
- **Auto-repair is disabled (`management.autoRepair: false`)**: GKE doesn't
  repair the `NotReady` nodes in `{leaking_nodepool_name}`. Their running VMs
  keep counting toward `specificReservation.inUseCount` in `{reservation_name}`,
  so `{failing_nodepool_name}` can't get reserved capacity. Proceed to Step 4.
- **Auto-repair is enabled (`management.autoRepair: true`), but nodes are still
  `NotReady`**:
  - Check whether the nodes have been `NotReady` for less than the repair time
    threshold (approximately 10 minutes), per
    [Repair criteria](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md).
  - Check the repair status and the failure reason in the operation history, per
    [Configure auto repair for TPU slice nodes](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/tpus.md)
    and
    [Get information about recent automated repair events](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md).

---

### Step 4: Recover or release the reservation capacity `[High Risk]`

> **Guardrail**: Don't modify GKE-managed instance groups or VMs directly
> through Compute Engine. Manage node pools through GKE. Never delete healthy
> node pools that run active jobs.

1. **If the user wants to repair `{leaking_nodepool_name}` in place, enable node
   auto-repair (doesn't free slots for `{failing_nodepool_name}`)**:
   - Per
     [Node repair process](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md),
     GKE drains and re-creates an unhealthy node.
   - Per
     [Node auto repair in TPU slice nodes](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md)
     and
     [Configure auto repair for TPU slice nodes](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/tpus.md),
     GKE re-creates the entire multi-host TPU slice node pool when a node in it
     needs repair. The re-created VMs still consume `{reservation_name}`, so
     `specificReservation.inUseCount` doesn't drop: enabling auto-repair makes
     the nodes in `{leaking_nodepool_name}` healthy again, **but
     `{failing_nodepool_name}` still can't get their slots**.
   - Link the user to
     [Enable auto-repair for an existing Standard node pool](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md)
     to turn on auto-repair for `{leaking_nodepool_name}`.
2. **If `{leaking_nodepool_name}` is stale or the user wants to free its slots
   for `{failing_nodepool_name}`, delete it through GKE**: Link the user to
   [Delete a node pool](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-pools.md)
   to delete `{leaking_nodepool_name}`, which frees the reserved slots its VMs
   use.
3. **After the user deletes `{leaking_nodepool_name}`, verify that enough
   reservation slots are free**: Follow
   [View reservations](https://docs.cloud.google.com/compute/docs/instances/reservations-view.md)
   to run `gcloud compute reservations describe {reservation_name} --zone={zone}
   --project={reservation_project_id}` and confirm that
   `specificReservation.inUseCount` drops so the free slots
   (`specificReservation.count - specificReservation.inUseCount`) are at least
   the number of nodes that `{failing_nodepool_name}` needs before retrying
   `{failing_nodepool_name}`.
