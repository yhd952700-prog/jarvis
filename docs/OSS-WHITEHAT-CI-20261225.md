# Whitehat suitable-47 CI batch 2026-12-25

Baseline integration/jarvis-2.0 `3b7cd9b23`. Scope: the CI items of the
whitehat suitable-47 list (2026-12-23 audit) that had not yet landed.
All four items integrated as dev/CI only, non-blocking first; nothing
ships in the product or the installer, no UI / fixed-name / staging /
releases/latest / enterprise surface touched, ci-cd not triggered.
Guard: `tests/test_whitehat_ci_guard.py`.

## 1. Dependabot hosted config — integrated

`.github/dependabot.yml`, directories verified against the tree:
pip `/`, github-actions `/`, npm `/frontend`, `/sidecar`,
`/sdk/javascript/jarvis-sdk`, gomod `/go-engine`, `/sdk/go/jarvis`,
cargo `/sdk/rust/jarvis-sdk`. Weekly, minor/patch grouped into one PR
per directory, open-PR limits 5 (pip, actions) / 3 (rest) so grouped
PRs cannot flood the 12-shard CI.
Notes: `sidecar/package.json` has zero third-party dependencies today
(entry kept so a future dependency is covered from day one; no PRs
while empty). Both Go modules are pure stdlib today (no require
lines), so gomod entries are dormant until a dependency lands.
`sdk/rust/jarvis-sdk` has no committed `Cargo.lock`; Dependabot
resolves from the manifest.

## 2. OpenSSF Scorecard — integrated, non-blocking

`.github/workflows/scorecard.yml`: weekly + manual + push to main,
job `continue-on-error`, SARIF uploaded to code scanning only,
`publish_results: false` (no OSSF public API publish, no id-token
permission). Actions SHA-pinned: actions/checkout v7.0.1
`3d3c42e5…`, ossf/scorecard-action v2.6.0 `23f22cd4…`,
github/codeql-action/upload-sarif v4.39.7 `536ab0cf…` (SHAs verified
via `gh api`, annotated tags dereferenced, 2026-12-25). The score is
a heuristic baseline for triage, never a merge gate by itself.
Registered in oss-registry.yaml, shipped=false.

## 3. govulncheck + cargo-audit + cargo-check — integrated, non-blocking

`.github/workflows/supply-chain-audit.yml`: weekly + manual + PRs
touching Go/Rust paths, all jobs `continue-on-error`.
cargo-check (added 2026-12-25) runs `cargo check --all-targets` on
`sdk/rust/jarvis-sdk` with the runner-preinstalled toolchain: the Rust
SDK previously had audit coverage but nothing in CI ever compiled it,
so a Dependabot major bump breaking the build would land unseen.
Baseline first — promote to blocking only after a green run is proven.
The SDK's reqwest TLS backend is pinned explicitly to `native-tls` in
Cargo.toml (reqwest 0.13 flipped default-tls to rustls; relying on
defaults would silently switch backends on upgrade), locked by
`tests/test_whitehat_ci_guard.py`.
govulncheck v1.1.4 (`go install …@v1.1.4`) over `go-engine` and
`sdk/go/jarvis`; both modules verified pure stdlib at baseline, so
today it audits stdlib/toolchain vulnerabilities and catches the
first real dependency the moment it lands.
cargo-audit 0.21.0 via taiki-e/install-action v2.91.8
`f3a5dec8…`; no `Cargo.lock` is committed, so the job runs
`cargo generate-lockfile` first and audits the resolved set
(reqwest/serde/tokio/… surface in Cargo.toml). Committing a lockfile
for reproducible audits remains an owner decision, not taken here.
Complements trivy/pip-audit, which do not cover the Go/Rust surfaces.
Registered shipped=false.

## 4. CodeQL — integrated, non-blocking, terms verified

`.github/workflows/codeql.yml`: python + javascript-typescript,
build-mode none, weekly + manual + push to main, `continue-on-error`,
SARIF only. Terms: `yhd952700-prog/jarvis` verified public via
`gh api` 2026-12-25 (private=false, visibility=public), so code
scanning runs under GitHub's public-repo terms; if the repo ever
goes private this workflow must be re-reviewed against the CodeQL
CLI licence before it keeps running. Dedup: semgrep (architecture
gate) and bandit in ci.yml stay the blocking SAST layer; CodeQL adds
interprocedural taint queries neither covers. Baseline findings get
triaged before anyone considers a gate; overlap during the baseline
period is accepted. Actions SHA-pinned (checkout v7.0.1,
codeql-action v4.39.7 `536ab0cf…`). Registered shipped=false.

## Honest limits

- None of the three workflows has run on GitHub yet; first real runs
  happen after merge (schedule/manual/main push). YAML validity,
  pin format, permissions and registry entries are guard-tested
  locally; CI behaviour (SARIF upload acceptance, CodeQL database
  build on this tree size, scorecard checks) is unverified until
  then.
- Dependabot takes effect only once the config is on the default
  branch; grouped PR volume is unmeasured until the first cycle.
- zizmor's pre-existing unpinned-uses baseline (115) is untouched;
  this batch adds zero unpinned actions.
