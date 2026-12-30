
    unless explicitly requested (for example, "ONLY for this agent"). Merely mentioning
    a specific agent name or ID in the request does NOT constitute an explicit
    request to pin/filter; you MUST still default to dynamic grouping to cover
    all agents. To cover all active agents in the project dynamically:

    *Good Example (PromQL Grouping):*

    ```promql
    sum(rate(workload_googleapis_com:gen_ai_invoke_agent_duration_count{monitored_resource="generic_node"}[5m])) by (gen_ai_agent_name)
    ```

    *Bad Example (PromQL Hardcoded Filter):*

    ```promql
    sum(rate(workload_googleapis_com:gen_ai_invoke_agent_duration_count{monitored_resource="generic_node", gen_ai_agent_name="support-bot"}[5m]))
    ```

    *   **For Reliability Metrics using PromQL**: ALWAYS use grouping
        aggregations. Group by `gen_ai_agent_name` (for example, `by
        (gen_ai_agent_name)`). Avoid filtering to a single ID/Name unless
        requested.
    *   **For Quality Metrics using Standard Threshold Filters**: Omit the
        `agent_resource_name` filter entirely. Configure the condition filter to
        only target the monitored resource type
        (`aiplatform.googleapis.com/OnlineEvaluator`) and metric type
        (`aiplatform.googleapis.com/online_evaluator/scores`) globally for the
        project.

    *Good Example (SQL Grouping):*

    ```sql
    SELECT
      JSON_VALUE(resource.attributes, '$."cloud.resource_id"') as agent_id,
      ...
    FROM ...
    GROUP BY agent_id
    ```

    *Bad Example (SQL Hardcoded Filter):*

    ```sql
    SELECT ...
    FROM ...
    WHERE JSON_VALUE(resource.attributes, '$."cloud.resource_id"') = 'support-bot'
    ```

    *   **For Downstream Calls using SQL**: Omit the `ENDS_WITH` filter
        targeting a specific agent name. Instead, extract the agent identifier
        (for example, `JSON_VALUE(resource.attributes, '$."cloud.resource_id"')`) and
        add it to the `GROUP BY` clause alongside the model or tool name.
*   **Directory Inference**: Prefer the path explicitly provided by the user (if
    any). Otherwise, deploy configuration files to target Terraform or SRE
    folders (such as `monitoring/`, `ops/`, `sre/`). Use tools to locate where
    alert policies or state pointers exist in the project, rather than blindly
    writing to the root.
*   **Notification Channels**: By default, never configure any notification
    channels without user input. If the user explicitly provides a notification
    channel in their prompt, configure the alerts to use it. If no notification
    channel is provided, you MUST explicitly ask the user in your final response
    if they would like to configure notification channels. **This is a mandatory
    question and you MUST NOT omit it from your response.** **IMPORTANT** Do NOT
    make assumptions about notification channels. If you search the codebase for
    a notification channel you must ALWAYS confirm with the user before using
    it.
*   **Plain English Response**: You MUST include a plain English explanation for
    what the alerts do in your response. This must explain in plain English what
    the alert measures, how the algorithm works, and what a trigger indicates.

### 6. Output Verification

*   **Background Task Cleanup**: You MUST verify the status of all background
    tasks that you spawn. Before completing your execution and returning your
    final response, you MUST terminate or kill any active or hanging background
    tasks (using the `manage_task` tool with action `kill`).
*   **Validate Configuration**: Run the **Config Linting** tool to make sure all
    the output files are written with the correct grammar and structure. See
    details about the tool in the `Tooling Scripts` section below.

## Tooling Scripts

Use the following scripts to discover agents, gather configuration details,
resolve duplicates, and validate configs:

1.  **Agent Information Gathering**: Streamlines discovery, environment auditing
    (Metric Scopes, BQ Datasets, Notification Channels), table derivations (Log
    & Trace), and Online Evaluator verifications.
        --agent-name {agent_name}`
2.  **Duplicate Verification & Merge**: Verifies pre-existing alerts in the
    target folder to ensure changes are merged in-place rather than appended:
        --engine-var '${var.gen_ai_agent_name}'`
3.  **Config Linting**: Validates PromQL grammar, matching engine labels, and
    HCL structure:
    *   **Self-Correction Loop**: If validation fails (exits non-zero or outputs
        errors), you MUST read the command output, locate the line/file
        containing the lint error, analyze the PromQL syntax or Terraform HCL
        issue, apply adjustments in-place, and re-run the `lint_syntax.py`
        validation. Repeat this loop until the validation script passes
        successfully.

## Gotchas & Behavioral Corrections

*   **Raw Error Boundaries**: Explain that raw error counts or absolute failed
    request count boundaries do not scale under changing traffic throughput.
    Recommend ratio-based error rate alerts instead.
*   **Safe Threshold Modulation E2E Validation**: When verifying a dynamic
    metric threshold policy end-to-end, do NOT attempt to force real platform
    errors. Instead, deploy the alert policy with standard safe bounds (Z-score
    multiplier > 15), then temporarily update standard deviation Z-score limits
    to a negative value (for example, > -3) to trigger/verify the "Firing" state before
    reverting. Always get confirmation before taking this action proactively.
*   **Expected Script Failures**:
    *   `scan_duplicates.py` exiting with code 1: Parse the JSON
        output for duplicate resource targets. Perform in-place upgrade edits,
        then re-check until it passes with 0.
    *   **Avoid Redundant Discovery Calls**: If `gather_agent_info.py`
        successfully returns the Trace or Log table names (or writes them to
        variables file), do NOT redundantly call
        `list_trace_scope_table_names.py` or `list_log_scope_table_names.py`.
        These scripts are run internally by `gather_agent_info.py` and are
        provided as external Fallbacks only.
    *   **Script Execution Failures & Self-Correction**: If the execution of
        `create_online_monitor.py`, `analyze_traffic.py`,
        `list_log_scope_table_names.py`, or `list_trace_scope_table_names.py`)
        fails unexpectedly, you MUST read and inspect the stdout/stderr logs or
        error output. Analyze the error message and attempt to dynamically
        correct parameters and retry execution before escalating or
        falling back to manual plans. Consult the relevant domain-specific
        reference file for detailed troubleshooting steps for specific scripts.
*   **Distribution Metric Aligner Constraint**: Standard `ALIGN_MEAN` cannot be
    applied to `DELTA` distribution metrics like `online_evaluator/scores`. You
    MUST use percentile-based aligners (like `ALIGN_PERCENTILE_50`) to reduce
    the score distribution into a comparable numeric stream.
*   **HCL Heredoc Interpolation**: When referencing Terraform variables inside
    PromQL or SQL queries (which are defined as strings), you MUST use the
    ${var.variable_name} syntax. Bare references like var.variable_name will
    fail at deployment time.
*   **Avoid Recursive Directory Operations**: You MUST NOT run recursive listing
    or search commands (such as `ls -R`, `find .`, or raw recursive `grep`) from
    the repository root if it contains a very large number of files, as this
    will freeze your session. Always target specific subdirectories.

## Supporting Links

*   [Continuous evaluation with online monitors](https://docs.cloud.google.com/gemini-enterprise-agent-platform/optimize/evaluation/evaluate-online)
*   [Agent Platform Quality Metrics](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/rubric-metric-details)
*   [Google Cloud Alerting Policies Guide](https://docs.cloud.google.com/monitoring/alerts)
*   [Google Cloud Monitoring PromQL Documentation](https://docs.cloud.google.com/monitoring/promql)
