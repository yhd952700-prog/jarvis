# DRILL-CHECK-D 20261228

演练残留新形状；drill a/b/c、simulation a-d、chaos a-c、
backup/restore 已判定面未重做。探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/restore_value.py` +
`src/common/backup_value.py` + `src/common/simulation_value.py`
（拆分/编码 secret 委托 distill、影子键委托 catalog、身份
形状/边缘委托 principal_names，无第二判定，本地弱分隔表删除）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 标点/实体/百分拆分 secret（`s,k-...` / `&#115;k-...` /
   `%73k-...`）照骑演练记录 message、证据 detail、台账读面，
   本地弱分隔表漏判。现委托 distill `secret_shaped`；
   `100% coverage` / `fish & chips` 散文保留。
2. 记录影子已知键（全角 `ok`=False 旁 exact ok）、secret
   额外字段静默丢弃照读通过；生产者 disk_files/disk_bytes
   从不对账，disk=0 旁 restored=2 照 ok。现影子/secret
   额外读不通过，disk 计数在场须与 restored 逐项一致。
3. backup_id 边缘/包裹/实体/设备/注入拼写（`(b1)` / `.b1` /
   `&#98;1` / `conin$` / `b1;rm`）照作第二备份身份、演练
   照过。现 backup 唯一权威委托 principal 形状/边缘拒绝；
   时间戳/连字符 id 保留。
4. 证据顶层 ok=False / status=failed 旁 passing checks 照读
   通过，started>finished 照过，边缘/编码 check 名照作第二
   check。现顶层裁定须与 checks 一致、起止对账、check 名
   身份判定。
5. chaos evidence 边缘/编码键（`.a` / `%61` / `%65rror`）
   照骑，编码 error 键读 passed evidence。现键身份判定拒绝。

## 验证
守卫 `tests/test_drill_check_d_20261228.py` 先红 5 后绿 5；
窄回归 drill a-d + chaos-c + simulation-d + backup-f +
restore e/f 47 passed（`--noconftest` 高载标注，终态以 CI
为准；drill-b 一守卫为 simulation-d 脱敏加强后的过期期望，
配套改精确脱敏断言，未降断言）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：边缘/
编码 backup_id 与 evidence 键今后拒绝，disk 计数不一致
演练读不通过，顶层裁定矛盾证据读失败。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号恢复。
