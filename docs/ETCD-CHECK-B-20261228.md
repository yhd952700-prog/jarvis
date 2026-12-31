# ETCD-CHECK-B 2026-12-28

范围：etcd 残留影子/编码/重复/信封一致性形状。etcd 首批
（exact/secret/无界、垃圾行/计数、false 读成功、信封/URL/
超时、endpoint）+ lease-e（影子主机、secret bytes 值）已
判定面未重做；探针只临时目录先实证全中。判定仍归唯一权威
`src/common/lease_value.py`（编码委托 grant、设备茎委托
path、version 文本委托 version_value），不另立副本。24 家
嘲讽常开到变态真狠，本批还账点：键换个拼写就是第二个租约、
重复行后写胜、别家键的 version 当本键用、影子记账键灌水
count_live。

## 真缺陷与修复

1. **键第二身份**：百分号编码/全角键与裸键并存，
   `alice:ads`/`alice::$DATA`/`CON` 段、尾点/尾空格、
   `./`/`../` 段照骑。现拒绝；café/裸 `%`/前缀键/
   `/jarvis/lease/alice` 保留。
2. **kvs 信封不一致**：重复键后写胜（mallory 行替换
   alice）、count 与行数不符照收、`more=true` 截断扫描
   读完整。现重复/count 不符/more 非 False 全拒绝。
3. **version 认别家键**：range 回别家键一行或多行，
   第一行 version 读成本键 version，CAS 拿外国计数器
   判定。现 `etcd_version_or_none` 只认本键单行，缺席 0。
4. **count_live 影子灌水**：`:CAPS`/`:EPOCH`/
   `__GLOBAL_TOKEN__`/`CONSUMED:` 影子记账键全计活租约
   （探针 1→7）。现排除项大小写折叠，影子键判定拒绝。
5. **主机第二拼写**：base URL 尾点/hex/octal/十进制 IP/
   全角主机照进网关，endpoint 垃圾 IPv6（`::ffff:999.1.1.1`、
   九组、`12345::`）照收。现 endpoint/base URL 共用主机
   判定（`_etcd_host_or_none`），IPv6 走 stdlib 解析规范化，
   scheme/host 大小写折一身份；127.0.0.1/[::1]/域名保留。

## 验证

守卫 `tests/test_etcd_check_b_20261228.py` 先红 5 后绿
5 passed；窄回归 etcd 首批+b+lease-e 16 passed，
lease a–e 26 passed/3 基线红（稀疏树缺 sidecar 1、
scheduler job_timeout 基线 2，与本批文件无关），
coordination etcd 子集 27 passed/2 skipped
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面拒绝/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：编码/
全角/ADS/设备键、重复 kvs、count 不符、截断扫描、影子
主机今后拒绝。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真 etcd 服务。
