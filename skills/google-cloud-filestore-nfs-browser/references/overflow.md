  --path=/backup/database_dump.tar.gz
```

## Context Window & LLM Safety Rules

1.  **Strictly Read-Only Guarantee**: This skill is strictly read-only. It
    provides no write, edit, delete, or truncate capabilities.
2.  **Never Dump Entire Large Files**: Always request a slice (`--lines`), head
    (`--head 50`), or tail (`--tail 50`) and explicitly explain that chunked
    reading protects the LLM context window against token overflow and client
    timeouts.
3.  **Handle Pagination**: Tree listings are capped at 100 entries per response.
    When truncated, the tool outputs a clear `[TRUNCATED]` notice so the agent
    can target specific subpaths.
4.  **Binary Protection**: Non-text files (e.g. `.tar.gz`, `.iso`, `.so`,
    compiled binaries) are detected via null-byte and magic-byte inspection; raw
    binary output is suppressed and metadata is displayed instead to prevent
    context corruption with non-printable characters.
5.  See
    [references/token-safety-guardrails.md](references/token-safety-guardrails.md)
    for full token guardrail details.

## Expected Errors & Recovery Strategies

| Error Type /        | Root Cause         | Recovery Strategy                           |
: Symptom             :                    :                                             :
| :------------------ | :----------------- | :------------------------------------------ |
| `FileNotFoundError: | Path does not      | Run `tree --path=/ --depth=2` to discover   |
: File not found`     : exist on the NFS   : valid directory hierarchies.                :
:                     : export.            :                                             :
| `PermissionError:   | Share POSIX        | Use `stat --path={path}` to inspect UID/GID |
: Permission denied`  : permissions        : and mode bits; request share admin adjust   :
:                     : restrict read      : permissions.                                :
:                     : access.            :                                             :
| `HTTPException: 403 | Path parameter     | Use clean paths (e.g. `/logs/app.log`)      |
: Access denied\:     : contains `../` or  : anchored to the NFS mount root.             :
: path traversal`     : a symlink          :                                             :
:                     : attempting escape  :                                             :
:                     : outside mount      :                                             :
:                     : point.             :                                             :
| `Jump Host          | VM is stopped or   | Verify VM status with `gcloud compute       |
: connection timed    : IAP firewall rule  : instances list` and verify firewall rules   :
: out / SSH failed`   : (`tcp\:22` from    : allow `tcp\:22` from the specific IAP       :
:                     : `35.235.240.0/20`) : netblock `35.235.240.0/20` (e.g., `gcloud   :
:                     : is missing.        : compute firewall-rules list                 :
:                     :                    : --filter="sourceRanges\:35.235.240.0/20"`). :
| `Bridge 404 /       | Cloud Run bridge   | Deploy bridge using                         |
: connection error`   : not deployed or    : `scripts/deploy_bridge.sh` or fall back to  :
:                     : URL invalid.       : GCE IAP Jump Host via `--jump-host`.        :

## Reference Directory

For progressive disclosure of deeper topics, consult the `references/`
directory:

-   [Usage Attribution](references/attribution.md)
-   [Multi-Engine Architecture & Execution Flow](references/architecture.md)
-   [Serverless NFS Bridge Setup Guide](references/nfs-bridge-setup.md)
-   [GCE Jump Host IAP SSH Guide](references/iap-jump-host.md)
-   [Token Safety & Context Guardrails](references/token-safety-guardrails.md)
-   [Troubleshooting & Common Errors](references/troubleshooting.md)

## Bundled Scripts & Components

The skill package bundles the following scripts and service components:

-   `scripts/nfs_browser.py`: Main CLI entrypoint for browsing, searching,
    reading, and stating NFS exports.
-   `scripts/formatters.py`: Output formatters for human-readable terminal
    rendering and token-safe summaries.
-   `scripts/jump_host_engine.py`: Remote SSH jump host execution engine via
    Google Cloud IAP tunnel.
-   `scripts/nfs_browser_test.py`: Comprehensive unit test suite covering
    formatters, HTTP bridge, and SSH jump host engines.
-   `scripts/deploy_bridge.sh`: Automated Cloud Run deployment script for the
    Serverless NFS Bridge.
-   `scripts/bridge_server/main.py`: FastAPI Cloud Run server implementation for
    direct NFS mounts.
-   `scripts/bridge_server/Dockerfile`: Container definition for packaging the
    Serverless NFS Bridge.
-   `scripts/bridge_server/requirements.txt`: Python dependencies for the Cloud
    Run bridge service.
