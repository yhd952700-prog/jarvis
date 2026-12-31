# SERVER-CHECK 2026-12-28（服务核查）

范围：独立服务残留面——旧指标服务 `src/api/server.py` 与内置
参考 MCP server `src/mcp_client/reference_server.py`。网关
a–f、MCP a–e、preview/web 已判定面未重做。探针只临时目录
先实证全中。判定归新唯一权威 `src/common/server_value.py`，
Host 解析委托 `http_headers.parse_host_header`、CSRF 委托
`csrf_value`、provider/model/latency 委托 `provider_value`、
成功率委托 `ratio_value`、secret 形状委托 `session_value`，
不另立副本。24 家嘲讽常开到变态真狠，本批还账点：旧服务
无鉴权写入口换个 Host/Origin 就能跨站写、参考 server 把
inf 当答案。

## 真缺陷与修复

1. **旧服务无 Host/CSRF 闸**：陌生 Host 健康检查 200、跨站
   Origin + 伪造 Host POST 写指标 200（未鉴权，DNS rebinding/
   CSRF 直达）。现纯 ASGI 闸：Host 只认回环
   （127.0.0.1/localhost/::1，`testserver` 拒绝）、重复守卫头
   拒绝、写请求走 `csrf_write_rejected`（同源回环 Origin
   放行）。
2. **文档面暴露**：`/docs`、`/redoc`、`/openapi.json` 全 200。
   现三面关闭 404。
3. **写 body 第二判定**：pydantic 模型收重复 JSON 键（后写胜，
   第二个 provider 静默替换）、额外字段忽略、provider 无界
   文本。现 `metric_payload_or_none`：exact bytes、64KiB 封顶
   先于解析、重复键拒绝、精确键集、逐值委托判定；端点只收
   `application/json`、流式封顶。旧 `ProviderMetricIn` 删除。
4. **参考 server 计算造假/回吐**：`1e308*10` 读 `inf`、
   inf-inf 读 `nan` 当答案，表达式无界，异常原文回吐。现
   `expression_or_none`（512 封顶/影子字形/secret 拒绝）+
   `calculation_result_or_none`（有限才读答案、-0.0 归一），
   失败只给人话不回吐原文。
5. **参考 server 路径回吐**：secret/控制/bidi/私用字形路径
   原样回吐，stat 异常裸崩。现 `file_path_or_none` 判定后
   才 stat/回吐，垃圾读中性拒绝，café/中文路径保留。

## 验证

守卫 `tests/test_server_check_20261228.py` 先红（模块缺失）
后绿 6 passed；窄回归 provider-check-c + api-readiness
9 passed、sse-replace9 legacy + runtime-baseline 3 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：旧指标服务今后只认回环 Host、
跨站写拒绝、文档面关闭、重复键/额外字段/超大 body 422；
参考 server 垃圾表达式/路径只读人话拒绝。如实未验：CI
终态、全量 conftest、常驻旧树、真外部 MCP（fastmcp 环境
缺席，参考 server 只验判定权威+接线）、Windows 真机、真账号。
