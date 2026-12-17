"""内置只读参考 MCP server（S3-3 首批清单 ①）。

随包附带、本地 stdio、无网络、无写操作，只有三个只读小工具：
``current_time``（当前时间）、``calculate``（纯算术，AST 白名单求值）、
``file_info``（只报文件元信息：是否存在/大小/修改时间，不读内容）。

用途：给 MCP 全链（配置→启用→发现→登记→聊天调用）提供一个可离线验真的
真实 server。默认配置中以 disabled 示例登记（见 configs/mcp/servers.json），
机主启用后即可用。运行：``python3 -m src.mcp_client.reference_server``。

注意：``file_info`` 行为只读（只报元信息、不读内容），但因接受任意路径
参数，按 R5-2 分类规则判特权类（write）、登记后须审批才激活——行为只读
≠ 分类只读。
"""

from __future__ import annotations

import ast
import operator
from datetime import datetime, timezone
from pathlib import Path

from fastmcp.server import FastMCP

mcp = FastMCP("jarvis-reference")


@mcp.tool(name="current_time", annotations={"readOnlyHint": True})
def current_time() -> str:
    """返回当前 UTC 时间（ISO 8601）。只读。"""
    return datetime.now(timezone.utc).isoformat()


_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))
    raise ValueError("只支持数字与 + - * / // % ** 运算")


@mcp.tool(name="calculate", annotations={"readOnlyHint": True})
def calculate(expression: str) -> str:
    """计算一个纯算术表达式（如 ``2 * (3 + 4)``），返回数字。只读、无副作用。"""
    try:
        value = _eval(ast.parse(str(expression), mode="eval"))
    except Exception as exc:  # noqa: BLE001 - 表达式问题给人话
        return f"算不了这个表达式：{exc}。只支持数字与 + - * / // % ** 运算。"
    return str(int(value) if float(value).is_integer() else value)


@mcp.tool(name="file_info", annotations={"readOnlyHint": True})
def file_info(path: str) -> str:
    """报告一个路径的元信息（存在/目录/大小/修改时间），不读取文件内容。只读。"""
    p = Path(str(path))
    if not p.exists():
        return f"{path}：不存在"
    st = p.stat()
    kind = "目录" if p.is_dir() else "文件"
    mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
    return f"{path}：{kind}，大小 {st.st_size} 字节，修改时间 {mtime}"


if __name__ == "__main__":
    mcp.run(show_banner=False)
