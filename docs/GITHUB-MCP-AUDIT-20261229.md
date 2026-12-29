# github-mcp-server 审计登记 2026-12-29

队列 89。github/github-mcp-server，约 3.5 万星（队列快照），
GitHub 官方 MCP 服务器，Go 实现，远程托管 + 本地 Docker/二进制。
许可证 MIT（多源核实；仓库原文未克隆核，见未验），可直接用保留
声明；本批只学设计未复制代码，未安装未运行未碰真实账号/令牌。
贸易只是其中要干的活，不单列核心。

## 三堆

- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、
  遥测默认关、localhost 绑定、MCP 形状判定（readOnlyHint 字符串
  不误读）、无主人登录墙。
- 缺且值得学（已落地）：工具集暴露判定
  `mcp_value.judged_mcp_tool_exposure/mcp_tool_may_expose`
  唯一权威——工具只从已启用工具集暴露，只读模式压过显式点名的
  写工具（它默认集含写工具、只读是刻意一步），写工具须批准，
  不可信公开内容读 lockdown，垃圾读 None 永不暴露。
- 不学：整套 Go 服务器当第二 MCP 权威、远程托管默认（数据出本机）、
  默认集写工具默认开、令牌宽 scope 默认面、Insiders 实验面默认开。
- 登记触发：令牌 scope 与工具集对齐判定、工具定义上下文预算判定、
  动态工具集（已移除）不复活、远程/本地面选择判定，待真 MCP 接线。

## 验证

守卫先红 ImportError 后绿 5；窄回归 github-mcp+chainlit+anarlog
14 passed（`--noconftest` 标注，终态以 CI 为准）；ruff 见 journal。
未验：许可证仓库原文、对方运行时、CI 终态、全量 conftest、
真 MCP/GitHub 接线、Windows 真机、Hughes 目检。
