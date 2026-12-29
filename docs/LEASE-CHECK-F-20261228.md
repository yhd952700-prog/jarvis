# LEASE-CHECK-F 2026-12-28

租约残留实体/注入/QP/填充形状核查。lease 首批/b/c/d/e 与
redis/etcd/mutex/semaphore 已判定面未重做；探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/lease_value.py`，
填充集委托 principal、实体委托 grant、secret 形状委托
distill、解码委托 protocol、敏感同义词委托 event，不另立
副本。24 家嘲讽常开到变态真狠，本批还账点：租约主人名字
加个实体拼写就是第二个、QP secret 进 etcd、影子信封键藏
截断扫描。

## 真缺陷与修复

1. **id/holder 实体/注入第二身份**：`alice&ampbob`/
   `alice&copybob`/`caf&eacute;`/`alice&#97;bob`/
   `alice;bob`/`alice|bob`/逗号/问号/井号/表意句点/
   Unicode 连字符/中点/QP `=61lice`/QP secret/小型大写/
   区域指示同形字/填充字形照作 id/holder/capability 与
   裸名并存，编码 capability 进 etcd 行。现拒绝；AT&T/
   café/alice.bob/mary-ann/`jarvis:lease:`/`read:all` 保留。
2. **文本填充/QP secret**：填充字形全隐形文本、QP secret
   照骑 optional_text/redis 文本/etcd value/base URL 路径。
   现拒绝；`/tmp/lease`、fish & chips 保留。
3. **mapping 影子键/同义词**：`n&#97;me` 旁 name、孤编码
   键、QP 键、`database_url`/`connection_string`、QP
   secret/填充/实体值照骑快照。现整份拒绝；author、
   `a=20b` 散文保留。
4. **etcd key 实体/注入**：实体/分号/竖线/问号/表意句点/
   QP 拼写照作第二 lease key。现拒绝；斜杠/冒号规范 key
   保留。
5. **etcd kvs 影子信封**：`More:true`/`Count:99` 被忽略
   截断扫描读完整、文本 count 照收、影子 `Value` 行读空、
   影子 `Kvs` version 读缺席 0。现影子信封/行键拒绝、
   count 只认 exact int。
6. **redis 计数 -0**：`-0` 读 0 第二拼写。现带符号计数
   拒绝，`0` 保留。

## 验证

守卫 `tests/test_lease_check_f_guards.py` 先红 6 后绿 6；
窄回归 lease 首批/b/c/d/e/f + election 两批 + fence 三批
**64 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：实体/
注入/QP/填充 id/holder/key、编码 mapping 键、敏感同义词
键、影子 etcd 信封键、带符号计数今后拒绝。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真
Redis/etcd。
