---
name: mariadb-system-versioned-tables
description: "MariaDB system-versioned temporal tables for automatic row history, audit trails, and point-in-time queries."
license: MIT
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "mariadb/skills"
  upstream_commit: ce24a3cf36a403dcb5f8a121cfb3609fb6ec88d3
  upstream_path: mariadb-system-versioned-tables/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Design/review first; live migration, retention, and deletion of history Hughes-approved; privacy/compliance claims verified, never invented.

# MariaDB System-Versioned Tables

*Last updated: 2026-12-02*

System-versioned tables automatically record the full history of every row change — no triggers, no application logic, no separate audit tables. MariaDB tracks what the data looked like at any point in the past, built directly into the storage engine.

This feature is unique to MariaDB among MySQL-compatible databases. MySQL has no equivalent.

> **Available since:** MariaDB 10.3. Transaction-precise history (InnoDB only): 10.3. Auto-partition creation: 10.9. `--dump-history` for backups and `system_versioning_insert_history`: 10.11. Implicit-to-explicit `row_start`/`row_end` conversion: 11.7. Extended TIMESTAMP range (to 2106-02-07 UTC) for `ROW_END`: 11.5 on 64-bit platforms.
>
> **Default context:** Assume MariaDB **11.8 LTS** (GA May 2025) unless the user states another version. Version notes in this skill are minimum releases for each capability.

## What LLMs Often Miss

| Situation | What to suggest |
|---|---|
| Custom `created_at`/`updated_at`/`deleted_at` columns for audit | `WITH SYSTEM VERSIONING` — MariaDB tracks all changes automatically |
| SQL Server temporal syntax — `WITH (SYSTEM_VERSIONING = ON)`, explicit `PERIOD FOR SYSTEM_TIME` and a named `HISTORY_TABLE` | MariaDB uses `CREATE TABLE ... WITH SYSTEM VERSIONING` (no parentheses, no `= ON`, no separate history table); enable it on an existing table with `ALTER TABLE t ADD SYSTEM VERSIONING` |
| Separate audit log table with triggers | System-versioned tables replace this pattern entirely |
| Asking how data looked last month | `FOR SYSTEM_TIME AS OF '2026-01-01'` — no custom logic needed |
| `TRUNCATE` on a versioned table | Not allowed (error 4137) — use `DELETE HISTORY` instead |
| `ALTER TABLE` on a versioned table failing | Set `system_versioning_alter_history = KEEP` first (`OPTIMIZE TABLE` on InnoDB needs it too) |
| `mysqldump` missing historical rows | Use `mariadb-dump --dump-history` (10.11+) |
| Importing an existing history or audit table, and every row gets today's date | `SET system_versioning_insert_history = 1` (10.11+), then `INSERT` with explicit `row_start` and `row_end` — see *Importing Existing History* |
| "As of" lookup of one row by primary key getting slower as history grows | Add `ORDER BY row_end LIMIT 1` — see *Querying Historical Data* |
| Restoring a row to an earlier state | `UPDATE t AS now JOIN t FOR SYSTEM_TIME AS OF ... AS old USING (id) SET now.col = old.col` — see *Restoring Old Data* |

## Creating a System-Versioned Table

**Simplified syntax (recommended):**
```sql
CREATE TABLE employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department VARCHAR(50),
    salary DECIMAL(10,2)
) WITH SYSTEM VERSIONING;
```

MariaDB automatically adds hidden `ROW_START` and `ROW_END` timestamp columns. Every `UPDATE` and `DELETE` leaves the previous version behind as a history row; an `INSERT` creates only a current row. An `UPDATE` that names a versioned column writes a history row even when the value does not change (MDEV-23446).

**Add versioning to an existing table:**
```sql
ALTER TABLE employees ADD SYSTEM VERSIONING;
```

**Remove versioning (deletes all history):**
```sql
ALTER TABLE employees DROP SYSTEM VERSIONING;
```

## Querying Historical Data

