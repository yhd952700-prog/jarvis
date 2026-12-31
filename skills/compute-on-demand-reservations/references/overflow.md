* **`status`**: Must be `READY` or `UPDATING` before instances can consume reserved capacity. While a reservation is `UPDATING` (for example, during a capacity resize or share-setting modification), its already provisioned capacity remains consumable up to `specificReservation.assuredCount`. Only `CREATING` and `DELETING` states block consumption.
* **`specificReservation.assuredCount`**: The number of reserved VM instances currently provisioned and physically backed by Compute Engine hardware. Note that `assuredCount` can be less than `specificReservation.count` while a reservation is actively upsizing or if a physical host failure degrades the reservation (`healthInfo.healthStatus: DEGRADED`).
* **`specificReservation.count`**: The total requested target number of VM instances in this reservation block.
* **`specificReservation.inUseCount`**: The number of reserved instances currently consumed by running VMs.
* **Available Reserved Capacity**:
  ```text
  Available Capacity = specificReservation.assuredCount - specificReservation.inUseCount
  ```

### Health & Consumption Thresholds

* **Available (`> 0`)**: Provisioned reserved capacity is immediately available. Workloads can launch with 100% provisioning assurance.
* **Exhausted (`inUseCount >= assuredCount`)**: Provisioned reserved capacity is fully consumed. New instances matching this specification fall back to unreserved on-demand capacity (if allowed) or fail to launch.

---

## Reservation Targeting Policies

Reservations operate under two distinct consumption modes defined by `specificReservationRequired`:

| Setting | Consumption Mode | Matching Behavior |
| :--- | :--- | :--- |
| `specificReservationRequired: false` | **Automatic (`ANY_RESERVATION`)** | Any newly created `STANDARD` VM whose properties **identically match all reserved `instanceProperties`** automatically consumes this reservation. |
| `specificReservationRequired: true` | **Targeted (`SPECIFIC_RESERVATION`)** | VMs do not consume this capacity unless they match all reserved `instanceProperties` and explicitly specify `--reservation-affinity=specific --reservation={reservation_name}`. |

### Exact Hardware & Property Matching Requirement

For a VM to consume a reservation (under either `ANY_RESERVATION` or `SPECIFIC_RESERVATION`), **every** property below must match the reservation's `specificReservation.instanceProperties` 100% identically:

* **Project and `zone`**: Same project for `LOCAL` reservations, or an authorized consumer project listed in `shareSettings.projectMap`, in the exact same `zone`.
* **`machineType`**: Exact machine type shape.
* **`minCpuPlatform`**: Must match verbatim. If the reservation was created without an explicit CPU platform (`"Automatic"`), passing `--min-cpu-platform` on the VM does **not** match (and vice versa).
* **`guestAccelerators`**: Exact GPU `acceleratorType` and `acceleratorCount` (if any).
* **`localSsds`**: Exact Local SSD partition count **and** exact storage interface (`NVME` versus `SCSI`, if any).
* **Placement policies**: Exact compact placement `resourcePolicies` and `locationHint` (if present on the reservation).
* **`provisioningModel`**: Must be `STANDARD` (`SPOT` VMs never consume On-Demand reservations).

> [!WARNING]
> **Silent Double-Billing Trap**: Under `ANY_RESERVATION` (`--reservation-affinity=any`, the default), if a newly created VM matches `zone` and `machineType` but differs on even a single property (such as `NVME` vs. `SCSI` Local SSD interface or `minCpuPlatform`), Compute Engine silently skips the reservation, launches an unreserved On-Demand VM, and bills for both the idle reservation and the new VM. Creating both the reservation and VMs from the same `--source-instance-template` prevents property drift.

### VM Provisioning Best Practices

When provisioning VMs, recommend private networking (`--no-address` paired with IAP TCP forwarding) and a custom least-privilege service account (`--service-account`):

