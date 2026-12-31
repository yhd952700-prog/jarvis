1. **Inspect Slice status and partition nodes**: Check the `Slice` custom
   resource `Status.Conditions` for a `SliceCreationFailed` status reason and
   identify the affected partitions, nodes, and `{mig_name}` by following the
   "Monitor the status of the Slice custom resource" and "Verify the status of
   the nodes and the partitions" sections of
   [Use dynamic slicing with a custom scheduler](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md),
   and
   [Monitor the status of the slice](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/use-gke-dynamic-slicing.md).
2. **Query Cloud Logging for MIG errors**: Once `{mig_name}` is identified (or
   by narrowing the results to `{mig_name}` once known), run this Cloud Logging
   query to detect errors on the backing instance group manager across
   `[{start_time}, {end_time}]`:
   ```
   resource.type="gce_instance_group_manager"
   resource.labels.instance_group_manager_name="{mig_name}"
   severity>=ERROR
   timestamp >= "{start_time}" AND timestamp <= "{end_time}"
   ```
- **Findings**:
  - If the `Slice` status reports `SliceCreationFailed` or the logs show
    instance group errors, proceed to Step 2.
  - If no error logs match and the TPU `Slice` status is `ACTIVE`, rule out MIG
    instability and check workload configuration.

---

### Step 2: Check MIG stability (`status.isStable`) `[Low Risk]`

Follow
[Check whether a MIG is stable](https://docs.cloud.google.com/compute/docs/instance-groups/getting-info-about-migs.md)
to inspect the stability (`status.isStable`) and version target status
(`status.versionTarget.isReached`) of `{mig_name}`:

- **What the fields mean**:
  - `status.isStable: false`: Changes are active or pending, or the MIG itself
    is being modified. Proceed to Step 3.
  - `status.versionTarget.isReached: false`: At least one instance isn't running
    the target version yet (see
    [Automatically apply VM configuration updates in a MIG](https://docs.cloud.google.com/compute/docs/instance-groups/rolling-out-updates-to-managed-instance-groups.md)).
    Proceed to Step 3.
  - `status.isStable: true` and `status.versionTarget.isReached: true`: No
    instances are undergoing or scheduled for changes (`currentAction` is `NONE`
    for all instances), and the MIG itself isn't being modified. This rules out
    MIG instability. If the `Slice` is still in `SliceCreationFailed`, hand off
    to `gke-ai-troubleshooting-tpu-dynamic-slices-monitoring`, or follow the
    "Create a Slice custom resource" and "Verify the status of the nodes and the
    partitions" sections of
    [Use dynamic slicing with a custom scheduler](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md).

---

### Step 3: Find failed or stalled instance operations `[Low Risk]`

Direct the user to the "Check the status of managed instances" and "List
instance errors" sections of
[View information about MIGs and managed instances](https://docs.cloud.google.com/compute/docs/instance-groups/getting-info-about-migs.md)
(include both section names and the document title) to inspect individual
instance states (`currentAction` and `instanceStatus`) and list the most recent
errors in `{mig_name}`:

- If the errors show capacity or quota failures such as
  `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS` or `QUOTA_EXCEEDED`, go to Step 5,
  item 2.
- Otherwise, proceed to Step 4 to check for node pool upgrade or auto-repair
  operations.

---

### Step 4: Check node pool operations `[Low Risk]`

A MIG that is still changing instances can be the result of a node pool upgrade
or repair:

1. **Check node pool upgrades**: Follow
   [Check node pool upgrade status](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/upgrading-a-cluster.md)
   to list the cluster operations and find upgrade operations targeting
   `{nodepool_name}` in `[{start_time}, {end_time}]`. Also review
   [Upgrade your node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   for dynamic slicing upgrade requirements (required surge settings and
   deleting active super-slices before upgrading).
   - If an upgrade operation is still running, go to Step 5, item 1 or item 3.
   - If an upgrade operation was cancelled, failed, or is incomplete, go to Step
     5, item 4.
2. **Check automated node repairs**: Follow
   [Get information about recent automated repair events](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair.md)
   to check for repair operations on `{nodepool_name}`.
   - If a node auto-repair operation is running, go to Step 5, item 1.
3. **If no operation or error explains the unstable MIG**: Go to Step 5, item 5
   to contact Cloud Customer Care.

---

### Step 5: Resolution `[High Risk]`

> **Guardrail**: Don't modify GKE-managed instance groups or VMs directly
> through Compute Engine. Manage node pools through GKE.

1. **Wait for an ongoing update or auto-repair to finish**: If a node pool
   upgrade or automated repair is still making progress, the user can wait until
   the MIG is stable (`status.isStable: true`) by following
   [Check whether a MIG is stable](https://docs.cloud.google.com/compute/docs/instance-groups/getting-info-about-migs.md).
2. **Resolve capacity or quota errors**: When Step 3 shows
   `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS` or `QUOTA_EXCEEDED`, rolling back
   an upgrade won't resolve the shortage. Follow
   [Issue: Node pool creation fails due to insufficient resources](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/node-pools.md)
   and the "Insufficient quota to satisfy the TPU request" and "Insufficient TPU
   resources to satisfy the TPU request" sections of
   [Troubleshoot TPUs in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/tpus.md).
3. **Cancel an in-progress node pool upgrade**: If the user wants to stop an
   upgrade that is still running, follow
   [Cancel a node pool upgrade](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/upgrading-a-cluster.md).
   For dynamic slicing node pools, also check
   [Upgrade your node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   for the required surge settings and deleting active super-slices before
   upgrading.
4. **Resume or roll back a cancelled, failed, or incomplete node pool upgrade**:
   - Follow the "Resume a node pool upgrade" or "Roll back a node pool upgrade"
     sections of
     [Manually upgrade a cluster's control plane or node pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/upgrading-a-cluster.md).
     As documented there, rollback applies if an in-progress upgrade was
     cancelled, the upgrade failed, or the upgrade is incomplete due to a
     maintenance window timing out (you can't roll back node pools once they
     have been successfully upgraded); alternatively, a cancelled or failed,
     partially completed upgrade can be resumed.
   - Afterwards, verify that the MIG is stable by following
     [Check whether a MIG is stable](https://docs.cloud.google.com/compute/docs/instance-groups/getting-info-about-migs.md).
5. **Escalate unexplained MIG instability**: If no node pool upgrade, repair
   operation, or capacity/quota error explains why `{mig_name}` remains
   unstable, direct the user to Cloud Customer Care by following
   [Get support](https://docs.cloud.google.com/kubernetes-engine/docs/getting-support.md).
6. **Verify node pool and slice recovery**: After the instance group is stable
   (`status.isStable: true`), follow the "Monitor the status of the Slice custom
   resource" and "Create a Slice custom resource" sections of
   [Use dynamic slicing with a custom scheduler](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/create-dynamic-slices.md)
   to verify that the `Slice` reaches the `ACTIVE` state. If the `Slice` stays
   in `SliceCreationFailed` after the MIG stabilizes, check whether the retry
   annotation documented in "Create a Slice custom resource" is set on the
   `Slice`.
