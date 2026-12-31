"""orphan cluster4: src 字符串字面量里的 docs/scripts/tests 指针必须存在。

模块 docstring 与用户可见文案指着不存在的文档（会议平台限制、语音
许可、主/子账号规矩等 10 个死指针），用户照着找只会扑空。合成评测
语料、上游登记、脚手架模板、拒绝示例显式登记豁免，豁免过期也红。
只扫字符串字面量（AST），注释不在本守卫范围。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REF = re.compile(r"(?:docs|scripts|tests)/[A-Za-z0-9_./-]+\.(?:md|py|sh|ps1|json)\b")

ALLOWED = {
    ("src/gateway/be_suggest_c.py", "tests/test_plugin.py"):
        "plugin 脚手架生成模板路径",
    ("src/integrations/hermes/text_sanitize.py",
     "tests/utils/test_ansi_strip.py"): "hermes 上游仓路径登记",
    ("src/knowledge/evaluation.py", "scripts/launch_gateway.py"):
        "合成评测语料虚构文档，非真实指针",
    ("src/selfmod/commands.py", "tests/test_x.py"): "命令拒绝示例占位",
}


def _missing():
    found = set()
    for path in (REPO / "src").rglob("*.py"):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(REPO).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for ref in REF.findall(node.value):
                    if not (REPO / ref).exists():
                        found.add((rel, ref))
    return found


def test_src_string_pointers_exist_or_registered():
    missing = _missing()
    unregistered = sorted(missing - set(ALLOWED))
    stale_allow = sorted(set(ALLOWED) - missing)
    assert not unregistered, f"src 字符串指针指向不存在文件: {unregistered}"
    assert not stale_allow, f"豁免已过期须删: {stale_allow}"
