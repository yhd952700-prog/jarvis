# DRILL-CHECK 20261227 演练核查

范围：备份/恢复演练残留面——`backup_drill_status` 证据/缓存/
计数、`run_temp_restore_drill` 校验/恢复/对账、a2a `drills`
台账。chaos ops 账本（chaos-check）、双引擎 chaos 适配
（simulation-check）、restore a/b/c 已判定面未重做。探针只
临时目录先实证。判定扩唯一权威 `src/common/restore_value.py`
（证据/状态/缓存/台账形状），不另立副本。

## 真缺陷与修复
1. **假演练通过（证据）**：`ok="false"` 真值、垃圾 check 项被
   忽略、重复 JSON 键后者胜，都读 `last_drill_ok=True`。现
   exact dict + 非空 checks + 每项 ok 恰为 True，重复键/
   NaN/Infinity 拒绝，证据 1MiB 有界读，符号链接/非普通
   文件读 False（缺失仍 None）。
2. **外部文件冒充演练计数**：证据/备份根/db 符号链接数到
   数据目录外文件；备份计数无界遍历；db 文件名含 `?` 时
   URI 误读 integrity 假阴性；垃圾 data_dir TypeError 崩。
   现符号链接不跟、计数封顶 10000/库 32、URI 用 as_uri
   转义、垃圾目录中性 ValueError。
3. **篡改缓存**：垃圾缓存崩、编造计数/未来戳照回。现缓存
   命中形状判定（有限戳、未过期不在未来、计数一致），
   垃圾重算；缓存封顶 64。
4. **假恢复演练通过**：`verify_backup`/`result.success`
   返回 `"false"` 真值仍报 ok=True，容器 backup_id（含
   secret 形状）骑行，钥匙/恢复错误原文回吐，计数垃圾
   照对账，落盘符号链接数外部文件。现只有恰为 True
   才过，id/计数判定，错误中性文案，对账不跟符号链接。
5. **drills 台账**：存量非 list 崩 append、无界增长、垃圾
   行永久留存；演练异常 500。现判定历史只留干净行封顶
   最新 100，异常记失败记录不回吐原文。

## 验证
守卫先红 5 后绿 5 passed；窄回归守卫+backend-suggest-a+
backup-check+restore-guard+chaos-check 30 passed，backup-age+
system-health+backup-restore-drill 18 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 见 journal。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号恢复。
