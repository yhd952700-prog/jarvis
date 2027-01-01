"""python-tuf 面守卫：单出口官方 Updater、状态如实、配套同批。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest_unconfigured():
    from src.upgrade.tuf_client import tuf_status

    status = tuf_status(env={})
    assert status["engine"] == "python-tuf"
    assert status["ready"] is False
    assert status["error"]


def test_single_exit_official_updater_no_handrolled_verify():
    src = (ROOT / "src/upgrade/tuf_client.py").read_text()
    assert "from tuf.ngclient import Updater" in src
    assert "updater.refresh()" in src
    assert "download_target" in src
    # 元数据校验全归上游：本面不自研哈希/序号/验签逻辑。
    for gone in ("hashlib", "sequence", "verify_signature", "Ed25519"):
        assert gone not in src, gone
    api = (ROOT / "src/upgrade/api.py").read_text()
    assert '"tuf": _tuf_view()' in api


def test_extra_pinned_and_hashed_poc():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"tuf==7.0.1"' in pyproject
    assert "securesystemslib[crypto]" in pyproject
    req = (ROOT / "packaging/ci-tuf-poc-requirements.txt").read_text()
    assert "tuf==7.0.1" in req
    assert "--hash=sha256:" in req
    workflow = (ROOT / ".github/workflows/tools-verify.yml").read_text()
    assert "ci-tuf-poc-requirements.txt" in workflow
    assert "tuf_update_poc.py" in workflow
