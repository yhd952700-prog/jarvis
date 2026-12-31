# JARVIS Muse工具盘点 2026-12-31 实测
可用：文件系统、终端Shell、git2.43.0、gh2.102.0已登录yhd952700-prog、rg14.1.0、jq1.7、python3.12.3、node24.22.1/npm10.9.4、tools-venv ruff0.17.5/pytest9.2.0、CI run日志gh实查、定时任务、Agent通信、长期状态文件、Artifact。
部分可用：浏览器（主线live，子代理search/open文本）、DB客户端（sqlite python）、Docker CI（Actions hosted，PR48 run53004907392 queued）、MCP GitHub/Gmail/Drive等连接器。
未配置本机（优先Actions不重复装）：fd/yq/uv/pnpm/actionlint/zizmor/playwright CLI/gitleaks/syft/grype/mypy——基线pyproject/CI已有声明的走CI，缺口登记F/G线配套同批补，不在本机乱装（配额91%）。
无法用：本机Docker/Podman（Hughes禁装）、正式服务直切（审批边界）。
CI能力实测：gh run list成功查run/分支/事件；日志artifact失败step SHA对照PR监控可用；最小权限恢复分支推送、禁自合并main。
