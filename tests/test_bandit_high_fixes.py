"""Bandit HIGH 四项回归（CI Security Scan，bandit 1.9.4 门禁）。

1. workbench 预建 Bot id 后缀 sha1（非安全用途，usedforsecurity=False）：
   摘要必须与改前逐字一致，已预建 Bot id 不漂移。
2. routines 错过汇总去重指纹 sha1（同上）：occurrence 键不变。
3/4. wake 模型包 zip/tar 解压不用 extractall：成员路径/类型真校验，
   绝对路径 / ``..`` 穿越 / 链接 / 特殊成员整包拒绝且不留半截结果，
   正常包照常解出。
"""

from __future__ import annotations

import io
import tarfile
import zipfile
from types import SimpleNamespace

import pytest

from src.voice.wake import (
    KWS_MODEL_FILES,
    KWS_MODEL_NAME,
    _safe_extract_tar,
    _safe_extract_zip,
    extract_kws_tarball,
)

# --------------------------------------------------------------------------- #
# sha1 摘要不变（期望值是改前 hashlib.sha1 的已知摘要，硬编码防漂移）
# --------------------------------------------------------------------------- #


def test_jarvis_bot_id_suffix_digest_unchanged(monkeypatch):
    from src.gateway import workbench

    created = {}

    class FakeStore:
        def list_bots(self, principals):
            return []

        def create_bot(self, principal, payload):
            created["principal"] = principal
            created["payload"] = payload
            return payload

    monkeypatch.setattr(workbench, "get_workbench_store", lambda: FakeStore())
    context = SimpleNamespace(principal="alice@example.com", subtree=[])
    workbench._ensure_jarvis_bot(context)
    # sha1("alice@example.com") = fc2398a73dd54d6237c4fdb58fd7d75347cf5af3
    assert created["payload"]["id"] == "jarvis-bot-fc2398a73dd5"


def test_missed_digest_occurrence_digest_unchanged():
    from src.tasks.routines import TRIGGER_SCHEDULE, send_missed_routines_digest

    claimed = []

    class FakeStore:
        def list_routines(self, limit=500):
            return [
                {
                    "routine_id": "routine-1",
                    "trigger_type": TRIGGER_SCHEDULE,
                    "enabled": True,
                    "next_run_at": 1700000000.0,
                    "name": "每日例程",
                }
            ]

        def claim_missed_digest(self, occurrence):
            claimed.append(occurrence)
            return True

        def release_missed_digest(self, occurrence):  # pragma: no cover
            raise AssertionError("发送成功不应撤回认领")

    result = send_missed_routines_digest(FakeStore(), now=1700003600.0, notify=lambda text: True)
    # fingerprint = "routine-1@1700000000"
    # sha1 = 68c04e5791709acc68bdb03fe99466b33b3e3377，取前 16 位。
    assert claimed == ["missed:68c04e5791709acc"]
    assert result["occurrence"] == "missed:68c04e5791709acc"


# --------------------------------------------------------------------------- #
# zip 安全解压
# --------------------------------------------------------------------------- #


def _make_zip(path, members):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members:
            zf.writestr(name, data)
    return path


def test_zip_normal_package_extracts(tmp_path):
    archive = _make_zip(
        tmp_path / "model.zip",
        [("model/", ""), ("model/weights.bin", b"\x00\x01\x02"), ("readme.txt", "ok")],
    )
    dest = tmp_path / "dest"
    with zipfile.ZipFile(archive) as zf:
        _safe_extract_zip(zf, dest)
    assert (dest / "model" / "weights.bin").read_bytes() == b"\x00\x01\x02"
    assert (dest / "readme.txt").read_text() == "ok"


@pytest.mark.parametrize(
    "evil_name",
    [
        "../evil.txt",
        "sub/../../evil.txt",
        "/abs/evil.txt",
        "C:/evil.txt",
        "..\\evil.txt",
    ],
)
def test_zip_traversal_member_rejected(tmp_path, evil_name):
    archive = _make_zip(tmp_path / "evil.zip", [("good.txt", "good"), (evil_name, "evil")])
    dest = tmp_path / "dest"
    with zipfile.ZipFile(archive) as zf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_zip(zf, dest)
    # 全成员预校验：恶意成员在后面，前面正常文件也不落盘。
    assert not (dest / "good.txt").exists()
    assert not (tmp_path / "evil.txt").exists()


