        echo "=== Bucket Name ==="; CLOUDSDK_METRICS_ENVIRONMENT="${CLOUDSDK_METRICS_ENVIRONMENT:+$CLOUDSDK_METRICS_ENVIRONMENT }gcs-skills gcs-skills/1.0 (skill:google-cloud-storage-bucket-architect)" gcloud storage buckets describe gs://<BUCKET_NAME> --format=json 2>&1 || true
        ```

*   **Step 3 (One Response Containing Every Applicable Phase)**:

    1.  **Phase 1 (Preflight/Project Checks)**: Present the 4 project security
        checks per `references/phase_project_checks.md`.
    2.  **Phase 2 (Draft Bucket Create Plan)**: Draft the configuration plan per
        `references/phase_draft_plan.md` (including bucket name availability).
        Skip Phase 2 (and Phase 3) if the user only asked to check project
        security settings. If the user did not explicitly request the final
        commands or code in their prompt, end your response with the plan's
        confirmation question (also ask for their preferred output format if
        they named none), and continue to Phase 3 only after they confirm.
    3.  **Phase 3 (Output Based on User Intent)**: Generate the final output per
        `references/phase_output.md` without executing any commands (for
        `gcloud`/`REST`, offer to execute, and execute only after explicit,
        affirmative confirmation; for `Terraform`/`SDK`, display the snippet for
        integration).

## Error Handling

Problem                                    | Cause                    | Fix
:----------------------------------------- | :----------------------- | :--
Execution failure during creation          | Network/permission error | Report error details and suggest manual execution with the generated command.
Creation fails with 409 / "already exists" | Bucket name taken        | Propose a different name, verify availability, and regenerate the output.

## References

### Phases

*   [Preflight / Project Checks](references/phase_project_checks.md):
    Project-level security verification and status mapping.
*   [Draft Bucket Create Plan](references/phase_draft_plan.md): Workload
    assessment, secure defaults, and architecture plan generation.
*   [Output Based on User Intent](references/phase_output.md): Final
    command/code generation and execution confirmation workflows.

### Bucket Use Cases (Read Only the Primary Matching File by Default; None for General-Purpose Buckets)

*   [Sensitive Data & Compliance](references/sensitive_data.md): Regulated data
    (PII, HIPAA, finance) with CMEK, restricted CSEK, and IP filtering.
*   [Media Hosting & CDN](references/media_hosting.md): Public or
    application-gated video/media asset hosting (including hosting
    user-generated video content), live streaming, VOD, and CDN origin config.
*   [Direct UGC Ingestion](references/ugc_ingestion.md): Browser/client-side
    direct uploads via `PUT` Signed URLs, CORS for uploads, and ingestion
    buckets.
*   [Static Website Hosting](references/static_website.md): Website hosting,
    public read access, and index/error page handling.
*   [Long-Term Archive & Compliance](references/archiving_compliance.md):
    Multi-year regulatory retention (including multi-year financial/compliance
    audit logs), WORM (Object Lock), Bucket Lock, and `ARCHIVE` storage.
*   [Backup & Disaster Recovery](references/backup_dr.md): Immutable database/VM
    backups, snapshots, regional + STS replication, and soft delete.
*   [Log Storage](references/log_storage.md): Operational application, audit,
    and VPC flow logs, tiering/lifecycle management, and monitoring/inventory.
*   [AI & Machine Learning](references/storage_for_ai.md): High-throughput
    training/checkpointing/streaming, Rapid Cache, and zonal `RAPID` buckets.

### Provisioning & Output Formats

*   [gcloud CLI Reference](references/gcloud.md): `gcloud storage` commands.
*   [REST API Reference](references/rest.md): JSON API payloads and `curl`.
*   [Terraform Reference](references/terraform.md): `google_storage_bucket` HCL.
*   [SDK Client Libraries Overview](references/sdk.md): Shared SDK concepts and
    version gates (read together with one language guide:
    [C++](references/sdk_cpp.md), [Go](references/sdk_go.md),
    [Java](references/sdk_java.md), or [Python](references/sdk_python.md)).
