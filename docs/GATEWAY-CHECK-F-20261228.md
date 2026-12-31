# GATEWAY-CHECK-F 2026-12-28 网关入口绑定残留面

范围：`src/gateway/__main__.py` 入口 resolve_bind / display_host /
resolve_log_dir / _can_bind / find_available_port /
write_gateway_port_file。gateway a-e（观察、timing/http_limits/
load_shed、OverloadGuard/GZip/view_as/license、network registry、
console_static）不重做。探针只临时目录先实证全中。判定归唯一
权威 `src/common/gateway_value.py`（新增 bind_host_or_none /
bind_port_or_none / display_host_or_default / log_filename_or_none /
port_attempts），主机形委托 remote_value.listen_host_or_none，
不另立副本。24 家嘲讽常开，本批还账点：网关入口换个拼写就绑
垃圾地址、IPv6 永远探不到空端口。

真缺陷与修复：
1. HOST 垃圾照绑：CRLF、`host:port`、命名空间、全角、通配 `*`、
   非规范数字 `127.1`/`999.1.1.1`、secret 形照进 uvicorn/日志/
   gateway.port。现判定拒绝、硬错误可读文案（同 PORT 契约，
   不静默回落回环掩盖操作者意图）；`0.0.0.0`/`::1`/`localhost` 保活。
2. PORT 影子拼写：全角/阿拉伯数字、`8_080`、`+8080`、`08080`
   被 int() 照收，与远程判定口径不一致。现只认规范 ASCII
   数字 1..65535、无前导零。
3. display_host 崩/骑行：evil str/容器崩启动打印，secret/CRLF/
   全角通配骑进 URL。现垃圾读回环不回吐，裸 IPv6 加方括号。
4. resolve_log_dir 崩/骑行：handlers list 崩、容器 filename 被
   str() 成怪目录、secret/CRLF 段骑进 mkdir 路径。现 exact
   dict 形状 + 判定 filename，垃圾回落程序 logs。
5. IPv6 端口探测永远假占用：_can_bind 只用 AF_INET，`::1`
   空端口读占用、find_available_port 直接抛。现按地址族探测
   （通配 :: 探 ::1）；requested 0/bool/str/float 垃圾拒绝，
   max_attempts 垃圾回默认、封顶 1000。gateway.port 写前判定，
   垃圾 host/port 不落盘。

验证：守卫 `tests/test_gateway_check_f_20261228.py` 先红 4 后绿 4；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：垃圾 HOST/影子 PORT 今后拒绝启动并给
可读文案。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真网关 E2E。
