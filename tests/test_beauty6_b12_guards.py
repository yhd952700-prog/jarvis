"""Beauty6 b12 full audit: seven questions + create advanced itemised."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
CREATE=(ROOT/"frontend/src/workbench/create-island.tsx").read_text(encoding="utf-8")
def test_b12_channel_cards_not_dead():
    # ci17/b39: channel cards now carry a real connect button (not dead
    # disabled) + status dot; pin exact new shape
    assert '<span class="jc-builtin-status"><span class="jc-builtin-dot warn" aria-hidden="true"></span>未连接</span>' in HOST
    assert 'class="chip jc-chan-conn" aria-label="连接 ' in HOST
    assert 'jcChannelConnect(' in HOST
def test_b12_create_advanced_itemised():
    for g in ("职位与空间","模型与记忆","技能与插件","安全与审批","协作","用量提醒"):
        assert g in CREATE, g
    assert "全部技能与工具默认可用" in CREATE
    assert "每位员工每天 5 美元、每任务 1 美元" in CREATE
    assert "生日就是创建日" in CREATE and "汇报链" in CREATE
def test_b12_tokens_unified():
    for t in ("--rd-pill:99px","--rd-12:12px","--fs-13:13px","--sp-4:16px"):
        assert t in HOST, t
