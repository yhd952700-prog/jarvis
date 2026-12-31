# Test infrastructure audit (gatekeeper, 2026-12-31)

Scope: what running tests still needs besides companion files.
Method: grep census over pyproject.toml, frontend/package.json and
.github/workflows at integration head, plus workflow job inventory.
Each row: present today / gap / mature OSS candidate / evidence.
Rows marked "candidate" are not installed yet; installing one is a
dependency change and must ship lock + license registry + NOTICE +
SBOM in the same batch (merge gate deps rule).

| Area | Present | Gap | Candidate (license) |
|---|---|---|---|
| Test selection | 32 fixed shards, full suite | no impact analysis | pytest-testmon (MIT) candidate |
| Lint once | Linting is its own job, not per-shard | none found | already single job |
| Parallel/cache | pytest-xdist, uv cache on lock-fed jobs, Node 24.24.0 pinned all jobs that spawn sidecar | Playwright browser re-downloaded per job | actions/cache for ms-playwright (MIT) candidate |
| Flaky governance | none | no rerun/quarantine registry | pytest-rerunfailures (MPL-2.0) candidate, quarantine-only |
| Factories/fixtures | faker present, fakeredis | no factory_boy/testcontainers/VCR | factory_boy (MIT), testcontainers (Apache-2.0), VCR.py (MIT) candidates |
| Time/random | none | no freezegun, seed discipline in conftest only | freezegun (Apache-2.0) candidate |
| Contract | schemathesis pinned in dev extra, jsonschema authority | dry-run only | already present |
| Property/fuzz | hypothesis present, ClusterFuzzLite weekly | atheris not wired | already present in part |
| Frontend unit | tsc typecheck, Playwright visual + axe in console audit | no Vitest/Testing Library, no ESLint/Prettier | vitest (MIT), eslint (MIT), prettier (MIT) candidates |
| Types | mypy/pyright mentioned, tsc wired | pyright not a blocking job | pyright (MIT) candidate |
| Security scan | Semgrep CE, Bandit, pip-audit, gitleaks, Trivy, zizmor | no Grype/Syft, no REUSE lint | syft+grype (Apache-2.0), reuse (GPL-3.0 tool, run only) candidates |
| Companion gate | merge_gate + Danger rules + pre-commit config + CODEOWNERS + branch protection (47 required checks) | Danger step not yet a CI job | danger (MIT) rules landed cluster69 |
| Load | none | no k6/Locust | k6 (AGPL-3.0, run only) / locust (MIT) candidates |
| Snapshot | none | no syrupy | syrupy (MIT) candidate |
| Coverage | coverage combine gate 80% in ci-cd | no diff-cover | diff-cover (Apache-2.0) candidate |
| Reports | artifacts per job, screenshots on failure | no JUnit/HTML aggregate | pytest-html (MPL-2.0) candidate |
| Windows/upgrade | windows-installer workflow, lifecycle E2E | real-machine acceptance still owed | already present in part |
| Secrets | first-run E2E fails honestly without key | no secrets inventory doc | inventory owed |
| Dev env | .nvmrc 24.24.0, .python-version | no devcontainer | devcontainers spec candidate |

Not swapped in this batch, with reason: installing any candidate
above changes pyproject/frontend manifests and therefore needs the
six companions regenerated in the same batch; that regeneration is
the exit line's big-batch surface, not a gatekeeper side edit.
The gate now refuses a manifest change that skips those companions,
so each candidate lands honestly or not at all.

## Second layer (Hughes: anything else missing?)

| Area | Present | Gap | Candidate (license) |
|---|---|---|---|
| Mutation testing | none | no mutmut | mutmut (BSD-3-Clause) candidate |
| Consumer contracts | schemathesis OpenAPI fuzz, jsonschema IPC | no Pact, no webhook replay/idempotency suite named | pact-python (MIT) candidate |
| API version compat | dual-engine contract workflow | no oasdiff gate | oasdiff (Apache-2.0) candidate |
| Concurrency/soak | chaos drill module, perf gates | no k6 soak, no leak soak job | k6 (AGPL-3.0 run-only), locust (MIT) candidates |
| Chaos | reliability chaos_drill | kill/network/disk/clock fault jobs not in CI | toxiproxy (MIT) candidate |
| Timezone/Unicode | tzdata locked, unicode guards | no DST/property suite named | hypothesis (MPL-2.0) present, strategies owed |
| Large files | bounded-read authorities | no oversized-input fuzz job | atheris (Apache-2.0) candidate |
| Isolation/security | guardrails, gitleaks, pip-audit, Trivy, bandit, semgrep, zizmor | no Grype, no Checkov | grype (Apache-2.0), checkov (Apache-2.0) candidates |
| Model quality | garak pinned dev, eval_report, golden gate | golden set size not gated in CI | already present in part |
| Install/update | windows installer + lifecycle E2E, signing pipeline | real-machine owed, backup/restore drill not in CI | already present in part |
| Docs | doc-lint, claim lint, docs-commands | no doctest job, no changelog gate | doctest stdlib candidate |
| Diagnostics | death_report, diagnostics modules | no diagnostic-bundle test named | owed |

Installing each candidate is a manifest change: lock + license
registry + NOTICE + SBOM same batch, enforced by the merge gate
deps rule and mirrored in dangerfile.js. This audit is the
checklist; it does not claim any candidate above is installed.
