-   **Mount stops responding due to the `fsGroup` setting**: A Pod configured
    with a `securityContext.fsGroup` on a volume that contains a **large number
    of files** makes the kubelet recursively change ownership on every file,
    which can time out the mount. The symptom is:

    ```
    Unable to attach or mount volumes for pod; skipping pod ... timed out waiting for the condition
    ```

    Confirm by checking the Pod logs for a `Setting volume ownership for ... and
    fsGroup set` entry, then apply one of:

    -   Reduce the number of files in the volume.
    -   Set `securityContext.fsGroupChangePolicy: OnRootMismatch` so ownership
        is only changed when the top-level permissions do not match.
    -   Stop using the `fsGroup` setting if it is not required.

#### Disk Performance & Node Storage Pressure

-   **Poor disk performance** (symptoms such as `task dockerd:... blocked for
    more than 300 seconds`, `PLEG is not healthy`, or slow `fs: disk usage`
    scans): the node boot disk is shared across the OS, container images, the
    overlay filesystem, and disk-backed `emptyDir` volumes, and performance is
    shared across all disks of the same type on the node.

    -   This commonly affects nodes using **standard persistent disks smaller
        than 200 GB**. Increase the disk size or switch to SSD, especially for
        production.
    -   Enable **Local SSD for ephemeral storage** on node pools whose workloads
        frequently use `emptyDir`.

-   **Slow disk operations cause Pod creation failures**: on affected node
    versions (GKE 1.18–1.23 before the fixed patch releases), the `k8s_node
    container-runtime` logs show `failed to reserve container name ... is
    reserved for ...` (containerd issue #4604).

    -   Mitigate with `restartPolicy: Always` or `OnFailure` in the PodSpec, and
        increase boot-disk IOPS (larger disk or a faster disk type).
    -   The permanent fix is containerd 1.6.0+; upgrade to a GKE version that
        includes it.

-   **`StoragePressureDetected` (high node storage pressure)**: node condition
    `StoragePressureRootFileSystem` becomes `True` (for example, `Disk
    /dev/nvme0n1 usage 89% exceeds threshold 85%`), caused by excessive
    `emptyDir` writes, large image pulls, or accumulating logs.

    -   Identify usage with `df -h` on the affected node (focus on
        `/mnt/stateful_partition` and ephemeral mounts).
    -   Remediate by using larger boot disks, adding Local SSDs for ephemeral
        storage, setting appropriate `ephemeral-storage` requests/limits, and
        cleaning up unused files/images/logs.

#### Storage Provisioning & Creation Failures

-   **`The selected machine type ... has a fixed number of local SSD(s)`**: the
    Local SSD count specified in `EphemeralStorageLocalSsdConfig` /
    `LocalNvmeSsdBlockConfig` does not match the fixed count included with the
    machine type.

    -   Specify a Local SSD count that matches the machine type. For
        **third-generation** machine series, omit the Local SSD `count` flag and
        the correct value is configured automatically.

-   **Hyperdisk Storage Pools: cluster or node-pool creation fails** with
    `ZONE_RESOURCE_POOL_EXHAUSTED` (or similar Compute Engine resource errors):
    the target zone lacks capacity for the requested Hyperdisk Balanced disks or
    machine type.

    -   Select a new zone in the same region that has capacity and where
        Hyperdisk Balanced Storage Pools are available. Because storage pools
        are **zonal**, delete and recreate the pool in the new zone, then create
        the cluster/node pool there.

#### Volume Expansion Not Reflecting in the Container

Volume expansion must always be driven through the **PersistentVolumeClaim**.
Editing the PersistentVolume directly can leave the container filesystem on the
old size.

1.  Keep the modified PersistentVolume object as it is.
2.  Edit the **PersistentVolumeClaim** and set `spec.resources.requests.storage`
    to a value **higher** than the current PersistentVolume size.
3.  The kubelet then resizes the PV, PVC, and container filesystem
    automatically. Verify inside the Pod:

    ```bash
    kubectl exec {pod_name} -n {workload_namespace} -- df -h
    ```

#### Cloud Storage FUSE Out-Of-Memory (OOM) Events

If Pods experience high memory use or OOM kills related to the Cloud Storage
FUSE CSI driver:

1.  Enable CPU/memory snapshots by configuring **Cloud Profiler** on the Cloud
    Storage FUSE CSI driver sidecar container.
2.  Locate the OOM event in **Cloud Logging**, filtering by Pod:

    ```
    jsonPayload.involvedObject.name="{pod_name}"
    jsonPayload.involvedObject.kind="Pod"
    OOMKilled
    ```

    If the sidecar mounter or GCSFuse process OOMs, the Pod name is the workload
    Pod's name; if the node driver OOMs, it is `gcsfusecsi-node-*`.
3.  Extract the Pod UID (`jsonPayload.involvedObject.uid`) and timestamp, then
    analyze the matching snapshot in **Cloud Profiler** using the
    `{pod_name}_{pod_uid}` Service Version at the OOM timestamp.

--------------------------------------------------------------------------------

### Step 3: Propose the GitOps Correction

Enforce the read-only diagnostics boundary: **do not** apply live mutations with
`kubectl edit`, `kubectl patch`, or `kubectl apply`. Instead, present the
corrected StorageClass, PersistentVolumeClaim, PodSpec (`securityContext`,
`restartPolicy`), or node-pool configuration as a reviewable patch to be applied
through the user's GitOps pipeline (for example, Config Sync, Argo CD, or Flux).

## References

-   [Troubleshoot storage in GKE](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/storage.md)
-   [Regional Persistent Disk restrictions](https://docs.cloud.google.com/compute/docs/disks/regional-persistent-disk.md#restrictions)
-   [Configure ephemeral storage with local SSDs](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/persistent-volumes/local-ssd.md)
-   [Cloud Storage FUSE CSI driver sidecar (enable Profiler)](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cloud-storage-fuse-csi-driver-sidecar.md#enable-profiler-sidecar)
-   [Hyperdisk Storage Pools](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/persistent-volumes/hyperdisk-storage-pools.md)
-   [N4 machine series storage support (Persistent Disk not supported)](https://docs.cloud.google.com/compute/docs/general-purpose-machines.md)
-   [Hyperdisk machine type support](https://docs.cloud.google.com/compute/docs/disks/hyperdisks.md)
-   [Hyperdisk automated disk type selection (dynamic StorageClass)](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/hyperdisk.md#automated_disk_type_selection)
