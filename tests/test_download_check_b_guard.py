"""download-check-b guard: ytdlp + model downloaders fail closed.

探针实证（临时目录）：evil str url 钩子崩 secret 外抛、凭据 URL
明文落 download-log、新文件符号链接指目录外报 ok、十万字 URL
照收；四模型下载器可预测 .downloading 跟随预置符号链接覆写
目录外文件、流无界（超期望大小照写）、Content-Length 垃圾
int() 崩/负数进状态、篡改状态容器骑行且 "false" 假运行堵死
重开。判定扩唯一权威 download_value。
"""
from __future__ import annotations

import os
from unittest import mock

import src.ai.tools.oss_tools as oss
import src.knowledge.local_embedding as le
import src.voice.voiceprint as vp
import src.voice.wake as wake


class _EvilStr(str):
    def strip(self):  # noqa: D102
        raise RuntimeError("evil-secret-hook")


class _Resp:
    headers: dict = {}

    def __init__(self, payload: bytes, headers=None):
        self._payload = payload
        self.headers = headers or {}
        self._done = False

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        if self._done:
            return b""
        self._done = True
        return self._payload


def test_ytdlp_evil_and_long_url_and_kind_rejected(tmp_path):
    with mock.patch.object(oss.shutil, "which", return_value="/bin/yt-dlp"):
        r = oss.media_download_ytdlp(_EvilStr("https://x.example/v"))
        assert not r["success"] and "evil-secret" not in str(r)
        r = oss.media_download_ytdlp("https://x.example/" + "a" * 100000)
        assert not r["success"]
        r = oss.media_download_ytdlp("https://x.example/v", kind=_EvilStr("video"))
        assert not r["success"]


def test_ytdlp_credential_url_not_logged_and_symlink_not_ok(tmp_path):
    dl = tmp_path / "downloads"
    dl.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("outside")

    def fake_run(args, **kw):
        os.symlink(victim, dl / "evil.mp4")
        err = kw.get("stderr")
        if hasattr(err, "write"):
            err.write(b"failed https://user:pw123@x.example/v?token=tok123")
        return mock.Mock(returncode=0, stderr="")

    with mock.patch.object(oss.shutil, "which", return_value="/bin/yt-dlp"), \
            mock.patch.object(oss, "data_dir", return_value=tmp_path), \
            mock.patch.object(oss.subprocess, "run", fake_run):
        r = oss.media_download_ytdlp(
            "https://user:pw123@x.example/v?token=tok123")
    assert not r["success"], r
    log = (dl / "download-log.jsonl").read_text()
    assert "pw123" not in log and "tok123" not in log
    assert "pw123" not in str(r) and "tok123" not in str(r)


def test_local_embedding_symlink_temp_and_unbounded(tmp_path):
    victim = tmp_path / "victim"
    victim.write_text("ORIGINAL")
    name, size, _sha = le.MODEL_FILES[0]
    os.symlink(victim, tmp_path / (name + ".downloading"))
    with mock.patch.object(le, "local_embedding_model_dir",
                           return_value=tmp_path), \
            mock.patch.object(le.urllib.request, "urlopen",
                              return_value=_Resp(b"X" * (size + 100000))):
        le._download_local_model()
    assert victim.read_text() == "ORIGINAL"
    assert le._LOCAL_DOWNLOAD.error
    # 无界流：普通 temp 也不许写过期望大小太多（封顶即停并删 temp）
    for f in tmp_path.iterdir():
        if f.name.endswith(".downloading") and not f.is_symlink():
            assert f.stat().st_size <= size


def test_wake_and_voiceprint_symlink_cl_and_cap(tmp_path):
    # KWS: 垃圾 Content-Length 不崩、符号链接不覆写
    wdir = tmp_path / "wake"
    wdir.mkdir()
    victim = wdir / "victim"
    victim.write_text("ORIGINAL")
    os.symlink(victim, wdir / (wake.KWS_TARBALL_NAME + ".downloading"))
    with mock.patch.object(wake, "wake_model_dir", return_value=wdir), \
            mock.patch.object(wake.urllib.request, "urlopen",
                              return_value=_Resp(b"Y" * 1000,
                                                 {"Content-Length": "junk"})):
        wake._download_kws_model()
    assert victim.read_text() == "ORIGINAL"
    assert "invalid literal" not in wake._KWS_DOWNLOAD.error
    assert wake._KWS_DOWNLOAD.total > 0

    # voiceprint: 负 CL 不进状态、符号链接不覆写、超长流封顶
    vdir = tmp_path / "vp"
    vdir.mkdir()
    victim4 = vdir / "victim4"
    victim4.write_text("ORIGINAL4")
    os.symlink(victim4, vdir / (vp.MODEL_NAME + ".downloading"))
    with mock.patch.object(vp, "voiceprint_dir", return_value=vdir), \
            mock.patch.object(vp.urllib.request, "urlopen",
                              return_value=_Resp(
                                  b"Z" * (vp.MODEL_SIZE_BYTES + 50000),
                                  {"Content-Length": "-5"})):
        vp._download_model()
    assert victim4.read_text() == "ORIGINAL4"
    assert vp._DOWNLOAD.total > 0

    # wake small: 符号链接 zip 不覆写
    sdir = tmp_path / "small"
    sdir.mkdir()
    victim5 = sdir / "victim5"
    victim5.write_text("ORIGINAL5")
    os.symlink(victim5, sdir / (wake.SMALL_MODEL_NAME + ".zip"))
    with mock.patch.object(wake, "wake_model_dir", return_value=sdir), \
            mock.patch.object(wake.urllib.request, "urlopen",
                              return_value=_Resp(b"Q" * 1000,
                                                 {"Content-Length": "junk"})):
        wake._download_small_model()
    assert victim5.read_text() == "ORIGINAL5"
    assert "invalid literal" not in wake._DOWNLOAD.error


def test_tampered_download_state_not_riding_or_blocking(tmp_path):
    le._LOCAL_DOWNLOAD.running = "false"
    le._LOCAL_DOWNLOAD.downloaded = {"api_key": "s3cr3t"}
    le._LOCAL_DOWNLOAD.error = {"x": "s3cr3t"}
    le._LOCAL_DOWNLOAD.file = {"x": 1}
    try:
        status = le.local_model_download_status()
        assert "s3cr3t" not in str(status)
        assert status["started"] is False
        assert isinstance(status["downloaded"], int)
        with mock.patch.object(le, "local_model_present", return_value=False), \
                mock.patch.object(le.threading, "Thread") as thread:
            r = le.start_local_model_download()
        assert r["started"] is True and thread.called
    finally:
        le._LOCAL_DOWNLOAD.running = False
        le._LOCAL_DOWNLOAD.downloaded = 0
        le._LOCAL_DOWNLOAD.error = ""
        le._LOCAL_DOWNLOAD.file = ""
        le._LOCAL_DOWNLOAD.done = False
