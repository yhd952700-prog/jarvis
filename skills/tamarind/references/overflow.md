guess filenames.
- ProteinMPNN designs must feed a folding tool's **sequence** field. A structural
  template field does not mean "fold this designed sequence". Read generated
  FASTA/CSV sequences and validate one folding settings object per sequence.
- Do not author internal fields such as `submit_method`, `msa`, or `monomer_msa`.

## Batches and pipelines

`POST /submit-batch` accepts one `type`, a nonempty `settings` array, `batchName`,
and optional parallel `jobNames`. Validate **every** row using array-mode
`/validate-job` (up to 1,000 rows per call), and use each row's normalized settings.
Submission allows up to **30,000 expanded jobs**, counting design fan-out, and
has a separate approximately **4.5 MB** request limit. Split on both constraints.
Do not assume old `weightedHoursBudget`, `maxRuntimeSeconds`, or `gpuType` request
fields enforce a cap: they are absent from the current batch schema. Use confirmed
account controls and an agreed job/sample count.

Poll `GET /jobs?jobName=<batchName>` until `batchStatus` is `Complete`, `Stopped`,
or `AggregationFailed`. Subjobs can finish before aggregation. Fetch the archive
through `/result` and handle 202; `resultUrl` is optional and is not a reliable
readiness signal. Page `GET /jobs?batch=...` using `startKey` to inspect children.

For new saved workflows use the template/run API under `/pipelines`: read the
current pipeline graph contract, validate the proposed run with
`POST /pipelines/validate`, submit with `POST /pipelines/submit` (required
`name`, `bindings`, and one of `templateId`/`pipeline`), and poll
`GET /pipelines/runs/{run_id}`. Its statuses are lowercase and separate from job
statuses. The legacy `/submit-pipeline` and `/run-pipeline` remain documented;
[API reference](references/api_reference.md) gives their actual required fields.

## MCP alternative

Connect to `https://mcp.tamarind.bio/mcp` with OAuth 2.1 or the `x-api-key` header.
The official guide confirms `submitJob`, `submitBatch`, `getJobs`, `getResult`,
`uploadFile`, and `getFiles`. Read the connected server's `tools/list` schemas
before using signatures or interpreting result envelopes.

If the connection advertises discovery/validation helpers such as
`getAvailableTools`, `getJobSchema`, or `validateJob`, use their current schemas.
Extra helpers, filter vocabularies, `submitBatch(fromJob=...)`, and upload-through-
MCP variants are not guaranteed by the public guide. This review's anonymous
`tools/list` request returned 401, so their current contracts were not verified.
Use the documented REST equivalents when needed.

## Recovery

HTTP auth failures differ by route: classic endpoints can answer **400**, jobs
can answer **401** or gateway **403**, and usage can answer **401**. A 403 is not
proof of a budget error. Check status and the actual response body before changing
settings. Submission errors may be JSON or plain text regardless of Content-Type.

A timeout/5xx on submit does not prove that nothing queued. Look up the persisted
name before retrying; for campaigns use `POST /jobs/search` with up to 1,000 names
per request. Respect rate limits and avoid one-request-per-job polling at scale.
A 413 rejects the oversized request before creating jobs; split the body or upload
file content separately. `DELETE /delete-job` is a **soft delete**: it hides the
job and leaves stored result files intact.

## Reference files

- [API reference](references/api_reference.md): endpoint shapes, validation,
  pagination, authentication differences, and legacy/new pipeline boundaries.
- [Tool catalog](references/tool_catalog.md): schema interpretation and discovery.
- [Examples](references/examples.md): current catalog-backed settings examples
  and tool-specific caveats, explicitly bounded by verification scope.
- [Workflows](references/workflows.md): executable HTTP recipes with local mocked
  verification; no authenticated scientific jobs were run for this review.
