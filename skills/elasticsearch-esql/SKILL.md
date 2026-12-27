---
name: elasticsearch-esql
description: "Write ES|QL queries: discover schema, pick version-supported commands, aggregate logs and metrics, and translate Query DSL to ES|QL."
license: Apache-2.0
source_tier: third_party
category: data
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "elastic/agent-skills"
  upstream_commit: 73360597b91126b30626295178c943d6df685795
  upstream_path: plugins/elasticsearch/skills/elasticsearch-esql/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft and read-only queries first on authorized data; live cluster changes, dashboards publishing, and spend Hughes-approved; credentials vault-only.

# Elasticsearch ES|QL

Run ES|QL with `POST /_query`. The [ES|QL reference](https://www.elastic.co/docs/reference/query-languages/esql.md)
covers [syntax](https://www.elastic.co/docs/reference/query-languages/esql/esql-syntax.md),
[commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands.md),
[functions and operators](https://www.elastic.co/docs/reference/query-languages/esql/esql-functions-operators.md),
[limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations.md), and the
[REST API](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest.md). Each page's `applies-to` tags give
version and Serverless support — compare them with `version.number` and `build_flavor` from `GET /`. This skill holds
what those pages do not make obvious.

<!-- begin-partial: preamble -->

## Environment Configuration

This skill executes Elasticsearch operations through one of two interfaces:

- **`elastic` CLI:** works with on-prem clusters, Elastic Cloud Hosted deployments, and Elastic Cloud Serverless
  projects.
- **mcp.elastic.co:** a remote MCP server, accessible at `https://mcp.elastic.co/mcp`. It works with Elastic Cloud
  Serverless projects only.

**Choose the interface.** Use the first rule that applies:

1. The user explicitly states the interface (CLI or MCP): use that one.
2. The `elastic` CLI is installed: use the CLI.
3. The mcp.elastic.co tools are available: use mcp.elastic.co, unless the user has said they are working with an on-prem
   cluster or an Elastic Cloud Hosted deployment. Do not ask whether the cluster is Serverless before trying:
   `list_projects` shows what projects mcp.elastic.co can reach.
4. Neither is available, or mcp.elastic.co is the only one available and cannot reach the user's cluster: stop and tell
   the user the task needs an interface that can. Ask the user whether they have an existing cluster they want to work
   with. If they don't and it's a new usage of Elastic, recommend mcp.elastic.co. Otherwise, recommend mcp.elastic.co
   for Elastic Cloud Serverless, and the CLI for on-prem clusters or Elastic Cloud Hosted deployments. Ask which the
   user has when it is unclear. Offer to set up the recommended interface, either by following the
   [CLI installation instructions](https://www.elastic.co/docs/reference/elastic-cli/cli/installation.md) or by
   connecting the MCP server, and continue once the user agrees and the interface works.

Stay with the chosen interface for the whole task so every operation reaches the same destination. Do not guess
credentials, call the HTTP API directly, or attempt other workarounds.

**Translate operations.** This skill references operations in HTTP-shorthand form (e.g., `GET /`, `GET /_cat/indices`,
`GET /{index}/_mapping`, `GET /{index}/_settings/index.mode`, `POST /_query`). Look up each shorthand in the reference
for the interface in use, and run it through that interface, replacing each `<placeholder>` with the value the process
calls for.

- **`elastic` CLI:** the [CLI operations](references/cli-operations.md) reference maps each shorthand to the equivalent
  `elastic` CLI command. Check the command's `--help` before adding flags a row doesn't show.
- **mcp.elastic.co:** the [MCP operations](references/mcp-operations.md) reference maps each shorthand to the equivalent
  tool call.
  - Call `list_projects` first and pass the chosen project's `id` as `<project-id>`. Ask the user when several projects
    could apply, and skip any marked `restricted`. When no listed project is the one the user is working with,
    mcp.elastic.co cannot reach their cluster: apply rule 4 instead of continuing.
  - `arguments` mirrors the REST request as `path`, `query`, and `body`.
  - Call `describe_tool` before adding arguments a row doesn't show, and `discover_tool` to find the `api` for an
    operation the table doesn't list.

For both interfaces, a row whose cell starts with `Gap:` cannot run through that interface. Check whether the other
interface's reference has an invocation for the operation. If so, tell the user the operation needs the other interface,
and offer to set it up when it is not available. Switch to it for the rest of the task only after the user agrees and
confirms it reaches the same cluster or project.

<!-- end-partial: preamble -->

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
