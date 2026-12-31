# REMOTE-CHECK-B 2026-12-26 远程核查续

范围：远程面本体判定（远程模式开关、实际绑定、Tailscale 探测、监听端口、LAN Host/Origin 白名单、HostGuard 形状）。remote-check 的 git 远程登记、vocabulary 的远程批准风险词表、session-check-b 的设备会话、token-check-b 的配对判定未重做。新唯一权威 `src/common/remote_value.py`（模式/端口/探测超时/IPv4/LAN 地址/对外绑定/容器形状），回环判定仍归 `src/common/loopback.py` 并同轮修形，`gateway.main._is_loopback_address` 第二份手写判定删除委托之。探针先实证。

## 真缺陷与修复
1. **回环误判开 LAN 白名单**：`localhost.`（尾点）、`::ffff:127.0.0.1`、`127.0.0.1%lo`、`127.1`、`0x7f000001` 绑定时真回环，旧判定读非回环 → `external_bind_enabled` 真值误开 LAN Origin 放行、远程模式不改绑。现 loopback 权威认尾点/mapped/zone/inet_aton 简写形；非字符串不崩读 False；`[[::1]]`/`127.0.0.1]`/`[127.0.0.1]` 畸形方括号不再读回环。
2. **空 host 透传等于绑全部网卡**：`effective_bind_host("", "off")` 原样回 `""`，uvicorn 空 host 绑所有网卡，与“默认只本机”相反。现空/空白 off 回 `127.0.0.1`、tailscale 回 `0.0.0.0`，垃圾形状 fail-closed 回环；list host/mode 不再崩。
3. **端口垃圾拼远程 URL / 放行 Origin**：env/存量 `gateway.port` 的 `99999`/`-1`/`true`/`8080.5` 原样成端口（true→1 假端口）；`resolve_listen_port` 认 `8_080`；开发回环 Origin 把 `8080@evil.example` 拼成 userinfo 形。现端口判定归 remote_value（真整数/纯数字串 1..65535），三面同走，垃圾不拼 URL 不放行。
4. **模式存量假报与崩**：`remote_access.json` 顶层 list 读 `("off","persisted")` source 冒充；mode 非字符串 str() 化；文件无界读。现只认 dict 字符串 mode、64KiB 上限，垃圾 `("off","default")`；`persist_remote_mode` list 不崩、巨值错误不再回显全文；env 垃圾 note 不回显原值。
5. **探测形状崩**：`tailscale ip` 超时 NaN/字符串崩状态接口、巨值无界挂；网卡名/地址非字符串崩；`_valid_ipv4` list/int 崩。现超时有限钳制 0.1..30 垃圾回默认，网卡枚举形状守卫，IPv4 判定归 remote_value。
6. **LAN 白名单收 0.0.0.0/保留地址**：`_lan_ipv4_addresses` 只排回环/链路本地/组播，`0.0.0.0` 与广播/保留地址可进 Host 白名单与 LAN Origin。现 LAN 地址判定排未指定/保留，枚举条目形状守卫；`HOST=[::]` 通配此前漏 LAN 地址补入，现同口径。
7. **HostGuard 裸字符串逐字拆**：`allowed_hosts="phone.example"` 拆成单字母主机集、裸 origin 同病，非字符串项 str() 化 repr；`lan_bind="false"` 真值开 LAN、`allow_ip_literals="false"` 真值放行任意 IP Host、loopback_port=true 与端口 1 相等。现裸串是一个条目、只收字符串项、旗标只认真 True、端口先判定。`resolve_trusted_hosts` 裸字符串 allow_origins 同修。

已查安全未重做：TRUSTED_HOSTS 环境 `*`/`*.example.com` 已被 parse_host_header 滤空、远程恢复/远程导出 env 开关只认显式真值、owner_data 本机判定转发头口径、device_sessions 本体。

## 登记残留
- 存量坏设置文件读面判定不回写清洗（删/改数据待 Hughes 批）。
- 同步远程包（apply_remote_bundle）本体未在本批重做，另批。
- 真 Tailscale/手机/Windows 真机未验。
