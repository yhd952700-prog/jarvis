"""bracex shell brace 展开唯一权威等价/负测（全球扩展第二十二批分片 A）。

旧面：terminal detection patterns.py 手写 ``_BRACE_ALTERNATION_RE``
全词匹配 ``{a,b,c}``（字符集限字母数字与 ``_./:%@+=^-``）做命令词
去混淆。探针实测旧缺陷（基线 314e6deb）：

* 前缀式 ``r{m,x} -rf /``、嵌套式 ``{r{m,x},-rf,/}``、
  空替代 ``{rm,,-rf,/}``、``~`` 替代 ``{rm,-rf,~}`` 均漏检
  （detect=False），而 ``{rm,-rf,/}`` 与 ``rm -rf /`` 均检出——
  shell 对这些拼写都会做 brace 展开，检测面却只认最窄一种。

bracex 3.3 已在锁（requirements:87、uv.lock）、oss-registry
原 used:no、MIT。本批收 src/common/brace_expand.py 单出口为
shell brace 展开唯一权威（bracex 展开 + 外壳 fail-closed：
引号/$/反斜杠/空白/分隔符在场不展开保字面语义、长度与展开数
上限、无展开返回 None 走既有去混淆路径），patterns.py 删手写
正则全委托；命令词变体拼接与检测契约不变。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.brace_expand import BraceExpandError, expand_brace_word
from src.computer.terminal.detection.patterns import (
    _deobfuscate_shell_word,
    detect_dangerous_command,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_bracex_is_sole_brace_expand_authority() -> None:
    common = (REPO_ROOT / "src/common/brace_expand.py").read_text(encoding="utf-8")
    assert "import bracex" in common
    patterns = (
        REPO_ROOT / "src/computer/terminal/detection/patterns.py"
    ).read_text(encoding="utf-8")
    assert "src.common.brace_expand" in patterns
    assert "_BRACE_ALTERNATION_RE" not in patterns
    assert "import bracex" not in patterns


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        # 旧手写面已覆盖式（等价不回退）
        ("{rm,-rf,/}", ["rm", "-rf", "/"]),
        ("{delete,print}", ["delete", "print"]),
        # 旧缺陷式：前缀/后缀/嵌套/空替代/~/glob 替代/序号
        ("r{m,x}", ["rm", "rx"]),
        ("pre{a,b}post", ["preapost", "prebpost"]),
        ("{r{m,x},-rf,/}", ["rm", "rx", "-rf", "/"]),
        ("{rm,,-rf,/}", ["rm", "-rf", "/"]),
        ("{rm,-rf,~}", ["rm", "-rf", "~"]),
        ("{rm,-rf,/*}", ["rm", "-rf", "/*"]),
        ("x{a,b}y{c,d}z", ["xaycz", "xaydz", "xbycz", "xbydz"]),
        ("{a..c}", ["a", "b", "c"]),
        ("{-1..1}", ["-1", "0", "1"]),
    ],
)
def test_expand_brace_word_equivalence(word: str, expected: list[str]) -> None:
    assert expand_brace_word(word) == expected


@pytest.mark.parametrize(
    "word",
    [
        "rm",  # 无 brace
        "{a}",  # 无替代，不展开
        "{}",
        "{a,b",  # 不平衡
        "{,}",  # 全空替代
        "'{rm,-rf,/}'",  # 引号内字面，shell 不展开
        '"{rm,-rf,/}"',
        "${IFS}",  # 参数展开不是 brace 展开
        "{a,b}$x",
        r"\{a,b}",  # 转义字面
        "{a,b};rm",  # 分隔符在场不是单个词
        "{a,b}|cat",
        "{a,b} c",  # 空白在场
        "",
    ],
)
def test_expand_brace_word_no_expansion(word: str) -> None:
    assert expand_brace_word(word) is None


def test_expand_brace_word_fail_closed() -> None:
    # 展开爆炸：超上限 typed error，绝不部分展开/猜测
    with pytest.raises(BraceExpandError):
        expand_brace_word("{a,b}" * 10)
    with pytest.raises(BraceExpandError):
        expand_brace_word("{1..1000}")
    # 超长 brace 词
    with pytest.raises(BraceExpandError):
        expand_brace_word("{" + "a," * 300 + "b}")
    # 非字符串形状
    with pytest.raises(BraceExpandError):
        expand_brace_word(None)  # type: ignore[arg-type]
    with pytest.raises(BraceExpandError):
        expand_brace_word(b"{a,b}")  # type: ignore[arg-type]


def test_deobfuscate_shell_word_contract() -> None:
    # 旧式等价
    assert _deobfuscate_shell_word("{rm,-rf,/}") == "rm -rf /"
    # 旧缺陷式治愈
    assert _deobfuscate_shell_word("r{m,x}") == "rm rx"
    assert _deobfuscate_shell_word("{r{m,x},-rf,/}") == "rm rx -rf /"
    assert _deobfuscate_shell_word("{rm,,-rf,/}") == "rm -rf /"
    assert _deobfuscate_shell_word("{rm,-rf,~}") == "rm -rf ~"
    # 无 brace / 引号字面走既有去混淆路径不变
    assert _deobfuscate_shell_word("rm") == "rm"
    assert _deobfuscate_shell_word("r''m") == "rm"
    # 超限 brace 词不崩、不猜测展开，原词保留给其余规则
    bomb = "{a,b}" * 10
    assert _deobfuscate_shell_word(bomb) == bomb


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf /",
        "{rm,-rf,/}",
        "r{m,x} -rf /",
        "{r{m,x},-rf,/}",
        "{rm,,-rf,/}",
        "{rm,-rf,~}",
    ],
)
def test_detect_brace_spelled_rm(command: str) -> None:
    detected, _description, _key = detect_dangerous_command(command)
    assert detected, command


@pytest.mark.parametrize(
    "command",
    [
        "echo {a,b}",
        "echo hello",
        "ls -la",
    ],
)
def test_detect_brace_benign_not_flagged(command: str) -> None:
    detected, _description, _key = detect_dangerous_command(command)
    assert not detected, command
