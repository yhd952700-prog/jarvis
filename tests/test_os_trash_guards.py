"""Guards: OS trash move via send2trash single exit (patrol-p)."""
import os

from src.common.os_trash import send_to_trash


def test_file_moves_to_os_trash(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    target = tmp_path / "报告2026.txt"
    target.write_text("hello", encoding="utf-8")
    assert send_to_trash(str(target)) is True
    assert not target.exists()
    trashed = list((home / ".local" / "share" / "Trash" / "files").iterdir())
    assert [p.name for p in trashed] == ["报告2026.txt"]


def test_directory_moves_and_garbage_refused(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    folder = tmp_path / "旧文件夹"
    folder.mkdir()
    (folder / "a.txt").write_text("x", encoding="utf-8")
    assert send_to_trash(folder) is True
    assert not folder.exists()
    assert send_to_trash(None) is False
    assert send_to_trash(123) is False
    assert send_to_trash(True) is False
    assert send_to_trash("") is False
    assert send_to_trash(str(tmp_path / "不存在.txt")) is False
    assert send_to_trash(os.sep) is False


def test_blind_random_names(tmp_path, monkeypatch):
    import random

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    rng = random.Random(20261229)
    names = [f"文件{rng.randint(1, 99999)}.md" for _ in range(3)]
    for name in names:
        p = tmp_path / name
        p.write_text(name, encoding="utf-8")
        assert send_to_trash(str(p)) is True
        assert not p.exists()
