"""Face: MCP official SDK whole-package POC.

Uses the official ``mcp`` Python SDK client (``ClientSession`` +
``stdio_client``, modelcontextprotocol/python-sdk, MIT) against the
in-tree FastMCP reference server: initialize -> tools/list -> tools/call.
No hand-written JSON-RPC; protocol authority is the official SDK.
"""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> int:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_client.reference_server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            assert names == ["calculate", "current_time", "file_info"], names
            result = await session.call_tool("calculate", {"expression": "2 * (3 + 4)"})
            text = "".join(
                getattr(c, "text", "") for c in result.content
            )
            assert "14" in text, text
            print(f"mcp official sdk POC PASS server={init.server_info.name} tools={names} calculate={text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
