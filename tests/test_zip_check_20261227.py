"""zip-check 20261227 guards: archive write/read/extract fail-closed.

Residual faces (archive/scan/spreadsheet/market judged faces not
redone): backup_zip_create write side, diagnostics verify_bundle
read side, voice wake model extraction.
"""
import io
import zipfile

import pytest

from src.ai.tools import oss_tools
from src.desktop.diagnostics import verify_bundle
from src.voice import wake

SECRET = "sk-live-SECRETVALUE123456"


def _src(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("hello")
    return src


def test_backup_target_symlink_not_followed(tmp_path, monkeypatch):
    src = _src(tmp_path)
    data = tmp_path / "data"
    (data / "backups").mkdir(parents=True)
    victim = tmp_path / "victim.bin"
    victim.write_bytes(b"VICTIM")
    monkeypatch.setattr(oss_tools, "data_dir", lambda: data)
    monkeypatch.setattr(oss_tools.time, "strftime",
                        lambda fmt: "20261227-160000")
    link = data / "backups" / "bk-20261227-160000.zip"
    link.symlink_to(victim)
    result = oss_tools.backup_zip_create(str(src), "bk")
    assert victim.read_bytes() == b"VICTIM"
    assert result.get("status") == "ok" or result.get("ok") is False \
        or "error" in result or result.get("status") == "failed"


def test_backup_same_stamp_does_not_overwrite(tmp_path, monkeypatch):
    src = _src(tmp_path)
    data = tmp_path / "data"
    monkeypatch.setattr(oss_tools, "data_dir", lambda: data)
    monkeypatch.setattr(oss_tools.time, "strftime",
                        lambda fmt: "20261227-160000")
    first = oss_tools.backup_zip_create(str(src), "bk")
    assert first["status"] == "ok"
    first_bytes = open(first["path"], "rb").read()
    (src / "a.txt").write_text("changed-content")
    second = oss_tools.backup_zip_create(str(src), "bk")
    assert open(first["path"], "rb").read() == first_bytes
    if second.get("status") == "ok":
        assert second["path"] != first["path"]


def test_backup_garbage_name_and_evil_str(tmp_path, monkeypatch):
    src = _src(tmp_path)
    data = tmp_path / "data"
    monkeypatch.setattr(oss_tools, "data_dir", lambda: data)
    for bad in ("..", ".hidden", "a\nb", "CON", "x" * 61, "trailing."):
        result = oss_tools.backup_zip_create(str(src), bad)
        assert result.get("status") != "ok", bad

    class Evil(str):
        def strip(self, *a):
            raise RuntimeError(SECRET)

    result = oss_tools.backup_zip_create(Evil(str(src)), "bk")
    assert result.get("status") != "ok"
    assert SECRET not in str(result)


def test_verify_bundle_bounded_and_no_echo(tmp_path):
    bundle = tmp_path / "b.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("SUMMARY.txt", "ok")
        zf.writestr("diagnosis.json", "{}")
        zf.writestr("manifest.json", "{}")
        # declared-huge member: 80MiB of zeros deflates tiny
        zf.writestr("big.txt", b"\0" * (80 * 1024 * 1024))
        zf.writestr(f"{SECRET}.exe", "x")
    violations = verify_bundle(bundle)
    assert violations
    assert all(SECRET not in v for v in violations)
    assert any("big" in v or "上限" in v or "过大" in v
               for v in violations)


def test_verify_bundle_member_count_and_duplicates(tmp_path):
    bundle = tmp_path / "b.zip"
    with zipfile.ZipFile(bundle, "w") as zf:
        zf.writestr("SUMMARY.txt", "ok")
        zf.writestr("SUMMARY.txt", "ok2")
        for i in range(2000):
            zf.writestr(f"f{i}.txt", "x")
    violations = verify_bundle(bundle)
    assert any("过多" in v or "重复" in v for v in violations)


class _FakeInfo:
    def __init__(self, filename, file_size):
        self.filename = filename
        self.file_size = file_size
        self.external_attr = 0o100644 << 16

    def is_dir(self):
        return self.filename.endswith("/")


class _FakeZip:
    def __init__(self, infos):
        self._infos = infos

    def infolist(self):
        return list(self._infos)

    def open(self, info, mode="r"):
        return io.BytesIO(b"x")


def test_wake_extract_declared_size_and_duplicates(tmp_path):
    dest = tmp_path / "dest"
    huge = _FakeZip([_FakeInfo("model.bin", 10 * 1024 ** 3)])
    with pytest.raises(ValueError):
        wake._safe_extract_zip(huge, dest)
    assert not (dest / "model.bin").exists()

    dup = _FakeZip([_FakeInfo("a.bin", 1), _FakeInfo("./a.bin", 1)])
    with pytest.raises(ValueError):
        wake._safe_extract_zip(dup, dest)

    many = _FakeZip([_FakeInfo(f"f{i}.bin", 1) for i in range(5000)])
    with pytest.raises(ValueError):
        wake._safe_extract_zip(many, dest)


def test_wake_extract_name_no_secret_echo(tmp_path):
    dest = tmp_path / "dest"
    bad = _FakeZip([_FakeInfo(f"../{SECRET}.bin", 1)])
    with pytest.raises(ValueError) as exc:
        wake._safe_extract_zip(bad, dest)
    assert SECRET not in str(exc.value)
