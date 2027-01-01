"""A4-A9 回归：CI 依赖/驱动/编码/导入/secret 面（2026-12-15 FIX2）。

每条都对应 MAPPING.md 实测存在的缺陷；改回去（psycopg2、明文 URL、
旧权限引擎导入、只装 [tests]、semgrep 裸装、argv 传 key、exit 3
转绿、cp1252 崩中文）这里就红。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _load_metrics_script():
    spec = importlib.util.spec_from_file_location(
        "verify_metrics_persist", ROOT / "scripts" / "verify_metrics_persist.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- A4 psycopg 驱动统一 + DATABASE_URL 脱敏 ----

def test_a4_postgres_url_normalized_to_psycopg_v3():
    m = _load_metrics_script()
    assert m._normalize_postgres_url("postgresql://u:p@h:5432/db") == \
        "postgresql+psycopg://u:p@h:5432/db"
    assert m._normalize_postgres_url("postgres://u:p@h/db") == \
        "postgresql+psycopg://u:p@h/db"
    assert m._normalize_postgres_url("postgresql+psycopg://u:p@h/db") == \
        "postgresql+psycopg://u:p@h/db"
    assert m._is_postgres_url("postgresql+psycopg://u:p@h/db")


def test_a4_database_url_redacted():
    m = _load_metrics_script()
    redacted = m._redact_database_url(
        "postgresql://alice:s3cret@db.example.com:5432/metrics?password=s3cret"
    )
    assert "s3cret" not in redacted and "alice" not in redacted
    assert "db.example.com:5432/metrics" in redacted


def test_a4_workflow_no_psycopg2_no_plaintext_url():
    yml = _read(".github/workflows/verify_metrics_persist.yml")
    assert "pip install sqlalchemy psycopg2" not in yml and "import psycopg2" not in yml
    assert "uv sync --frozen" in yml and "--extra postgres" in yml
    assert "GITHUB_ENV" not in yml
    assert 'print(f"DATABASE_URL={db}")' not in yml
    script = _read("scripts/verify_metrics_persist.py")
    assert 'print(f"DATABASE_URL={DATABASE_URL}")' not in script
    assert '"psycopg[binary]>=3.2,<4.0"' in _read("pyproject.toml")


# ---- A5 Windows 编码安全降级 ----

class _FakeStream:
    def __init__(self, encoding: str, tty: bool):
        self.encoding = encoding
        self.errors = "strict"
        self._tty = tty

    def isatty(self):
        return self._tty

    def reconfigure(self, encoding=None, errors=None):
        if encoding:
            self.encoding = encoding
        if errors:
            self.errors = errors


def test_a5_cp1252_console_switches_to_utf8(monkeypatch):
    from src.common import stdio

    out, err = _FakeStream("cp1252", tty=True), _FakeStream("cp1252", tty=True)
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    stdio.ensure_utf8_streams()
    assert out.encoding == "utf-8" and err.encoding == "utf-8"
    "中文".encode(out.encoding)  # 不崩


def test_a5_cp936_console_kept(monkeypatch):
    from src.common import stdio

    out = _FakeStream("cp936", tty=True)
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", _FakeStream("cp936", tty=True))
    stdio.ensure_utf8_streams()
    assert out.encoding == "cp936"  # 中文控制台本来正常，不强切


def test_a5_redirected_stream_utf8_and_never_raises(monkeypatch):
    from src.common import stdio

    out = _FakeStream("cp936", tty=False)
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", None)
    stdio.ensure_utf8_streams()
    assert out.encoding == "utf-8"


def test_a5_cp1252_subprocess_prints_chinese():
    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    proc = subprocess.run(
        [sys.executable, "-c",
         "from src.common.stdio import ensure_utf8_streams; "
         "ensure_utf8_streams(); print('中文输出不崩')"],
        cwd=ROOT, env=env, capture_output=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert "中文输出不崩" in proc.stdout.decode("utf-8")


def test_a5_entries_wired():
    for rel in ("src/gateway/__main__.py", "src/desktop/__main__.py",
                "src/cli/__init__.py", "scripts/acceptance/account_tree_e2e.py",
                # multiuser workflow 的两个 CI 入口（run 50775834186：
                # 入口没接助手，cp1252 首个中文检查名即崩）
                "scripts/acceptance/run_multiuser_acceptance.py",
                "scripts/acceptance/readable_export_e2e.py"):
        assert "ensure_utf8_streams()" in _read(rel), rel
    # logging_config 旧调用点不变（re-export）
    from src.logging_config import ensure_utf8_streams as via_logging
    from src.common.stdio import ensure_utf8_streams as direct
    assert via_logging is direct


# ---- A6 旧权限引擎已删（B-05）----

def test_a6_ci_imports_are_real_exports():
    import importlib

    import pytest


    for mod in ("src.security.rbac", "src.security.abac",
                "src.security.authorization"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(mod)
    ci = _read(".github/workflows/ci.yml")
    assert "security.rbac" not in ci
    assert "security.abac" not in ci
    assert "from src.security import VaultTransitCrypto" in ci


# ---- A7 alembic [tests,migrations] ----

def test_a7_main_test_job_installs_migrations():
    ci = _read(".github/workflows/ci.yml")
    # 锁版安装面单一权威 scripts/ci/bootstrap-test-env.sh（内含
    # uv sync --frozen + tests/migrations extras，不再浮动 pip）；
    # 主 test job 必须走它，脚本本身必须真装 migrations。
    assert "bash scripts/ci/bootstrap-test-env.sh" in ci
    bootstrap = _read("scripts/ci/bootstrap-test-env.sh")
    assert "uv sync --frozen --no-dev --extra tests --extra migrations" \
        in bootstrap


def test_a7_full_suite_workflows_install_migrations():
    # q 批：凡真跑全量 pytest 的 workflow 都必须装 [migrations]，
    # 否则 alembic 迁移/startup_migration 用例只会诚实 skip 而非真跑
    # （requirements.txt 是默认依赖产物、不含 alembic）。
    # ci-cd.yml test job 跑全量 tests/（security job 只跑 -m security，
    # 不在此列）；release-readiness.yml --full 真跑全量套件，两 job
    # 同一安装面。
    cicd = _read(".github/workflows/ci-cd.yml")
    assert "bash scripts/ci/bootstrap-test-env.sh" in cicd
    bootstrap = _read("scripts/ci/bootstrap-test-env.sh")
    assert "--extra tests --extra migrations" in bootstrap
    readiness = _read(".github/workflows/release-readiness.yml")
    assert readiness.count(
        "bash scripts/ci/bootstrap-test-env.sh"
    ) == 2


# ---- A8 semgrep 钉版 + 规则改名，不降级 ----

def test_a8_semgrep_pinned_and_blocking():
    ci = _read(".github/workflows/ci.yml")
    # Scorecard PinnedDependencies: semgrep+mcp 钉版在 hashed 文件里，
    # CI 以 --require-hashes 安装，不再裸 pip install 钉版串。
    assert "--require-hashes -r packaging/ci-semgrep-requirements.txt" in ci
    hashed = _read("packaging/ci-semgrep-requirements.txt")
    assert "semgrep==1.183.0" in hashed and "mcp==1.29.0" in hashed
    assert "--error" in ci  # blocking 不降级
    rules = _read(".semgrep/jarvis.yml")
    assert "id: liuhao-" not in rules and rules.count("id: jarvis-") == 5
    assert "liuhao.yml" not in _read(".semgrep/README-LICENSE-NOTE.md")


# ---- A9 E2E key 外部 Secret ----

def test_a9_e2e_key_external_secret_env_only_no_fake_green():
    yml = _read(".github/workflows/first-run-e2e.yml")
    assert "secrets.JARVIS_E2E_API_KEY" in yml
    assert '--api-key "$JARVIS_E2E_API_KEY"' not in yml  # 不进 argv
    assert "::warning::NOT VERIFIED" not in yml  # exit 3 不转绿
    assert 'exit "$code"' in yml


# ---- A10 CI 锁版安装：不许浮动装最新 ----

def test_a10_workflows_install_locked_not_floating():
    """项目依赖一律 uv sync --frozen（uv.lock=发行版）；不在 lock 的工具
    必须钉版。裸 `pip install <name>` / `--upgrade pip` / `npx playwright`
    浮动装最新，改回去这里就红。"""
    import re

    wf_dir = ROOT / ".github" / "workflows"
    problems = []
    for wf in sorted(wf_dir.glob("*.yml")):
        for lineno, raw in enumerate(
            wf.read_text(encoding="utf-8").splitlines(), 1
        ):
            line = raw.strip()
            if line.startswith("#"):
                continue
            if "--upgrade pip" in line or "npx playwright" in line:
                problems.append(f"{wf.name}:{lineno}: {line}")
            # pip install 后每个包参数必须带 == 钉版（-r/-e/--flag 除外；
            # -e . 项目安装已由 uv sync 取代，出现即浮动面回归）。
            m = re.search(r"\bpip install\b(.*)$", line)
            if m and "uv pip install" not in line:
                args = m.group(1).split()
                # Scorecard PinnedDependencies: --require-hashes -r <hashed
                # file> 是钉版+哈希面（文件内逐包 ==+--hash，守卫在
                # test_scorecard_governance），不算浮动。
                if "--require-hashes" in args and "-r" in args:
                    pass
                else:
                    pkgs = [a.strip('"\'') for a in args if not a.startswith("-")]
                    if any("==" not in pkg for pkg in pkgs) or "-e" in args:
                        problems.append(f"{wf.name}:{lineno}: {line}")
            if re.search(r"\buv sync\b", line) and "--frozen" not in line:
                problems.append(f"{wf.name}:{lineno}: {line}")
            if "uv tool run" in line and "==" not in line:
                problems.append(f"{wf.name}:{lineno}: {line}")
    assert problems == [], "floating installs in CI:\n" + "\n".join(problems)
