"""语音工具烟测（能力阶段，宪章决定 ④ 第三项）。

- 注册/分档：两件工具进目录 + 规格 + 分档，均 B 档默认关。
- 诚实失败：缺文件、不支持的后缀、空文字、出目录写，一律 success False。
- 闭环：中文 TTS -> wav -> 中文 STT，文字对得上（本机引擎实跑）。
  用真实数据目录（模型文件在 <数据目录>/voice/kokoro/ 与 voice/models/，
  不进代码仓）；首次跑会下 small 模型（约 466MB），之后离线复用。
  引擎未装时闭环测试 skip（诚实跳过，不假装通过）。
"""

from __future__ import annotations

import os
import wave
from pathlib import Path

import pytest

from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
from src.ai.tools.voice_tools import voice_speak, voice_transcribe
from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
from src.voice.stt import stt_status
from src.voice.tts import tts_status

#: 闭环断言用的期望词（转写可能有个别字错，命中 2 个以上即算对上）。
EXPECTED_WORDS = {"你好", "贾维斯", "天气", "不错", "出门", "走走"}

#: Whisper 常出繁体字（賈維斯/天氣/不錯/出門）；比对前先把期望词里
#: 可能出现的繁体字形转回简体，只覆盖这几个词的字，不作通用转换。
_TRAD_TO_SIMP = str.maketrans(
    {"賈": "贾", "維": "维", "氣": "气", "錯": "错", "適": "适", "門": "门"}
)


def _to_simplified(text: str) -> str:
    return text.translate(_TRAD_TO_SIMP)


def test_voice_tools_registered():
    names = {tool.name for tool in build_plugin_tools()}
    assert "voice_transcribe" in names
    assert "voice_speak" in names
    catalog = {entry["id"]: entry for entry in PLUGIN_TOOL_CATALOG}
    for tool_id in ("jarvis.voice.transcribe", "jarvis.voice.speak"):
        assert catalog[tool_id]["grade"] == "B"
        assert catalog[tool_id]["available"] is True
    for tool_id in ("jarvis.voice.transcribe", "jarvis.voice.speak"):
        grade = CHAT_TOOL_GRADES[tool_id]
        assert grade["grade"] == "B"
        assert grade["default_enabled"] is False


def test_transcribe_missing_file_is_honest():
    result = voice_transcribe("/no/such/file.wav")
    assert result["success"] is False
    assert result["error"]


def test_transcribe_unsupported_suffix_is_honest(tmp_path):
    bad = tmp_path / "note.txt"
    bad.write_text("hello", encoding="utf-8")
    result = voice_transcribe(str(bad))
    assert result["success"] is False
    assert result["error"]


def test_speak_empty_text_is_honest():
    result = voice_speak("")
    assert result["success"] is False
    assert result["error"]


def test_speak_outside_data_dir_is_rejected():
    result = voice_speak("你好", out_path="/tmp/voice-evil.wav")
    assert result["success"] is False
    assert result["error"]


def _seed_tmp_data_dir():
    """把真实数据目录的模型接到 conftest 的临时数据目录里。

    conftest 把 JARVIS_DATA_DIR 指到 tmp_path/data（测试隔离），所以
    状态检查在临时目录里找不到模型文件；这里把真实目录的 kokoro 模型
    与 HF 缓存软链进来（只读使用，临时目录随测试销毁）。模型不在盘上
    时不建链，状态检查会诚实报缺失、测试跳过。
    """
    tmp_root = Path(os.environ["JARVIS_DATA_DIR"])
    real_root = Path(
        os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    ) / "jarvis"
    voice_dir = tmp_root / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    kokoro_link = voice_dir / "kokoro"
    if not kokoro_link.exists() and (real_root / "voice" / "kokoro").is_dir():
        kokoro_link.symlink_to(real_root / "voice" / "kokoro", target_is_directory=True)
    models_link = voice_dir / "models"
    # 注意：download_root 的布局是「模型仓库直接在该目录下」
    # （models--Systran--... 直接在 voice/models/ 里，没有 hub/ 一层），
    # 不是 HF_HOME 的布局。真实数据目录里已有完整 small 模型（464M，
    # 上一轮直跑下载的），直接链过去；链 HF_HOME
    # （~/.cache/huggingface）会错一层，离线检查会报快照不完整。
    real_models = real_root / "voice" / "models"
    if not models_link.exists() and real_models.is_dir():
        models_link.symlink_to(real_models, target_is_directory=True)


def test_round_trip_zh(monkeypatch):
    """中文闭环：TTS 合成 -> wav -> STT 转写，文字对得上。"""
    # 离线模式：模型已在 HF 缓存里，禁止 faster-whisper 再连 Hub；
    # 否则 snapshot_download 会在缓存目录里建临时目录并 rmtree 清理，
    # 撞上 conftest 的删除护栏（仓库外路径一律拒绝删除）。
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    _seed_tmp_data_dir()
    stt = stt_status()
    tts = tts_status()
    if not stt["available"]:
        pytest.skip(f"STT 引擎未装好：{stt.get('install_hint', '')[:80]}")
    if not tts["available"]:
        pytest.skip("TTS 引擎未装好：kokoro 模型文件缺失")
    text = "你好，我是贾维斯。今天天气不错，适合出门走走。"
    spoken = voice_speak(text)
    assert spoken["success"] is True, spoken.get("error", "")
    assert spoken["engine"] == "kokoro-onnx"
    wav_path = Path(spoken["path"])
    assert wav_path.is_file()
    try:
        with wave.open(str(wav_path), "rb") as wav:
            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2
            assert wav.getnframes() > 0
        heard = voice_transcribe(str(wav_path), language="zh")
        assert heard["success"] is True, heard.get("error", "")
        assert heard["engine"] == "faster-whisper"
        assert heard["text"], "转写结果是空的"
        heard_simp = _to_simplified(heard["text"])
        hits = {word for word in EXPECTED_WORDS if word in heard_simp}
        assert len(hits) >= 2, f"转写对不上：{heard['text']!r}，命中 {hits}"
    finally:
        try:
            wav_path.unlink()
        except OSError:
            pass
