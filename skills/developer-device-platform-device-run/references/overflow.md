3.  **Confirm cost.** **Explicit user confirmation required.** Device Run
    sessions are billed to the active Google Cloud project. Before submitting,
    tell the user the project (`${PROJECT_ID}`), the devices, the number of
    jobs, and the timeout, warn that this incurs charges, and STOP until they
    approve. Include this billing warning in **every** answer that shows a
    submit command, even when you only explain the steps or the user will run
    the command themselves.

4.  **Submit.** Pick the submit type:

    *   Native executable or shell script: see
        [android_executable.md](references/android_executable.md).
    *   Instrumentation test APK: see
        [instrumentation.md](references/instrumentation.md).
    *   Same binary with several configurations (different flags, inputs or
        environment variables) per device: see
        [multi_config_runs.md](references/multi_config_runs.md).

5.  **Wait.** For runs longer than a few minutes, submit with `--async` and
    follow [session_lifecycle.md](references/session_lifecycle.md).

6.  **Collect results.** Download and map artifacts to devices with
    [results.md](references/results.md).

7.  **Report** one row per device: device ID, job folder (`job-NNN`), result,
    key outputs, and the `gs://` path of the session folder. Call out failed,
    timed-out or cancelled jobs explicitly instead of dropping them.

## Rules

*   **Always set the timeout.** `--executable-timeout` (or
    `--instrumentation-timeout`) defaults to `5m`; the valid range is `1m` to
    `3h`. Estimate the run time and set it explicitly.
*   **Arguments are comma-separated.** Each element of `--executable-args`
    becomes one argument. Rewrite space-separated command lines. If a value
    contains a comma, use the `^SEP^` prefix (see
    [android_executable.md](references/android_executable.md)).
*   **No shell in the direct call.** With a binary as `--executable` there is no
    shell: set environment variables with `--executable-env-vars`, not `export`.
*   **Do not overwrite shared inputs.** DDP fetches inputs when a job starts.
    Never overwrite a `gs://` script or binary that a pending session uses; use
    local paths (auto-uploaded) or a unique `gs://` path per run.
*   **Label sessions** with `--labels` (for example `purpose=smoke,build=1234`)
    so they are easy to find later.
*   **Poll politely.** Never poll in a tight loop; poll every 30 to 60 seconds
    and report progress (see
    [session_lifecycle.md](references/session_lifecycle.md)).
*   **Cancel on request.** If the user wants to stop, cancel the session (see
    [session_lifecycle.md](references/session_lifecycle.md)) and tell the
    user it was cancelled.
*   **Do not use the Device Streaming API** (`devicestreaming.googleapis.com`,
    `deviceSessions`) to run batch jobs; that is for interactive leases.

## Reference index

*   [device_selection.md](references/device_selection.md): map device names
    such as "Pixel 10" to catalog IDs, OS versions, physical vs virtual.
*   [android_executable.md](references/android_executable.md): flags, direct
    call, shared libraries, script as executable.
*   [instrumentation.md](references/instrumentation.md): APK tests, sharding,
    test targets.
*   [session_lifecycle.md](references/session_lifecycle.md): sync vs async,
    wait, describe, cancel, status and result types.
*   [results.md](references/results.md): bucket layout, job-to-device mapping,
    logs.
*   [multi_config_runs.md](references/multi_config_runs.md): run
    the same binary with several configurations per device.
*   [troubleshooting.md](references/troubleshooting.md): common failures.
