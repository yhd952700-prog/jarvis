"""清理版入口 TDZ/英文 toast 回归（2.0.2 入口接线后重定向）。

旧守卫钉 ui2-workbench 旧入口的状态声明前移与 _zhErr/toastErr；
2.0.2 起入口 = ui2-clean 逐字副本，旧标识符已退役。等强重定向：
入口与清理版字节一致（防旧入口冒充）；清理版 toast 不得直拼
e.message 英文细节；adapter errorText 必须中文兜底（code 映射 +
无中文 message 时通用中文人话），toast 经 errorText 不弹英文。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = (ROOT / "ui2-workbench" / "index.html").read_bytes()
CLEAN = (ROOT / "ui2-clean" / "index.html").read_bytes()
SRC = ENTRY.decode("utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_entry_is_clean_baseline_bytes():
    assert ENTRY == CLEAN
    assert "JarvisClean" in SRC


def test_clean_state_single_declaration():
    # TDZ 防线：核心状态名只声明一次，重复 let/const 即整脚本 SyntaxError
    for name in ("providers", "state", "LIVE"):
        decls = re.findall(r"(?m)^(?:let|const|var) " + name + r"=", SRC)
        # b357/b358 panels: IIFE-scoped var state x2, no TDZ clash
        want = 3 if name == "state" else 1
        assert len(decls) == want, (name, decls)
    assert SRC.count("let state=") == 1


def test_catch_toast_never_raw_english_detail():
    assert not re.search(r'toast\("[^"]*"\+[^)]*\.message', SRC)
    assert not re.search(r"toast\([^)]*\be\.message\b", SRC)
    # adapter errorText 中文兜底：code 映射在位、无中文时通用人话
    assert "ZH_ERR_BY_CODE" in ADAPTER
    assert "操作未成功，请重试" in ADAPTER
    assert "return (e.message || String(e))" not in ADAPTER
