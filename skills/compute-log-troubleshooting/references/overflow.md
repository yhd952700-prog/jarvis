- **Conceptual or query-syntax questions**: Answer immediately from the rules
  below without running shell or MCP commands, or blocking on intake prompts.
- **Read-only or `"Do not execute"` requests**: Never invoke terminal or
  mutating MCP commands when the user asks not to execute commands, declines
  approval, or works in a read-only environment. Provide copy-pasteable `gcloud`
  commands (without `--quiet`) and valid MCP JSON arguments, and end with an
  explicit confirmation prompt before the user applies mutating steps.
- **Live troubleshooting missing inputs**: If `{project_id}`, `{vm_name}` (or
  numeric `{instance_id}`), `{zone}`, or the **time window of the issue** is
  missing (see Prerequisite #4), ask the user for the missing details in a
  single concise turn **without probing `gcloud config list` first**: briefly
  note the main candidate causes for the symptom (such as OOM kills, full boot
  disk, startup or service crashes, or firewall or SSH blocks), clarify whether
  to run diagnostics via connected MCP or `gcloud` tools or provide
  copy-pasteable `gcloud` commands, and offer to list VMs via `list_instances`
  once `{project_id}` and `{zone}` are confirmed.

### 2. Resolve `{vm_name}` to numeric `{instance_id}` and check telemetry state

In Cloud Logging, `resource.labels.instance_id` on `gce_instance` stores the
**numeric VM ID** (64-bit integer), **not** `{vm_name}`. Filtering
`resource.labels.instance_id="{vm_name}"` silently returns **zero entries**.
Always resolve `{instance_id}` and inspect disk interfaces (`NVME` vs. `SCSI`),
`serviceAccounts[].scopes`, and `serial-port-logging-enable` metadata first:

```bash
gcloud compute instances describe {vm_name} --project={project_id} --zone={zone} \
    --format="yaml(id, status, machineType.basename(), disks, serviceAccounts, metadata.items, networkInterfaces)"
```

For lightweight MCP discovery when only `id`, `status`, and `machineType` are
needed, call `get_instance_basic_info` with `{"project": "{project_id}", "zone":
"{zone}", "name": "{vm_name}"}` and `list_instance_attached_disks`.

### 3. Compute Engine log stream reference (why queries return 0 rows)

By default, Compute Engine VMs send **neither** guest OS logs (`syslog`) **nor**
serial console logs to Cloud Logging. Use this matrix to identify which log
streams are enabled by default, how to filter each stream, and when to fall back
to the live hypervisor serial buffer:

| Log Stream | Enabled by Default? | Exact `resource.type` & `log_id` or Command | VM Identifier Filter | Default Severity & Filtering Notes |
| --- | --- | --- | --- | --- |
| **Control-Plane & Host Audit Logs** | **Yes** | `resource.type="gce_instance"` + `log_id("cloudaudit.googleapis.com/activity")` or `log_id("cloudaudit.googleapis.com/system_event")` | `resource.labels.instance_id="{instance_id}"` or `protoPayload.resourceName:"{vm_name}"` | `system_event` entries (`hostError`, `migrateOnHostMaintenance`, `guestTerminate`, `preempted`) log at `INFO` and route to `_Required` (not `_Default`). Delegate deep host-event recovery to `compute-host-events-troubleshooting`. |
| **Guest OS & App Logs (Ops Agent)** | **No** (Requires Ops Agent + `roles/logging.logWriter`) | `resource.type="gce_instance"` + `log_id("syslog")` (Linux) or `log_id("windows_event_log")` (Windows) | `resource.labels.instance_id="{instance_id}"` or `labels."compute.googleapis.com/resource_name"="{vm_name}"` | Default Linux pipeline writes to `syslog` (not `journald`). If the disk hits 100% full, OOM kills the agent, or IAM `logWriter` is missing, final crash logs **never reach Cloud Logging**. |
| **Serial Console in Cloud Logging** | **No** (Requires `serial-port-logging-enable=true` metadata) | `resource.type="gce_instance"` + `log_id("serialconsole.googleapis.com/serial_port_1_output")` | `resource.labels.instance_id="{instance_id}"` | Ingested at `INFO` or `DEFAULT` even for kernel panics and OOM kills—**never** add `severity>=ERROR` or `severity>=ALERT`, which filters out every serial log line. |
| **Live Hypervisor Serial Ring Buffer** | **Yes** (Last 1 MB on running VMs; no metadata needed) | `gcloud compute instances get-serial-port-output {vm_name} --project={project_id} --zone={zone} --port=1` | `{vm_name}` + `--zone={zone}` | **Primary fallback when Cloud Logging is empty or SSH is unreachable.** Captures kernel panics, OOM kills, `google_metadata_script_runner`, and full-disk boot errors directly from the hypervisor. |
| **VPC Firewall Rules Logging** | **No** (Opt-in per firewall rule via `--enable-logging`) | `resource.type="gce_subnetwork"` + `log_id("compute.googleapis.com/firewall")` | `jsonPayload.instance.vm_name="{vm_name}"` | Uses `gce_subnetwork` (never `gce_instance`), `severity=DEFAULT`, and `jsonPayload.disposition="DENIED"` (never `"DROPPED"`). VPC Flow Logs (`vpc_flows`) do **not** capture ingress packets denied by firewall rules. |

### 4. Apply explicit time bounds (`--freshness` vs. `timestamp>=`)

Consult
[Logging query language](https://docs.cloud.google.com/logging/docs/view/logging-query-language.md)
for filter syntax details and apply explicit time bounds on every query:

- **`gcloud logging read` default 24-hour window**: `gcloud logging read`
  defaults to `--freshness=1d` and silently excludes log entries older than 24
  hours. Always pass `--freshness=7d` (or explicit RFC 3339 bounds
  `timestamp>="{start_time}" AND timestamp<="{end_time}"` computed from the
  target time window—never hardcode static example dates).
- **Cloud Logging `list_log_entries`**: Has **no** default 24-hour bound. Always
  include `timestamp>="{start_time}"`, `"orderBy": "timestamp desc"`, and a
  bounded `"pageSize"` (for example, `20`) to prevent slow multi-day scans and
  timeouts. Standard `entries.list` queries do not charge per byte scanned; scan
  charges apply only to BigQuery queries on linked datasets.

### 5. Correlate hypervisor vs. Ops Agent metrics

- **Built-in hypervisor metrics (`compute.googleapis.com/instance/*`)**: Always
  available without an agent—check
  `compute.googleapis.com/instance/cpu/utilization`, `disk/read_bytes_count`,
  `disk/write_bytes_count`, and `network/received_bytes_count` via Cloud
  Monitoring's `list_timeseries` or `query_range` tools. For **`E2` VMs only**,
  built-in GA hypervisor balloon metrics also expose RAM and swap without Ops
  Agent (`compute.googleapis.com/instance/memory/balloon/ram_size`, `ram_used`,
  `swap_in_bytes_count`, and `swap_out_bytes_count`).
- **Guest RAM, swap, and filesystem metrics (`agent.googleapis.com/*`)**:
  Required on non-`E2` VMs for guest RAM and swap—and on all VMs for filesystem
  utilization—via the **Ops Agent** (see
  [Install the Ops Agent](https://docs.cloud.google.com/logging/docs/agent/ops-agent/installation.md)).
  - `agent.googleapis.com/memory/percent_used` emits five separate `state`
    series (`buffered`, `cached`, `free`, `slab`, `used`): filter with
    `metric.labels.state = "used"` to isolate active non-cache process memory
    during Linux OOM diagnosis (`state != "free"` includes reclaimable Linux
    page cache, which is routinely 90–99% on healthy VMs, and returns multiple
    unaggregated series unless reduced). Also check
    `agent.googleapis.com/swap/percent_used` for swap pressure.
  - `agent.googleapis.com/disk/percent_used` emits three `state` series (`free`,
    `used`, `reserved`): inspect `state = "free"` (or aggregate `used` plus
    `reserved`) to measure available filesystem headroom.

## Diagnostic and remediation playbooks

**MUST READ**: Before diagnosing or remediating a specific symptom, read the
matching playbook in `references/`:

| Symptom | Playbook reference |
| --- | --- |
| Memory exhaustion, Linux OOM killer, process crashes, or VM memory right-sizing | [OOM and memory exhaustion](references/oom-memory.md) |
| Missing IAM permissions, legacy OAuth scopes, Secret Manager or Cloud Storage 403s, or Ops Agent ingestion failures | [IAM, OAuth scopes, and Ops Agent 403s](references/iam-oauth-ops-agent.md) |
| Full boot or data disk (`No space left on device`, `ENOSPC`), snapshot backups, Hyperdisk or Persistent Disk resize, or partition expansion | [Disk space exhaustion and resizing](references/disk-full-resize.md) |
| Boot errors, startup script failures, unreachable SSH, serial console modes, or VPC Firewall Rules Logging blocks | [Boot, startup scripts, SSH, and firewall triage](references/boot-ssh-firewall.md) |

## Verification, rollback, cleanup, and cost governance

1. **Verify recovery**: Confirm instance state (`RUNNING`), clean serial console
   tail (`get-serial-port-output`), restored disk headroom (`df -Th` and
   `df -i`), and fresh telemetry in Cloud Logging and Cloud Monitoring.
2. **Rollback temporary interactive serial access**: If
   `serial-port-enable=TRUE` was temporarily enabled for emergency login,
   disable it immediately:
   ```bash
   gcloud compute instances add-metadata {vm_name} --project={project_id} \
       --zone={zone} --metadata=serial-port-enable=FALSE
   ```
3. **Clean up temporary snapshots and rescue resources**: Once disk and OS
   stability are verified, delete temporary pre-resize snapshots or rescue VMs
   so storage charges do not accumulate (omit `--quiet` on manual `delete`
   commands so interactive confirmation prevents accidental data loss):
   ```bash
   gcloud compute snapshots delete {snapshot_name} --project={project_id}
   gcloud compute instances delete {rescue_vm_name} --project={project_id} --zone={zone} --delete-disks=all
   ```
4. **Pricing reference**: Point users to
   [Google Cloud Observability pricing](https://cloud.google.com/products/observability/pricing),
   [Compute Engine pricing](https://cloud.google.com/compute/all-pricing), and
   [Google Cloud pricing](https://cloud.google.com/pricing) rather than quoting
   hardcoded dollar rates (Cloud Logging charges depend on log storage volume
   and retention settings, while resized disks and retained snapshots incur
   ongoing storage charges until deleted).
