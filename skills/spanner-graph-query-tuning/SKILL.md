---
name: spanner-graph-query-tuning
description: "Optimizing ISO GQL queries on Spanner Graph requires aligning pattern matching and path aggregation with Spanner's distributed query execution engine. Small syntactic choices in `MATCH` and `NEXT` sta"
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
  upstream_path: skills/cloud/spanner-graph-query-tuning/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Spanner Graph Query Tuning Best Practices

Optimizing ISO GQL queries on Spanner Graph requires aligning pattern matching
and path aggregation with Spanner's distributed query execution engine. Small
syntactic choices in `MATCH` and `NEXT` statements can mean the difference
between a targeted index seek (`SeekableKeySize: [N]`) and a full multi-way
cross apply over millions of intermediate paths.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites & Cloud Environment Setup

Before profiling or executing queries against a Spanner instance (see
`spanner-basics` for general Spanner instance provisioning and MCP setup):

1. **Google Cloud SDK (`gcloud`) & Static Analysis Fallback**: Verify whether
   the CLI is installed (do not install `gcloud` without explicit user
   permission; see
   [Install the Google Cloud SDK](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
   If `gcloud` or live Spanner database access is unavailable, do not block on
   executing `gcloud spanner databases ddl describe` or
   `--query-mode=PROFILE`—instead, perform static GQL query analysis and
   rewrites directly using the user-provided query, DDL, or execution plan and
   the bundled `references/` guides.
2. **Project, Billing & API**: Verify an active Google Cloud project with
   billing enabled (required even when provisioning a free trial instance) is
   configured (`gcloud config set project {project_id}`) and, after the user
   confirms, enable the Spanner API
   (`gcloud services enable spanner.googleapis.com`). Ask the user before
   changing the active project, billing, or enabled APIs, because these commands
   change the user's Google Cloud environment and can incur costs.
3. **Authentication & Identity and Access Management (IAM) Roles**: Authenticate
   via `gcloud auth login` or `gcloud auth application-default login` (or
   `GOOGLE_APPLICATION_CREDENTIALS` for service accounts). Inspecting DDL and
   profiling queries requires `roles/spanner.databaseReader` (or
   `roles/spanner.databaseUser`) on `{database_id}`.
4. **Instance Region, Pricing & Teardown**: For test instances, default to
   `regional-us-central1` unless specified otherwise (see
   [Spanner instance configurations](https://docs.cloud.google.com/spanner/docs/instance-configurations.md),
   [Google Cloud locations](https://cloud.google.com/about/locations),
   [Spanner pricing](https://cloud.google.com/spanner/pricing), and
   [Google Cloud pricing](https://cloud.google.com/pricing)). After benchmarking
   on temporary test resources, remind the user to delete temporary test
   databases
   (`gcloud spanner databases delete {database_id} --instance={instance_id}`) or
   test instances (`gcloud spanner instances delete {instance_id}`) so they do
   not incur ongoing Spanner compute and storage charges.

---

## Closed-Loop Query Profiling Workflow

Never apply join or index hints blindly. Always inspect the database DDL,
profile the baseline query, apply structural GQL rewrites first, validate
compilation with `PLAN`, and re-profile to verify latency and scanned rows:

1. **Fetch the schema DDL and profile the baseline query** using
   `gcloud spanner databases ddl describe` and
   `gcloud spanner databases execute-sql` with `--query-mode=PROFILE` (or
   `--query-mode=PLAN` if the baseline times out):

   ```bash
   gcloud spanner databases ddl describe {database_id} --instance={instance_id}

   gcloud spanner databases execute-sql {database_id} \
     --instance={instance_id} \
     --query-mode=PROFILE \
     --sql="GRAPH MyGraph MATCH ... RETURN ..."
   ```

2. **Inspect key execution plan metrics** (detailed in
   [references/profile-and-hints-guide.md](references/profile-and-hints-guide.md)):
   - **Join Type**: Check whether traversal steps use `Distributed Cross Apply`
     (nested-loop index seeks per input row) or `Hash Join` (set-based scan +
     build/probe).
   - **`SeekableKeySize` vs. `Residual Condition`**: In each `TableScan` or
     `IndexScan`, check whether predicates are pushed down into
     `SeekableKeySize: [N]` (index key seek) or evaluated after scanning as a
     `Residual Condition`.
   - **Row Amplification (`Rows Returned` vs. `Storage Read`)**: Identify which
     `MATCH` hop causes combinatorial path explosion before a downstream filter
     or `GROUP BY`.
3. **Apply structural GQL rewrites first** (see
   [Core ISO GQL Query Rewrite Rules](#core-iso-gql-query-rewrite-rules) and
   [references/gql-rewrite-patterns.md](references/gql-rewrite-patterns.md)) and
   validate syntax/compilation quickly with `--query-mode=PLAN`.
4. **Apply statement or element hints only if the optimizer chooses a suboptimal
   physical plan** (see
   [Hint Selection and Guardrails](#hint-selection-and-guardrails)), and re-run
   `--query-mode=PROFILE` to confirm improvement. If a hint degrades latency,
   revert it immediately.

---

## Core ISO GQL Query Rewrite Rules

Before adding optimizer hints, restructure the GQL query so the cardinality
stays small at every step:

### Rule 1: Start Traversals from the Lowest-Cardinality Anchor Node

Order your `MATCH` patterns so the most selective filter (such as
`WHERE n.id = @id` or a selective indexed property) appears **first** in the
pattern chain:

- **Prefer:**

  ```sql
  GRAPH FinGraph
  MATCH (p:Person {id: @person_id})-[o:Owns]->(a:Account)-[t:Transfers]->(b:Account)
  RETURN a.id AS account_id, b.id AS to_account_id, t.amount
  ```

- **Avoid:** Placing unselective patterns first or writing disconnected
  comma-separated patterns, which can delay selectivity application:

  ```sql
  GRAPH FinGraph
  MATCH (a:Account)-[t:Transfers]->(b:Account),
        (p:Person {id: @person_id})-[o:Owns]->(a:Account)
  RETURN a.id AS account_id, b.id AS to_account_id, t.amount
  ```

### Rule 2: Eliminate Multi-Arm Star Query Cartesian Explosions (3 Patterns)

When a query traverses multiple independent 1:N arms from a hub node (for
example, fetching a consumer's emails, phones, addresses, and accounts, or a
router's interfaces and alarms) in a single comma-separated `MATCH`, Spanner
produces an $M \times N \times K$ **Cartesian product** (or sequential
`DistributedOuterApply` joins with `OPTIONAL MATCH`). Choose one of three
remedies based on the required output shape:

1. **Chained `NEXT` + Early Aggregation or Nested `ARRAY { MATCH ... }`
   Subqueries**: Collapse each arm to 1 row per anchor node via `GROUP BY`
   across `NEXT` stages, or collect each 1:N arm into an array column.
   Subqueries cannot redeclare an outer graph variable, so bind a new variable
   and compare it to the outer one
   (`ARRAY { MATCH (n2)-[:HasEmail]->(e:Email) WHERE n2 = n RETURN e.addr }`).
2. **Factorized Execution Hint (`@{factorized_mode=factorize_both}`)**: When
   flat cross-product output rows are genuinely needed, attach
   `@{factorized_mode=factorize_both}` to the conditionally independent arms
   (`MATCH (a)-[e1]->(a1), @{factorized_mode=factorize_both}(a)-[e2]->(a2)`) so
   Spanner evaluates each branch once ($M + N + K$) before forming the final
   result. Return per-arm columns; with `RETURN COUNT(*)` Spanner rejects the
