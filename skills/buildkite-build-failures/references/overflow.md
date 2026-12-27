- Identify soft failures by `soft_failed: true`. Do not use the step name or a non-zero `exit_status` alone.
- `soft_fail` can allow only some exit statuses, for example `soft_fail: [{exit_status: 1}]`. The same step with a different exit status has `soft_failed: false` and is a blocking failure. The `soft_failed` field is authoritative, so the pipeline YAML is not needed to tell them apart.
- Describe soft failures as non-blocking, allowed failures. Do not describe them as passing tests or as proof that the problem is harmless.
- When explaining a red build, do not read their logs, retry them, or propose fixes, unless the user asks about them or evidence connects them to the reported failure.
- A soft-failed step still ran. Later steps can depend on it, and it adds to build duration.

## Drill Into Logs

Use the log tools on one blocking job at a time, with the job's `id` from the summary as `job_id`. All three tools also take `org_slug`, `pipeline_slug`, and `build_number`.

1. Call `tail_logs` with `tail: 100` when the summary's 50 lines end before the cause.
2. Call `search_logs` with a pattern, `context: 3`, and `limit: 20` to find the first error, not the last symptom.
3. Call `read_logs` with `seek` set to a match's `rn` and `limit: 100` to read a section in order.

| Tool | Parameter | Default | Description |
|------|-----------|---------|-------------|
| `tail_logs` | `tail` | `10` | Final log entries to return |
| `search_logs` | `pattern` | (required) | Go RE2 regular expression. No lookahead or backreferences |
| `search_logs` | `case_sensitive` | `false` | Case-insensitive unless set |
| `search_logs` | `context` | `0` | Lines before and after each match. Overrides `before_context` and `after_context` when non-zero |
| `search_logs` | `limit` | `0` (all matches) | Maximum matches. Always set it |
| `search_logs` | `reverse` | `false` | Search from the end of the log |
| `search_logs` | `seek_start` | `0` | Zero-based row; `0` starts at the end with `reverse: true` |
| `read_logs` | `seek` | `0` | Zero-based row to start from |
| `read_logs` | `limit` | `0` (all remaining rows) | Maximum entries. Always set it |

Each log entry is `{"ts": 1696168225123, "c": "Test failed: assertion error", "rn": 42}`: a Unix timestamp in milliseconds, the content with ANSI codes removed, and the zero-based row number. Use `rn` as `seek` in `read_logs` or `seek_start` in `search_logs`.

The first error in a log is usually the cause; later errors are often consequences of it. Search with `reverse: false` from the start of the failing command, not only from the end of the log.

For search patterns per failure type, asymmetric context, `invert_match`, cache settings for running builds, and token costs, read `references/log-tools.md`.

## Failed Tests and Flaky Labels

When the build has Test Engine data, each failed or timed-out job in the summary has `failed_tests` and `failed_tests_status`: `found`, `none_recorded`, `ingestion_pending`, or `unavailable`.

- An empty or absent `failed_tests` list does not mean the tests passed. Follow the job's `failed_tests_hint`, and use the log tail as the authoritative fallback.
- `failed_tests` lists only tests whose every execution in that job failed. A test that failed and then passed on retry is not in the list, so the log can show more failures than `failed_tests`.
- When a test has `failure_detail_status: "not_retrieved"` and both `test_suite_slug` and `run_id`, call `get_failed_executions` with them for the full error and stack trace, and page past the first 100 executions when necessary. When `run_id` is absent, list the runs with `get_build_test_engine_runs` and query each one.
- A `flaky` label is not a diagnosis. Trace the actual error in `failure_reason`, `failure_expanded`, or the job log, and propose a permanent fix.
- Never conclude that a failure is flaky from a pull request title or a commit message.

> For `retry:`, `soft_fail:`, and other pipeline YAML changes in a fix, see the **buildkite-pipelines** skill.

## Annotations and Artifacts

