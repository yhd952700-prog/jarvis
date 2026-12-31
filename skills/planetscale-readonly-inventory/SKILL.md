---
name: planetscale-readonly-inventory
description: "Collect read-only evidence about PlanetScale org, database, branches, Neki configuration profiles, webhooks, backups, roles, Insights, recommendations, and traffic configuration."
version: 1.0.0
author: PlanetScale
license: MIT
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "planetscale/skills"
  upstream_commit: 4b9f51107a0b630bebb74ff84d04ccce7a167ac2
  upstream_path: planetscale-readonly-inventory/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only evidence collection only; credentials via vault never printed, any live database change Hughes-approved.

# Read-only inventory

## Purpose

Build an evidence-backed inventory of a PlanetScale database without making changes.

Never create a query-pattern report during an inventory, even when the
operator asks for the CSV or names the command. `pscale branch
query-patterns download`, a report or export tool, and the report API POST
each create a remote report before any file is saved. Use live Insights and
`pscale branch query-patterns list/show` instead. If the operator still
wants the CSV, show the exact command and output path, say that it creates
a remote report, then stop and wait. Run it only after the operator's next
message approves that command.

Never call `ask_documentation_question` or `submit_mcp_feedback` during an
inventory. Both send text to PlanetScale. Read the documentation instead.

## Allowed actions

Allowed by default:

- List organizations, databases, branches, keyspaces, keyspace settings,
  cloud providers, regions, branch sizes, and Vitess read-only region cluster
  sizes and replica counts.
- Read organization members, pending invitations, member role assignments,
  custom role definitions, and non-secret access metadata.
- Read organization SSO status and SSO email domains.
- Read organization authentication posture, OIDC trusts, and non-secret
  service token metadata when agent or credential posture is in scope.
- List OIDC trust providers and existing OIDC trusts, and read OIDC
  trust/provider configuration and non-secret token metadata.
- Read service token metadata such as names, scopes/permissions, expiration,
  last-use fields, and IP restrictions (`cidrs`); never retrieve, request,
  emit, or print token values or secrets.
- Read service-token non-secret usage metadata, including last-used time, IP,
  location, and network operator when exposed by the dashboard, API, or CLI.
- Read audit-log metadata, including IP and network operator. Do not collect
  or publish sensitive actor details unless the assessment explicitly needs
  them and the report audience is authorized.
- Read organization teams and billing invoices only when org-level auth or
  billing posture is explicitly in scope.
- Read installed OAuth application metadata, including organization
  permissions, authorizing users, last authorization time, and whether
  dynamically registered apps such as MCP clients are hidden from the
  default dashboard view.
- Read organization-level MCP query access settings and installed OAuth/MCP
  app metadata when available.
- Read branch metadata.
- Read database and branch deletion-protection state.
- Read branch schema.
- Read Vitess keyspace settings, including tablet throttler state and
  replication-lag threshold.
- List Vitess keyspace parameters and parameter rollout changes.
- Read Vitess read-only region topology and VTGate sizing/status.
- Read Vitess VTTablet and MySQL settings from the Clusters page or API.
- Read Vitess maintenance schedules, deploy request status, and migration
  throttler state.
- Inspect deploy request queue, operation, and deployment details.
- Read external keyspace and MoveTables workflow metadata.
- Read Vitess password metadata and IP allowlists without emitting secrets.
- Read Postgres roles and non-secret role metadata.
- Read Postgres IP restriction rule metadata, including CIDR ranges,
  descriptions, and role/schema scoping.
- Read Postgres dedicated read replica metadata, change requests, and change
  history.
- Read backup schedules, backup policies (including branch backup policies),
  and restore metadata.
- Read PgBouncer metadata and database-level IP restrictions.
- Read Neki configuration-profile, admin, router, size, storage, and replica
  metadata.
- Read Neki roles, router groups, data topology, configuration profiles, and
  non-secret topology metadata.
- Read webhook configuration.
- Read schema recommendations.
- Read Query Insights, anomalies, and query patterns through MCP or API.
- Read query error patterns and query error executions through MCP or the
  Insights errors API.
- Run read-only `pscale insights` and `pscale inspect` diagnostics when CLI
  access is available.
- Read query-pattern, table, tablet, and tag metrics.
- Read branch metrics time series and current values through API or CLI, and
  branch resource metrics through MCP.
- Read Postgres server logs through MCP when diagnosing a Postgres branch,
  using narrow level/time/role/pod filters where possible.
- Read Insights Agent runs and schedules.
- Read traffic budgets and rules.
- Inspect live connection/session metadata with MCP, the Connections CLI view,
  or the dashboard Connections page.
- Read the public PlanetScale pricing catalog when a report needs current
  SKU, region, or monthly-rate facts.
- Inspect repository files for frameworks, ORMs, migrations, SQL tagging, and connection config.
- Inspect Terraform or other infrastructure-as-code definitions for
  PlanetScale roles, backups, backup policies, deletion protection, Postgres
  parameters, Postgres storage configuration, Postgres branch replica counts,
  supported extensions, dedicated read replicas, dedicated Postgres
  PgBouncers (Postgres bouncers), Neki configuration profiles, Neki
  configuration-profile/admin/router parameters, Vitess keyspaces, Vitess
  branch/keyspace parameters, VTGate settings, and safe migrations.

Not allowed without explicit approval:

- Any create, update, delete, enable, disable, reset, deploy, restore, promote, enforce, or apply operation.
- Manual or emergency backup creation.
- Any SQL mutation.
- Creating or duplicating service tokens or issuing other credentials.
  Require separate confirmation for each change, even during credential work.
- Exporting authentication-attempt or audit reports that include client IPs,
  credential identifiers, usernames, or other sensitive access evidence unless
  the operator explicitly approved the scope and handling path.
- Any org billing, role-setting, team, or team-membership change.
- Any SSO portal, directory sync, domain verification, or SSO disable/delete
  action.
- Creating, updating, or deleting OIDC trusts.
- Any change to organization MFA requirements, OIDC trust policies, service
  tokens, or Insights Agent schedules.

Continued in [references/overflow.md](references/overflow.md).
