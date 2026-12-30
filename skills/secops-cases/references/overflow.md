    remote tools are registered, report that manual case creation is unavailable and direct
    the analyst to the SOAR UI. Do not simulate the call by another means.
  - **Local**: `create_case(name=..., priority=..., description=..., environment=...)`
- **Post-Creation Actions**:
  1. Record the returned `case_id`.
  2. Post an initial investigation comment documenting the creation trigger.
  3. Associate known entity indicators or link relevant alerts.

---

### 3. Case Inspection and Alert Linking

Cases group one or more related security alerts that represent a single attack
chain or incident scope. Alert linking connects new detections to existing cases.

- **Step 1: Retrieve Case Context & Comments**
  - **Remote**: Call `get_case` (`projectId`, `customerId`, `region`, numeric
    string `caseId`, `expand="tasks,tags,products"`) and `list_case_comments`
    (`projectId`, `customerId`, `region`, `caseId`) to review case metadata and
    existing analyst notes.
  - **Local**: Call `get_case_full_details(case_id=...)` to inspect case
    details and existing comments.
- **Step 2: Inspect Associated Alerts**
  - **Remote**: Call `list_case_alerts` with `projectId`, `customerId`,
    `region`, and numeric string `caseId`.
  - **Local**: Call `list_alerts_by_case(case_id=...)`.
- **Step 3: Analyze Alert Grouping & Evidence**
  - Identify alert group identifiers from `list_case_alerts` (Remote) or
    `list_alert_group_identifiers_by_case` (Local).
  - Retrieve underlying raw connector events using `list_connector_events` (Remote) or `list_events_by_alert` (Local).
  - Retrieve involved entities using `list_involved_entities` (Remote) or `get_entities_by_alert_group_identifiers` (Local).
- **Step 4: Correlate and Link Alerts**
  - When investigating incoming alerts that share indicators (same target host, compromised user credentials, or command-and-control IP) with an open case, group or associate the alert with the existing `case_id` rather than generating redundant cases.
  - Document the alert correlation rationale in a case comment.

---

### 4. Updating Case Priority, Stage, and Alerts

As evidence emerges during an investigation, adjust the case priority and
operational stage to reflect current risk.

- **Priority Levels**:
  - `PRIORITY_INFO` (Remote) / `PriorityInfo` (Local): Informational events
    with no immediate operational impact.
  - `PRIORITY_LOW` (Remote) / `PriorityLow` (Local): Low severity, standard
    tracking, no business disruption.
  - `PRIORITY_MEDIUM` (Remote) / `PriorityMedium` (Local): Anomalous behavior
    requiring validation within standard SLA.
  - `PRIORITY_HIGH` (Remote) / `PriorityHigh` (Local): Active exploit attempts
    or confirmed credential misuse.
  - `PRIORITY_CRITICAL` (Remote) / `PriorityCritical` (Local): Confirmed
    breach, active ransomware, or sensitive data exfiltration.
- **Updating Priority**:
  - **Remote**: Call `update_case(caseId=..., priority="PRIORITY_HIGH")`.
  - **Local**: Call `change_case_priority(case_id=..., case_priority="PriorityHigh")`.
- **Updating Description & Scope**:
  - When the attack vector or blast radius is confirmed, update the case summary.
  - **Remote**: Call `update_case(caseId=..., description="...")`.
  - **Local**: Call `update_case_description(case_id=..., description="...")`.
- **Updating Lifecycle Stage & Assignment**:
  - **Remote**: Call `update_case` with `projectId`, `customerId`, `region`,
    numeric string `caseId`, `stage`, and `assignee`. Default out-of-the-box
    stages include `Triage`, `Assessment`, `Investigation`, `Incident`,
    `Improvement`, and `Research` (tenants may define custom stages). Remote
    `update_case` has no `status` or `severity` field, cannot set a case to
    `CLOSED` (use `execute_bulk_close_case`), and does not update tags (use
    local `add_case_tag`, the SOAR UI, or a case comment).
  - **Local**: Call `change_case_stage` (`case_id`, `stage`), `assign_case`
    (`case_id`, `user`), and `add_case_tag` (`case_id`, `tag`).
- **Updating or Closing Individual Case Alerts**:
  - **Remote**: Call `update_case_alert` with `projectId`, `customerId`,
    `region`, and numeric string `caseId` and `caseAlertId` (e.g., `"456"`,
    `"789"`, not integers, alert titles, or `alertGroupIdentifier`). Alert
    `priority` uses `INFORMATIVE`, `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` (no
    `PRIORITY_` prefix). Closing uses `status="CLOSE"` (not `"CLOSED"`).
    Because `closureDetails` subfields are marked read-only in the remote MCP
    schema and may be stripped or rejected by strict MCP clients, always also
    record closure rationale via `create_case_comment`.
  - **Last-Open-Alert Restriction**: `update_case_alert` cannot close the last
    open alert in a case and returns an error if attempted, because closing the
    final alert implicitly closes the parent case. Use `execute_bulk_close_case`
    instead, even for a single case.

  ```text
  # Update SOAR case alert priority
  update_case_alert(projectId="...", customerId="...", region="us",
                    caseId="456", caseAlertId="789", priority="HIGH")

  # Close a non-final SOAR alert in a multi-alert case
  update_case_alert(projectId="...", customerId="...", region="us",
                    caseId="456", caseAlertId="789", status="CLOSE",
                    closureDetails={"reason": "NOT_MALICIOUS",
                                    "rootCause": "Verified benign",
                                    "comment": "Approved admin script."})
  ```

