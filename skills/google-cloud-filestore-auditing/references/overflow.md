#### Option A: Filestore MCP Tools (Recommended when MCP is mounted)

1.  **Instances Discovery**: Call
    `list_instances(parent="projects/{project_id}/locations/-")`.
2.  **Backups Discovery**: Call
    `list_backups(parent="projects/{project_id}/locations/-")`.

#### Option B: `gcloud` CLI (Terminal / Coding Harnesses)

1.  **Instances Discovery**:

    ```bash
    gcloud filestore instances list --project="{project_id}" --format="json"
    ```
2.  **Backups Discovery**:

    ```bash
    gcloud filestore backups list --project="{project_id}" --format="json"
    ```

    *(Note: Do NOT pass `--location=-` to `gcloud filestore backups list`;
    omitting the flag queries all regions across the project automatically).*

#### Option C: GCP REST API (`call_gcp_api` in Gemini Enterprise File Agent / curl)

1.  **Instances**: `GET
    https://file.googleapis.com/v1/projects/{project_id}/locations/-/instances`
2.  **Backups**: `GET
    https://file.googleapis.com/v1/projects/{project_id}/locations/-/backups`

#### Option D: Standalone Script Runner

For environments with standard python3 execution enabled, the agent may invoke
the portable script: `python3 scripts/filestore_audit.py
--project="{project_id}" [--format=markdown|json]`

--------------------------------------------------------------------------------

### 2. Audit Evaluation & Vector Checks

For each discovered instance, evaluate three audit vectors:

#### Vector 1: Disaster Recovery & Backup Protection

-   Match backups to instances using full canonical resource URIs
    (`backup.sourceInstance == instance.name`).
-   **Unprotected Instance**: If `backup_count == 0`, assign **`HIGH`** severity
    finding: *"Instance has 0 backups on file share '{share_name}'. Disaster
    recovery is not configured."*
-   **Stale Backup**: If latest backup is older than SLA (default: 7 days),
    assign **`MEDIUM`** severity finding: *"Latest backup is {days} days old
    (exceeds SLA threshold of 7 days)."*
-   Refer to `references/backup-dr-governance.md` for backup retention and SLA
    rules.

#### Vector 2: Security & Access Governance

-   Inspect `fileShares[0].nfsExportOptions`:
    -   **Open Network Exposure**: If `0.0.0.0/0`, `0.0.0.0`, or `::/0` is
        present in `ipRanges`, assign **`CRITICAL`** severity (if `accessMode:
        READ_WRITE`) or **`HIGH`** severity (if `READ_ONLY`): *"Export rule
        exposes share to 0.0.0.0/0 with accessMode='{access_mode}'."*
    -   **Missing Root Squashing**: If `squashMode: NO_ROOT_SQUASH`, assign
        **`CRITICAL`** severity (if world-exposed) or **`HIGH`** severity (for
        internal subnets): *"Export rule has squashMode='NO_ROOT_SQUASH'. Remote
        root clients retain superuser UID 0 privileges."*
    -   **Default Open VPC Export**: If `nfsExportOptions` is empty, assign
        **`MEDIUM`** severity: *"No explicit NFS export options configured.
        Share defaults to open client access within VPC with NO_ROOT_SQUASH."*
-   Refer to `references/security-access-governance.md` for export option
    configurations.

#### Vector 3: Zone Isolation & Reliability Compliance

-   **Physical Zone Isolation (PZI)**: If `satisfiesPzi: false`, assign
    **`MEDIUM`** severity: *"Instance does not satisfy Physical Zone Isolation
    (PZI)."*
-   **Physical Zone Separation (PZS)**: If tier is `REGIONAL` or `ENTERPRISE`
    and `satisfiesPzs: false`, assign **`HIGH`** severity: *"Enterprise/Regional
    tier instance does not satisfy Physical Zone Separation (PZS)."*
-   **Performance Limits**: Extract `performanceLimits.maxWriteIops` and
    `performanceLimits.maxReadThroughputBps` (convert to MB/s).
-   Refer to `references/zone-isolation-pzi-pzs.md` for datacenter failure
    domain isolation standards.

--------------------------------------------------------------------------------

### 3. Executive Posture Scoring & Grading

