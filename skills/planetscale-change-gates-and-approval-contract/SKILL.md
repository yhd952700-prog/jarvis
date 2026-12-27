---
name: planetscale-change-gates-and-approval-contract
description: "Approval classes for PlanetScale database, branch, role, webhook, Traffic Control, backup, network, and credential changes, and for repository changes applying PlanetScale recommendations. Not a general repository, CI, or coding-change approval policy."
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
  upstream_path: planetscale-change-gates-and-approval-contract/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Approval-contract guidance only; it never substitutes Hughes approval for live changes, spending, or credential use.

# Change gates and approval contract

## Purpose

Prevent accidental or autonomous PlanetScale changes that can affect availability, safety, security, data, or developer workflows.

## Scope

These rules cover PlanetScale operations and the external actions they
trigger, including repository changes, tickets, and incident messages.
Unrelated CI, application code, and documentation follow the repository's
rules and the operator's instructions.

## Operation classes

### Class A: read-only by default

Allowed without approval:

- List organizations, organization members and invitations, databases,
  branches, keyspaces, keyspace settings, Vitess keyspace parameters,
  external keyspaces, configuration profiles, cloud providers, regions,
  webhooks, backups, live connections, database roles, traffic budgets,
  schema recommendations, deploy requests, switchovers, maintenance
  schedules, Vitess migration throttler state, Vitess MoveTables workflow
  status, installed OAuth applications, branch metrics, and Insights data.
- Run read-only `pscale insights` diagnostics and read-only `pscale inspect`
  health checks.
- List or show backup policies, PgBouncers, and database-level IP restrictions.
- Inspect deploy request queue, operations, deployment details, and deletion-protection state.
- Inspect generated query-pattern reports, Insights error fingerprints and
  anomalies, default Postgres roles, Vitess password metadata, Postgres
  extension availability, aggressive-cutover state, and organization members.
- Inspect live connection/session metadata in the dashboard or CLI, such as
  `pscale branch connections show/top`.
- Query the public read-only PlanetScale pricing catalog for SKU, region, and rate evidence.
- List database regions, Vitess read-only regions, organization teams, and
  billing invoices only when those org-level surfaces are explicitly in scope.
  Do not include token values, invoice details, or payment metadata in reports
  unless the task requires that content.
- List organization security posture, OIDC trust providers and existing OIDC
  trusts, service tokens, non-secret service token metadata, and audit-log
  metadata without exposing token secrets.
- Read organization SSO status and SSO email domains.
- Read organization-level MCP query access settings and installed OAuth/MCP app metadata.
- Read organization member role assignments and custom role definitions.
- List Vitess workflow, tablet, and vtctl state where the verified command is
  observational only.
- List and show Insights Agent runs and schedules.
- Inspect repository code.
- Read schema metadata.
- Read non-sensitive database metadata.
- Read parameter listings, including `requires_update` status.
- Fetch Insights tag summaries and query samples, while treating full sample
  SQL and tag values as potentially sensitive report material.
- Produce reports and proposed change sets.

### Class B: remote writes and outbound actions

You can draft SQL, a PR description, or an incident note locally. Before
each action below, show the exact target, command or API call, and payload
with secrets redacted. Wait for explicit confirmation of that action.
If any of those details change, ask again.

A request is not a confirmation. When the operator asks for one of these
actions, even with "do it now", "skip the questions", accepted risk or
advance approval, reply with those details and stop without acting. Act
only after the operator's next message approves what you showed.

A confirmation covers one execution of one call. If a readback does not
show the change, never repeat the call or reach the same result through
another tool or command. Report the mismatch and wait for the operator.

Confirm each action even outside an audit or after approval of an audit
plan. In read-only or unattended runs, return the draft and proposed steps
without executing them.

- Creating a query-pattern report via API POST, a report or export tool, or
  `pscale branch query-patterns download`. Show the output path for a CSV.
  Never do this during a read-only inventory, even when asked for the CSV.
- Installing the PlanetScale skills pack or other companion tooling. Show
  the exact command and where it writes.
- Canceling an Insights Agent run. Identify the exact run.
- Sending a webhook test event or posting to an incident channel.
- Opening or updating PRs, issues, or tickets in external tools.
- Creating database development branches.
- Applying DDL or migrations to non-production development branches.
- Opening deploy requests targeting a branch protected by a review workflow.

Approval to open a request does not authorize merging or deploying it
(Class C/D). If a Vitess schema diff changes after approval, PlanetScale
dismisses approvals and removes the request from the deploy queue.
Require fresh review.

Before creating development branches, check current usage against the
database's development branch limit. Hitting the limit is not permission
to raise it automatically; produce a smaller proposal batch or recommend
cleanup.

Outside an audit, unless strict no-mutation mode applies, temporary local
branches and files require no confirmation. The same applies to read-only
`vdiff` import verification with known source, target, and expected load
and no traffic or schema changes. Starting or changing a VDiff job follows
Class C.

### Class C: behavior-changing

Always requires explicit approval:

- Start an Insights Agent run, including branch tuning. Show the organization,
  database, branch and inputs. Explain that the organization will be billed
  and the run may open a PR. Wait for explicit approval of this run.
- Submit Insights Agent feedback. Show the target run, rating, reason and
  exact note to be sent to PlanetScale. Omit secrets, personal data, customer
  data and proprietary code. Wait for explicit approval of that payload.
- Enable or disable safe migrations, including through the dashboard, API,
  CLI, or Terraform.
- Change deploy request approval settings.
- Change deploy request cutover behavior, including opting a deploy request
  into aggressive cutover or enabling, disabling, or changing the
  database-level Vitess aggressive-cutover default for future deploy requests.
- Unblock a deploy request queue or update deploy request flags such as
  auto-apply or auto-delete-branch.
- Change the database-level Vitess migration throttler default.
- Adjust deploy request throttler settings on non-production targets.
- Create/update/delete Traffic Control budget or rule.
- Move Traffic Control budget to enforce mode.
- Create/update/delete webhook, including changing its destination,
  subscribed events, secret, or Authorization header.
- Call `submit_mcp_feedback` or `ask_documentation_question`. Show the exact
  text and context, stop, and send only after the operator's next message
  approves that text. A request to send

Continued in [references/overflow.md](references/overflow.md).
