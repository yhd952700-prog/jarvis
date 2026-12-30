---
name: spanner-relational-to-graph
description: "Convert an existing Spanner relational schema into a valid, production-ready `CREATE OR REPLACE PROPERTY GRAPH` DDL definition while keeping existing relational tables intact."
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
  upstream_path: skills/cloud/spanner-relational-to-graph/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Spanner Relational-to-Property-Graph Schema Conversion

Convert an existing Spanner relational schema into a valid, production-ready
`CREATE OR REPLACE PROPERTY GRAPH` DDL definition while keeping existing
relational tables intact.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Prerequisites & Cloud Environment Setup

When inspecting a live Spanner instance or verifying DDL (see `spanner-basics`
for general Spanner instance provisioning and MCP setup):

1. **Google Cloud SDK (`gcloud`)**: Ensure the CLI is installed (see
   [Install the Google Cloud SDK](https://docs.cloud.google.com/sdk/docs/install-sdk.md)).
2. **Project, Billing & API**: Verify an active Google Cloud project with
   billing enabled (required even when provisioning a free trial instance) is
   configured (`gcloud config set project {project_id}`) and, after the user
   confirms, enable the Spanner API
   (`gcloud services enable spanner.googleapis.com`). Ask the user before
   changing the active project, billing, or enabled APIs, or creating or
   deleting instances, because these commands change the user's Google Cloud
   environment and can incur costs.
3. **Authentication & IAM Roles**: Authenticate via `gcloud auth login` or
   `gcloud auth application-default login` (or `GOOGLE_APPLICATION_CREDENTIALS`
   for service accounts). Listing instances/databases requires
   `roles/spanner.viewer`, inspecting DDL requires
   `roles/spanner.databaseReader`, and applying `CREATE VIEW` /
   `CREATE PROPERTY GRAPH` DDL requires `roles/spanner.databaseAdmin`.
4. **Instance Region & Pricing**: For sandbox test instances, default to
   `regional-us-central1` unless specified otherwise (see
   [Spanner instance configurations](https://docs.cloud.google.com/spanner/docs/instance-configurations.md),
   [Google Cloud locations](https://cloud.google.com/about/locations),
   [Spanner pricing](https://cloud.google.com/spanner/pricing), and
   [Google Cloud pricing](https://cloud.google.com/pricing)).

---

## Core Principles

1. **Zero Data Duplication**: Spanner Graph maps existing relational tables or
   SQL views directly into graph nodes and edges via `CREATE PROPERTY GRAPH`
   metadata—without copying data or breaking existing SQL applications.
2. **Preserve Existing Tables**: Treat all existing relational tables as
   read-only inputs. Do not drop, rename, or alter existing columns or primary
   keys when adding a property graph view. If an implicit relationship requires
   key transformation (for example, unnesting an array or casting mismatched key
   types), define a new SQL bridge view
   (`CREATE VIEW ... SQL SECURITY INVOKER AS ...` by default, or
   `SQL SECURITY DEFINER` when row-level access control is needed) and bind the
   edge or node to that view.
3. **100% Table Accounting**: Account for every relational table in the input
   schema—either mapped into `NODE TABLES` / `EDGE TABLES` or explicitly listed
   as excluded (such as pure system audit logs, schema migration state tables,
   or unlinked lookup tables).

---

## Step-by-Step Conversion Workflow

### Step 1: Discover or Parse the Relational Schema

- **If the user provides DDL statements in the prompt**, parse all
  `CREATE TABLE`, `PRIMARY KEY`, `INTERLEAVE IN PARENT`, and `FOREIGN KEY`
  definitions directly.
- **If the user provides a live Spanner instance and database ID** (or a Google
  Cloud Console URL containing
  `instances/{instance_id}/databases/{database_id}?project={project_id}`),
  extract `project`, `instance`, and `database` and retrieve the live DDL using
  the read-only `gcloud` command:

  ```bash
  gcloud spanner databases ddl describe {database_id} \
    --instance={instance_id} \
    --project={project_id}
  ```

  - **Live-Database Safety Rule**: `gcloud spanner databases ddl describe` is
    read-only and safe to run automatically, whereas applying `CREATE VIEW` or
    `CREATE OR REPLACE PROPERTY GRAPH` via `gcloud spanner databases ddl update`
    mutates the live database—always ask for **explicit user confirmation**
    before running `gcloud spanner databases ddl update` (and state this
    confirmation requirement clearly in your response even if `ddl describe`
    fails due to missing credentials or network access).
  - See [references/cloud-spanner-guide.md](references/cloud-spanner-guide.md)
    for environment discovery, emulator setup, and verification workflows.

### Step 2: Classify Relational Tables into Nodes and Edges

Apply the structural classification rules in
[references/patterns.md](references/patterns.md):

1. **Core Entity Tables -> `NODE TABLES`**:
   - Tables representing domain nouns (`Users`, `Accounts`, `Products`,
     `Devices`, `Documents`) become node tables.
   - Use the table's full `PRIMARY KEY` as the node `KEY (...)`.
2. **Pure or Attributed M:N Junction Tables -> `EDGE TABLES`**:
   - Tables that link two entity keys (such as
     `ProjectAssignments(emp_id, project_id)` or `WireTransfers(transfer_id)`
     with `src_account_id` and `dst_account_id`) become edge tables.
   - If the table also represents an entity referenced by other tables (for
     example, `Orders` is a child of `Customers` and a parent of `OrderItems`),
     map `Orders` as **both** a `NODE TABLE` (`Orders AS OrderNode`) and an
     `EDGE TABLE` (`Orders AS PlacedOrder`).
3. **1:N Foreign Keys and Interleaved Parent-Child Tables -> `EDGE TABLES`
   (`Table AS Edge`)**:
   - An entity table `B` with a foreign key (or interleaved parent key prefix)
     referencing `A` can simultaneously act as a `NODE TABLE` (`B AS NodeB`) and
     an `EDGE TABLE` (`B AS EdgeBA`) connecting `B` to `A` (or `A` to `B`).
   - **Self-Referential Hierarchies**: A table like
     `Employees(emp_id, manager_id)` maps to `Employees AS Employee` in
     `NODE TABLES` and `Employees AS ReportsToEdge` in `EDGE TABLES`
     (`SOURCE KEY (emp_id) REFERENCES Employee(emp_id)` and
     `DESTINATION KEY (manager_id) REFERENCES Employee(emp_id)`).
4. **Implicit Relationships (Arrays, JSON, Polymorphic Keys) -> Bridge Views**:
   - When relationships are embedded in `ARRAY<INT64>` columns, JSON fields, or
     type-mismatched keys (`INT64` vs. `STRING`), create a SQL bridge view that
     flattens and projects `(edge_key, src_key, dst_key)` and register the view
     in `EDGE TABLES` with an explicit `KEY (...)`.
   - **View Security (`INVOKER` vs. `DEFINER`)**: Every Spanner view requires a
     `SQL SECURITY` clause. `SQL SECURITY INVOKER` is the common default when
     callers already hold permissions on the underlying tables, whereas
     `SQL SECURITY DEFINER` is supported when you need row-level / fine-grained
     access control so callers can query the graph view without direct
     base-table grants.
   - **View Key Uniqueness & `validate_element_key_uniqueness`**: By default,
     Spanner syntactically verifies that a view's declared `KEY` is unique
     (either a single base table's primary key or matched by `SELECT DISTINCT` /
     `GROUP BY`), failing otherwise with
     `cannot verify the specified element key ... is unique`. Use
     `SELECT DISTINCT` (or `GROUP BY` the key columns) when inputs can contain
