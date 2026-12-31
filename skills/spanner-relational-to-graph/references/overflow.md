     duplicate keys (such as duplicate elements inside an `ARRAY`); if you know
     the view's `KEY` is **already semantically unique** (for example, a
     key-preserving `JOIN` or `UNNEST(...) WITH OFFSET`), you can instead append
     `OPTIONS (validate_element_key_uniqueness = false)` to
     `CREATE PROPERTY GRAPH` to skip syntactic validation without extra
     `DISTINCT` / `GROUP BY` overhead (you remain responsible for ensuring keys
     are unique in data).

### Step 3: Decide Graph Scoping (Unified vs. Multi-Graph)

- **Default to 1 Unified Property Graph** when tables share a connected domain.
- **Recommend Multiple Property Graphs** only when the database contains
  completely disconnected business domains or exceeds ~12+ distinct node/edge
  types where domain-specific subgraphs improve query ergonomics.

### Step 4: Author the `CREATE OR REPLACE PROPERTY GRAPH` DDL

Follow the exact syntax and structural invariants in
[references/spanner-graph-ddl-syntax.md](references/spanner-graph-ddl-syntax.md)
and [references/structural-invariants.md](references/structural-invariants.md):

```sql
CREATE OR REPLACE PROPERTY GRAPH GraphName
  NODE TABLES (
    TableName AS NodeAlias
      KEY (pk_col1, pk_col2)
      LABEL NodeLabel
  )
  EDGE TABLES (
    EdgeTableName AS EdgeAlias
      KEY (edge_pk_col1, edge_pk_col2)
      SOURCE KEY (src_fk_col1) REFERENCES SourceNodeAlias(src_pk_col1)
      DESTINATION KEY (dst_fk_col1) REFERENCES DestNodeAlias(dst_pk_col1)
      LABEL EdgeLabel
  );
```

#### Critical DDL Invariants Checklist

- `NODE TABLES` must be declared **before** `EDGE TABLES`.
- Every `NodeAlias` and `EdgeAlias` must be **globally unique** across the
  entire `CREATE PROPERTY GRAPH` statement (if a table is used as both a node
  and an edge, give them distinct aliases, e.g., `Orders AS OrderNode` and
  `Orders AS PlacedOrderEdge`).
- **Decouple Edge Identity (`KEY`) from Endpoint Topology (`SOURCE KEY` /
  `DESTINATION KEY`)**:
  - `KEY (...)` uniquely identifies the edge row in the backing table or view
    (for example, `KEY (transfer_id)` or `KEY (src_id, dst_id, transfer_ts)`),
    while `SOURCE KEY` and `DESTINATION KEY` specify the endpoints. Spanner
    enforces uniqueness: on a table, a custom `KEY` must contain all primary key
    columns or match a `UNIQUE` index (so `KEY (src_id, dst_id, transfer_ts)` on
    a table whose primary key is `transfer_id` fails unless such an index
    exists). Rows where any `KEY`, `SOURCE KEY`, or `DESTINATION KEY` column is
    `NULL` are silently skipped by `MATCH`.
  - In `SOURCE KEY (...) REFERENCES NodeAlias(...)` and
    `DESTINATION KEY (...) REFERENCES NodeAlias(...)`, the target after
    `REFERENCES` must be the **`NodeAlias`** (not the underlying relational
    table name if an alias was used, and not the `LABEL` name), and the column
    count and data types must match the referenced node's `KEY` 1-to-1. Spanner
    does not always enforce the count: with an explicit column list it accepts a
    partial composite key, and each edge then silently matches every node
    sharing that value.
- **Property Exposure (Default `ALL COLUMNS` vs. Explicit `PROPERTIES (...)` /
  `NO PROPERTIES`)**:
  - By default, omitting the `PROPERTIES` clause (implicit
    `PROPERTIES ALL COLUMNS`) exposes all columns of the input table and is
    concise when a table has its own label and non-conflicting column types.
  - Use explicit `PROPERTIES (col1 [AS alias], ...)`,
    `PROPERTIES ALL COLUMNS EXCEPT (...)`, or `NO PROPERTIES` in four
    relational-conversion cases: (1) **cross-table property type conflicts**
    (aliasing colliding column names), (2) **shared `LABEL`s** across tables,
    (3) **dual `Table AS Node` + `Table AS Edge` or pure junction mappings**
    (`NO PROPERTIES` or edge-only columns so node attributes are not duplicated
    onto edges), and (4) **excluding internal/sensitive columns or avoiding
    duplicate exposure of a `DYNAMIC PROPERTIES (json_col)` column**
    (`PROPERTIES ALL COLUMNS EXCEPT (json_col)`).
  - If two elements share the same `LABEL` name, they must expose the **exact
    same set of property names and data types** under that label.
  - A property name must have **one data type across the whole graph**, even
    under different labels or on node vs. edge tables (for example, `id INT64`
    in one table and `id STRING` in another fails with
    `The property declaration of 'id' has type conflicts`). Alias
    (`id AS user_id`) or `CAST` one side.
