# Obscura 审计登记（2026-12-29）

对象：h4ckf0r0day/obscura，Rust 无头浏览器引擎（V8 + 自有渲染），
约 4.5 万星。许可证：README 明示 Apache 2.0、GitHub 元数据
Apache-2.0（LICENSE 文件未逐字克隆核对，如实登记）；本批只学
设计、未复制代码，注释保留署名。只静态审计公开 README/资料，
未下载运行、未抓真实站点、未操作账号。

## 三堆
- 已有更强：SSRF/egress 判定（admin/host/loopback 多批，含
  inet_aton 简写、mapped、zone 形）、审批门、Space 隔离、
  浏览器形状唯一权威。Obscura 的 DNS 解析时 SSRF 检查与
  默认拦截内网与贾维斯同向，不重复造。
- 缺且值得学（本批落地）：CDP/MCP 非 loopback 绑定须强
  bearer token（>=32 字节、真熵）才许监听，loopback 默认。
  贾维斯此前无浏览器控制端点绑定判定。落地
  browser_value.judged_cdp_bind/cdp_bind_may_listen，loopback
  拼写委托 loopback 权威，主机名（非 loopback 名）拒绝，
  垃圾/弱 token 拒绝不读 loopback。
- 登记触发：轻量引擎当浏览器选项（CDP/MCP 接法、单文件
  三端、worker 按 RSS/年龄/连接数回收、脚本执行预算、
  截图/PDF/流式）——待浏览器引擎选型批次实测兼容缺口
  （长尾 CSS/Web API/媒体/字体与 Chromium 差异、WebGL
  预览限 Linux）再定，不假装已接。
- 不学（禁区）：隐身反指纹绕反爬、住宅代理绕封、
  navigator.webdriver 伪装、tracker 拦截冒充合规。

## 验证
守卫 tests/test_obscura_audit_20261229.py 先红（ImportError）
后绿 3；窄回归 browser guards a/b/c + 本守卫 23 passed /
1 红（test_approval_shapes_no_repr_consume，还原本批文件
复跑同红，基线红无关；--noconftest 高载标注，终态 CI 为准）；
ruff F,E9 净；tests 零删除。
未验：CI 终态、全量 conftest、Obscura 运行时、Windows 真机、
真浏览器兼容、Hughes 目检。
