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
    # 建议钮已 island 化：React onClick 经 bridge.onSuggestion 直达
    # 宿主 sendSuggestion->sendCore，不填输入框等二次点击。
    isl = (INDEX.parent.parent / "frontend/src/workbench/islands.tsx").read_text(
        encoding="utf-8")
    assert "onClick={() => bridge.onSuggestion(t)}" in isl
    assert "onSuggestion:t=>sendSuggestion(t)" in SRC
    assert "function sendSuggestion(t){" in SRC
    assert "sendCore(t)}" in SRC


def test_suggestion_copy_not_duplicated_with_greeting():
    assert "想让我先做什么" not in SRC
    # suggestions are role-scoped now (CEO / lead / member sets)
    for label in ("汇报全部空间的情况", "看各空间待批准的事",
                  "汇报各空间负责人的状态",
                  "汇报本空间成员的状态", "列本空间今天的工作计划",
                  "看待批准的事",
                  "汇报我手头工作的进度", "列我今天的工作计划",
                  "请示负责人"):
        assert label in SRC, label


def test_suggestion_no_model_is_honest_not_fake_done():
    # 等强重定向（清理版入口）：未连模型时消息只记录、明示未
    # 执行，不假装开始/完成；live 未配模型另有横幅指去连接。
    assert "消息先帮你记下了。连接一个模型后，它就能回复你、开始干活。" in SRC
    # 连接直达新口径（ci-ch）：横幅带 "models" 直达动作。
    assert 'if(info&&info.needsModelSetup)liveBanner("ok","尚未连接模型，连接后员工才能回复和干活",false,"models")' in SRC


def test_voice_listening_state_wave_timer_toggle():
    assert "聆听中…再点麦克风停止" in SRC
    assert "voice-wave" in SRC and "@keyframes voiceWave" in SRC
    assert "recTimer=setInterval" in SRC
    assert "aria-pressed" in SRC and "停止语音输入" in SRC
    assert "rec.stop()" in SRC


def test_voice_result_backfills_input_and_errors_honest():
    # 等强重定向（清理版入口）：语音现行真录音链——演示未连接、
    # 不支持录音、麦克风权限、没听清、转写失败全部诚实明示；
    # 转写结果回填输入框（保留已有文字）不自动发送。
    assert 'if(!live()){toast("语音未连接后端，连接后才能用语音输入。");return}' in SRC
    assert "这台设备不支持录音，语音未接通。" in SRC
    assert "navigator.mediaDevices.getUserMedia({audio:true})" in SRC
    assert "JarvisAdapter.voiceTranscribe(blob).then(function(r){" in SRC
    assert 'inp.value=(inp.value?inp.value+" ":"")+r.text;inp.focus();toast("已填入输入框")' in SRC
    assert 'else toast("没听清，请再说一次。");' in SRC
    assert "麦克风没打开：请允许麦克风权限后再试。" in SRC
