"""Presidio 面守卫：单出口、状态如实、回落唯一权威、正则核已删。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_knowledge_regex_core_deleted():
    src = (ROOT / "src/knowledge/pii.py").read_text()
    for gone in ("_EMAIL_RE", "_CN_MOBILE_RE", "_CN_ID_RE",
                 "_CREDIT_CARD_RE", "_detect_regex", "import re"):
        assert gone not in src, gone
    assert "presidio_pii" in src


def test_status_honest_and_fallback_redacts():
    from src.common.presidio_pii import presidio_status
    from src.knowledge.pii import redact_text

    status = presidio_status()
    assert status["engine"] == "presidio"
    assert isinstance(status["ready"], bool)
    if not status["ready"]:
        assert status["error"]
    out = redact_text("手机 13900001111，邮箱 a@b.example.com，"
                      "Mr. John Smith")
    assert "13900001111" not in out
    assert "a@b.example.com" not in out
    assert "John Smith" not in out
    assert "[REDACTED]" in out


def test_extra_pinned_whole_set():
    # 锁冲突诚实处理：analyzer numpy<2.5 vs 核心 numpy>=2.5.5
    # 同环境不可共装，extra 必须为空（钉版会令 uv lock 无解，
    # CI Lockfile Freshness 红），整套钉版只在隔离哈希锁。
    import tomllib
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert data["project"]["optional-dependencies"]["presidio"] == []
    req = (ROOT / "packaging/ci-presidio-poc-requirements.txt").read_text()
    assert "presidio-analyzer==2.2.366" in req
    assert "presidio-anonymizer==2.2.366" in req
    assert "--hash=sha256:" in req
