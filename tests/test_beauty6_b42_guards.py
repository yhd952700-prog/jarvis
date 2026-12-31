"""beauty6-b42/b43/b45: 3D overview warm, chat grid, journey local fallback."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8", errors="ignore")


def test_create_employee_local_fallback_when_backend_unreachable():
    assert "function localCreate()" in HOST
    assert "还没连上|http_501|Failed to fetch" in HOST


def test_create_space_local_fallback():
    assert "空间「\"+name+\"」建好了（还没连后端，先存这台设备）" in HOST


def test_breadcrumb_first_navigation_has_back():
    assert 'var stack=[],cur="chat"' in HOST
    assert ".view>.jc-crumb" in HOST
    assert "grid-column:1/-1" in HOST


def test_3d_overview_warm_and_truthful():
    assert "还没连后端，先看本机演示" in HOST
    assert "jcL3BackendLive" in HOST
    assert "jcL3Thumb" in HOST
    assert "演示状态（本机）· 未连接后端" not in HOST


def test_chat_composer_centred_full_width():
    assert ".composer{width:100%;max-width:var(--win-lg)" in HOST
