"""shell brace 展开唯一权威（bracex，全球扩展第二十二批分片 A）。

旧面：terminal detection patterns.py 手写 ``_BRACE_ALTERNATION_RE``
全词匹配 ``{a,b,c}``（字符集限字母数字与 ``_./:%@+=^-``）做命令词
去混淆。shell 的 brace 展开远不止这一种拼写：前缀/后缀
（``r{m,x}``、``pre{a,b}post``）、嵌套（``{r{m,x},-rf,/}``）、
空替代（``{rm,,-rf,/}``）、``~``/glob 替代、序号
（``{a..c}``）全都真展开，旧面全部漏检（探针实测
``r{m,x} -rf /`` 等 detect=False）。

本模块是全仓唯一的「shell brace 展开」出口：

1. 展开归 bracex（MIT，已在锁 3.3，wcmatch 传递依赖）——
   替代/嵌套/序号/转义语义都由库判定，不再手写正则切分。
   bracex 缺失直接 ImportError，绝不回落手写面（回落即第二权威）。
2. 外壳 fail-closed：只对安全字符集的单个词展开。引号、``$``、
   反斜杠、空白与 shell 分隔符在场一律不展开（返回 ``None``）——
   引号内 brace 是字面、``${...}`` 是参数展开不是 brace 展开，
   展开它们会把字面文本误判成命令。调用方拿 ``None`` 走既有
   去混淆路径，契约不变。
3. 长度与展开数双上限：超长 brace 词、展开爆炸
   （``{a,b}`` 连乘、``{1..1000}``）一律抛 ``BraceExpandError``，
   绝不部分展开或猜测；调用方保留原词给其余检测规则。
   无展开（无 brace、无替代、不平衡、全空替代）返回 ``None``。
"""

from __future__ import annotations

import re
from typing import List, Optional

#: brace 词长度上限（命令词远短于此；超长即异常形状）。
_MAX_WORD_LENGTH = 512
#: 展开数上限（命令词去混淆只需看清首词与参数，64 足够）。
_MAX_EXPANSIONS = 64

# 安全字符集：旧手写面字符集 + ~（家目录替代）与 glob 元字符
# * ? [ ]（brace 展开后 shell 还会 glob，检测面保留原样拼接）。
# 引号/$/反斜杠/空白/分隔符不在集内——在场即不展开。
_SAFE_WORD_RE = re.compile(r"^[A-Za-z0-9_./:%@+=^~*?\[\]{},-]+$")


class BraceExpandError(ValueError):
    """brace 展开失败（fail-closed）。``reason`` 为机读分类。"""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


def expand_brace_word(word: str) -> Optional[List[str]]:
    """展开单个 shell 词的 brace 替代；不适用时返回 ``None``。

    返回展开后的词表（shell 语义：一个词变多个词，顺序同 shell）。
    无 brace/无替代/不平衡/全空替代/含不安全字符返回 ``None``；
    超长、展开爆炸、非字符串形状抛 ``BraceExpandError``。
    """
    if not isinstance(word, str):
        raise BraceExpandError(
            "shape", f"brace 词必须是 str，实际 {type(word).__name__}"
        )
    if "{" not in word or "}" not in word:
        return None
    if len(word) > _MAX_WORD_LENGTH:
        raise BraceExpandError(
            "too_long", f"brace 词超长（{len(word)} > {_MAX_WORD_LENGTH}）"
        )
    if not _SAFE_WORD_RE.match(word):
        return None

    import bracex

    try:
        expanded = bracex.expand(word, limit=_MAX_EXPANSIONS)
    except bracex.ExpansionLimitException as exc:
        raise BraceExpandError(
            "limit", f"brace 展开超上限 {_MAX_EXPANSIONS}：{word!r}"
        ) from exc
    if not expanded or expanded == [word]:
        return None
    return list(expanded)
