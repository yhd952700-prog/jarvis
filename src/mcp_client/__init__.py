"""MCP 客户端桥（S3-3）：配置存储、工具发现、V7 技能包式登记、聊天接入。

为什么不在 ``src/adapters`` 下：``tests/test_adapters_wiring_status.py`` 的护栏
规定 ``src/gateway`` / ``src/ai`` 运行时不得 import ``src/adapters``（唯一例外是
``src/gateway/mcp.py``）。本包是中立层：内部可以引用适配器，对外给网关与聊天
主循环提供不带 adapters 前缀的接口。
"""
