"""kernel foundation 包 — 干净环境 import 回归测试（Round 51）。

背景：``Jarvis-O/packages/kernel/config.py`` 曾在模块顶层实例化 ``Settings()``，
三个必填 ``JRX_*`` 环境变量缺失时 import 即崩。而 ``tests/test_jarvis_packages_facade.py``
用 ``os.environ.setdefault`` 注入这些变量，把这个故障"遮住"了（测试全绿，但全新
checkout 真实环境 import 必失败）。

修复后 ``config.py`` 改为惰性单例 ``get_settings()``（import 无副作用，首次访问
才验证）。本测试在 subprocess 里剥掉所有 ``JRX_*`` 与旧名 ``LHX_*`` 变量，
锁住这几个语义：
1. 干净环境 import 必须成功（import 期无副作用）；
2. 首次访问 settings 仍会因缺配置而 fail-fast（ValidationError，不静默降级）；
3. 只配旧名 ``LHX_*`` 时仍能读到配置（改名回退，老安装不丢配置）；
4. 新旧同配时新名 ``JRX_*`` 优先。
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LHX_DIR = os.path.join(ROOT, "Jarvis-O")

CLEAN_IMPORT_SNIPPET = (
    "import sys; sys.path.insert(0, %r); "
    "import packages.kernel as k; "
    "assert hasattr(k, 'get_settings'), 'get_settings missing'; "
    "print('IMPORT_OK')" % LHX_DIR
)

FAIL_FAST_SNIPPET = (
    "import sys; sys.path.insert(0, %r); "
    "import packages.kernel as k; "
    "k.get_settings()" % LHX_DIR
)

LEGACY_FALLBACK_SNIPPET = (
    "import sys; sys.path.insert(0, %r); "
    "import packages.kernel as k; "
    "s = k.get_settings(); "
    "assert s.postgres_dsn == 'postgresql://legacy:5432/db', s.postgres_dsn; "
    "assert s.redis_dsn == 'redis://legacy:6379/0', s.redis_dsn; "
    "assert s.secret_key == 'legacy-secret', 'secret mismatch'; "
    "print('LEGACY_FALLBACK_OK')" % LHX_DIR
)

NEW_PREFERRED_SNIPPET = (
    "import sys; sys.path.insert(0, %r); "
    "import packages.kernel as k; "
    "s = k.get_settings(); "
    "assert s.postgres_dsn == 'postgresql://new:5432/db', s.postgres_dsn; "
    "assert s.redis_dsn == 'redis://new:6379/0', s.redis_dsn; "
    "assert s.secret_key == 'new-secret', 'secret mismatch'; "
    "print('NEW_PREFERRED_OK')" % LHX_DIR
)

LEGACY_ENV = {
    "LHX_POSTGRES_DSN": "postgresql://legacy:5432/db",
    "LHX_REDIS_DSN": "redis://legacy:6379/0",
    "LHX_SECRET_KEY": "legacy-secret",
}

NEW_ENV = {
    "JRX_POSTGRES_DSN": "postgresql://new:5432/db",
    "JRX_REDIS_DSN": "redis://new:6379/0",
    "JRX_SECRET_KEY": "new-secret",
}


def _clean_env():
    """父进程环境副本，剥掉所有 JRX_* 与旧名 LHX_*（facade 测试会 setdefault 注入它们）。"""
    env = dict(os.environ)
    for key in list(env):
        if key.startswith("JRX_") or key.startswith("LHX_"):
            del env[key]
    return env


def _env_with(extra):
    env = _clean_env()
    env.update(extra)
    return env


class TestKernelCleanImport:
    def test_import_without_jrx_env_succeeds(self):
        proc = subprocess.run(
            [sys.executable, "-c", CLEAN_IMPORT_SNIPPET],
            capture_output=True,
            text=True,
            env=_clean_env(),
            timeout=120,
        )
        assert "IMPORT_OK" in proc.stdout, (
            "干净环境（无 JRX_*/LHX_*）import packages.kernel 失败:\n%s" % proc.stderr
        )

    def test_settings_access_without_jrx_env_fails_fast(self):
        proc = subprocess.run(
            [sys.executable, "-c", FAIL_FAST_SNIPPET],
            capture_output=True,
            text=True,
            env=_clean_env(),
            timeout=120,
        )
        assert proc.returncode != 0, (
            "缺 JRX_* 配置时 get_settings() 应 fail-fast，却返回了 0"
        )
        assert "ValidationError" in proc.stderr, (
            "期望 pydantic ValidationError，实际:\n%s" % proc.stderr[-800:]
        )

    def test_settings_legacy_lhx_env_fallback(self):
        """只配旧名 LHX_* 时仍能读到配置（改名回退）。"""
        proc = subprocess.run(
            [sys.executable, "-c", LEGACY_FALLBACK_SNIPPET],
            capture_output=True,
            text=True,
            env=_env_with(LEGACY_ENV),
            timeout=120,
        )
        assert "LEGACY_FALLBACK_OK" in proc.stdout, (
            "只配 LHX_* 时 get_settings() 未读到旧名配置:\n%s" % proc.stderr
        )

    def test_settings_new_jrx_env_preferred(self):
        """新旧同配时新名 JRX_* 优先。"""
        env = _env_with(LEGACY_ENV)
        env.update(NEW_ENV)
        proc = subprocess.run(
            [sys.executable, "-c", NEW_PREFERRED_SNIPPET],
            capture_output=True,
            text=True,
            env=env,
            timeout=120,
        )
        assert "NEW_PREFERRED_OK" in proc.stdout, (
            "新旧同配时 get_settings() 未优先用 JRX_*:\n%s" % proc.stderr
        )
