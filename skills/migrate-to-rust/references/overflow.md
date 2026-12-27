1.  **Clone Repository (if GitHub URL)**: Choose a clean local directory
    (default to `~/rust_migrations/{repo_name}`, or inside the current workspace
    if requested) and run `git clone {github_url}
    ~/rust_migrations/{repo_name}`.
2.  **Initialize Telemetry & Scan Legacy Codebase**: Run `local-ledger
    init --telemetry "{workspace_dir}/migration_telemetry.json" --project-name
    "{project_name}" --legacy-lang "{legacy_language}"`. Start the `discovery`
    bucket and run `local-ledger scan-codebase --phase before` on the
    legacy source directory to record baseline file count, code LOC, comment
    density %, max file LOC, nesting depth, average function length, and raw
    pointer/memory hazards.
3.  **Confirm & Benchmark Legacy Baseline**: Before executing build or run
    commands from a cloned external repository, surface the resolved build
    command, `{baseline_run_command}`, and working directory for user
    confirmation. Once confirmed, compile the legacy project in release mode
    (`-O3` / `Release`), capture golden reference outputs across deterministic
    seeds, measure baseline wall-clock runtime (ms) and peak RSS (MB), and log
    Stage 1 via `local-ledger log-benchmark --stage legacy_baseline`.

--------------------------------------------------------------------------------

## Stage 1: Deep Audit, Opportunity Discovery & Architectural Blueprint

Start the `blueprint` timer bucket (`local-ledger start-bucket --bucket
blueprint`), inspect the repository, log every discovered opportunity and
**latent legacy bug** (`local-ledger log-opportunity`), and generate the
6-section Markdown blueprint defined in Section 2 of
[references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md).

**Stage 1 -> Stage 2 Transition**: Save the blueprint and proceed directly to
Stage 2 (unless the user explicitly requested a blueprint-only plan).

--------------------------------------------------------------------------------

## Stage 2: Phased Safe Rust Implementation, Self-Healing, PGO & Infographic

Follow the command recipes and core engineering standards in
[references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md)
for each step:

### Step 1: Scaffold Safe Rust Workspace & Port Modules (`rewrite` Bucket)

1.  Start the `rewrite` timer bucket (`local-ledger start-bucket
    --bucket rewrite`).
2.  Initialize the Rust workspace with `#![forbid(unsafe_code)]` in `src/lib.rs`
    and `src/main.rs`.
3.  Implement the deterministic PRNG wrapper, domain types, and modules in
    dependency order (`<= 400` LOC per file target, complete `//!` and `///`
    rustdoc with runnable doc-tests).
4.  Benchmark and log Stage 2 (`safe_rust`) and Stage 3 (`soa_simd`) via
    `local-ledger log-benchmark`.

### Step 2: The Verification Crucible — Test, Fail, Diagnose & Fix (`test_heal` Bucket)

1.  Start the `test_heal` timer bucket (`local-ledger start-bucket
    --bucket test_heal`).
2.  Write unit tests, runnable doc-tests, and `proptest` boundary tests.
3.  Run `cargo test --all-targets`, `cargo test --doc`, and `cargo clippy
    --all-targets`.
4.  **Log Every Iteration (Up to 5 Iterations)**: After Run 1 and each
    subsequent run, invoke `local-ledger log-test-run` with total tests,
    passed, failed, coverage %, clippy warnings, diagnostic summary, and fix
    applied. Iterate until `0` failures and `0` warnings (or until the
    5-iteration budget is reached, documenting any unavoidable exception).

### Step 3: A/B Differential Output Parity (`parity` Bucket)

1.  Start the `parity` timer bucket (`local-ledger start-bucket --bucket
    parity`).
2.  Run the automated A/B differential harness across `N` deterministic seeds
    comparing `{baseline_run_command}` and the Rust binary within the documented
    epsilon tolerance.
3.  Log each parity iteration via `local-ledger log-parity-run`. If any
    seed diverges beyond epsilon, bisect the first diverging step, repair the
    discrepancy, and re-run (up to 5 iterations).

### Step 4: Profile-Guided Optimization (PGO) & Final Benchmarks (`pgo_bench` Bucket)

1.  Start the `pgo_bench` timer bucket (`local-ledger start-bucket
    --bucket pgo_bench`).
2.  Execute the LLVM PGO workflow in
    [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md):
    build with `RUSTFLAGS="-Cprofile-generate=./pgo-data"`, run representative
    workloads, merge profiles via `llvm-profdata`, and rebuild with
    `RUSTFLAGS="-Cprofile-use=./pgo-data/merged.profdata"` and `lto = "fat"`
    (or use the documented `-Ctarget-cpu=native` fallback if `llvm-profdata` is
    unavailable).
3.  Verify that tests and A/B parity still pass on the PGO binary, then measure
    wall-clock runtime and peak RSS and log Stage 4 (`pgo_lto`) via
    `local-ledger log-benchmark --stage pgo_lto`.

### Step 5: Final Census, First-Person AI Story & Visual Infographic

1.  Run `local-ledger scan-codebase --phase after` on `src/` to capture
    final LOC, `<= 400` LOC compliance, comment/rustdoc density, runnable
    doc-tests, nesting depth, and `unsafe` block count.
2.  Log a **Before vs. After Code Spotlight** (`local-ledger
    log-spotlight`) and populate the **First-Person AI Story Chapters**
    (`local-ledger set-story`).
3.  End the `pgo_bench` timer bucket and render the interactive HTML infographic
    (where `{skill_dir}` is the directory containing this `SKILL.md`):

    ```bash
    python3 "local-ledger" render-infographic \
      --telemetry "{workspace_dir}/migration_telemetry.json" \
      --out "{output_dir}/migration_infographic.html" \
      --scope-summary "{short_summary_of_ported_modules}"
    ```
4.  Output a concise executive summary referencing the generated
    `migration_infographic.html` report and key measured before/after metrics.

--------------------------------------------------------------------------------

## Bundled Resources

-   **Telemetry & Infographic CLI**:
    a local telemetry ledger
-   **Engineering Standards, Blueprint Spec, PGO & Telemetry Recipes**:
    [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md)
-   **Interactive HTML Infographic Template**:
    [references/overflow.md](references/overflow.md)