- **Optional Reverse Edge Alias (Naming Only)**:
  - A single physical edge table can be registered a second time in
    `EDGE TABLES` under a reverse alias (swapping `SOURCE KEY` and
    `DESTINATION KEY`) when the domain needs a distinct directional label. Don't
    add one for performance: for undirected traversals use `-[e:LABEL]-` plus a
    reverse index; querying a swapped-key alias as a label union forces a union
    across two edge definitions at every hop, which is slower than `-[e:LABEL]-`
    on quantified paths.

### Step 5: Verify the DDL and Provide Recommendations

1. **Verify the DDL** (when a target Spanner database or local emulator is
   available; see
   [references/cloud-spanner-guide.md](references/cloud-spanner-guide.md)).
   Never apply DDL to a shared or production database without explicit user
   confirmation.
2. **Present a Structured 5-Part Deliverable** (modeled in
   [references/synthesized-conversions.md](references/synthesized-conversions.md)):
   - **Part 1: Graph Extension Summary & Mapping Matrix** (100% accounting of
     included and excluded tables).
   - **Part 2: Complete Executable Spanner Graph DDL** (any required
     `CREATE VIEW ... SQL SECURITY {INVOKER | DEFINER}` statements followed by
     `CREATE OR REPLACE PROPERTY GRAPH`).
   - **Part 3: Performance & Indexing Recommendations** (such as
     reverse-traversal secondary indexes
     `ON EdgeTable (dst_key, src_key) INTERLEAVE IN DestNodeTable` or
     `STORING (...)`, simplifying over-wide composite keys on junction tables,
     and high-degree hub foreign-key considerations).
   - **Part 4: Sample ISO GQL Queries** using
     `GRAPH GraphName MATCH ... RETURN ...` (see
     [references/gql-cheat-sheet.md](references/gql-cheat-sheet.md)).
   - **Part 5: Schema Verification Status**.

---

## Reference Documentation

- **[Spanner Discovery Guide](references/cloud-spanner-guide.md)**: Extracting
  DDL from Spanner via `gcloud`, parsing console URLs, and validating
  `CREATE PROPERTY GRAPH` on a sandbox or Spanner Emulator.
- **[Relational-to-Graph Mapping Patterns](references/patterns.md)**: Detailed
  rules for classifying entity tables, junction tables, interleaved hierarchies,
  self-referential FKs, polymorphic tables, and SQL bridge views.
- **[Spanner Graph DDL Syntax](references/spanner-graph-ddl-syntax.md)**: Exact
  BNF grammar and syntax rules for `CREATE PROPERTY GRAPH`, `NODE TABLES`,
  `EDGE TABLES`, `KEY`, and `PROPERTIES`.
- **[Structural Invariants](references/structural-invariants.md)**: How to
  prevent and fix the 8 most common Spanner Graph DDL mistakes (alias
  collisions, shared-label and graph-wide property type conflicts, partial or
  mismatched key references, unverifiable view keys, and custom key uniqueness),
  with the actual Spanner error messages.
- **[ISO GQL Cheat Sheet](references/gql-cheat-sheet.md)**: Quick syntax
  reference for writing valid Spanner Graph ISO GQL queries (`MATCH`,
  `WHERE`/`FILTER`, quantified paths `{m,n}`, `NEXT`, `RETURN`).
- **[Synthesized Examples](references/synthesized-conversions.md)**: Four
  complete relational-to-property-graph conversion examples (E-Commerce,
  Financial AML, Enterprise Org Matrix, and Threat Intelligence).
- **Official Spanner Graph Schema Design Documentation**:
  [Spanner Graph schema design best practices](https://docs.cloud.google.com/spanner/docs/graph/best-practices-designing-schema.md)

If you need product information that's not found in these references, use the
`search_documents` tool of the Developer Knowledge MCP server.
