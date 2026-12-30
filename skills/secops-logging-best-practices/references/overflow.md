     * **`4768`** (Kerberos TGT, plus **`4769`** Service Ticket, **`4739`** Domain Policy, **`4720`/`4722`-`4726`** User Lifecycle, **`4727`-`4735`/`4754`-`4758`/`4764`** Group Management): Captures Golden Ticket, AS-REP Roasting, Kerberoasting, and privileged group tampering.
   * **PowerShell Event ID `4104` (ScriptBlock Logging)**: Enable `Turn on PowerShell Script Block Logging` (plus Module Logging `4103`) to capture de-obfuscated script payloads.
   * **Sysmon Operational Event IDs `1`, `3`, `11`, and `22` (`Microsoft-Windows-Sysmon/Operational`)**: **`1`** Process Creation (`ParentCommandLine`, `SHA256`, `IMPHASH`), **`3`** Network Connection (`DestinationIp`, `DestinationPort` bound to process GUID), **`11`** File Created, and **`22`** DNS Query (`QueryName`, `QueryResults` bound to process).
2. **ASD/ACSC WELF Noisy SACL Pruning (`4662` / `5156`) & Kerberos `0x17` (RC4-HMAC) vs `0x12` (AES256) Baseline**:
   * **Preventing `4662` & `5156`/`5158` Event Storms at the WEC XPath Filter**: Suppress Windows Filtering Platform **`5156` and `5158`** noise across workstations/member servers at WEC XPath and Bindplane OP. Scope Domain Root (`domainDNS`) Event ID **`4662`** SACLs strictly to **`AccessMask = "0x100"` (`ControlAccess`)** on Tier-0 replication GUIDs **`DS-Replication-Get-Changes` (`1131f6aa-9c07-11d1-f79f-00c04fc2dcd2`)**, **`DS-Replication-Get-Changes-All` (`1131f6ad-9c07-11d1-f79f-00c04fc2dcd2`)**, and **`DS-Replication-Get-Changes-In-Filtered-Set` (`89e95b76-444d-4c62-991a-0facbeda640c`)** (plus `AdminSDHolder`/`krbtgt` `0x20`/`0x40000`), excluding DC machine accounts (`principal.user.userid = /\$$/`) and Entra Connect (`MSOL_...`).
   * **Kerberos `4768` / `4769` Downgrade Hunting (`0x17` RC4-HMAC vs `0x12` AES256)**: Enforce GPO `Configure encryption types allowed for Kerberos = AES256_HMAC_SHA1` so **`TicketEncryptionType = "0x12"` (`AES256-CTS-HMAC-SHA1-96`)** is the baseline (`msDS-SupportedEncryptionTypes = 0x18`), and alert in Google SecOps (`WINEVTLOG` `USER_LOGIN`) on **`4768` / `4769`** where **`additional.fields["TicketEncryptionType"] = "0x17"` (`RC4-HMAC`)** and `target.resource.name != /^krbtgt/ nocase` and `target.resource.name != /\$$/` (**Kerberoasting `T1558.003`**, **AS-REP Roasting `T1558.004`**).

### C. Overcoming the Network Appliance, Smart Controller & BMC (`iDRAC`/`iLO`) "EDR Blind Spot" (CSA 250204 & DoW OT ZT)

1. **Out-of-Band mTLS Syslog (RFC 5425) & NetFlow/IPFIX to Bindplane OP**: Stream auth logs, CLI/WebGUI commands, and config changes over **out-of-band mTLS syslog (RFC 5425)** AND **NetFlow/IPFIX** directly to an isolated **Bindplane OP** collector over a dedicated management VLAN.
2. **Inside-Out East-West Egress Monitoring**: Monitor edge appliances from the internal side (NetFlow/IPFIX, Zeek, internal firewall): alert whenever the **VPN internal interface IP** (or router/BMC IP) initiates east-west connections to Domain Controllers or Tier-0 servers over SMB (`445`), LDAP (`389`/`636`), WinRM (`5985`/`5986`), RDP (`3389`), RPC (`135`), Kerberos (`88`), or SSH (`22`).
3. **Bindplane OP (`observiq-otel-collector`) Collector Sizing, Non-Root ACLs, `memory_limiter`, OTTL Batching & `journald` Routing**:
    * **Sizing, Non-Root ACLs & OOM Prevention**: Size `observiq-otel-collector` at **`4 vCPU / 8 GB RAM` per `15,000-20,000 EPS`**, run as a non-root service user using POSIX file ACLs (`setfacl -m u:otel:r /var/log/auth.log /var/log/audit/audit.log`), and configure `memory_limiter` with `limit_percentage: 80` and `spike_limit_percentage: 15` (`95%` high-watermark).
    * **Transform Batching, Cloud Logging Sinks & Homogeneous Routing**: Cap `transform` processor blocks at **`<= 100` OTTL statements**, configure `exporters.googlecloud` with **`log.default_log_name` feeding `sinks/bp_*_logs`** (omitting hardcoded `project:` to use ADC), and split multi-type `systemd-journald` inputs via the **OTel `routing` connector** into homogeneous per-type pipelines (`body["SYSLOG_IDENTIFIER"] == "sysmon"` -> `LINUX_SYSMON` vs. `JOURNALD`).
