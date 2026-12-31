"""Beauty6 b11: 实验入口+模板库独立区+社媒补齐 (gap audit 18:53)."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOST=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
def test_b11_social_registry_parity():
    for n in ("Facebook","Instagram","Threads","TikTok","YouTube","LinkedIn","Pinterest","Reddit","Bluesky","Mastodon","小红书"):
        assert '"'+n+'", "社媒"' in HOST, n
    assert '"X", "社媒"' in HOST
    assert HOST.index("Mastodon") < HOST.index("小红书")
def test_b11_templates_section():
    assert 'id="templatesWrap"' in HOST and 'id="phTemplatesWrap"' in HOST
    assert "模板库" in HOST and "组织模板" in HOST and "流程模板" in HOST
def test_b11_experiments_entry():
    assert 'id="experimentsWrap"' in HOST and 'id="phExperimentsWrap"' in HOST
    assert "跑基准" in HOST and "批准与部署" in HOST and "回滚与演练" in HOST
    assert "不显示假实验" in HOST and "不显示假模板" in HOST
