---
name: spanner-graph-schema-best-practices
description: "Design and optimize physical table layouts, primary keys, secondary indexes, and graph topologies for **Spanner Graph** (`CREATE PROPERTY GRAPH`) to maximize performance."
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/spanner-graph-schema-best-practices/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Spanner Graph Schema Design & Topology Best Practices

Design and optimize physical table layouts, primary keys, secondary indexes, and
graph topologies for **Spanner Graph** (`CREATE PROPERTY GRAPH`) to maximize
performance.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Safety & Verification Rules

- **Obtain Confirmation Before Mutating Remote Databases**: Do not execute
  `gcloud spanner databases ddl update`, `create`, or `delete` against a remote
  Spanner instance without explicit user confirmation, because DDL mutations on
  live databases can trigger long-running schema backfills or break production
  queries. Always validate candidate DDL on the local Spanner Emulator first or
  output the DDL commands for user approval.
- **Obtain Confirmation Before Changing the Google Cloud Environment**: Ask the
  user before running `gcloud services enable`, changing the active project or
  billing account, or creating or deleting Spanner instances, because these
  commands change the user's Google Cloud environment and can incur costs.
- **Inspect Live Catalog Read-Only**: When reviewing an existing Spanner
  database, export the schema with `gcloud spanner databases ddl describe
  {database_id} --instance={instance_id} --project={project_id}` rather than
  guessing column types or key orders.

## Prerequisites & Google Cloud Environment Setup

Before running `gcloud spanner` or emulator commands, verify these requirements
(see `spanner-basics` for instance provisioning and MCP setup):

- **Google Cloud CLI & Static Fallback**: Check if the gcloud CLI is installed
  (never install it without explicit user permission; see
  [Install the gcloud CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
  If the gcloud CLI or the emulator is unavailable, generate and review DDL
  statically using the rules and reference templates below.
- **Project, Billing & API**: Set the target project (`gcloud config set project
  {project_id}`), ensure an active billing account is attached (required even
  for free trial instances; see
  [Spanner pricing](https://cloud.google.com/spanner/pricing) and
  [Google Cloud pricing](https://cloud.google.com/pricing)), and after user
  confirmation run `gcloud services enable spanner.googleapis.com
  --project={project_id}`.
- **Authentication & Least-Privilege Identity and Access Management (IAM)**:
  Authenticate via `gcloud auth login`, `gcloud auth application-default login`,
  or `GOOGLE_APPLICATION_CREDENTIALS`. Use `roles/spanner.databaseReader` (or
  `roles/spanner.viewer`) for read-only `ddl describe`, and
  `roles/spanner.databaseAdmin` for creating databases or applying DDL updates.
- **Region & Instance Config**: Select a supported configuration such as
  `regional-us-central1` (`gcloud config set spanner/instance {instance_id}`;
  see [Instance configurations](https://docs.cloud.google.com/spanner/docs/instance-configurations.md)
  and [Google Cloud locations](https://cloud.google.com/about/locations)).

## Terminology Glossary

For core Spanner Graph concepts (`Node table`, `Edge table`, `Label`,
`Property`), see the
[Spanner Graph schema overview](https://docs.cloud.google.com/spanner/docs/graph/schema-overview.md).
Use these optimization-specific terms consistently when reasoning about and
explaining Spanner Graph schemas:

Term | Definition
--- | ---
**Folded edge** | A `many-to-{0,1}` or `many-to-1` edge stored as a foreign-key column on the source node table, projected via `{node_table} AS {edge_type}` instead of a separate edge table.
**1:N containment child node** | A node table interleaved in its parent node table (`INTERLEAVE IN PARENT`) because each child is owned by exactly one parent; it serves as both a node type and the parent-to-child edge type.
**Remote interleaved index** | A secondary index on an edge table co-located with the destination node table via `INTERLEAVE IN {dest_node_table}` (no `PARENT` keyword) to accelerate reverse traversal.
**Hub / super node** | A node with thousands or millions of incoming or outgoing edges.

## Core Schema Design Workflow

Follow this 5-step workflow when designing a new Spanner Graph schema or
optimizing an existing one.

**MUST READ**: Steps 1–4 below summarize the core rules and guardrails. Complete
decision matrices, trade-offs, and full multi-table `CREATE TABLE`,
`CREATE INDEX`, and `CREATE PROPERTY GRAPH` DDL templates live in the reference
guides—read [Topology & Edge Folding](references/topology-and-edge-folding.md)
(Steps 1–2) and
[Edge Traversal & Indexing](references/edge-traversal-and-indexing.md)
(Steps 3–4) before recommending or generating DDL.

### Step 1: Choose Schematized vs. Schemaless Data Management

Select the graph storage model based on schema stability and query patterns.
Read the *Compare schema types* section of the official
[Spanner Graph schema design best practices](https://docs.cloud.google.com/spanner/docs/graph/best-practices-designing-schema.md)
alongside Section 1 of
[Topology & Edge Folding](references/topology-and-edge-folding.md) for full DDL:

Option | Best For | Key Mechanism
--- | --- | ---
**Schematized (Default)** | Stable domain models, strong type enforcement, non-JSON native types (`TIMESTAMP`, `INT64`, `NUMERIC`), and single-type quantified paths | Separate typed node/edge tables with explicit `LABEL` and `PROPERTIES (col1, col2)` declarations
**Schemaless (Hybrid Properties Design)** | Many node or edge types that are impractical to maintain as separate tables, frequently evolving schemas, polymorphic edges connecting many node types, or latency-sensitive quantified path queries (`-{1, 3}->`) spanning multiple node or edge labels | Single node table and single edge table using `DYNAMIC LABEL (label)` and `DYNAMIC PROPERTIES (properties)`, plus an explicit `PROPERTIES (...)` list keeping frequently filtered/indexed columns as typed static properties alongside the `JSON` payload

If the user hasn't already described their schema and workload, ask before
choosing: how many node and edge types they need to maintain (for example, more
than 50 node types and 150 edge types), and whether latency-sensitive queries
traverse multiple labels (for example, `-[:Transfer|Withdraw]->{1, 3}`) across a
large number of intermediate paths (for example, more than 10,000).

Store `DYNAMIC LABEL` values in lowercase and enforce it with
`CHECK (label = LOWER(label))`. Rows with uppercase or mixed-case label values
silently get no dynamic label and drop out of labeled `MATCH` patterns (query
labels themselves are case-insensitive).

### Step 2: Optimize Physical Primary Keys & Topology Restructuring

Before creating secondary indexes, optimize physical table topology so common
traversals execute as local primary-key prefix seeks instead of distributed
joins. See [Topology & Edge Folding](references/topology-and-edge-folding.md)
for full multi-table DDL examples:

1. **Re-Key Standalone Edge Tables by `(src_id, dst_id, [edge_id])`, Enforce
   `NOT NULL`, and Prefer `INT64` / Native `UUID` Keys**:
   - Avoid a synthetic `PRIMARY KEY (edge_id)` as the leading key column on an
