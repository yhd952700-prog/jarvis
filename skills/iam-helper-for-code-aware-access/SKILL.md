---
name: iam-helper-for-code-aware-access
description: "**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST read and follow the instructions in [Usage Attribution](references/attribution.md)."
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
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/iam-helper-for-code-aware-access/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# IAM Helper for Code Aware Access

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you MUST
read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Scanner Authority & Project Guidelines

> [!IMPORTANT]
>
> -   **Rely exclusively on the skill's scripts** (`analyzer.py`, `policy.py`)
>     for the required permissions and roles. **Do NOT manually browse or
>     analyze application source code files** (e.g., Python code files) to
>     verify, extract, or re-do the API client library usage analysis or
>     permissions/role identification.
> -   **DO read and respect project guidelines/instruction files** (such as a
>     local `GEMINI.md` or files in `.agents/` / `.gemini/` directories) to
>     align on target configuration rules, file placement conventions, and
>     preferences.

## Workflow

The skill is a three-step pipeline:

1.  **Scan code and save output to a scratch scan results file**: scan
    the target codebase for Google Cloud API calls using the Python analyzer
    script and write them to a scan results text proto (`.txtpb`).
2.  **Generate policies based on the scan results file**: map the scan results
    to IAM permissions, roles, or allow policies using the policy script.
3.  **Generate Responses**: formats the output according to the user's request.

> [!WARNING] **Output Volume & Stream Truncation**: Scan results can be hundreds
> of lines and get truncated in shell output. **Always save the scan
> output to a scratch file** (e.g., `-o <scratch_dir>/scan_results.txtpb`)
> before reading it or feeding it to the policy generator, and **delete it
> before giving your final answer to prevent wasting user disk space**.

--------------------------------------------------------------------------------

## Prerequisites

`policy.py` calls `policyassist.googleapis.com`, which requires the following
prerequisites:

-   **Google Cloud CLI**: `gcloud` must be installed and configured.
-   **Project and ADC quota project**: the user must have a project and an ADC
    quota project set.
-   **API enablement**: the user must enable the `policyassist.googleapis.com`
    API.
-   **Authentication**: ADC credentials must be provided.
-   **Billing**: an active billing account must be attached to the quota and
    target projects.
-   **IAM**: `roles/serviceusage.serviceUsageConsumer`
    (`serviceusage.services.use`) on the quota project.

To resolve missing prerequisites, follow the steps in the
"**PolicyAssist API Errors**" portion of the Troubleshooting section below.

## Pipeline Execution

Follow this 3-step pipeline to identify required permissions.

> [!NOTE] **Paths**: All script and virtual environment paths below are relative
> to this skill's root directory; run the commands from there. Pass
> `<path_to_target_codebase>` (and the `-p` interpreter path) as absolute paths.
> `<scratch_dir>` is a writable temporary directory outside the skill directory,
> e.g. your scratch or temp directory.
>
> **Choosing an invocation method**: Prefer `uv` if it is available on `PATH`
> (check with `uv --version`); it resolves each codebase's dependencies
> automatically. The skill directory might be read-only, so never write into it:
> 1. If `uv` is available, set `UV_PROJECT_ENVIRONMENT` to a directory in
> `<scratch_dir>`, pass `--frozen`, and write scan results to `<scratch_dir>`,
> as in the commands below.
> 2. Else if `uv` is not available, use any Python environment with the
> `scripts/proto` package and the `runtime` dependency groups of
> `scripts/python/pyproject.toml` and `scripts/policy/pyproject.toml` installed,
> and run the same scripts with its `python`.

### Step 1: Scan code and save output to a scratch scan results file

**Before running the scanner, identify scanner exclusions:**

The analyzer scans every Python file it finds, including tests. Before running
the command, determine the glob patterns that should be ignored by the scanner.
Test code often calls Google Cloud APIs against fakes or fixtures, which would
add permissions the application does not need. Unless it's clear the user
intends to scan test code, before scanning, determine where the target codebase
keeps its tests, e.g. from its directory layout or pytest `testpaths` /
`python_files` settings in `pyproject.toml`, `pytest.ini` or `setup.cfg`, and
pass one `-e` glob per location, e.g. `-e '*_test.py'`, `-e 'test_*.py'`,
`-e conftest.py` and `-e integration_tests`. Globs containing a `/` match the
path relative to `<path_to_target_codebase>`, others match any file or directory
name. `*` also matches `/`, and a leading `**/` matches at any depth. pytest
settings are relative to the directory of the file that holds them, so rewrite
paths taken from them relative to `<path_to_target_codebase>`. Quote globs so
the shell does not expand them.

**Run this command to scan the target codebase:**

```bash
# uv
UV_PROJECT_ENVIRONMENT=<scratch_dir>/venv-analyzer \
uv run --frozen --project scripts/python \
python scripts/python/analyzer.py <path_to_target_project> \
-o <scratch_dir>/scan_results.txtpb \
-p <python_env_path> \
[-t <timeout>] \
[-e <glob>]... \
[--verbose]
```

**Scan Options:**

-   `-p` / `--python-env`: The target codebase's Python interpreter. Always
    check if `<path_to_target_codebase>/.venv` exists before scanning. You MUST
    pass `-p <path_to_target_codebase>/.venv/bin/python` (or on Windows
    `...\.venv\Scripts\python.exe`) on the first scan attempt so Jedi can
    resolve imported codebase dependencies. Ensure that any Python env sent to
    the scanner is trusted by the user, for example, comes from the user's own
    codebase.
-   `-t` / `--timeout`: Timeout in seconds for scanning a single file, e.g.
    `-t 120`. The default is `60.0` seconds.
-   `-e` / `--exclude`: Exclude globs that are ignored during scanning. For
    example, to exclude all test files, use `-e '*_test.py'`.

### Step 2: Generate policies based on the scan results file

Run the policy generator tool passing the scratch `.txtpb` file that contains
the scan results:

**When generating an allow policy, IAM roles, or Terraform bindings:**

```bash
# uv
UV_PROJECT_ENVIRONMENT=<scratch_dir>/venv-policy \
uv run --frozen --project scripts/policy \
python scripts/policy/policy.py <scratch_dir>/scan_results.txtpb \
--principal my-sa@project.iam.gserviceaccount.com \
--project my-project-id \
--response_type allow_policy
```

**When generating only permissions:**

```bash
# Permissions only: no --principal needed
UV_PROJECT_ENVIRONMENT=<scratch_dir>/venv-policy \
uv run --frozen --project scripts/policy \
python scripts/policy/policy.py <scratch_dir>/scan_results.txtpb \
--project my-project-id \
--response_type permissions
```

**Policy Generation Options:**

-   `--principal`: The principal the code runs as, i.e. the principal
    associated with its Application Default Credentials. Accepted values are a
    service account email (e.g. `my-sa@project.iam.gserviceaccount.com`) or a
    fully-qualified principal (e.g. `user:alice@example.com`). Required for
    `allow_policy`, not used for `permissions`. If the user has not said which
    principal the code runs as, ask them.
-   `--project` (Optional): Google Cloud Project ID to grant access to, without
