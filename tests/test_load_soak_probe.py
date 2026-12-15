"""Short soak: the load-soak probe passes against a real temp gateway.

Charter decision 2, item 5 -- a probe that only checks an idle ready 200
is worthless; this runs the probe end-to-end (boot, register, login,
concurrent mixed load, post-load verdicts) with a small request count so
it stays fast enough for the suite. The full 100-request soak is the
operator/R7 usage (scripts/load_soak_probe.py --requests 100).
"""
import json
import os
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 历史布局 venv-v6 在整合/验收树不存在；用当前解释器（跑测试的
# venv）启动网关才是真实链路，写死不存在的路径只会 FileNotFound。
_LEGACY_VENV_PYTHON = os.path.join(REPO, "..", "venv-v6", "bin", "python")
VENV_PYTHON = _LEGACY_VENV_PYTHON if os.path.exists(_LEGACY_VENV_PYTHON) else sys.executable


@pytest.mark.slow
def test_load_soak_probe_short(tmp_path):
    data_dir = tmp_path / "soak-data"
    proc = subprocess.run(
        [sys.executable, os.path.join(REPO, "scripts", "load_soak_probe.py"),
         "--requests", "20", "--workers", "2",
         "--data-dir", str(data_dir), "--keep",
         "--python", VENV_PYTHON, "--repo", REPO],
        capture_output=True, text=True, timeout=900,
        env={**os.environ, "TMPDIR": "/tmp"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # First JSON block is the result dict; SOAK PASS is printed after it.
    assert "SOAK PASS" in proc.stdout
    result = json.loads(proc.stdout.split("SOAK PASS")[0].rsplit("}", 1)[0] + "}")
    assert result["ok"] is True
    assert result["ok_requests"] == 20
    assert result["bad_requests"] == 0
    assert result["ready_after"] == 200
    assert result["quota_markers"] == []
    assert result["sqlite_sidecars"] == []
