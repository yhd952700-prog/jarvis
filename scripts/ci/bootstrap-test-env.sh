#!/usr/bin/env bash
# Unified CI/local test-environment bootstrap (single authority).
# Authority doc: docs/testing/CI-TEST-ENVIRONMENT.md
#
# Installs the locked test environment exactly as the 32-shard jobs do and
# smoke-checks the imports collection depends on. Extra uv extras may be
# appended by the caller, e.g.:  bootstrap-test-env.sh --extra google
# Never export a temporary PYTHONPATH here: package resolution is declared
# once in pyproject.toml ([tool.pytest.ini_options] pythonpath) plus the
# explicit plugins/*/__init__.py package declarations.
set -euo pipefail
cd "$(dirname "$0")/../.."

command -v uv >/dev/null 2>&1 || { echo "::error::uv not found (CI pins uv 0.13.13 via astral-sh/setup-uv)"; exit 2; }
python3 -c 'import sys; assert sys.version_info[:2] == (3, 12), sys.version' \
  || { echo "::error::Python 3.12 required (.python-version), got: $(python3 --version)"; exit 2; }

uv sync --frozen --no-dev --extra tests --extra migrations "$@"

# Import smoke: the exact names collection needs. plugins.regex is the
# historical ModuleNotFoundError (route F audit 2026-12-31); run from the
# repo root with the venv interpreter and no PYTHONPATH crutch.
.venv/bin/python -c "import plugins.regex.regex_plugin; import pytest; print('bootstrap import smoke OK, pytest', pytest.__version__)"
echo "bootstrap-test-env: OK (.venv ready; add \$PWD/.venv/bin to PATH in CI)"
