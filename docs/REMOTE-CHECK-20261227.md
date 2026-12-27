# REMOTE-CHECK 2026-12-27 远程核查续批

范围：远程残留面（存量模式/端口文件读面、Tailscale 探测地址、三份探针拷贝、监听主机形状、evil 子类）。remote-check-b 本体、network-check-b 双引擎适配、sync a/b/c 远程包已判定面未重做。探针只临时目录/假值先实证。判定扩唯一权威 `src/common/remote_value.py`（新增 `tailscale_ipv4_or_none`/`listen_host_or_none`），存量文件读委托 `upgrade_value.read_marker_json_file` 唯一权威，不另立副本。

## 真缺陷与修复
1. **重复键翻远程模式**：`remote_access.json` 写 `{"mode":"off","mode":"tailscale"}` 后者胜读 tailscale；`gateway.port` 重复键同病、符号链接跟随外部文件定模式/端口、端口文件无界整读。现两文件同走 read_marker_json_file（符号链接不跟随、64KiB 有界、重复键/NaN 拒绝），垃圾读 off/无端口。
2. **探测地址任意 IPv4 照收**：`tailscale ip` 返回公网/局域网地址被当 Tailscale 地址拼远程 URL（`http://8.8.8.8:8080/`）、进 Host 白名单（main 补入）、进证书 SAN（gen_local_cert）、打印远程行（start_jarvis）——三份探针拷贝同病。现只认 CGNAT 100.64.0.0/10，判定归 remote_value，三处委托；stdout/网卡枚举有界扫描。
3. **垃圾监听主机读对外绑定**：`JARVIS_LISTEN_HOST="evil host\nSet-Cookie: x"` 原样骑行状态响应且 external 读真误开 LAN 放行。现 listen_host_or_none 判定（有界主机名/IP 形，host:port 形拒绝），remote_access 垃圾回回环、main 垃圾读空不对外。
4. **evil str 子类钩子崩且 secret 外抛**：remote_mode/ipv4/lan_subnet/external_bind/string_items/loopback/effective_bind_host isinstance 放行子类 strip/lower 钩子。现 exact 类型判定，钩子不跑，垃圾 fail-closed。

验证：守卫先红 6 后绿 6；窄回归 remote 三批 12、lan/device/dual remote 15、host-c/gen-cert 8 passed（`--noconftest` 高载标注，终态以 CI 为准）；tailscale 隔离 conftest 回归高载 OOM 未终态如实未验；ruff F,E9 净。

残留：存量坏设置文件读面判定不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、常驻旧树、真 Tailscale/手机、Windows 真机。
