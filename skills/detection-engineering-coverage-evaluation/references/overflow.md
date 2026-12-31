    -   Each call to `evaluate_rule_coverage_long_running` returns a
        `google.longrunning.Operation` object containing an operation `name`
        (e.g., `projects/.../operations/dea-12345`) and `done: false`. Because
        you called `evaluate_rule_coverage_long_running` once for each TDO, you
        will receive multiple operation names to track.
    -   **Polling Strategy:** Use the `schedule` tool to set a 60-second (1
        minute) one-shot timer (`DurationSeconds="60"`,
        `TimerCondition="never"`, `Prompt="Poll get_operation status for all
        pending operations"`) and stop calling tools for the turn. Upon
        receiving the wakeup event, call `get_operation` for each ongoing
        operation. Repeat every 1 minute until `done` is `true` for **ALL**
        operations.
        -   **Exception:** If the `schedule` tool is not available, check
            `get_operation(name=...)` for each ongoing operation every 1 minute
            using available delay tools, or poll across conversation turns. Do
            NOT invoke `get_operation` in a continuous, immediate loop without
            pauses.
    -   When `done` is `true` for an operation, its `result.response` field will
        contain an `EvaluateRuleCoverageLongRunningResponse` object.
    -   `EvaluateRuleCoverageLongRunningResponse` contains `coverageResults`: a
        list of `EvaluatedRuleCoverageResult` objects (each having
        `matchedRule`, `feedbackId`, and `threatDetectionOpportunityId`).
    -   Collect and inspect `coverageResults` across all completed responses to
        determine which rules matched which TDOs. If `coverageResults` is empty
        for a TDO, there is a coverage gap and you should call `generate_rules`
        next.
    -   **Strict Gate Requirement:** No downstream steps (Step 5 or Step 6) may
        be initiated until `get_operation` returns `done: true` for **ALL**
        coverage evaluation operations and all
        `EvaluateRuleCoverageLongRunningResponse` payloads across all TDOs are
        retrieved. Reason: Generating rules before coverage evaluation is
        complete can lead to duplicate rules being created for threats that are
        already covered by existing rules.

-   **Summary of Step:** Report which rule IDs matched for this event, if any.
    If no rules matched, clearly state "No rules matched." Provide counts of
    events evaluated. Do not output the full coverage evaluation JSON.

-   **Next Step:** The identified matched rules will be fetched and summarized

### 5. Fetch Rule Summary

For every distinct rule ID identified:

-   Call `get_rule` to check the rule details.

    -   **Default Value Handling:** Because Protobuf JSON serialization omits
        boolean fields when they are set to `false`, if `alertingEnabled` is not
        present in the response payload, assume that alerting is turned off
        (`alertingEnabled: false`). Do not infer alerting status from other
        parameters.
    -   **Required Field Extraction:** Extract and record the following fields
        from the `get_rule` response for each matched rule:
        -   `ruleId` (the rule ID)
        -   `displayName` (rule display name)
        -   `owner` (rule owner or author)
        -   `type` (rule type)
        -   `alertingEnabled` (alerting status)

-   **Summary of Step:** For each rule ID, report its rule display name, rule
    owner, rule type, and whether alerting is enabled (`alertingEnabled: true`
    or `false`) so these values are available for the **Coverage Eval** output
    summary.

-   **Next Step:** Review coverage gaps and potentially generate new rules.

### 6. Gap Mitigation

**CRITICAL GATING RULE:** Do NOT invoke `generate_rules` until Step 4 is fully
completed (`get_operation` returned `done: true` for ALL operations) AND the
verified `coverageResults` confirm that no existing rules matched a given TDO.
Calling `generate_rules` before operation completion for all TDOs is strictly
prohibited. Reason: Generating rules before coverage evaluation is complete can
lead to duplicate rules being created for threats that are already covered by
existing rules.

If gaps are found:

-   Call `generate_rules` for the relevant TDOs.

-   **Summary of Step:** For each gap, describe what coverage was missing and
    confirm if a new rule was generated. Provide a brief summary of what the
    *newly generated rule* aims to detect.

-   **Next Step:** Provide a final structured summary of all findings and gaps.

### 7. Provide Summary

-   Format and present a final structured summary of all findings and gaps.
    Refer to the **Output Format** section below for the required schema.

-   **Summary of Step:** Present the structured summary of TDOs, coverage,
    missing coverage, and errors.

-   **Next Step:** Ask the user if they would like to create the newly generated
    rules in their SecOps environment.

### 8. Rule Creation

-   If new rules were generated in Step 6, present them to the user and ask if
    they would like to create these rules in their SecOps environment. Allow the
    user to approve or reject each rule. For each approved rule, use the user's
    configured SecOps MCP server and the SecOps tool `create_rule` to add the
    rule to their SecOps environment. Pass the YARA-L rule text string via the
    `rule` parameter of the `create_rule` tool.

-   **Summary of Step:** Report which rules were approved and successfully
    created in the SecOps environment.

-   **Next Step:** The detection engineering coverage evaluation workflow is
    complete.

## Output Format

Provide a summary for each TDO processed:

**TDO:** {tdo summary}

**Coverage Eval:** [{rule id, rule display name, rule owner, rule type, rule
alerting enabled}, ...]

**Missing Coverage:** [{summary, generated rule}] // Only if gaps exist

**Errors:** [{if any errors encountered, specify the tool}]

--------------------------------------------------------------------------------

## Tool Reference

-   **generate_threat_detection_opportunity**: Initial tool for threat analysis.
-   **generate_synthetic_events**: Generates logs simulating the TDO.
-   **evaluate_rule_coverage_long_running**: Evaluates whether existing rules
    detect the synthetic UDMs for a specific TDO via a long-running operation.
    Must be called in parallel separately for each TDO after all synthetic
    events across all TDOs have been generated.
-   **get_operation**: Used to poll all long-running operations (like coverage
    evaluation) until `done` is `true` for each operation.
-   **get_rule**: Use to get details of the rule that detected the events. If
    `alertingEnabled` is absent in the response, assume alerting is turned off
    (`alertingEnabled: false`).
-   **generate_rules**: Codifies detection logic for gaps.
-   **create_rule**: Deploys the rule in the SecOps environment.
