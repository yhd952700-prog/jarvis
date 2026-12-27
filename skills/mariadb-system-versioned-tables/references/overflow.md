- **The server checks almost nothing.** A version whose start is not before its end is refused (error 4112), and so are two versions of a row with the same end (duplicate key, because `ROW_END` is part of the primary key). Overlapping versions and gaps are accepted without a word; an overlap makes `AS OF` return two rows for one primary key. Validate the imported history yourself (each version must end exactly when the next one starts).
- **Second-precision sources need care.** Two changes of one row in the same second would give a version that starts and ends at the same instant. Spread them, for example one microsecond apart, which is why the columns above are `TIMESTAMP(6)`.
- **Declare history partitions before loading, never rely on `AUTO` to make them.** An `INSERT` never creates history partitions, even when it writes history. Rows whose `ROW_END` lies beyond the last existing history partition are put into that last partition; later, the first `UPDATE` or `DELETE` makes `AUTO` add the missing partitions without moving those rows, and from then on partition pruning hides them: `FOR SYSTEM_TIME AS OF` returns nothing, with no error (MDEV-42485, related to MDEV-29674). `CHECK TABLE` then reports `Found a misplaced row` and `REPAIR TABLE` moves the rows. Avoid it by creating all partitions up front: `PARTITION BY SYSTEM_TIME INTERVAL 1 YEAR STARTS '2015-01-01 00:00:00' AUTO PARTITIONS 13`.
- It only works while `secure_timestamp` allows a session to change its timestamp (the default, `NO`). No privilege beyond `INSERT` on the table is needed, so under that default every account that can insert can also write history with any dates.
- Do not hard-code the "still current" value of `ROW_END` (2038-01-19 before 11.5, 2106-02-07 from 11.5 on 64-bit). Test `ROW_END > NOW(6)`, or query without `FOR SYSTEM_TIME`.

## Transaction-Precise History (InnoDB Only)

For exact transaction-boundary tracking instead of timestamps:

```sql
CREATE TABLE ledger (
    id INT,
    amount DECIMAL(10,2),
    trx_start BIGINT UNSIGNED GENERATED ALWAYS AS ROW START,
    trx_end   BIGINT UNSIGNED GENERATED ALWAYS AS ROW END,
    PERIOD FOR SYSTEM_TIME(trx_start, trx_end)
) WITH SYSTEM VERSIONING;

SELECT * FROM ledger FOR SYSTEM_TIME AS OF TRANSACTION 12345;
```

Uses `mysql.transaction_registry` internally. Not compatible with `PARTITION BY SYSTEM_TIME`. A transaction id that is not in the registry is error 4129.

## Column-Level Control

Exclude specific columns from versioning (useful for frequently-updated columns like counters):

```sql
CREATE TABLE products (
    id INT PRIMARY KEY,
    name VARCHAR(100),
    price DECIMAL(10,2),
    view_count INT WITHOUT SYSTEM VERSIONING  -- not tracked
) WITH SYSTEM VERSIONING;
```

Or declare versioning on single columns; the table becomes system-versioned and its other columns are left out:
```sql
CREATE TABLE config (
    setting_name VARCHAR(50),
    value TEXT WITH SYSTEM VERSIONING  -- only this column tracked
);
```

An `UPDATE` that touches only untracked columns writes no history row. An `UPDATE` that touches both writes one, and that history row is a copy of the whole old row, untracked columns included.

## Managing History Growth

Every update adds a row. For high-update tables, history grows fast. Use partitioning to keep current data performant:

```sql
-- Separate current and historical partitions:
CREATE TABLE events (
    id INT,
    payload JSON
) WITH SYSTEM VERSIONING
  PARTITION BY SYSTEM_TIME (
    PARTITION p_hist HISTORY,
    PARTITION p_cur  CURRENT
  );

-- Auto-rotate history by time interval (10.9+):
CREATE TABLE prices (
    symbol VARCHAR(10),
    price DECIMAL(10,4)
) WITH SYSTEM VERSIONING
  PARTITION BY SYSTEM_TIME INTERVAL 1 MONTH AUTO;
```

A partition list, if given, needs at least one `HISTORY` partition and exactly one `CURRENT` partition, last (error 4128 otherwise).

**Delete old history:**
```sql
-- Delete all history before a date:
DELETE HISTORY FROM employees BEFORE SYSTEM_TIME '2024-01-01';

-- Delete all history:
DELETE HISTORY FROM employees;

-- With several history partitions, drop whole ones (never the only one, never the current one):
ALTER TABLE prices DROP PARTITION p0;
```