def test_zip_symlink_member_rejected(tmp_path):
    archive = tmp_path / "link.zip"
    info = zipfile.ZipInfo("link.txt")
    info.create_system = 3  # unix
    info.external_attr = 0o120777 << 16  # symlink
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(info, "/etc/passwd")
    dest = tmp_path / "dest"
    with zipfile.ZipFile(archive) as zf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_zip(zf, dest)
    assert not (dest / "link.txt").exists()


def test_zip_through_existing_symlink_dir_rejected(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    dest = tmp_path / "dest"
    dest.mkdir()
    (dest / "link").symlink_to(outside, target_is_directory=True)
    archive = _make_zip(tmp_path / "evil.zip", [("link/evil.txt", "evil")])
    with zipfile.ZipFile(archive) as zf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_zip(zf, dest)
    assert not (outside / "evil.txt").exists()


# --------------------------------------------------------------------------- #
# tar 安全解压
# --------------------------------------------------------------------------- #


def _tar_bytes(members, mode="w:bz2"):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode=mode) as tf:
        for member, data in members:
            if data is None:
                tf.addfile(member)
            else:
                member.size = len(data)
                tf.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


def _regular(name, data=b"data"):
    return tarfile.TarInfo(name), data


def test_tar_normal_package_extracts(tmp_path):
    archive = tmp_path / "model.tar.bz2"
    dir_member = tarfile.TarInfo("model/")
    dir_member.type = tarfile.DIRTYPE
    archive.write_bytes(
        _tar_bytes(
            [
                (dir_member, None),
                _regular("model/weights.bin", b"\x03\x04"),
                _regular("./readme.txt", b"ok"),
            ]
        )
    )
    dest = tmp_path / "dest"
    with tarfile.open(archive, "r:bz2") as tf:
        _safe_extract_tar(tf, dest)
    assert (dest / "model" / "weights.bin").read_bytes() == b"\x03\x04"
    assert (dest / "readme.txt").read_bytes() == b"ok"


def test_extract_kws_tarball_normal_package(tmp_path):
    archive = tmp_path / "kws.tar.bz2"
    archive.write_bytes(
        _tar_bytes([_regular(f"{KWS_MODEL_NAME}/{name}", b"model") for name in KWS_MODEL_FILES])
    )
    dest = tmp_path / "dest"
    model_dir = extract_kws_tarball(archive, dest)
    assert model_dir == dest / KWS_MODEL_NAME
    for name in KWS_MODEL_FILES:
        assert (model_dir / name).read_bytes() == b"model"
    assert (model_dir / "keywords.txt").is_file()


@pytest.mark.parametrize(
    "evil_name", ["../evil.txt", "sub/../../evil.txt", "/abs/evil.txt", "..\\evil.txt"]
)
def test_tar_traversal_member_rejected(tmp_path, evil_name):
    archive = tmp_path / "evil.tar.bz2"
    archive.write_bytes(_tar_bytes([_regular("good.txt", b"good"), _regular(evil_name, b"evil")]))
    dest = tmp_path / "dest"
    with tarfile.open(archive, "r:bz2") as tf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_tar(tf, dest)
    assert not (dest / "good.txt").exists()
    assert not (tmp_path / "evil.txt").exists()


@pytest.mark.parametrize(
    ("member_type", "linkname"),
    [
        (tarfile.SYMTYPE, "/etc/passwd"),
        (tarfile.LNKTYPE, "/etc/passwd"),
        (tarfile.FIFOTYPE, ""),
        (tarfile.CHRTYPE, ""),
    ],
)
def test_tar_link_and_special_members_rejected(tmp_path, member_type, linkname):
    member = tarfile.TarInfo("evil")
    member.type = member_type
    member.linkname = linkname
    archive = tmp_path / "evil.tar.bz2"
    archive.write_bytes(_tar_bytes([_regular("good.txt", b"good"), (member, None)]))
    dest = tmp_path / "dest"
    with tarfile.open(archive, "r:bz2") as tf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_tar(tf, dest)
    assert not (dest / "good.txt").exists()
    assert not (dest / "evil").exists()


def test_tar_through_existing_symlink_dir_rejected(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    dest = tmp_path / "dest"
    dest.mkdir()
    (dest / "link").symlink_to(outside, target_is_directory=True)
    archive = tmp_path / "evil.tar.bz2"
    archive.write_bytes(_tar_bytes([_regular("link/evil.txt", b"evil")]))
    with tarfile.open(archive, "r:bz2") as tf, pytest.raises(ValueError, match="模型包"):
        _safe_extract_tar(tf, dest)
    assert not (outside / "evil.txt").exists()
