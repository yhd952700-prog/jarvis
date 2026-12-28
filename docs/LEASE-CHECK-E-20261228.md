# LEASE-CHECK-E 2026-12-28

租约残留影子/第二身份形状核查。lease 首批/b/c/d 与 redis/etcd
已判定面未重做；探针只临时目录先实证全中。判定仍归唯一权威
`src/common/lease_value.py`，影子/拆分 secret 委托 org、编码委托
grant、Windows 别名委托 path、命名空间委托 principal、敏感键
委托 auth，不另立副本。24 家嘲讽常开到变态真狠，本批还账点：
租约身份换个拼写就是第二个、影子数字崩计数、secret 换个
分隔符就进 etcd。

## 真缺陷与修复

1. **id 第二身份**：PUA/行首组合标记/拆分 secret/百分号编码/
   `CON`/`con.txt`/`alice:ads`/`alice::$DATA`/边缘标点照骑，
   全角拼写与裸名并存。现拒绝影子/编码/设备/ADS/边缘，全角
   NFKC 折叠为一身份；café/中文/`jarvis:lease:` 前缀/
   `localhost:2379`/`llama3:8b`/点分能力名保留。holder
   命名空间 `agent:alice`/`human/alice` 拒绝。
2. **列表影子重复**：capabilities/id_list/endpoints 大小写与
   全角影子重复两份。现折叠为一，首写胜。
3. **mapping 敏感/影子**：`csrf`/`jwt`/`pass_word` 敏感同义词
   键、拆分 secret 值、大小写影子重复键照骑，-0.0 非规范。
   现拒绝，-0.0 归一，`author` 保留。
4. **redis 影子数字**：全角/阿拉伯数字计数照收，上标数字
   `²`/`①` 让 int() 崩。现只认 ASCII 数字；redis 文本影子/
   拆分 secret 拒绝。
5. **etcd endpoint 影子主机**：下划线主机、尾点、超长标签、
   hex IP、边缘连字符照收。现 DNS 标签判定；localhost/
   nextcloud.local/IPv4/IPv6 保留。
6. **etcd key/value secret**：PUA/拆分 secret key、secret
   bytes value 照骑（str 形早已拒绝）。现同判定，kvs 值面
   同走，不可解码 bytes 拒绝。

## 验证

守卫 `tests/test_lease_check_e_guards.py` 先红 6 后绿 6；
窄回归 lease 首批/b/c/d/e **29 passed**（`--noconftest`
高载标注，终态以 CI 为准；redis 守卫本地缺 cachetools
收集失败为已知基线）；computer lease + scheduler host
lease 32 passed / 2 红，2 红在同基线 HEAD 无本批改动的
他线树同红（基线，非本批引入）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：影子/
编码/设备/ADS id、命名空间 holder、敏感键 mapping、影子
数字计数、下划线 etcd 主机今后拒绝。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真 Redis/etcd。
