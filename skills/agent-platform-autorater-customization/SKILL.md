---
name: agent-platform-autorater-customization
description: "Customizes an autorater (evaluation metric) for an AI agent so its grades match the user's own judgment, starting from the agent's real trajectories. Use when a user wants a metric tailored to their agent, wants to turn failing"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_path: skills/cloud/agent-platform-autorater-customization/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Agent Platform Autorater Customization

This skill helps a user build graders for their agent that judge the way they
do. You do the reading, writing and testing; the user makes the judgment calls.
The result is a set of metrics registered in the Agent Platform evaluation
service, one or more for each criterion the user cares about.

Carry out the steps below in order. Don't summarize them to the user.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Setup

Check each item before the first evaluation call, and ask the user to fix what
is missing. Ask before installing anything, because it changes the user's
environment.

1.  **Python SDK.** Install or upgrade the Agent Platform SDK with the
    evaluation extra:

    ```bash
    pip install --upgrade 'google-cloud-aiplatform[evaluation]>=2.8.0,<3'
    ```

    Keep the quotes; unquoted, the shell reads `>=` as a redirect. The
    `gcloud` CLI is also needed for authentication; if it is missing, point the
    user to https://cloud.google.com/sdk/docs/install instead of installing it.
2.  **Project and billing.** Use the project the user names, or ask for one
    (`gcloud config set project {project_id}`). The project needs an active
    billing account: evaluation calls are billed as model usage. See
    https://cloud.google.com/pricing for current prices; don't quote numbers.
3.  **API.** Enable the Agent Platform API:
    `gcloud services enable aiplatform.googleapis.com`.
4.  **Authentication.** Run `gcloud auth login` for the CLI and
    `gcloud auth application-default login` for the SDK and scripts, or set
    `GOOGLE_APPLICATION_CREDENTIALS` to a service account key file.
5.  **IAM.** The user or service account needs `roles/aiplatform.user` to run
    evaluations and register metrics. Don't grant broader roles such as
    `roles/aiplatform.admin`; ask the user to request the narrower role if it
    is missing.
6.  **Region.** Use `us-central1` unless the user needs another region (see
    https://cloud.google.com/about/locations), and pass it to
    without a location so it runs in that region or its US/EU multi-region;
    other judge models may leave the region (see
    [SDK gotchas](references/sdk_gotchas.md)). Pass `--allow_cross_region_model`
    leave the region.

## Working with the user

-   At each **Approval** point, show the proposal and ask: "Would you like to
    change anything, or go ahead with this version?" Wait for a clear yes;
    silence is not approval.
-   For setup choices (project, region, storage), suggest a default.
-   Everything the user reviews (cases, grades, metric definitions) goes in a
    review page, not in chat; see [Review pages](#review-pages). Chat updates
    say what you did, the numbers, and what you need.
-   When you ask about a trajectory in chat, quote the relevant lines.

## Inputs

The user brings a folder of trajectories: the ones they think went wrong, plus
some good ones. Optional: a note or rating per trajectory (thumbs, human score,
an old autorater's verdict), an existing rubric, or reference answers.

-   Use all of them unless grading them would be slow or costly in the
    evaluation service. Then agree a sample with the user that covers the
    failures and a few good cases, and say what was left out.
-   AgentData JSONL is best; see
    [Converting trajectories](references/converting_trajectories.md). If you
    can't map a format to AgentData with confidence, don't guess: say you need
    to convert it to AgentData, and ask the user for a schema, a converter, or
    one example mapped by hand. Then check every converted case.
-   Building a dataset is not this skill's job. If the user has no folder yet,
    help them pick and convert trajectories, then continue.

## Terms

-   **Criterion:** one thing the user cares about in the agent's behavior: the
    answer is correct, the right tool is called, the system instructions are
    followed throughout. A criterion holds for the whole dataset; every
    trajectory, or every turn, is graded on it, and it can be N/A for some.
-   **Rubric:** one yes/no check.
-   **Metric:** what grades a criterion in the evaluation service: code, one
    rubric, or several weighted rubrics. A criterion gets as many metrics as it
    needs, for example a code check for the tool call plus a judge for the
    answer.

The predefined multi-turn metrics also turn intents into rubrics with an
importance, but they score the unweighted share of rubrics that pass. Custom
metrics add rubrics written for the user's agent, weights, must-pass rubrics,
and a pass threshold.

## Steps

### 1. Confirm the inputs

Ask where the folder is and whether any trajectories have a note or rating.

### 2. Propose criteria (Approval)

Read the trajectories and the user's notes, and propose the criteria the data
supports, as few as cover the problems the user cares about. They can cover any
part of the trajectory: the final answer, tool calls and arguments, following
the system instructions, handling of errors or clarifications. In a multi-agent
system, a criterion can be about the whole system (routing, the final answer) or
about one sub-agent; say which. For each, give:

-   a one-line statement and why it matters for this agent;
-   how many cases show a problem, with one quoted example;
-   the metrics you plan to build for it (see step 4), with one line on why.

Never propose a criterion you can't point to in the data or the user's notes.
Flag any criterion you doubt, with the reason (for example, it can't be graded
where tool results were trimmed). Also note problems in any existing grading: a
judge that never saw data the agent had, evidence trimmed from the trajectory,
golden answers that were never run.

This step makes no evaluation-service calls. If the user wants help finding
patterns in ten or more failing cases, you can grade them with
`MULTI_TURN_TASK_SUCCESS` and run `client.evals.generate_loss_clusters` after
step 3. Loss clusters run in the client's location, like the judges, and only
work for `multi_turn_task_success` and `multi_turn_tool_use_quality`, not for
custom metrics.

Save the approved criteria as `criteria.md`.

### 3. Agree data rules and spend (Approval)

Ask whether the trajectories may be sent to the evaluation service, which
project to bill, and where outputs may be stored. Show the number of calls
(cases × metrics × samples × rounds, with one call per step for step-based
metrics) and point to https://cloud.google.com/pricing for the cost. Ask again
before any run beyond that.

### 4. Build the metrics

Use the simplest form that grades the criterion: simpler forms cost less, give
the same answer every time, and are easier to trust.

Criterion can be graded by                                                  | Form                    | SDK
--------------------------------------------------------------------------- | ----------------------- | ---
An exact rule on the output or trajectory (a tool name, a format, a number) | Code                    | `types.CodeExecutionMetric` (runs in the service; can be registered)
One judgment that is the same for every case                                | LLM, one rubric         | `types.LLMMetric` with a yes/no check and a reference

> 其余上游内容见 references/overflow.md。
