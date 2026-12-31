---
name: planetscale-postgres-safety-review
description: "Review PlanetScale Postgres for Traffic Control, query tags, roles, pg_strict, backups/PITR, private connectivity, webhooks, branches, and safe agent operation."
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
  upstream_path: planetscale-postgres-safety-review/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only safety review only; schema/data changes on live databases Hughes-approved with backup/rollback evidence.

# Postgres safety review

## Purpose

Recommend best practices for a PlanetScale Postgres database. Focus on availability protection, application isolation, recovery, safe automation, and observability. Do not apply changes.

## Branch and schema workflow

PlanetScale Postgres branches do not use Vitess-style deploy requests. Schema changes are made directly to each branch, and production schema changes should be managed through the application’s normal migration workflow with a branch validation step.

Check:

- Whether a development or test branch exists.
- Current development branch count and whether the database's configured
  development branch limit leaves room for migration-test branches. The
  default limit is 100 and the setting can range from 1 to 5,000.
- Whether branches are empty or restored from backup.
- Whether deletion protection is enabled for the database and critical
  branches.
- Whether incident drills need point-in-time restore branches created with
  `pscale branch create ... --restore-point`; the flag is Postgres-only,
  requires either `--restore` or `--from`, and cannot be combined with
  `--seed-data`.
- Whether dedicated read replicas exist, their regions, and whether any
  migration or workload-split plan depends on detaching one.
- Whether migrations are tested against a branch before production.
- Whether application migrations are reversible or have a documented rollback strategy.
- Whether production DDL is manually reviewed.
- Whether any active or recent switchovers need read-only follow-up with
  `pscale branch switchover list` and `pscale branch switchover show`.

Recommend:

- Create or use a non-production branch for migration testing.
- Keep test and proposal branches short-lived; if the development branch
  limit is close or reached, recommend cleanup before raising the cap.
- Run migration validation and application tests against that branch.
- For imports or larger Postgres migrations, use the PlanetScale Discovery Tool
  report with the public PlanetScale Migration Assessment Tool to identify
  compatibility blockers, migration complexity, and recommended next steps
  before choosing the migration path. The assessment runs client-side; still
  treat the report as customer data and do not generate or upload one without
  approval.
- Treat production migration application as an explicit human-approved deployment step.
- Use PITR/backup restore branches for incident recovery, not as an automatic rollback mechanism.
- Enable deletion protection for production databases, production branches, and
  other long-lived branches that should not be removable in a single step.
- If Terraform manages branches, keep `deletion_protected` in Terraform for
  `planetscale_postgres_branch` resources so disabling protection is reviewed
  as infrastructure code before a branch resource can be removed.
- Use switchover list/show output to monitor operator-started switchovers by
  ID; starting a switchover remains an operational action requiring approval.
- Treat detaching a dedicated read replica as an irreversible topology
  change: it becomes an independent writable branch, stops replicating from
  its parent, and needs its first backup to finish before restore/PITR and
  new replica operations are available on that branch.

Do not create branches, run migrations, disable deletion protection, delete
protected resources, or restore backups without approval. Do not detach
dedicated read replicas without explicit approval; for production moves,
confirm replication lag and the write-cutover plan first.

## Database deletion safety

Check whether the database or organization requires two administrators to
approve database deletion. If the organization has at least two
administrators, recommend enabling the requirement at the organization level
so new databases inherit it. Changing the setting requires approval; deleting
a production database remains a never-autonomous operation.

## Branch topology and replicas

Check:

- Branch size and replica count.
- Whether production is single-node (`replicas = 0`) or high availability
  (`replicas` from 2 to 8, or the cluster-size default when unset).
- Whether Terraform manages Postgres branches with the
  `planetscale_postgres_branch.replicas` attribute.

Recommend:

- Align production replica topology with the customer's availability target.
- Keep Terraform as the source of truth when it already manages branch
  topology; review replica changes like other infrastructure changes.
- Treat branch size and replica topology as availability-affecting changes.

Do not change branch size or replica topology without approval.

## Primary movement and switchovers

Postgres branches can perform an on-demand switchover to move the primary. Use
this for planned primary movement or to verify that the application tolerates a
primary change before depending on unplanned failover behavior.

Check:

- Current primary and replica topology.
- Whether an eligible replica exists; without replicas, a switchover restarts
  the single instance in place.
- Whether the application, poolers, and connection retry behavior tolerate a
  primary change or restart.
- Whether a switchover runbook names the target branch, candidate replica if
  any, expected client impact, monitoring, and rollback/escalation path.
- Whether switchovers have been tested outside production.

Recommend:

- Rehearse switchovers on a non-production branch when possible.
- Schedule production switchovers in a planned maintenance window unless they
  are part of an approved incident procedure.
- Prefer automatic candidate selection unless the operator has a specific
  replica target and has confirmed its region and health.

Do not trigger a switchover without approval. Production switchovers can move
the primary or restart the branch and should be treated as availability-impacting
operations.

## Cloud provider and region

Check:

- Cloud provider and region.
- Whether the provider/region supports the required PlanetScale Postgres
  features.
- Whether an existing database move to another provider is being requested.

PlanetScale Postgres can be created in Azure regions as well as AWS and
Google Cloud regions. Azure-hosted Postgres databases retain high
availability, branching, Query Insights, automated backups, and Metal cluster
support. Moving an existing database to Azure requires contacting
PlanetScale support; do not present it as an agent-executable migration.

Do not create databases or initiate provider/region moves without approval.

Continued in [references/overflow.md](references/overflow.md).