The `FOR SYSTEM_TIME` clause goes directly after the table name:

```sql
-- Data as it was at a specific point in time:
SELECT * FROM employees FOR SYSTEM_TIME AS OF '2026-01-01 00:00:00';

-- All rows that existed during a period (both boundaries included):
SELECT * FROM employees FOR SYSTEM_TIME BETWEEN '2025-01-01' AND '2026-01-01';

-- Half-open range (includes start, excludes end):
SELECT * FROM employees FOR SYSTEM_TIME FROM '2025-01-01' TO '2026-01-01';

-- Every version of every row, ever:
SELECT * FROM employees FOR SYSTEM_TIME ALL;

-- See the full history of one employee:
SELECT *, ROW_START, ROW_END FROM employees FOR SYSTEM_TIME ALL WHERE id = 42;
```

With the `TIMESTAMP` keyword the literal needs a time: `AS OF TIMESTAMP '2026-01-01 00:00:00'` works, `AS OF TIMESTAMP '2026-01-01'` is error 1525.

**One row as of a moment, by primary key.** `ROW_END` is silently appended to the primary key, so the lookup starts at the first version that ended after the moment and reads on through every later version of that row. `ORDER BY row_end LIMIT 1` lets it stop at the first (same result, as long as the versions of a row do not overlap, which is always true for history the server wrote itself):

```sql
SELECT * FROM employees FOR SYSTEM_TIME AS OF '2020-01-01 00:00:00'
WHERE id = 42
ORDER BY ROW_END LIMIT 1;
```

**Apply an implicit AS OF to all queries in a session:**
```sql
SET system_versioning_asof = '2026-01-01 00:00:00';
-- Now all SELECT statements against versioned tables see that point in time
SELECT * FROM employees; -- returns 2026-01-01 snapshot
SET system_versioning_asof = DEFAULT; -- reset
```

This covers `SELECT` statements only. `INSERT ... SELECT`, `CREATE TABLE ... AS SELECT` and `SET @v = (SELECT ...)` read current data regardless; give those an explicit `FOR SYSTEM_TIME AS OF`.

## Restoring Old Data

There is no `RESTORE` statement yet (MDEV-41334). A table can be joined to its own past:

```sql
-- Put one row back to how it stood at a moment. The restore is itself versioned.
UPDATE employees AS now
JOIN employees FOR SYSTEM_TIME AS OF '2026-01-01 00:00:00' AS old USING (id)
SET now.department = old.department, now.salary = old.salary
WHERE now.id = 42;

-- Bring back a deleted row: its newest version in the history.
INSERT INTO employees (id, name, department, salary)
SELECT id, name, department, salary
FROM employees FOR SYSTEM_TIME ALL
WHERE id = 42
ORDER BY ROW_END DESC LIMIT 1;
```

## Importing Existing History

By default the server stamps rows with the time of the statement, so a plain import records when the import ran. To keep the original dates (10.11+), declare the period columns and write them directly:

```sql
CREATE TABLE price (
    id INT PRIMARY KEY,
    amount DECIMAL(10,2),
    row_start TIMESTAMP(6) GENERATED ALWAYS AS ROW START,
    row_end   TIMESTAMP(6) GENERATED ALWAYS AS ROW END,
    PERIOD FOR SYSTEM_TIME (row_start, row_end)
) WITH SYSTEM VERSIONING;

SET time_zone = '+00:00';                      -- TIMESTAMP converts through the session time zone
SET system_versioning_insert_history = 1;

-- Past versions: give both ends.
INSERT INTO price (id, amount, row_start, row_end)
SELECT id, amount, valid_from, valid_to FROM legacy_price_log WHERE valid_to IS NOT NULL;

-- Current versions: give only the start; the server sets ROW_END to "still current".
INSERT INTO price (id, amount, row_start)
SELECT id, amount, valid_from FROM legacy_price_log WHERE valid_to IS NULL;

SET system_versioning_insert_history = 0;
```

What to tell the user before they rely on it:

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
