
-   Omit the `distance_type` argument so that `AI.SEARCH` uses the distance
    metric that matches the AI index.
-   Use the `distance` column only to rank rows within one result. Don't treat
    it as an absolute relevance score or compare it across queries or tables.
-   Show `CREATE AI INDEX` and `DROP AI INDEX` statements and run them only if
    the user explicitly asks. Warn that creating or rebuilding an AI index
    reindexes the table from scratch and adds compute, embedding, and storage
    costs. `ALTER AI INDEX` and `CREATE OR REPLACE AI INDEX` aren't supported,
    so to change the indexed columns, drop the index and create a new one.

## Clean up

Confirm with the user before running any delete statement. Deleting the table
also deletes its AI index. To delete an unused AI index without deleting the
table, run a `DROP AI INDEX` statement:

```sql
DROP AI INDEX IF EXISTS {index_name}
ON `{project_id}.{dataset_id}.{table_name}`;
```

Replace the following:

-   `{index_name}`: the unqualified name of the AI index.
-   `{project_id}`, `{dataset_id}`, and `{table_name}`: the project ID, dataset
    ID, and table name of the indexed table.

For details, see
[Delete an AI index](references/ai_index.md#delete-an-ai-index).

## References

Reference                                                     | Contents
:------------------------------------------------------------ | :-------
[AI index DDL and limits](references/ai_index.md)             | `CREATE AI INDEX` and `DROP AI INDEX` syntax, column selection, and limits
[AI.SEARCH on AI-indexed tables](references/ai_search.md)     | Two-argument `AI.SEARCH` rules, options, subquery pre-filtering, and examples
[AI index status and coverage](references/ai_index_status.md) | Status and column queries, background job cost queries, and result interpretation
[Usage Attribution](references/attribution.md)                | Standardized usage attribution tags for `gcloud` CLI, REST API, and MCP requests

## Related skills

-   [BigQuery Basics](../bigquery-basics) skill: Core BigQuery concepts,
    resource management, CLI, and client libraries.
-   [BigQuery AI & ML](../bigquery-ai-ml) skill: `AI.SEARCH` on `AI.EMBED`
    generated columns, `VECTOR_SEARCH` with precomputed embeddings, and other
    `AI.*` and `ML.*` functions.
-   [BigQuery Optimization Workflow](../bigquery-optimization) skill: Keyword
    search indexes (`CREATE SEARCH INDEX`, `SEARCH()`) and query optimization.
