"""回归：托盘服务根必须是程序目录，不是数据目录（真机 D:\\JarvisData 误认）。"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_desktop_service_root_is_program_root():
    src = (REPO / "scripts" / "jarvis_desktop.py").read_text(encoding="utf-8")
    assert "desktop_service.REPO_ROOT = ROOT" in src
    assert "desktop_service.REPO_ROOT = data_dir" not in src


def test_runner_chain_under_program_root():
    from src.desktop.service import _check_runner_files

    kind, missing = _check_runner_files(REPO)
    assert kind is None, missing
