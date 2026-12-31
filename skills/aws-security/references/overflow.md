
- Evidence states, used in every workflow: OBSERVED for a scoped read that returned the fact; validated NOT ENABLED; UNKNOWN for denied, partial, stale or missing evidence; NOT ASSESSED for an intentionally unrun check; NOT APPLICABLE for a verified ineligible check; ADVISORY for requirements-only advice. Only validated negatives establish a gap, so UNKNOWN and NOT ASSESSED are never gaps.

### Focused recommendations

Read only the domain relevant to the decision; follow additional links only for a necessary prerequisite or collection procedure. The matrix's trigger rows may be read to route a decision and supply its content; that read authorizes no account discovery and carries no priority.

| Decision | Reference under `references/service-recommendations/` |
|---|---|
| Runtime, scanner, image, AI, malware, repository/CI/CD, CIS or SBOM coverage | `detection-and-vulnerability.md` |
| Posture, correlation, investigation and log-lake fit | `posture-and-investigation.md` |
| Sensitive data discovery | `data-discovery.md` |
| WAF placement and bot/fraud controls | `web-protection.md` |
| DNS, segmentation, endpoints, network boundaries, Shield and Firewall Manager suitability | `network-protection.md` |
| Routed inspection and Network Firewall | `network-firewall.md` |
| Certificate renewal, monitoring and private PKI | `certificates.md` |
| Private/authenticated application testing and assurance | `application-security.md` |

Apply these rules even when loading a domain directly:

- Requirements-only advice is ADVISORY, without a gap priority or live discovery. Never attach Critical, High, Medium or Low to any recommendation, gap, table column or sequencing statement in such an answer, including under a renamed heading such as urgency or design-stage priority. Confirm workloads, existing protections and constraints from the request; missing requirements are NOT ASSESSED.
- Before authorized live reads, verify identity, selected profile, accounts, regions and relevant organization role using the recommendation workflow's scope procedure. Propagate the profile to every call. Reuse complete scope-matched evidence; do not enumerate members without an explicit detailed-account request.
- Record source, timestamp, resource/account/region scope, completion and errors. Configuration, membership or presence does not prove enabled status, delivery, enforcement, renewal or effective coverage. Report observed fields separately from inferred explanations. Denied, partial, stale or missing evidence is UNKNOWN; intentionally unrun checks are NOT ASSESSED; verified irrelevant/ineligible checks are NOT APPLICABLE. Only validated negatives establish NOT ENABLED.
- Summarize scoped evidence, limitations, advisory action, exact guide section (or `n/a (not guide-sourced)`) and cost/visibility implications. Pricing not assessed means cost UNKNOWN; never infer free/no incremental cost from read-only advice. Quantified savings need matching usage, payer, plan and time evidence. Follow the full workflow's cost rules before reductions.
- Apply the matrix's Priority assignment and Report format sections only when assigning a priority to a verified gap. Preserve service severity and AttackSequence/Exposure ordering separately. Pinned guide commit `f2b28d7c31c490ad676273307cbdb900c16daed8` establishes provenance, not current availability; verify eligibility/pricing conflicts through current AWS documentation (MCP first).
- Never initiate scans, pentests, verification, investigations, queries, analyses, captures or exports, including DryRun writes. No suppression, archival or dismissal advice. A separate implementation handoff names the owner, scope, intended behavior, prerequisites and validation; it does not authorize execution. Route to `waf`, `route53`, `shieldadvanced` or `pentesting-with-aws-security-agent` only if installed and suitable; otherwise name the responsible owner. Do not assume a Network Firewall skill exists. Accepted work requires an operation-specific least-privilege implementation task.

## Procedure registry

| Procedure | Factual request / intent | Reference |
|---|---|---|
| `service-recommendations` | Explicit service-selection, coverage-improvement, prioritization, or cost advice, including single-service advice; factual current-state reviews stay in the service procedures even when they span organization coverage | `references/service-recommendations.md` |
| `guardduty-configuration` | User wants to verify GuardDuty deployment completeness | `references/guardduty-configuration.md` |
| `guardduty-findings` | User wants a findings posture snapshot | `references/guardduty-findings.md` |
| `inspector-configuration` | User wants to verify Inspector deployment | `references/inspector-configuration.md` |
| `inspector-findings` | User wants vulnerability overview | `references/inspector-findings.md` |
| `security-hub-configuration` | User wants to verify Security Hub V2 (OCSF) setup | `references/security-hub-configuration.md` |
| `security-hub-findings` | User wants Security Hub V2 (OCSF) findings overview | `references/security-hub-findings.md` |
| `security-hub-cspm-configuration` | User wants to verify compliance standards setup | `references/security-hub-cspm-configuration.md` |
| `security-hub-cspm-findings` | User wants compliance findings overview | `references/security-hub-cspm-findings.md` |
| `macie-configuration` | User wants to verify Macie deployment | `references/macie-configuration.md` |
| `macie-findings` | User wants sensitive data overview | `references/macie-findings.md` |
| `detective-configuration` | User wants to verify Detective deployment | `references/detective-configuration.md` |
| `detective-investigations` | User wants investigation landscape overview | `references/detective-investigations.md` |
| `security-lake-configuration` | User wants to verify Security Lake deployment | `references/security-lake-configuration.md` |
| `security-lake-sources` | User wants data lake health overview | `references/security-lake-sources.md` |
| `organization-policies` | User wants to review or discover AWS Organizations service policies | `references/organization-policies.md` |

## Security Hub distinction

Security Hub V2 uses OCSF (Exposure, attack paths, connectors and V2 automation); CSPM uses ASFF (standards, controls and compliance). Both have automation rules: ask which product/data format if unclear. For V2 automation requests, use V2 procedures rather than CSPM rule procedures.

## Security considerations

Apply these checks only when relevant to an authorized assessment. Conceptual advice does not authorize live collection; unrequested checks remain NOT ASSESSED.

- **Logging and monitoring**: Verify CloudTrail is enabled for security service and Organizations API calls, CloudTrail log file validation is active, and CloudWatch metric filters or alarms exist for anomalous privileged read patterns such as unexpected volume, unusual principals, or unexpected regions.
- **Encryption and destinations**: Verify publishing or export destinations such as S3 buckets, SNS topics, and CloudWatch Logs use KMS encryption at rest and TLS in transit. For downstream S3 or SNS destinations, verify resource policies use `aws:SourceArn` and `aws:SourceAccount` condition keys where applicable.
- **Notification recipients**: Verify SNS topic subscriptions and other security alarm recipients are restricted to authorized security personnel, and periodically audit subscription endpoints.
- **Credential management**: Confirm CLI execution is using temporary credentials such as IAM roles or AWS SSO. Verify third-party integration credentials, API tokens, or connector secrets are stored in AWS Secrets Manager or AWS Systems Manager Parameter Store rather than plaintext configuration files or environment variables.
- **Security references**: Consult [AWS Security Hub best practices](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-v2-recommendations.html), [AWS CloudTrail security best practices](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/best-practices-security.html), [IAM security best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html), and the [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/) for current service guidance.
- **Sensitive data**: Security service outputs may contain sensitive information such as IP addresses, resource identifiers, account IDs, vulnerability details, exposure paths, and threat intelligence. Classification and handling requirements are customer-specific; do not store or share outputs in unprotected channels without verifying organizational data handling policies.
