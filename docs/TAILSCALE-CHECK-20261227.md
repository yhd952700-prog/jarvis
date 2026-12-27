# TAILSCALE-CHECK 20261227

范围：Tailscale 残留面——网卡枚举、CLI 探针输出、显式绑定主机透传、
探测超时默认值、警告/保存错误回吐、脚本拷贝（gen_local_cert /
start_jarvis）。remote-check（存量模式/端口文件、探针 CGNAT 范围、
监听主机）、remote-check-b、network-check-b 已判定面未重做。
探针只临时目录/假可执行文件先实证。

真缺陷与修复（判定唯一权威 `src/common/remote_value.py`）：
1. 网卡枚举 evil dict/list 子类钩子崩且 secret 外抛、evil addr 属性
   崩、无界 CGNAT 表实测 16384 条直进 Host 白名单。现 exact 容器、
   逐项隔离、`tailscale_addresses_or_empty` 去重封顶 16。
2. CLI 探针三份拷贝 `capture_output` 无界捕获，假/坏 tailscale 狂喷
   输出吃光状态接口内存。现 `tailscale_cli_addresses` stdout 封顶
   64KiB（超限杀进程整表拒绝）、stderr 丢弃、超时判定，三处委托。
3. `effective_bind_host` 垃圾显式主机（换行/host:port/300 字/路径）
   原样透传 uvicorn 与日志。现 `listen_host_or_none` 判定，垃圾
   fail-closed 回环；方括号只认成对 IPv6 形。
4. `probe_timeout` 垃圾默认值（inf/负/容器）照回，subprocess 超时
   挂死或崩。现默认值同判定，垃圾读出厂 5 秒。
5. `warn_if_exposed` 垃圾 host 换行伪造日志、容器 remote_mode 崩；
   保存远程模式 OSError 原文（含路径）回吐。现判定后打印、错误中性。
6. start_jarvis `_is_loopback` 拷贝与唯一权威口径不一（localhost./
   127.1 不认）。现委托 `common.loopback`，删拷贝。

验证：守卫先红 5 后绿 5；窄回归 tailscale/remote 两批/guard/lan/
gen-cert/dual remote 30 passed（`--noconftest` 高载标注，终态 CI
为准）；ruff F,E9 净。旧 remote 测试 monkeypatch 缝改真假可执行
文件走有界 CLI，断言不降。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、真 Tailscale/手机、
Windows 真机。
