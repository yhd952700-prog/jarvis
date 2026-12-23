"""日期串解析唯一权威（python-dateutil，全球扩展第十二批分片 B）。

旧面是 ai/tools/builtin.DateTimeTool._parse_date 手写 7 格式
strptime 轮询。带首尾空白、HH:MM、ISO 时区/小数秒、月份名
日期全被误拒；每加一种格式就要再改一处手写表。

裸换 ``dateutil.parser.parse`` 有三处实测分歧，本模块单出口收紧：

1. ``dayfirst=True`` 会误读 ISO（2026-01-02 -> 2 月 1 日），
   ``dayfirst=False`` 又改掉旧契约的斜杠日优先
   （01/02/2026 旧 = 2 月 1 日）。按形状分流：年优先形状走
   ``yearfirst=True``，斜杠 d/m/Y 形状走 ``dayfirst=True``
   （12/31 这类 d/m 不成立时 dateutil 自动回落 m/d，与旧面一致）。
   形状判定（完整年月日门 + 分流）已真移植到 TS 核心
   ``sidecar/src/date-shape-judgement.ts``（IPC ``date.shape``，
   双引擎 204A），本模块只按旧序提取 typed facts（isinstance
   种类、旧 strip() 探针、剥离后文本的字符类骨架）并按回码
   分流/拒绝；日期原文绝不进 IPC。核心不可用抛错 fail-closed，
   绝不本地编造分流、绝不以编造的路由解析日期。
2. 残缺日期裸 dateutil 会拿今天补齐（2026 -> 今日月日、
   2026-01 -> 今日日），两位年会被误读（01/02/26 ->
   2001-02-26）。形状门只放行完整年月日（四位年），其余
   fail-closed，绝不猜测补齐。
3. 带时区输入转 UTC naive 返回，保调用方 add_days/diff 的
   naive 算术契约（aware 与 naive 混排不崩）。

非法输入抛 ``ValueError("Could not parse date: <原文>")``，
与旧面文案逐字一致。账本摄入面（tasks/content_patrol 的
Excel 序列日期 + 内嵌日期搜索）语义不同，不经此出口。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dateutil import parser as _parser

#: 骨架里保留字面的字母：时间分隔 T、时区名 Z/UTC/GMT、
#: 序数后缀 st/nd/rd/th。其余 ASCII 字母一律 "A"。
_LITERAL_LETTERS = frozenset("TZUCGMstndrh")


def _skeleton(text: str) -> str:
    """剥离后文本的字符类骨架（typed facts，原文不进 IPC）。

    一字一码：Unicode 十进制数字 "0"（旧正则 ``\\d``）、
    字面字母保留、其余 ASCII 字母 "A"、U+0020 空格、
    其余 Unicode 空白 "W"（旧正则 ``\\s``）、换行 "N"、
    标点 - / : . , + 保留、其余 "X"。同码连跑截到 10
    ——形状模式对更长的同码连跑不可区分（数字组至多
    8、字母组至多 9、小数秒至多 6，空白与分隔连跑只
    问有无/单复），判定等价由差分验证。骨架读底层
    存储，与旧正则读的同一缓冲。
    """
    plain = str.__getitem__(text, slice(None))
    codes: list[str] = []
    for char in plain:
        if char.isdecimal():
            codes.append("0")
        elif char in _LITERAL_LETTERS:
            codes.append(char)
        elif "A" <= char <= "Z" or "a" <= char <= "z":
            codes.append("A")
        elif char == " ":
            codes.append(" ")
        elif char == "\n":
            codes.append("N")
        elif char.isspace():
            codes.append("W")
        elif char in "-/:.,+":
            codes.append(char)
        else:
            codes.append("X")
    compressed: list[str] = []
    run_code = ""
    run_len = 0
    for code in codes:
        if code == run_code:
            run_len += 1
        else:
            run_code = code
            run_len = 1
        if run_len <= 10:
            compressed.append(code)
    return "".join(compressed)


def parse_date_string(date_str: str) -> datetime:
    """解析完整日期串为 naive datetime；非法抛 ValueError。

    只接受完整年月日（四位年）：年优先形状（ISO/YMD/紧凑/
    月份名）与斜杠 d/m/Y 形状，可带 HH:MM[:SS[.ffffff]] 与
    时区（aware 转 UTC naive）。残缺日期、两位年、相对词、
    尾随垃圾一律拒绝，不补齐不猜测。形状判定在 TS 核心
    （dual204 A），本函数只提取探针事实并按回码分流；
    dateutil 解析与 UTC 转换留在本地。
    """
    from src.dual_engine.date_shape_judgement import judge

    errors: dict[str, BaseException] = {}
    if isinstance(date_str, str):
        text = date_str.strip()
        if isinstance(text, str):
            facts: dict[str, Any] = {
                "value_kind": "str",
                "skeleton": _skeleton(text),
            }
        else:
            # 旧面正则对非 str 的 strip() 结果抛 TypeError；
            # 探针错误由核心选源后本地原样重抛。
            errors["strip_probe"] = TypeError(
                "expected string or bytes-like object, "
                f"got '{type(text).__name__}'"
            )
            facts = {
                "value_kind": "str",
                "skeleton": "",
                "error_source": "strip_probe",
            }
    else:
        text = ""
        facts = {"value_kind": "other"}
    verdict = judge("date_shape_judgement", facts)
    action = verdict.get("action")
    if action == "raise":
        raise errors[verdict["source"]]
    if action == "dayfirst":
        kwargs = {"dayfirst": True}
    elif action == "yearfirst":
        kwargs = {"yearfirst": True}
    else:
        raise ValueError(f"Could not parse date: {date_str}")
    try:
        parsed = _parser.parse(text, **kwargs)
    except (ValueError, OverflowError):
        raise ValueError(f"Could not parse date: {date_str}") from None
    if parsed.tzinfo is not None:
        try:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
        except (ValueError, OverflowError):
            raise ValueError(f"Could not parse date: {date_str}") from None
    return parsed
