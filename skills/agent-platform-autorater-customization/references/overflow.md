
Several checks, some more important than others                             | LLM, weighted rubrics   | `types.StepBasedLLMMetric`: one judge step; code computes the weighted score
Checks that differ per case, with no good reference                         | Generated checklist     | `types.StepBasedLLMMetric`: one step writes checks from the conversation, one grades them
Long or multi-turn traces, per-turn verdicts, or several judging stages     | Step-based, multi-stage | `types.StepBasedLLMMetric`
One sub-agent of a multi-agent system                                       | Step-based, one agent   | `types.StepBasedLLMMetric` with a code preprocessor that keeps that agent's events

Start each metric from its template in
[Metric templates](references/metric_templates.md); each template says what it
doesn't catch. For weighted rubrics, propose the rubrics, a weight for each, the
must-pass rubrics and a pass threshold, and keep the weights in the parser code
so the judge grades each rubric on its own. Write checks as described in
[Writing LLM checks](references/writing_checks.md). For multi-turn
conversations, decide per criterion whether to grade each turn or the whole
conversation; see [Multi-turn conversations](references/multi_turn.md).

### 5. Grade and show the results

pass threshold as `--threshold`, so PASS and FAIL on the page match the metric.

Optional: if the user has an existing autorater, or wants to compare with a
built-in metric such as `MULTI_TURN_TASK_SUCCESS`, grade with it too and show it
as a baseline. It adds calls, and a built-in metric grades overall task success
rather than the user's criteria.

### 6. Optional: align the metrics with the user's ratings

Ask whether the user wants to mark the grades and have you improve the metrics,
at about a minute per case. Skip to step 7 if not.

1.  Set aside about 20% of the cases as held back. Build the review page without
    them.
2.  The user marks each verdict Agree or Disagree on the review page, with a
    reason when they disagree, and gives you `labels.json`. If the user already
    has human ratings, use them and ask only about the cases where a metric
    disagrees.
    Measure judge noise before trusting a change; see
    [Noise and agreement](references/noise_and_agreement.md).
4.  Revise the metrics yourself (rubric wording, weights, must-pass rubrics,
    threshold, reference, code), save each round as a new version, grade again,
    and show the user what changed and the new agreement. When a label
    contradicts the trajectory, quote the lines and ask the user.
5.  Stop when agreement stops improving by more than the noise, or when the user
    is satisfied. Grade the held-back cases once. Don't revise on them; if a
    held-back case breaks, report overfitting and suggest more labeled cases.

### 7. Review and register (Approval)

Registering the metrics is the goal of this skill. Add to the review page, for
each metric: its criterion, the final definition (rubrics, weights, must-pass
rubrics, threshold, judge model, sample count), its grades, agreement on labeled
and held-back cases if step 6 ran, and open questions. After approval, register
each metric with `create_evaluation_metric`; it creates a shared resource.

Hand over an output folder with:

-   `criteria.md`: the approved criteria, each listing the metrics that grade
    it;
-   `metrics/`: the final definition of every metric, as the file the evaluation
    registered name;
-   `metrics.md`: one entry per metric with its criterion, form, rubrics,
    weights, must-pass rubrics, threshold, judge model and sample count, and a
    code snippet that runs it by registered name;
-   `labels.json` and earlier versions, if step 6 ran;
-   `report.md`: the numbers and open questions.

To run the metrics on a full dataset, point to `agent-platform-eval-flywheel`.

## Review pages

Build one self-contained HTML page per round with
the user's browser can reach it). For each case it shows the user's note or
rating, each metric's PASS/FAIL, score, explanation and rubric verdicts, the
baseline if one ran, and the trajectory with tool results collapsed. The user
marks Agree or Disagree on each verdict with a reason; marks are saved in the
browser, and "Download labels.json" exports them in the format

## Rules

-   All grading goes through the evaluation service. Labels come only from the
    user: don't grade trajectories or draft labels with your own model calls or
    subagents, because tuning a metric to another model's labels only teaches
    one model to agree with another.
-   Grade only the cases in the folder while building; the full dataset is for
    after registration.
-   Every number you report comes from a result file. Report a range when runs
    differ.
-   Keep proprietary trajectories and outputs, including review pages, where the
    user said. Never paste them into shared docs, bugs or chats.
-   Read the installed SDK source before using a name; versions differ.

## Cleanup

Registered metrics stay in the project until deleted. When the user wants to
remove a metric they no longer use, or one registered by mistake, confirm the
name with them, then run
`client.evals.delete_evaluation_metric(metric_resource_name={name})`. List them
with `client.evals.list_evaluation_metrics()`. Local outputs (results, review
pages, labels) stay where the user chose; offer to delete them at the end.

## Scripts

All have `--help`.

    metric, per rubric or per turn.

## References

-   [Converting trajectories](references/converting_trajectories.md)
-   [Metric templates](references/metric_templates.md)
-   [Writing LLM checks](references/writing_checks.md)
-   [Multi-turn conversations](references/multi_turn.md)
-   [Noise and agreement](references/noise_and_agreement.md)
-   [SDK gotchas](references/sdk_gotchas.md)