Uploaded test reports, server logs, and screenshots often contain the error that the job log does not. The summary lists artifacts from failed jobs, ranked as failed-test files, then screenshots, then logs. When `artifacts_truncated` is `true`, call `list_artifacts_for_job` for the full list. Fetch content with `get_artifact`.

Annotation bodies are unrendered Markdown or HTML. Resolve `artifact://` references against the same build with `list_artifacts_for_build` and `get_artifact`. If `download_url_auth` is `none`, fetch the presigned URL without an Authorization header. Keep the URL private.

## Compare With a Passing Build

`compare_builds` compares a build with the most recent earlier successful build on the same branch, or with `baseline_build_number`. It reports jobs as `newly_failing`, `recovered`, `still_failing`, or `state_changed`, and includes log tails for up to three newly blocking failures.

- A job in `still_failing` also failed on the baseline. That does not establish the same cause, and it does not justify a retry. Compare the errors.
- A change in `soft_failed` shows as `state_changed`, never as `newly_failing`. A step that soft-failed before and hard-fails now is a newly blocking failure; read it with the `newly_failing` jobs.
- Jobs without a step `key` match by a unique exact name with matching type, group, matrix values, and parallel position. Ambiguous names stay unmatched. Renamed steps, changed matrix values, or changed parallelism can show as added and removed jobs, not as a failure change.

## Retry Only With Permission

Retry a job only when the user explicitly permits it. A retry spends agent time, can repeat side effects such as deploys, and can hide a real failure.

- If available, preview bulk retries with `retry_failed_jobs` and `dry_run: true`. Show the proposed `retried` list and check for side effects before asking. If approval covers only specific jobs, retry those UUIDs individually: the bulk candidate list can change.
- `retry_failed_jobs` retries only infrastructure failures: `expired`, agent lost (exit status `-1` with no signal reason), `agent_stop`, `agent_refused`, and `stack_error`. It skips soft-failed, canceled, and timed-out jobs and all command failures, and reports why it skipped each one.
- `retry_job` retries one job. Use it for a skipped job only after inspecting that job.
- A passing retry does not prove the failure was flaky. Report the original error with the retry result.

## Common Mistakes

| Mistake | What happens | Fix |
|---------|-------------|-----|
| Reading logs before calling `get_build_failure_summary` | Many calls and tokens for context the summary already returns | Call the summary first; use log tools only for gaps |
| Treating `broken` or `waiting_failed` jobs as causes | Diagnosis targets jobs that never ran and have no logs | Find the blocking `failed` or `timed_out` job they depend on |
| Treating a soft-failed job as the reason the build is red | Fixes and retries target a job that did not block the build | Check `soft_failed: true` and focus on blocking failures |
| Calling `search_logs` or `read_logs` without `limit` | The whole log returns and floods the context | Set `limit: 20` for searches and `limit: 100` for reads |
| Reading only the last error in the log | The report names a symptom, not the cause | Search for the first error after the failing command starts |
| Concluding "flaky" from a label, a title, or a passing retry | The real defect stays in the code | Trace the error and propose a permanent fix |
| Retrying without the user's permission | Repeats side effects and hides the failure | Ask first; use `retry_failed_jobs` for infrastructure failures only |
| Debugging code for an `expired` job or exit status `-1` | Time spent on code that never ran or ran correctly | Check agent capacity, queues, and `agents:` targeting |

## Additional Resources

### Reference Files

- **`references/log-tools.md`** — Search patterns by failure type, context settings, `invert_match`, cache settings for running builds, and token costs per call

## Further Reading

- [Buildkite MCP server](https://buildkite.com/docs/apis/mcp-server)
- [Buildkite MCP server tools](https://buildkite.com/docs/apis/mcp-server/tools)
- [Job states](https://buildkite.com/docs/pipelines/configure/defining-steps#job-states)
- [Command step attributes, including soft_fail and retry](https://buildkite.com/docs/pipelines/configure/step-types/command-step)
- [Test Engine labels](https://buildkite.com/docs/test-engine/test-suites/labels)