* To consume a targeted reservation (`specificReservationRequired: true`) during instance creation (note: passing `--reservation-affinity=specific` against a reservation with `specificReservationRequired: false` is rejected by Compute Engine):
  ```bash
  gcloud compute instances create {vm_name} \
    --project={project_id} \
    --zone={zone} \
    --machine-type={machine_type} \
    --reservation-affinity=specific \
    --reservation={reservation_name} \
    [--no-address] \
    [--service-account={service_account_email}]
  ```
* To prevent an instance from consuming any reservation:
  ```bash
  gcloud compute instances create {vm_name} \
    --project={project_id} \
    --zone={zone} \
    --machine-type={machine_type} \
    --reservation-affinity=none \
    [--no-address] \
    [--service-account={service_account_email}]
  ```

---

## Cross-Project Shared Reservations

Shared reservations allow multiple projects within the same Google Cloud organization to draw from a shared pool of reserved capacity.

* Inspect `shareSettings`:
  * `shareType: LOCAL`: Reservation is private to the host project.
  * `shareType: SPECIFIC_PROJECTS`: Shared with specific consumer projects keyed under `projectMap` (mapping each project ID or number to `{"projectId": "..."}`).
* **Visibility & CUD Caveats**:
  * Running `gcloud compute reservations list --project={consumer_project_id}` in a consumer project **never** displays shared reservations owned by a host project; always query `--project={host_project_id}` (or Cloud Asset Inventory) to inspect `assuredCount` and `inUseCount`.
  * Committed Use Discount (CUD) pricing only covers shared reservation consumers when the host and consumer projects belong to the **same Cloud Billing account**.
* Consumer projects consume shared capacity by specifying `--project={consumer_project_id}` and referencing the host project in `--reservation`:
  ```bash
  gcloud compute instances create {vm_name} \
    --project={consumer_project_id} \
    --zone={zone} \
    --machine-type={machine_type} \
    --reservation-affinity=specific \
    --reservation=projects/{host_project_id}/reservations/{reservation_name} \
    [--no-address] \
    [--service-account={service_account_email}]
  ```

---

## Operational Guardrails & Recommendations

* **Human-Approval Guardrail**: Never execute mutating commands (`gcloud compute reservations create`, `gcloud compute reservations update`, `gcloud compute reservations delete`, or `gcloud compute instances create`) without explicit human approval from the user. Provide copy-pasteable commands and highlight billing implications first.
* **Compute Engine MCP Server Guardrail**: When the Compute Engine MCP server is enabled, inspect the in-session MCP tool schemas before invoking them (in case newer MCP server versions add support); unless verified in the current schema:
  * MCP `list_reservations` is single-zone only and **strips `specific_reservation` counts/shape and `share_settings`** (call `get_reservation_details` per reservation or use `gcloud compute reservations list`).
  * No MCP tools exist to create, update, or delete reservations.
  * MCP `create_instance` omits `reservation_affinity`, `min_cpu_platform`, and `local_ssd` (cannot target `SPECIFIC_RESERVATION` or shared reservations and risks silent unreserved double-billing); fall back to `gcloud` CLI when these parameters are absent from the tool schema.
* **Missing Reservation Advisory**: When no matching or available reservation exists in the target zone:
  * Inform the user that instances launch against unreserved on-demand capacity (subject to stock availability).
  * If guaranteed capacity is required, advise creating a new reservation using `gcloud compute reservations create`.
  * If the workload is interruptible or fault-tolerant, suggest evaluating Spot
    VMs using `gcloud compute advice capacity --provisioning-model=SPOT`.
* **Negative Guardrail (No Spot Telemetry for On-Demand)**: Do not use Spot
  capacity advice (`gcloud compute advice capacity --provisioning-model=SPOT`)
  or emit obtainability scores when inspecting or verifying standard On-Demand
  reservations. On-Demand reservation checks must inspect concrete reservation
  status and counts via `gcloud compute reservations list` and `describe`.
