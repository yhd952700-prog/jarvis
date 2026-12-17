"""accept2:空聊天建议钮直发 + 语音反馈状态契约。

建议钮点击直接 sendCore,不再只填输入框等二次点击;未连模型先诚实
明示,不假装开始/完成。语音钮有聆听状态条(波形/计时/再点停止),
识别文字回填输入框,权限拒绝/不支持诚实提示,不假装识别。
真浏览器 390/1440 实测见交付截图 accept2-voice-*.png。
"""
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "ui2-workbench" / "index.html"
SRC = INDEX.read_text(encoding="utf-8")


def test_suggestion_chips_send_directly_not_fill_only():
    assert "fillComposer" not in SRC
    assert "onclick=\"sendSuggestion('${t}')\"" in SRC
    assert "function sendSuggestion(t){" in SRC
    assert "sendCore(t)}" in SRC


def test_suggestion_copy_not_duplicated_with_greeting():
    assert "想让我先做什么" not in SRC
    for label in ("汇报现在的情况", "列今天的工作计划", "看待批准的事"):
        assert label in SRC


def test_suggestion_no_model_is_honest_not_fake_done():
    assert "还没连接模型：消息会发出，但现在不能真正干活" in SRC
    assert "!protoModelReady()" in SRC


def test_voice_listening_state_wave_timer_toggle():
    assert "聆听中…再点麦克风停止" in SRC
    assert "voice-wave" in SRC and "@keyframes voiceWave" in SRC
    assert "recTimer=setInterval" in SRC
    assert "aria-pressed" in SRC and "停止语音输入" in SRC
    assert "rec.stop()" in SRC


def test_voice_result_backfills_input_and_errors_honest():
    assert "r.interimResults=true" in SRC
    assert "input.value=baseVal+finalText" in SRC
    assert "已填入输入框，检查后点发送" in SRC
    assert "麦克风权限被拒绝" in SRC
    assert "当前浏览器不支持语音输入，请打字发送" in SRC
    assert "没听到声音，请再试一次或打字发送" in SRC
