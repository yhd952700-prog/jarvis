-   **Upfront Check**: Before you run Earth Engine code for the user,
    proactively run `scripts/initialize_ee.py`. Do not ask them for a project
    ID. If the user only asks a question or asks you to write code (not run
    it), answer directly without running the check, because their own
    environment, not yours, will execute the code.
-   **No Ad-Hoc Probing**: Don't read credential files (`~/.config/earthengine`,
    `~/.config/gcloud`) or write your own `ee.Initialize()` checks. When you
    need to know the state of the user's setup, run `scripts/initialize_ee.py`.
-   **Intercept & Redirect**: If initialization fails, halt execution. Show the
    user the output or prompt them to run the specified commands or browser
    registration link. Do not attempt to run downstream analytical tasks until
    initialization succeeds.
-   **Ask Before Changing Cloud Configuration**: Get the user's approval before
    running commands that change their project, such as `gcloud services
    enable earthengine.googleapis.com` or IAM role grants.
-   **Re-validate Before Resuming**: After the user completes authentication or
    registration, re-run `scripts/initialize_ee.py` to ensure success before
    resuming their primary workflow.

### 4. Seamless Workflow Resumption

Once initialization succeeds (verified by the `OK: Earth Engine successfully
initialized` message), automatically resume the user's primary analytical
workflow. Do not leave the user hanging.

## Service Accounts

Read [Service Accounts](references/service-accounts.md) only when the code will
run as a service account (Cloud Run, Compute Engine, GKE, or CI). It covers
attached service accounts, required IAM roles, and when key files are
acceptable. Skip it for local or notebook setup.

## References

-   [Earth Engine authentication and initialization](https://developers.google.com/earth-engine/guides/auth)
-   [Earth Engine access control (IAM roles)](https://developers.google.com/earth-engine/guides/access_control)
-   [Python installation](https://developers.google.com/earth-engine/guides/python_install)
