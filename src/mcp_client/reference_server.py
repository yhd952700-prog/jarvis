"""内置只读参考 MCP server（S3-3 首批清单 ①）。

随包附带、本地 stdio、无网络、无写操作，只有三个只读小工具：
``current_time``（当前时间）、``calculate``（纯算术，simpleeval 唯一求值权威）、
``file_info``（只报文件元信息：是否存在/大小/修改时间，不读内容）。

用途：给 MCP 全链（配置→启用→发现→登记→聊天调用）提供一个可离线验真的
真实 server。默认配置中以 disabled 示例登记（见 configs/mcp/servers.json），
机主启用后即可用。运行：``python3 -m src.mcp_client.reference_server``。

注意：``file_info`` 行为只读（只报元信息、不读内容），但因接受任意路径
参数，按 R5-2 分类规则判特权类（write）、登记后须审批才激活——行为只读
≠ 分类只读。
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastmcp.server import FastMCP

mcp = FastMCP("jarvis-reference")


@mcp.tool(name="current_time", annotations={"readOnlyHint": True})
def current_time() -> str:
    """返回当前 UTC 时间（ISO 8601）。只读。"""
    return datetime.now(timezone.utc).isoformat()


@mcp.tool(name="calculate", annotations={"readOnlyHint": True})
def calculate(expression: str) -> str:
    """计算一个纯算术表达式（如 ``2 * (3 + 4)``），返回数字。只读、无副作用。

    求值走唯一安全数学权威（simpleeval，经 src.common.safe_math）；
    本面只许纯算术：无常数、无函数、无复数。表达式形状与结果
    判定归 src.common.server_value（server-check：无界表达式、
    inf/nan 读答案、异常原文回吐此前照骑）。
    """
    from src.common.safe_math import evaluate_math_expression
    from src.common.server_value import (
        calculation_result_or_none,
        expression_or_none,
    )

    judged = expression_or_none(expression)
    if judged is None:
        return "算不了这个表达式。只支持数字与 + - * / // % ** 运算。"
    try:
        value = evaluate_math_expression(judged, allow_complex=False)
    except Exception:  # noqa: BLE001 - 表达式问题给人话，不回吐原文
        return "算不了这个表达式。只支持数字与 + - * / // % ** 运算。"
    result = calculation_result_or_none(value)
    if result is None:
        return "算不了这个表达式。只支持数字与 + - * / // % ** 运算。"
    return result


@mcp.tool(name="file_info", annotations={"readOnlyHint": True})
def file_info(path: str) -> str:
    """报告一个路径的元信息（存在/目录/大小/修改时间），不读取文件内容。只读。

    路径形状判定归 src.common.server_value：控制/bidi/私用
    字形与 secret 形路径拒绝且不原样回吐。
    """
    from src.common.server_value import file_path_or_none

    judged = file_path_or_none(path)
    if judged is None:
        return "路径不合法，无法报告元信息。"
    p = Path(judged)
    try:
        if not p.exists():
            return f"{judged}：不存在"
        st = p.stat()
        kind = "目录" if p.is_dir() else "文件"
    except (OSError, ValueError):
        return f"{judged}：无法读取元信息"
    mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
    return f"{judged}：{kind}，大小 {st.st_size} 字节，修改时间 {mtime}"


if __name__ == "__main__":
    mcp.run(show_banner=False)
