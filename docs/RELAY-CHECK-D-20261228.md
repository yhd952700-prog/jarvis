# RELAY-CHECK-D 2026-12-28

中继核查续批 d：首批+b+c 已判定面未重做，探针只临时目录
假值先实证全中。判定仍归唯一权威 `src/common/relay_value.py`，
保留身份委托 principal 权威、Windows 别名茎委托 path 权威、
分隔拆分 secret 委托 audit 权威、影子折叠委托 principal 权威，
不另立副本。24 家嘲讽常开，本批还账点：中继身份/内部头
换个分隔符拼写就多一枚。

## 真缺陷与修复

1. 设备保留/别名/命名空间身份：`null`/`global_legacy` 占位、
   `CON`/`con.txt`/`progra~1` Windows 别名、尾点、
   `device.alice`/`agent.alice` 分隔命名空间照作设备身份；
   现 `clean_device_id` 拒绝，设备表/撤销名单/Cookie 同判。
   `console`/`auxiliary`/`mary-ann` 保留。
2. 头名分隔符影子：`x_jarvis_token`/`x.jarvis.token`/
   `x_forwarded_for` 照转发给网关与中继真值头并发；现判定
   折 `_`/`.` 为 `-` 同判，空间头只认连字符规范拼写
   （大小写变体保留）。响应面 `x-jarvis-*` 内部头全族不
   下发手机（此前只剥 relay/token，local-proof/signature/
   metrics-token 照泄漏），影子 Cookie 名同判。
3. 展示影子字形：私用区/未分配/包围标记/行段分隔/行首
   组合标记照骑展示名/健康状态/设备名；现拒绝，
   café/中文保留。
4. 分隔拆分 secret 与凭证键：`s.k-<token>` 照骑权限面；
   `cookie`/`jwt`/`session_id` 键照骑 principal 面；影子
   重复键（name + 全角 name）与影子权限并存。现同判拒绝/
   只留首形，`author` 保留。
5. `-0.0` 与巨浮点：健康时间戳/过期/principal 余额非规范
   零归一正零，principal 巨浮点（1e308）与巨 int 同帽拒绝。

## 验证

守卫 `tests/test_relay_check_d_20261228.py` 先红 5 后绿 5；
窄回归 relay 四批 + lan_relay（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）；部署注意：保留/别名设备 id、分隔符影子
内部头、影子字形展示名今后拒绝，存量此类设备行读无效
须重新配对。CI 终态、全量 conftest、常驻旧树、真手机、
Windows 真机未验。
