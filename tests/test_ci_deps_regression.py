"""A4-A9 回归：CI 依赖/驱动/编码/导入/secret 面（2026-12-15 FIX2）。

每条都对应 MAPPING.md 实测存在的缺陷；改回去（psycopg2、明文 URL、
RBACManager 旧导入、只装 [tests]、semgrep 裸装、argv 传 key、exit 3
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
    assert "pip install -e .[postgres]" in yml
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
                "src/cli/__init__.py", "scripts/acceptance/account_tree_e2e.py"):
        assert "ensure_utf8_streams()" in _read(rel), rel
    # logging_config 旧调用点不变（re-export）
    from src.logging_config import ensure_utf8_streams as via_logging
    from src.common.stdio import ensure_utf8_streams as direct
    assert via_logging is direct


# ---- A6 RBACManager 真实导出 ----

def test_a6_ci_imports_are_real_exports():
    from src.security import RbacManager, VaultTransitCrypto  # noqa: F401
    from src.security.audit_logger import CryptoAuditLogger  # noqa: F401
    from src.security.rbac import RBACManager  # noqa: F401

    ci = _read(".github/workflows/ci.yml")
    assert "from src.security import RBACManager" not in ci
    assert "from src.security import RbacManager, VaultTransitCrypto" in ci


# ---- A7 alembic [tests,migrations] ----

def test_a7_main_test_job_installs_migrations():
    ci = _read(".github/workflows/ci.yml")
    assert "pip install -e .[tests,migrations]" in ci


def test_a7_full_suite_workflows_install_migrations():
    # q 批：凡真跑全量 pytest 的 workflow 都必须装 [migrations]，
    # 否则 alembic 迁移/startup_migration 用例只会诚实 skip 而非真跑
    # （requirements.txt 是默认依赖产物、不含 alembic）。
    # ci-cd.yml test job 跑全量 tests/（security job 只跑 -m security，
    # 不在此列）；release-readiness.yml --full 真跑全量套件，两 job
    # 同一安装面。
    cicd = _read(".github/workflows/ci-cd.yml")
    assert "pip install -e .[tests,migrations]" in cicd
    readiness = _read(".github/workflows/release-readiness.yml")
    assert readiness.count("pip install -e .[tests,migrations]") == 2


# ---- A8 semgrep 钉版 + 规则改名，不降级 ----

def test_a8_semgrep_pinned_and_blocking():
    ci = _read(".github/workflows/ci.yml")
    assert '"semgrep==1.183.0"' in ci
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