Requires `DELETE HISTORY` privilege. `TRUNCATE` is not allowed on versioned tables. `DELETE HISTORY` takes no `WHERE`: the history of a single row cannot be removed on its own (MDEV-39738). After history is removed, `AS OF` a moment before the cut returns no rows, exactly as if the rows had not existed then.

## ALTER TABLE on Versioned Tables

By default, `ALTER TABLE` on a versioned table raises an error (4119) to protect history integrity. To allow it:

```sql
SET system_versioning_alter_history = KEEP;
ALTER TABLE employees ADD COLUMN manager_id INT;
SET system_versioning_alter_history = ERROR; -- restore default
```

`KEEP` allows the alter but historical rows for the new column will have `NULL` values, or the column's `DEFAULT` if it has one — the history then shows a value that was never stored at that time. This is usually acceptable for adding columns.

**Convert hidden `ROW_START`/`ROW_END` to explicit columns** (11.7+, MDEV-27293) — once a table is versioned with the hidden form (no `PERIOD FOR SYSTEM_TIME` clause), you can promote them to explicit columns later without dropping versioning. Useful if you initially started simple and later want explicit naming for tooling, or need to import history into them.

## Key Gotchas

- **`TRUNCATE` is prohibited** on versioned tables (error 4137). Use `DELETE HISTORY` or partition management instead.
- **Replication**: `ROW_END` is implicitly added to the Primary Key. On replicas, this can cause duplicate key errors during log replay. Fix: set `secure_timestamp = YES` on the replica.
- **Backups**: `mysqldump` / `mariadb-dump` skips historical rows by default. Use `--dump-history` (10.11+) to include them. Such a dump turns `system_versioning_insert_history` on for itself (MDEV-16546); the account that restores it must be allowed to, and `secure_timestamp` must allow session timestamp changes.
- **Table growth**: without partitioning, history rows accumulate indefinitely. Plan partitioning from the start for high-update tables. `information_schema.TABLES.TABLE_ROWS` is an estimate and can be far off for a history of large rows; count with `FOR SYSTEM_TIME ALL`.
- **The session clock is trusted.** With `secure_timestamp = NO` (the default) any session can `SET timestamp`. Two changes of one row at the same instant keep only the later one; an `UPDATE` stamped earlier than the row's current version removes that version from the history instead of adding one (MDEV-41003). Only `DELETE HISTORY` needs a privilege of its own: an account with plain `INSERT` and `UPDATE` rights can add a back-dated version or make one disappear. Do not treat the history as tamper-proof unless `secure_timestamp` is set.
<!-- Jarvis claim gate: UNVERIFIED — the line above describes a third-party/topic source, not a Jarvis audit-integrity claim. -->
- **Full-text search does not reach history.** `MATCH ... AGAINST` over `FOR SYSTEM_TIME ALL` finds only words in current rows (MDEV-36991); use `LIKE` for a search of old versions.
- **`SYSTEM` as a column name**: `ALTER TABLE t ADD system INT` and `ALTER TABLE t DROP system` are parsed as the start of `ADD`/`DROP SYSTEM VERSIONING` and fail. Write `ADD COLUMN system INT`, or use backticks: `` `system` ``.

## Use Cases

- **Audit trails** — what changed and when, without application code (the server does not record who; add a column for that)
- **GDPR / PCI DSS compliance** — prove what personal data contained at any date (erasing one person's history is a separate problem: see `DELETE HISTORY` above)
- **Point-in-time recovery** — restore a row or table to a previous state without a full backup restore
- **Slowly-changing dimensions** — track employee department/salary history, product price history
- **Debugging** — see exactly what changed and when in production data

## Sources

- [System-Versioned Tables — MariaDB Docs](https://mariadb.com/docs/server/reference/sql-structure/temporal-tables/system-versioned-tables)
- [Use Cases for MariaDB Data Versioning — MariaDB Blog](https://mariadb.com/resources/blog/use-cases-for-mariadb-data-versioning/)
- [Rewinding Time in MariaDB Databases — MariaDB Blog](https://mariadb.com/resources/blog/rewinding-time-in-mariadb-databases-system-versioning-and-application-time/)

*For topics not covered here, see the official MariaDB documentation at [mariadb.com/docs](https://mariadb.com/docs).*