Calculate fleet posture grade as defined in `references/audit-rules-matrix.md`:

-   **Grade F (🔴 CRITICAL RISK)**: $\ge 1$ `CRITICAL` findings.
-   **Grade C (🟠 ELEVATED RISK)**: 0 Critical, but $\ge 1$ `HIGH` findings.
-   **Grade B (🟡 MODERATE)**: 0 Critical/High, but $\ge 1$ `MEDIUM` findings.
-   **Grade A (🟢 HEALTHY)**: 0 findings across all vectors.

Calculate `Backup Protection Rate %`: $$\text{Protection Rate} =
\frac{\text{Total Instances} - \text{Unprotected Instances}}{\text{Total
Instances}} \times 100$$

--------------------------------------------------------------------------------

### 4. Required Output Format

**Every audit report response MUST include the following structured sections in
Markdown:**

#### 1. Executive Posture Scorecard

```markdown
## Executive Posture Scorecard: `{project_id}`

| Metric | Status | Details |
| :--- | :--- | :--- |
| **Overall Health Posture** | **[🔴 CRITICAL RISK / 🟠 ELEVATED RISK / 🟡 MODERATE / 🟢 HEALTHY]** | [Grade F / C / B / A] |
| **Instances Audited** | `[count]` | Total Filestore instances evaluated |
| **Backup Protection Rate** | **[pct]%** | `[protected]/[total]` instances have active backups |
| **Critical & High Security Findings** | `[crit] Critical, [high] High` | Open exports (0.0.0.0/0) or NO_ROOT_SQUASH |
| **PZI Isolation Compliance** | `[pzi_count]/[total]` | Physical Zone Isolation adherence |
```

#### 2. Priority Findings & Remediation Matrix

List findings ranked by severity (`CRITICAL` $\to$ `HIGH` $\to$ `MEDIUM` $\to$
`LOW`):

```markdown
## Priority Findings & Remediation Matrix

| Severity | Instance ID | Category | Finding Description | Remediation Plan |
| :--- | :--- | :--- | :--- | :--- |
| 🚨 **CRITICAL** | `[instance]` | Security | [Description] | [Remediation] |
| ⚠️ **HIGH** | `[instance]` | Disaster Recovery | [Description] | [Remediation] |
```

#### 3. Filestore Instance Inventory & Compliance Status

```markdown
## Filestore Instance Inventory & Compliance Status

| Instance ID | Location | Tier | Capacity | Reserved CIDR | Write IOPS | Throughput | PZI | PZS | Backups | Latest Backup |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `[id]` | `[loc]` | `[tier]` | `[cap] GiB` | `[cidr]` | `[iops]` | `[tp] MB/s` | ✅ Yes / ❌ No | ✅ Yes / ❌ No / N/A | 🔴 0 / ✅ `[n]` | `[date]` |
```

#### 4. Automated Remediation & Mandatory Confirmation Gate

If any unprotected instances are discovered, display attributed backup creation
commands and conclude with an explicit confirmation request:

```bash
gcloud filestore backups create [INSTANCE]-backup-[DATE] \
    --project=[PROJECT_ID] \
    --instance=[INSTANCE] \
    --file-share=[SHARE] \
    [--instance-zone=[ZONE] | --instance-location=[REGION]] \
    --region=[BACKUP_REGION]
```

> **Confirmation Required**: Would you like me to proceed with creating baseline
> backups for the unprotected instances? Please confirm to proceed.

**CRITICAL RATIONALE**: Do NOT execute backup creation without explicit user
confirmation. Confirmation is strictly required before executing any mutation or
backup creation commands in order to prevent unintended operational disruption,
unwanted resource allocation, or unexpected backup storage billing.

--------------------------------------------------------------------------------

## Reference Directory

For progressive disclosure and deep architectural guidance, consult the
following references:

-   [Usage Attribution](references/attribution.md)
-   [Security & Access Governance](references/security-access-governance.md)
-   [Disaster Recovery & Backup Governance](references/backup-dr-governance.md)
-   [Zone Isolation (PZI) & Reliability (PZS)](references/zone-isolation-pzi-pzs.md)
-   [Audit Rules & Scoring Matrix](references/audit-rules-matrix.md)
-   [Standalone Python Audit Script](scripts/filestore_audit.py)