---

### 5. Adding Case Comments and Investigation Notes

Document every investigative step, enrichment finding, and remediation action
to maintain an auditable chain of custody.

- **When to Comment**:
  - Documenting SIEM UDM search results or IOC matches.
  - Recording host isolation, password reset, or IP blocking actions.
  - Summarizing communications with asset owners or incident commanders.
- **Tool Invocations**:
  - **Remote**: Call `create_case_comment(caseId=..., comment=...)`.
  - **Local**: Call `post_case_comment(case_id=..., comment=...)`.
- **Comment Format Standard**:
  ```markdown
  ### Investigation Note: [Topic]
  - **Timestamp / Phase**: Triage / Containment / Remediation
  - **Findings**: Summary of extracted artifacts and validated activity.
  - **Entities Involved**: Host: `hr-ws-04`, User: `jdoe`, IP: `198.51.100.22`
  - **Actions Taken**: Blocked external IP on firewall; forced credential rotation.
  - **Next Steps**: Monitor authentication logs for recurring anomalies.
  ```

---

### 6. Case Closure and Final Determination

When containment and verification are complete, close the case with full
attribution and structured categorization.

- **Closure Criteria**:
  - All linked alerts have been investigated.
  - Containment and remediation actions are validated.
  - Final executive summary is recorded in comments.
- **Closure Categorization Enums**:
  - **Remote `closeReason`** (case-sensitive `UPPER_SNAKE_CASE`; unrecognized
    values silently map to `CLOSE_REASON_UNSPECIFIED`): `MALICIOUS` (confirmed
    security threat), `NOT_MALICIOUS` (benign true positive or authorized
    administrative activity), `MAINTENANCE` (scheduled testing or system
    maintenance), `INCONCLUSIVE` (insufficient telemetry to confirm or refute
    malicious intent), `UNKNOWN`.
  - **Local `reason`** (`PascalCase`): `Malicious`, `NotMalicious`,
    `Maintenance`, `Inconclusive`.
- **Tool Invocations**:
  - **Remote (SOAR Case or Last Open Alert)**: `execute_bulk_close_case` is the
    only remote tool that sets a SOAR case to `CLOSED` (use for bulk closure,
    single-case closure, or closing the last open alert). Required parameters:
    `projectId`, `customerId`, `region`, integer `casesIds` (e.g., `[456]`, not
    strings), and uppercase `closeReason`. `rootCause` and `closeComment` are
    optional in the schema but required by SOC policy. Custom fields and `tags`
    are not supported on bulk close.
  - **Remote (Non-Final SOAR Alert in a Multi-Alert Case)**: Call
    `update_case_alert` with numeric string `caseId` and `caseAlertId`,
    `status="CLOSE"`, and `closureDetails` (also log rationale with
    `create_case_comment` in case `closureDetails` subfields are stripped).
  - **Remote (Standalone SIEM Alert)**: For a SIEM alert (`de_...`), call
    `update_security_alert`. This updates SIEM alert feedback only and does
    not close linked SOAR cases or case alerts. Both `reason="false_positive"`
    and `reason="resolved"` map to `REASON_NOT_MALICIOUS`; use them for
    FP/benign closures, and omit `reason` or pass `"other"` for true-positive
    SIEM alerts.
  - **Local**: Call `close_case` (`case_id`, `root_cause`, `reason`, `comment`,
    `tags`) for SOAR cases, or `do_update_security_alert` for SIEM alerts.

  ```text
  # Remote: close SOAR case (or last open alert in a case)
  execute_bulk_close_case(projectId="...", customerId="...", region="us",
                          casesIds=[456], closeReason="NOT_MALICIOUS",
                          rootCause="Authorized admin script",
                          closeComment="Verified against change ticket.")

  # Remote: close non-final SOAR alert in a multi-alert case
  update_case_alert(projectId="...", customerId="...", region="us",
                    caseId="456", caseAlertId="789", status="CLOSE",
                    closureDetails={"reason": "NOT_MALICIOUS",
                                    "rootCause": "Authorized admin script",
                                    "comment": "Verified benign."})

  # Remote: close standalone SIEM detection alert (SIEM only, not SOAR)
  update_security_alert(projectId="...", customerId="...", region="us",
                        alertId="de_11111111-2222-3333-4444-555555555555",
                        status="CLOSED", verdict="false_positive",
                        reason="false_positive",
                        rootCause="Authorized admin script",
                        comment="Verified benign.")
  ```
- **Verification**:
  - Call `list_cases` or `get_case` to confirm status reflects closed state.

---

## Best Practices & Safety Guardrails

1. **Verify Case Existence Before Updates**: Fetch case details with `get_case`
   or `get_case_full_details` before modifying priority, stage, comments, or
   closing the case, because updating a nonexistent or closed case causes RPC
   failures and risks modifying stale incident state.
2. **Document Root Cause Before Case Closure**: Every case closure must include a specific root cause and explanatory comment, because missing root-cause metadata prevents SOC metrics tracking, breaks compliance audit trails, and stops detection engineers from tuning noisy rules.
3. **Preserve Case History**: Append notes via comments rather than overwriting descriptions unless correcting factual inaccuracies, ensuring an immutable chronological audit trail for incident response handovers.
4. **Correlate Before Creating**: Search existing open cases (`list_cases`) before creating a new case to prevent ticket fragmentation and avoid split investigations for the same alert cluster.
