# DESKTOP-CHECK 20261227 桌面探测核查

范围：`src/desktop/probe.py` 残留面（http_json / port_is_free /
pick_port / listener_pids / port_owner / discover_service /
lan_addresses）；快捷方式（shortcut-check）、图标字节
（icon-check-b）、托盘（tray-check）、stop 已判定面未重做，
探针先实证。

## 真缺陷与修复

新唯一权威 `src/common/probe_value.py`（端口委托
`show_value.judged_port`、超时委托 `timeout_value`，不另立副本）：

1. `http_json` 文档称不抛异常，容器/None/list URL 却裸崩
   AttributeError；`file://` 被真读本地文件后因 status=None 崩；
   ftp/data 照探；带凭证 URL 照探；垃圾 timeout（str/inf）裸崩、
   bool 读 1 秒；响应正文无界 read；异常原文回吐（可带 URL 凭证）。
   现 URL 只认有界 http(s)+有主机+无凭证，timeout 判定封顶 60s，
   正文封顶 1MiB，错误只留类型名，status 判定。
2. `port_is_free(True/0)` 假空闲（绑 1/临时端口），str/容器/
   float/负/超界端口与容器/None host 裸崩 bind。现端口/host
   全判定，垃圾读 False（不可用），IPv6 host 走 AF_INET6。
3. `pick_port` 垃圾参数裸崩 TypeError、负 count 误报全占用、
   65535 被占时扫到 65536 裸崩 OverflowError。现参数判定
   RuntimeError 中性报错，扫描封顶 65535。
4. `discover_service("89")` 裸串逐字拆成端口 8/9，容器端口
   进 URL 异常回吐 secret repr。现端口表只认 list/tuple/range
   判定端口（封顶 256），垃圾跳过。
5. `lan_addresses` 篡改 getaddrinfo 形状裸崩，`0.0.0.0`
   读成局域网地址（手机地址会拼出 http://0.0.0.0:port/）。
   现形状全判定，unspecified/reserved 不读 LAN。
6. Windows 面：`_windows_probe_targets` 容器 host 裸崩、
   垃圾 port 照进目标；`_bind_status` 垃圾 family 裸崩、
   error 回吐异常原文；listener pid 0/负/天文照收、stdout
   形状未判定；进程名/路径容器 repr 与无界多行进描述。
   现全判定，pid 有界、标签有界单行、错误只留类型名。

## 验证

守卫 `tests/test_desktop_check_20261227.py` 先红 5 后绿
5 passed；回归守卫+shortcut+desktop system layer 相关子集
24 passed / 11 skipped，3 红为稀疏树缺 `sidecar/` 既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge-gate 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机 netstat/tasklist、真网关探测。
