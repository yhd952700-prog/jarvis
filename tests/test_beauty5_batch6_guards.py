"""第五轮美化批6守卫：构建产物 assets 必须含批5标记（防源码已合、产物漂移）。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SEC = (ROOT/"ui2-clean/assets/secondary-islands.js").read_text(encoding="utf-8", errors="ignore")
ENDICT = (ROOT/"ui2-clean/assets/en-dict.js").read_text(encoding="utf-8", errors="ignore")
INDEX = (ROOT/"ui2-clean/index.html").read_text(encoding="utf-8", errors="ignore")

def test_secondary_asset_carries_batch5():
    assert "搜索设置" in SEC
    assert "data-approval-id" in SEC
    assert "先显示" in SEC

def test_en_dict_asset_rebuilt():
    assert "Search settings" in ENDICT or "搜索设置" in ENDICT

def test_index_carries_batch5_style():
    assert ".set-search" in INDEX
