"""剩余12窗 live 补验+美化守卫（台账 31/32/33/34/35/45/73/77/
92/98/113/117，2026-12-24）。

live 真数据实拍量测：chip35/mic40/switch26/react-flow32/
suggest37/send36 归 ctl44；询盘无空间诚实选空间态（不报
validation_error）；任务区内联样式归令牌类；证据命名空间
统一；3D 注入层键44。live 原后端调用不变，不改定版三区/
四入口与右区六键；45 只拍入口面不走外部 OAuth，98 诚实
未接通不索麦克风。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
TASK = (WB / "task-island.tsx").read_text(encoding="utf-8")
EVIDENCE = (WB / "evidence-island.tsx").read_text(encoding="utf-8")
VOICE = (WB / "voice-island.tsx").read_text(encoding="utf-8")
CONNECT = (WB / "connect-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_chip_and_controls_44():
    # 31-35/73/77 共用 chip 桌面35 -> ctl44
    assert ".chip{display:inline-flex;align-items:center;justify-content:center" in CSS
    assert "min-height:var(--ctl);border:1px solid var(--border-strong);background:var(--panel)" in CSS  # ci55 b22 contrast
    # 73 工具开关命中区44（视觉轨 ::before 26）
    assert ".jc-switch{flex:none;width:46px;height:44px;min-height:var(--ctl)" in CSS
    assert ".jc-switch::before{" in CSS
    assert ".jc-switch.on::before{background:var(--amber)}" in CSS
    # 33 流程图缩放键44：源头 org-flow OVERRIDES 定44，不靠宿主
    # !important 覆写（ci-cu：宿主规则删，author !important 回4锁）
    org = (WB / "org-flow-chunk.tsx").read_text(encoding="utf-8")
    assert ".jarvis-org-flow .react-flow__controls-button{" in org
    assert "width:44px;height:44px}" in org
    assert "width:32px;height:32px" not in org
    assert ".react-flow__controls-button{width:44px!important" not in CSS
    # 98 麦克风键44 + 语音条44，诚实未接通文案保留
    assert ".jc-mic{flex:none;width:44px;height:44px;" in CSS
    assert ".voice-bar{display:flex;align-items:center;min-height:var(--ctl);" in CSS
    assert "语音输入未接通" in VOICE
    # 建议药丸/发送键同归44
    assert ".suggest-chip{min-height:var(--ctl);" in CSS
    assert ".send{width:44px;height:44px;" in CSS


def test_task_sections_tokens_and_inquiry_no_space():
    # 31/32/33/34/35 内联样式清零归令牌类
    assert "style={{" not in TASK
    assert 'className="card jc-card-mb"' in TASK
    assert ".jc-card-mb{margin-bottom:var(--sp-3)}" in CSS
    assert ".jc-card-mt{margin-top:var(--sp-3)}" in CSS
    # 32 无空间诚实态：宿主不发请求、岛明示选空间，不报字段错
    assert "if(!spaceId()){st.inquiry={configured:false,noSpace:true" in INDEX
    assert "noSpace:!!d.noSpace" in INDEX
    assert "先选择一个空间" in TASK
    assert "未选空间" in TASK
    assert "noSpace?: boolean" in TASK


def test_evidence_and_subscription_and_tool_confirm():
    # 113 命名统一空间（不混 Space），摘录展开键原44保留
    assert "未选择空间" in EVIDENCE
    assert "未选择 Space" not in EVIDENCE
    assert "看原文里的话" in EVIDENCE
    assert "收起原文" in EVIDENCE
    assert ".jc-ev-more{min-height:var(--ctl);" in CSS
    # 45 订阅入口面：名+状态点、其他订阅44、官方授权说明一处
    assert "订阅登录" in CONNECT
    assert ".jc-connect-sub .sub-btn{display:flex;align-items:center;gap:var(--sp-2);min-height:var(--ctl-lg)}" in CSS
    assert ".jc-sub-other{" in CSS and "min-height:var(--ctl)" in CSS
    # 73 C档启用确认危险色保留（触发需待启用C档工具）
    assert 'modal.kind === "tool-enable-confirm"' in SKILLS
    assert "确认启用 C 档工具" in SKILLS
    assert "可操控电脑或看屏幕。确认后下一句话生效。" in SKILLS


def test_living3d_injected_keys():
    # 92 注入层键44/字号13/圆角12，chip 12
    assert "#jcLiving3D button{" in INDEX
    assert "min-height:44px;font-size:var(--fs-13)" in INDEX
    assert "#jcLiving3D .jcL3Chip{display:inline-flex;align-items:center;min-height:32px" in INDEX
