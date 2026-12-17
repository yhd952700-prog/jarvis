"""live Approvals TDZ + 错误提示英文回归。

根因:liveApprovals/liveMH 等状态 let 声明在主脚本后段,初始化中途
出错时全进 TDZ;typeof 未初始化 let 直接抛 ReferenceError(守不住),
pick catch 把 e.message 英文原样弹 toast。修复:状态声明前移主脚本
最前;catch toast 一律 toastErr/_zhErr 只中文人话,技术细节进 console。
"""
import re
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "ui2-workbench" / "index.html"
SRC = INDEX.read_text(encoding="utf-8")
MAIN = SRC.index("<script>\n/* 状态声明前移")
APPROVAL = SRC.index("const APPROVAL_OPEN=")


def test_live_state_declared_at_script_top():
    for name in ("liveApprovals", "liveMH", "liveApps", "vaultLive",
                 "providers", "uiSet", "pushState", "pairState",
                 "liveUsage", "liveDrafts", "state"):
        decl = re.search(r"(?m)^(?:let|const) [^\n]*\b" + name + r"=", SRC)
        assert decl, name
        assert MAIN < decl.start() < APPROVAL, name
        assert len(re.findall(r"(?m)^(?:let|const) [^\n]*\b" + name + r"=", SRC)) == 1, name


def test_catch_toast_never_raw_english_detail():
    assert "function _zhErr(e)" in SRC
    assert "function toastErr(prefix,e)" in SRC
    # toast 不得直拼 errorText / e.message 英文细节
    assert not re.search(r'toast\([^)]*errorText\(', SRC)
    assert not re.search(r'toast\("[^"]*"\+[^)]*\.message', SRC)
    assert 'toast("打开失败："+_zhErr(e)' in SRC
