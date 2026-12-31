  --field-mask="finding.name,finding.parentDisplayName,finding.findingClass,finding.category,finding.state,finding.eventTime,finding.severity,finding.resourceName" \
  --format="json" --order-by="severity,event_time desc" --limit=100
```

| Intent / Target Finding Class | `--filter` Expression                      |
| :---------------------------- | :----------------------------------------- |
| **All Active Findings**       | `state="ACTIVE"`                           |
| **Vulnerabilities**           | `state="ACTIVE" AND                        |
:                               : findingClass="VULNERABILITY"`              :
| **Misconfigurations**         | `state="ACTIVE" AND                        |
:                               : findingClass="MISCONFIGURATION"`           :
| **Toxic Combinations**        | `state="ACTIVE" AND                        |
:                               : findingClass="TOXIC_COMBINATION"`          :
| **External Exposures**        | `state="ACTIVE" AND                        |
:                               : findingClass="EXTERNAL_EXPOSURE"`          :
| **Threats**                   | `state="ACTIVE" AND findingClass="THREAT"` |
| **Observations**              | `state="ACTIVE" AND                        |
:                               : findingClass="OBSERVATION"`                :
| **Sensitive Data Risks**      | `state="ACTIVE" AND                        |
:                               : findingClass="SENSITIVE_DATA_RISK"`        :
| **Chokepoints**               | `state="ACTIVE" AND                        |
:                               : findingClass="CHOKEPOINT"`                 :
| **Posture Violations**        | `state="ACTIVE" AND                        |
:                               : findingClass="POSTURE_VIOLATION"`          :
| **Secrets**                   | `state="ACTIVE" AND findingClass="SECRET"` |
| **SCC Errors**                | `state="ACTIVE" AND                        |
:                               : findingClass="SCC_ERROR"`                  :
| **Specific Category**         | `state="ACTIVE" AND category="{category}"` |

### 3. Discovery & Aggregation (Grouping)

**Intent**: User wants high-level counts or landscape overview (e.g., "What are
the most common findings?", "Show me a summary by category"). \
**Action**: Use `gcloud scc findings group`. Specify `--location={location}`
(default `global` unless querying a specific region). Allowed fields for
`--group-by` are strictly: `resource_name`, `category`, `state`, `parent`.

```bash
gcloud scc findings group {parent} \
  --location={location} \
  --group-by="{group_by_field}" \
  --filter="state=\"ACTIVE\"" \
  --format="json"
```

--------------------------------------------------------------------------------

## Payload Analysis & Handoff

Once the finding JSON payload is retrieved:

*   **For `TOXIC_COMBINATION` Findings**:
    1.  Verify the `attackExposure` field is present and has a `score > 0`.
    2.  Inspect the attack path nodes, edges, or referenced
        `attackExposureResult` to identify exposed resources and attack
        trajectories.
*   **For `VULNERABILITY` Findings**:
    1.  Extract CVSS scores, exploit signals (`exploitationActivity`,
        `observedInTheWild`, `zeroDay`), upstream fix status
        (`upstreamFixAvailable`), and affected package details from the
        `vulnerability` object to evaluate risk:
        -   `vulnerability.cve.id`
        -   `vulnerability.cve.cvssv3.baseScore`
        -   `vulnerability.cve.cvssv3.attackVector`
        -   `vulnerability.cve.exploitationActivity`
        -   `vulnerability.cve.observedInTheWild`
        -   `vulnerability.cve.zeroDay`
        -   `vulnerability.cve.upstreamFixAvailable`
        -   `vulnerability.offendingPackage.packageName`
        -   `vulnerability.offendingPackage.packageVersion`
        -   `vulnerability.fixedPackage.packageVersion`
        -   `vulnerability.securityBulletin.suggestedUpgradeVersion`
*   **Handoff**: Do not draft remediation plans, patch resources, or execute
    configuration commands. Pass the extracted finding payload to the
    appropriate remediation or IAM analyzer skill to manage the remediation
    action loop.

--------------------------------------------------------------------------------

## Reference Schema

See [finding_schema.md](references/finding_schema.md) for the JSON structure of
a Security Command Center finding.