4. **Debian 12 ("Bookworm") Missing `rsyslog` Dual-Emission (`NIX_SYSTEM` + `JOURNALD`)**:
    * **Root Cause**: Debian 12 ships with **`systemd-journald` only** (**`rsyslog` is absent by default**), leaving **`/var/log/auth.log` at `0 bytes`**. Without `rsyslog`, Python `syslog.syslog(syslog.LOG_AUTH)` calls only reach `JOURNALD` (parsing as `STATUS_UPDATE`) and **never trigger the `filelog/secure-logs` receiver for `NIX_SYSTEM`**.
    * **Python Fix (`SyslogDualEmitter`)**: Sanitize `\r`/`\n`/control characters (preventing CWE-117 log injection), call `syslog.syslog(syslog.LOG_AUTH | syslog.LOG_INFO, safe_payload)`, and atomically append RFC 3164 `<38>Mmm dd HH:MM:SS <host> <ident>[<pid>]: <safe_payload>` lines to `/var/log/auth.log` (`0640`, `os.O_NOFOLLOW`) if `st_size` does not increase:

    ```python
    import os, re, socket, syslog, time

    class SyslogDualEmitter:
      def __init__(self, ident: str = "custom-auth", auth_log_path: str = "/var/log/auth.log"):
        self.ident = ident
        self.auth_log_path = auth_log_path
        self.hostname = socket.gethostname().split(".")[0]
        syslog.openlog(ident=self.ident, logoption=syslog.LOG_PID, facility=syslog.LOG_AUTH)

      def emit(self, payload: str) -> None:
        safe_payload = re.sub(r"[\x00-\x1f\x7f]+", " ", payload).strip()
        before_size = os.stat(self.auth_log_path).st_size if os.path.exists(self.auth_log_path) else 0
        syslog.syslog(syslog.LOG_AUTH | syslog.LOG_INFO, safe_payload)
        after_size = os.stat(self.auth_log_path).st_size if os.path.exists(self.auth_log_path) else 0
        if after_size <= before_size:
          ts = time.strftime("%b %e %H:%M:%S", time.localtime())
          line = f"<38>{ts} {self.hostname} {self.ident}[{os.getpid()}]: {safe_payload}\n".encode("utf-8")
          flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
          fd = os.open(self.auth_log_path, flags, 0o640)
          try:
            os.write(fd, line)
          finally:
            os.close(fd)
    ```
5. **WireGuard CLI Diagnostic Redaction (`wg show all dump`)**: Redact private keys (`<REDACTED_PRIVKEY>`), preshared keys (`<REDACTED_PSK>`), and public keys (`srv_pub_key_N` and `peer_pub_key_N`):

    ```bash
    wg show all dump | awk -F'\t' 'OFS="\t" {if (NF==5) {$2="<REDACTED_PRIVKEY>"; $3="srv_pub_key_" (++s)} if (NF==9) {$2="peer_pub_key_" (++p); if ($3!="(none)") $3="<REDACTED_PSK>"} print}'
    ```
6. **Non-EDR Smart Controllers (`OT ZT 1.7.1`) & Server BMCs (`iDRAC` / `iLO` / `Redfish`)**: Enforce **`view` vs. `change` access levels** (`OT ZT 1.7.1`) and config verification (`2.6.2`) via passive SPAN/TAP (`BRO_JSON`, `DRAGOS`, `NOZOMI_GUARDIAN`) and proxy `C2C` (`2.2.1`). Isolate BMCs (`Dell iDRAC`, `HPE iLO`, `Redfish`/IPMI) on a dedicated management VLAN, stream Redfish/syslog over **RFC 5425 mTLS syslog to Bindplane OP**, and apply **inside-out east-west egress monitoring**.

### D. Linux `auditd` Immutable `execve` Rules (`-e 2`), Kubernetes `audit-policy.yaml` Secret Redaction & OT EWS Logging

1. **Linux `auditd` Immutable Kernel Process Auditing (`/etc/audit/rules.d/audit.rules`, `AUDITD`)**: Capture `execve`/`execveat` for human sessions (`auid>=1000` and `auid!=unset`) locked in memory with **`-e 2`** at the end of `/etc/audit/rules.d/audit.rules` (coalesce user via `strings.coalesce($e.about.user.user_display_name, $e.target.user.userid, $e.principal.user.userid)`):

    ```text
    -D
    -b 8192
    -f 1
    -a always,exit -F arch=b64 -S execve,execveat -F auid>=1000 -F auid!=unset -k exec_monitor
    -a always,exit -F arch=b32 -S execve,execveat -F auid>=1000 -F auid!=unset -k exec_monitor
    -a always,exit -F arch=b64 -S init_module,finit_module,delete_module -k kernel_modules
    -w /etc/sudoers -p wa -k identity_mod
    -e 2
    ```
