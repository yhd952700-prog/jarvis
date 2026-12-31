     - **Post-Exploitation Activity**: Child processes spawned, lateral movement connections, or persistence mechanisms created within $\pm 2$ hours of initial contact.

---

## 3. Prevalence Searching

Prevalence searching identifies novel, rare, or abnormal artifacts across enterprise endpoints and network flows. Adversary tools and customized payloads frequently exhibit low prevalence compared to standard software.

### Prevalence Analysis Workflow

1. **Define Baseline Population**:
   - Target telemetry with high baseline homogeneity (e.g., Windows workstations, Linux cloud workloads).
2. **Execute Low-Prevalence Search**:
   - Search for rare binary executions or network destinations across a 10-day lookback window.
   - Filter for rare parent-child process pairs or rare execution paths:
     ```udm
     metadata.event_type = "PROCESS_LAUNCH"
     AND (
       target.process.file.full_path = /\\AppData\\Local\\Temp\\/nocase
       OR target.process.file.full_path = /\\Users\\Public\\/nocase
       OR target.process.file.full_path = /tmp\//
     )
     ```
3. **Evaluate Prevalence Metrics**:
   - In Google SecOps, examine the 10-day asset prevalence count:
     - **Prevalence $\le 2$ assets**: High investigative priority. Likely bespoke malware, targeted utility, or lateral movement.
     - **Prevalence $3 - 10$ assets**: Medium priority. Investigate role of affected endpoints (e.g., developer machines vs. domain controllers).
     - **Prevalence $> 100$ assets**: Standard enterprise software or common update script.
4. **Prevalence Pivot**:
   - If a binary hash has low prevalence, pivot to its parent process name, command line parameters, and code signing status (`target.process.file.security_result`).

---

## 4. Outlier & Anomaly Detection

Outlier detection identifies statistical and behavioral deviations from established baseline patterns without relying on known indicators.

### Key Outlier Hunting Patterns

> **Note:** Unescape Markdown table-escaped pipes (`\|` -> `|`) when
> constructing UDM Search or YARA-L 2.0 queries.

| Outlier Type | Behavioral Indicator | UDM Detection Pattern |
| :--- | :--- | :--- |
| **Volume Outlier** | Massive outbound data transfer or beaconing spike | `metadata.event_type = "NETWORK_CONNECTION" AND network.sent_bytes > 104857600` |
| **Temporal Outlier** | Administrative access during non-business hours | `metadata.event_type = "USER_LOGIN" AND security_result.action = "ALLOW"` (analyze timestamp against normal schedule) |
| **Process Outlier** | Rare LOLBin invocation or unexpected parentage | `metadata.event_type = "PROCESS_LAUNCH" AND principal.process.file.full_path = /w3wp\.exe/ nocase AND target.process.file.full_path = /(cmd\|powershell)\.exe/ nocase` |
| **Entity Outlier** | First-time cloud administrative role assumption | `metadata.event_type = "USER_RESOURCE_ACCESS" AND principal.user.role_name = /admin/ nocase` |

### Outlier Investigation Steps

1. **Baseline Extraction**: Extract normal behavior ranges for user accounts, service accounts, or host groups.
2. **Threshold Filtering**: Apply threshold queries in UDM to eliminate normal operational noise.
3. **Contextual Analysis**:
   - Cross-reference with maintenance windows, scheduled deployment tasks, and user role descriptions.
   - Review related alerts on the involved entities using `list_security_alerts` or `list_cases`.
4. **Corroborate with Threat Intelligence**: Check if the outlier entity connects to unrated or recently registered domains.

---

## 5. Common Procedures

### Finding Relevant SOAR Cases

Prior to opening a new investigation, verify whether existing cases already track the observed activity:

1. **Search Existing Cases**:
   - Query cases by host, user, or IOC indicator:
     - Remote: `list_cases` with search term filters.
     - Local: `list_cases`
2. **Inspect Case Details**:
   - Verify relevance and avoid duplicate ticket creation:
     - Remote: `get_case`
     - Local: `get_case_full_details`

### Hunt Report & Escalation

When concluding a threat hunt:

- **Generate Threat Hunt Summary Report**:
  - **Hypothesis**: The initial suspicion or triggering threat intelligence.
  - **Telemetry Examined**: UDM event types, lookback duration, and query syntax.
  - **Findings**: Confirmed malicious detections, suspicious anomalies, or clean baseline confirmation.
  - **Recommendations**: New YARA-L detection rule opportunities, credential resets, or firewall blocks.
- **Escalation**:
  - Post findings to SOAR:
    - Remote: `create_case_comment`
    - Local: `post_case_comment`

---


## Threat Hunting & Advisory UDM Reference Modules

Load the relevant threat-intelligence reference module below when hunting specific adversary tradecraft for High-Density UDM Hunting Selectors, MITRE ATT&CK / ATLAS mappings, and false-positive baseline exclusions (unescape Markdown table-escaped pipes `\|` -> `|` when constructing UDM Search or YARA-L 2.0 queries):

| Threat Domain | Reference Module | Primary Hunt Coverage |
| :--- | :--- | :--- |
| **Nation-State APT Espionage** | [01_nation_state_apt_espionage.md](references/01_nation_state_apt_espionage.md) | ORB proxy meshes, `netsh portproxy` / `ntdsutil` LOTL, router subshells/GRE/TFTP, `BRICKSTORM` & `VIRTUALPITA` ESXi/vCenter persistence, DPRK IT laptop-farm IP-KVMs |
| **Ransomware & eCrime Operations** | [02_ransomware_and_ecrime_operations.md](references/02_ransomware_and_ecrime_operations.md) | 22-second IAB hand-offs (`FAKEUPDATES` -> `VIPERTUNNEL`), `REDBIKE`/Akira Veeam `9392` & portable `QEMU`, `AGENDA`/Qilin `SYSTEMBC.LINUX`, Trusted Service Infrastructure (TSI) recovery denial |
| **Edge Appliances & Zero-Days** | [03_edge_appliances_and_zero_day_exploitation.md](references/03_edge_appliances_and_zero_day_exploitation.md) | Non-EDR VPN/firewall egress hunts, vCenter `Snapshot Mounting` (`vmtoolsd.exe` offline `ntds.dit` theft), SAP NetWeaver, Oracle EBS (`GOLDVEIN.JAVA`), SharePoint `ToolShell` |
| **Red Team Assessments, Cloud NHIs & LOTL** | [04_red_team_assessments_lotl_and_soc_ir.md](references/04_red_team_assessments_lotl_and_soc_ir.md) | CISA `AA26-237A` hybrid AD-to-cloud pivots, MAQ/ESC1, cascading SaaS/OAuth NHI compromises (`GATO-X`, `TruffleHog`, `DeviceCode`), ClickFix lures, repository secret mining |
| **OT / ICS & AI Workload Security** | [05_ot_ics_and_ai_workload_security.md](references/05_ot_ics_and_ai_workload_security.md) | OT Zero Trust controls, `PIPEDREAM` (`CODESYS`/`FINS`/`OPC UA`), `BAUXITE` MQTT/PCOM, `FrostyGoop` Modbus `502` & `AcidPour`, model distillation (`AA26-251A`), AI CLI secret stealers (`QUIETVAULT`, `PROMPTFLUX`) |
