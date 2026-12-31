# CI Test Environment (single authority)

Date: 2026-12-31. Sources: ROUTE-C / ROUTE-F CI audits (jarvis-2.0-programme).
This file is the one place that states how the test environment is built;
workflows must not invent their own install combinations for the shard jobs.

## Bootstrap

```bash
bash scripts/ci/bootstrap-test-env.sh            # shard jobs (ci / release-readiness)
bash scripts/ci/bootstrap-test-env.sh --extra google   # ci-cd shard job
```

The script runs `uv sync --frozen --no-dev --extra tests --extra migrations`
(plus caller extras), requires Python 3.12 (`.python-version`) and uv
(CI pins uv 0.13.13, Node 24.24.0 via `.nvmrc`/setup-node), then smoke-imports
`plugins.regex.regex_plugin` and `pytest` with the venv interpreter.
CI shard jobs call this script and then add `.venv/bin` to `GITHUB_PATH`.

## Package declaration: plugins (no temporary PYTHONPATH)

Root cause (route F): `plugins/` sits at the repo root, its subdirectories
had no `__init__.py`, `pyproject.toml` setuptools discovery only covers
`src/`, and pytest had no `pythonpath` — so `import plugins.regex...`
worked only by cwd/rootdir accident and failed on clean runners
(`ModuleNotFoundError: plugins.regex` during collection).

Single-authority fix, all three parts required:

1. Every `plugins/<name>/` carries an explicit `__init__.py`
   (regular subpackage, not a namespace accident).
2. `pyproject.toml` `[tool.pytest.ini_options]` declares
   `pythonpath = ["."]` — the only place test import roots are declared.
3. Workflows and scripts must never set a temporary `PYTHONPATH` to mask
   a missing declaration (guarded by `tests/test_ci_test_env_contract.py`).

3b. `src/plugins/__init__.py` extends its `__path__` with the repo-root
   `plugins/` directory: `tests/conftest.py` puts `src/` first, so bare
   `import plugins` binds `src/plugins` and `plugins.regex` was the exact
   collection `ModuleNotFoundError` (reproduced locally 2026-12-31 before
   this bridge, import OK after). Declaration in the package itself,
   not an environment crutch.

Known collision, deliberately not renamed here: `src/plugins/` (sandbox)
vs root `plugins/` (chat plugins). Production code loads the root package
under the alias `jarvis_chat_plugins` (`src/ai/tools/plugin_tools.py`);
tests that need the root package pin the repo root first
(`tests/test_all_plugins.py`). Renaming either tree is a separate ruling.

## Collection gate (zero errors)

`python scripts/verify_test_collection.py` (shard 0, before unit tests):
full `pytest --collect-only` must end with 0 collection errors and at
least `MIN_TESTS` collected. A collection ImportError aborts the whole
tree, so "subset green" is never evidence. `scripts/ci_pytest_shard.py`
independently refuses to shard an unreconciled/partial collection.

## 32-shard timeout arithmetic

Constants live once in `scripts/ci_pytest_shard.py`
(`COLLECT_TIMEOUT_S`, `SHARD_RUN_TIMEOUT_S`, `JOB_OVERHEAD_BUDGET_S`,
`JOB_TIMEOUT_MINUTES`) and the guard test checks every shard workflow
against them:

| Budget | Seconds | Minutes |
| --- | ---: | ---: |
| Full collection cap | 900 | 15 |
| Shard run cap | 3000 | 50 |
| Setup/deps/go-build overhead budget | 900 | 15 |
| **Job `timeout-minutes` (ci / ci-cd / release-readiness shard jobs)** | **4800** | **80** |

15 + 50 + 15 = 80. At 60 the runner cancelled heavy shards before the
shard script's own rc=124 verdict could fire (cluster46). Raising a cap
without raising the job timeout (or vice versa) fails the guard test.
Shard 0 additionally runs collection verification, gate-contract and
flake8 steps inside the same job budget; if those grow, raise the
overhead budget and job timeout together, in this table first.

## Services and honest NOT_VERIFIED

Shard jobs start real redis + etcd service containers (health-checked);
gate-check/verify_metrics use postgres. fakeredis (+lupa, from the
`tests` extra) covers Lua semantics. Qdrant has no service container —
its surface is substitute/mock only and must be reported NOT_VERIFIED
as a real-service integration, never as passed. Real model APIs and
production databases must never be touched by unit tests. Signing /
first-run / mirror surfaces need controlled credentials; missing
credentials are NOT_VERIFIED, not green.

## Bans

No deleting/skipping tests, no weakened assertions, no
`continue-on-error` / `|| true`, no mock presented as integration,
no undeclared `pip install`, no temporary `PYTHONPATH`.