2. **Kubernetes `audit-policy.yaml` Level Tiering & Secret Redaction (`KUBERNETES_AUDIT`)**: Global `RequestResponse` causes **kube-apiserver OOM crashes** and leaks **`secrets`, `configmaps`, `tokenreviews`, and `serviceaccounts/token` bearer JWTs** (`responseObject.status.token`). Enforce top-to-bottom first-match tiering: **`level: None`** for `/healthz*`, `/readyz*`, `/livez*`, `/metrics` (and optionally routine `system:nodes`/`system:kube-controller-manager` `serviceaccounts/token` rotations); **`level: Metadata`** (zero bodies) for **`secrets`**, **`configmaps`**, **`serviceaccounts/token`** (subresource must be named explicitly; `level: Request` is an optional `serviceaccounts/token`-only alternative retaining `audiences`/`expirationSeconds` without `responseObject.status.token`), **`tokenreviews`**, and **`subjectaccessreviews`**; and **`level: RequestResponse`** for **`pods/exec`**, **`pods/attach`**, **`pods/portforward`**, **`clusterrolebindings`**, **`rolebindings`**, and admission webhooks:

    ```yaml
    apiVersion: audit.k8s.io/v1
    kind: Policy
    omitStages: ["RequestReceived"]
    rules:
      - level: None
        nonResourceURLs: ["/healthz*", "/readyz*", "/livez*", "/metrics"]
      - level: Metadata
        resources:
          - group: ""
            resources: ["secrets", "configmaps", "serviceaccounts/token"]
          - group: "authentication.k8s.io"
            resources: ["tokenreviews"]
      - level: RequestResponse
        resources:
          - group: ""
            resources: ["pods/exec", "pods/attach", "pods/portforward"]
          - group: "rbac.authorization.k8s.io"
            resources: ["clusterrolebindings", "rolebindings"]
    ```
3. **NSA `CSI_HARDENING_OT_WITH_ZT` (Oct 2026) OT Engineering Workstation (EWS) Logging**: Under **Activities `4.4.1`, `4.4.3`, `7.1.2`, `1.2.1`, and `3.3.1`**, stream EWS telemetry (`WINDOWS_SYSMON`, `WINEVTLOG`, `AUDITD`, `OSQUERY_EDR`) covering: (a) **USB/removable media & peripheral connections** (`OT ZT 7.1.2` & `4.4.1`, Windows `6416`/`4663`, Linux `udev`/mount); (b) **transient PLC programming sessions** (`OT ZT 1.2.1`, `1.7.1`, `2.6.2`: `Studio 5000`/`TIA Portal`/`Unity Pro` correlated with **`S7comm` `TCP/102`**, **Modbus `TCP/502`**, **`EtherNet/IP` `TCP/44818`**, **Unitronics `TCP/20256`**, **DNP3 `TCP/20000`**); and (c) **SIEM-integrated File Integrity Monitoring (`FIM`, `OT ZT 4.4.3`)** on **PLC logic files (`.ACD`, `.L5X`, `.S7P`, `.AP16`), CAD drawings (`.DWG`), and SOPs**.

## 2. Practitioner Logging Reference Map

Read the matching `< 800`-line reference file in a single full read when deeper schemas or baselines are needed:

* [Priority SIEM Ingestion Matrix (NSA/DoD May 2025, DISA SRG V1R7, CIRCIA, CNSSI 1253F & DoD AI RMF)](references/01_priority_siem_ingestion_matrix.md)
* [Windows WEF, WELF 4662 SACLs, Sysmon & Insider Threat Auditing](references/02_windows_event_logging_wef_and_sysmon.md)
* [Linux AuditD (-e 2), UK NCSC Compromised Cloud Logging & Kubernetes audit-policy.yaml](references/03_linux_cloud_and_kubernetes_logging.md)
* [Network Appliances (CSA 250204), BMCs, Smart Controllers & WireGuard](references/04_network_appliances_csa250204_and_protective_monitoring.md)
* [CISA BOD 25-01, ScubaGoggles GWS Baselines, UK NCSC AXT & M365 Purview](references/05_saas_workspace_scuba_and_m365.md)
* [WEF XPath & Sysmon Priority Collection XML Template](assets/wef_sysmon_priority_collection.xml)
* [Usage Attribution](references/attribution.md)
* [Contributing Guidelines](references/contributing.md)
