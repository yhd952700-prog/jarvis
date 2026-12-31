    - **Full Report**: See [verification_report.md](file:///{artifact_dir}/verification_report.md) for full details, verification results, and file-by-file rationale.
    ````

## Playbooks, Knowledge Guides, & Helper Scripts

All bundled markdown references and helper scripts live relative to this
`SKILL.md` (when executing helper scripts from inside the iOS project root,
resolve `scripts/...` against the directory containing `SKILL.md`):

-   **Task Playbooks**:
    -   [iOS deep link integration playbook](references/task_deeplink_integration.md)
    -   [iOS conversion tracking playbook](references/task_conversion_tracking.md)
-   **Conversion Tracking Knowledge Guides**:
    -   [iOS GA4F SDK first-time setup guide](references/knowledge_ios_setup.md)
    -   [iOS GA4F SDK update and migration guide](references/knowledge_ios_sdk_update.md)
    -   [iOS online sales and ecommerce events guide](references/knowledge_ios_ecommerce.md)
    -   [iOS screen view logging guide](references/knowledge_ios_screen_views.md)
-   **Helper Scripts**:
    -   [iOS project discovery, local AASA fetcher, and `--conversion_tracking` / `--sdk_management` inspector](scripts/discover_and_validate.sh)
    -   [Local AASA path and query rule matcher](scripts/aasa_path_matcher.py)
    -   [iOS Simulator URL and `--conversion_tracking` log verifier](scripts/verify_on_simulator.sh)
