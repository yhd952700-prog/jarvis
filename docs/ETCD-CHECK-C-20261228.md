# ETCD-CHECK-C 2026-12-28

etcd 残留新形状核查。判定归唯一权威 `src/common/lease_value.py`
（计数委托 `version_value.judged_counter_version`，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **错误信封读空/假成功**：`{"code":14,"message":...}` 在 HTTP 200
   读空 range、version 0、ping/put/delete 假成功、grant/CAS 照收。
   现 `etcd_reply_or_none` 拒绝 error/code/message/details（含影子
   拼写），`_post` 与 ping/put/delete/grant/CAS 各面同判；影子
   `id`/`Succeeded` 旁 exact 字段拒绝。
2. **同义词/额外字段信封藏真行**：`rows`/`keys`/`items` 信封与
   顶层 `api_key` 读空 range。现 range 信封只认
   header/kvs/count/more，header 字段与计数判定，行只认
   key/value/version/create_revision/mod_revision/lease 且计数
   判定（垃圾 version/lease、负 mod_revision、影子 secret 拒绝）。
3. **version 信封不对账**：more/count 不符照读 version、空行
   count 5 读 0。现与 kvs 同信封判定。
4. **count 文本回归**：lease-f int-only 拒绝真网关 proto3 int64
   文本 count（`"1"`），etcd-check-b 守卫在 integration 上红。
   现规范十进制文本与 exact int 同判，`01`/垫空格仍拒绝；
   lease-f 旧断言收回。
5. **endpoint 第二主机拼写**：zone id `fe80::1%eth0`、
   IPv4-mapped/compatible `[::ffff:127.0.0.1]`/`[::127.0.0.1]`
   与点分四段并存。现拒绝；`::1`/真 IPv6 保留。

## 验证

守卫 `tests/test_etcd_check_c_20261228.py` 先红 5 后绿 5；
etcd 首批/b/c 15 passed；coordination etcd 子集 27 passed/
2 skipped；lease a–f 31 passed/3 基线红（scheduler 基线，
etcd-check-b journal 已记）+ lease-f count 断言收回后复跑；
`--noconftest` 高载标注，终态以 CI 为准。ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）。部署注意：错误/同义词信封、影子 grant/CAS 字段、
zone/mapped endpoint 今后拒绝；规范文本 count 今后读真。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 etcd 服务。
