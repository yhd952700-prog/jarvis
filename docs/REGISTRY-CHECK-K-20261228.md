# REGISTRY-CHECK-K 20261228

注册表残留面续批 k：身份形状与目录标签权威对齐、标点/编码
拆分 secret、egress IDN 主机、披露编码路径、个人数据精确形、
merge params/verdict 跨字段一致性。registry a–j 已判定面未
重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/registry_value.py`（形状委托 catalog 标签权威、
拆分 secret 委托 grant 权威，本地弱表副本删除）。

## 真缺陷与修复

1. **身份形状分裂**：`../alice`/`c:/alice`/`conin$`/
   `alice:ads.txt`/`&#97;lice`/`%61lice`/`(null)`/`CON`/
   `.alice`/`-alice`/`(alice)`/`a..b` 照作注册名/错误码，
   目录标签面早已拒绝。现委托 catalog 共享形状判定 +
   百分编码/Windows 别名/边缘标点拒绝；a/b、llama3:8b、
   jarvis.memory.search、docs/guide: intro、café、1.0 保留。
   egress 自由文本字段是句子不套身份形状。
2. **标点/编码拆分 secret**：本地 compact 表只去 /|:;,，
   `s.k-`/`s(k-`/`s#k-` 等全标点拆分与 `%73k-`/`&#115;k-`
   编码拆分照进注册名与正文。现委托 grant 拆分 secret
   权威 + 下划线折叠 + 解码副本同判，本地弱表删除；
   docs/guide: intro、rock & roll、100% coverage 保留。
3. **egress 主机 IDN/zone**：`münchen.example` 被拒而
   punycode 拼写照登记，一主机两身份；`[fe80::1%25eth0]`
   zone id 照作可登记主机。现 IDN 规范化 punycode 一拼写，
   zone id 拒绝。
4. **披露编码路径**：`docs/%2e%2e/secret.md`/`docs/conin$`
   照作披露位置。现百分编码拒绝、形状委托 catalog 权威；
   docs/a..b.md、.hidden/a.md、docs/100%.md 保留。
5. **个人数据前缀误读**：否认/是的/视配置而定 以判定前缀
   开头照过。现只认 否/是/视配置 + 可选括号注精确形
   （95 条真实 egress 条目构造复核无误）。
6. **merge 一致性**：disk_mode none 带 disk 条目、item_index
   越界/跨面重复照过 IPC；同一 id 进同维度两个分组照收。
   现跨字段判定拒绝；历史列表重复 disk id_token 仍可暂存。

## 验证

守卫 `tests/test_registry_check_k_20261228.py` 先红 6 后绿
6 passed；窄回归 registry c/e/f/g/h/i/j/k + definition
**48 passed**、egress d/e + migration 首批/c + version-d
**27 passed**（`--noconftest` 高载标注，终态以 CI 为准；
registry 首批/errorcode 收集错 error_types、egress 全量
ui2-clean 与 migration-b scripts 缺失为稀疏树基线，非本批）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：穿越/编码/
设备/边缘标点注册名今后拒绝，IDN 主机存 punycode 形，
个人数据只认精确形。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
