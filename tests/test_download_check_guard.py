"""download-check guard: shape judgement, no-delete, symlink refusal."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from src.upgrade import downloader
from src.upgrade.downloader import cleanup_download, download_release, verify_signature
from src.upgrade.errors import ManifestError, SignatureError
from src.upgrade.models import DownloadResult, ReleaseInfo

DATA = b"hello-artifact"
SHA = hashlib.sha256(DATA).hexdigest()


@pytest.fixture(autouse=True)
def _hash(monkeypatch):
    monkeypatch.setattr(
        downloader, "_sha256_file",
        lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest())


class _Src:
    def __init__(self, loc):
        self.loc = loc

    def resolve_artifact(self, release):
        return self.loc


def _rel(**kw):
    d = dict(version="1.0", artifact="pkg.zip", sha256=SHA, size=len(DATA))
    d.update(kw)
    return ReleaseInfo(**d)


@pytest.fixture()
def src(tmp_path):
    p = tmp_path / "pkg.zip"
    p.write_bytes(DATA)
    return p


def test_cleanup_false_string_never_deletes(tmp_path):
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "keep.txt").write_text("keep")
    f = victim / "pkg.zip"
    f.write_bytes(DATA)
    for temp in ("false", 1, None, ["x"]):
        cleanup_download(DownloadResult(
            path=str(f), sha256=SHA, size=1, release=_rel(),
            signature_verified=False, signature_note="x", temporary=temp))
        assert (victim / "keep.txt").exists()
    # 真 True 但不是下载临时目录名：也不删
    cleanup_download(DownloadResult(
        path=str(f), sha256=SHA, size=1, release=_rel(),
        signature_verified=False, signature_note="x", temporary=True))
    assert (victim / "keep.txt").exists()


def test_preexisting_target_and_part_symlink_refused(tmp_path, src):
    td = tmp_path / "td"
    td.mkdir()
    pre = td / "pkg.zip"
    pre.write_text("PREEXISTING")
    with pytest.raises(ManifestError):
        download_release(_Src(str(src)), _rel(sha256="0" * 64), target_dir=td)
    assert pre.read_text() == "PREEXISTING"

    td2 = tmp_path / "td2"
    td2.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("OUT")
    (td2 / "pkg.zip.part").symlink_to(outside)
    with pytest.raises(ManifestError):
        download_release(_Src(str(src)), _rel(), target_dir=td2)
    assert outside.read_text() == "OUT"


def test_shape_garbage_refused_not_crash(tmp_path, src):
    cases = [
        dict(release=_rel(size=str(len(DATA)))),
        dict(release=_rel(size=True)),
        dict(release=_rel(size=-1)),
        dict(release=_rel(sha256=[SHA])),
        dict(release=_rel(sha256="zz")),
        dict(release=_rel(signature=["x"])),
        dict(max_bytes="100"),
        dict(max_bytes=True),
        dict(max_bytes=0),
        dict(timeout="x"),
        dict(timeout=float("nan")),
        dict(timeout=-1),
        dict(public_key=["k"]),
        dict(target_dir=[str(tmp_path)]),
    ]
    for i, kw in enumerate(cases):
        release = kw.pop("release", _rel())
        kw.setdefault("target_dir", tmp_path / f"t{i}")
        with pytest.raises((ManifestError, SignatureError)):
            download_release(_Src(str(src)), release, **kw)
    for loc in ([str(src)], None, 123, ""):
        with pytest.raises(ManifestError):
            download_release(_Src(loc), _rel(), target_dir=tmp_path / "tx")


def test_upper_sha_and_long_name_ok(tmp_path, src):
    r = download_release(_Src(str(src)), _rel(sha256=SHA.upper()),
                         target_dir=tmp_path / "ok")
    assert Path(r.path).read_bytes() == DATA
    # 源文件本身超长名建不了；用 location 名超长经本地路径不存在应诚实拒绝，
    # 文件名判定单独验封顶
    from src.upgrade.downloader import _artifact_filename
    name = _artifact_filename(_rel(version="v" * 300), "")
    assert len(name.encode()) <= 255
    name2 = _artifact_filename(_rel(), "/tmp/" + "a" * 300 + ".zip")
    assert len(name2.encode()) <= 255 and name2.endswith(".zip")


def test_verify_signature_shape(tmp_path, src):
    for sig, pk in [(["x"], "k"), ("AAAA", ["k"]), ("AAAA", 123),
                    (123, "k")]:
        with pytest.raises(SignatureError):
            verify_signature(src, _rel(signature=sig), pk)
    with pytest.raises(SignatureError):
        verify_signature(src, _rel(signature="AAAA",
                                   signature_algorithm=["ed25519"]), "k")
    with pytest.raises(SignatureError):
        verify_signature(tmp_path / "missing.zip",
                         _rel(signature="AAAA"), "k")
