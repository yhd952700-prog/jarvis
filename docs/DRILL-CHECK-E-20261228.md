# DRILL-CHECK-E 20261228

演练残留新形状；drill a-d、simulation/chaos、backup/restore
已判定面未重做。探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/restore_value.py` +
`src/common/simulation_value.py` + `src/common/backup_value.py`
（敏感键委托 event、填充/影子折叠委托 principal_names、
加密格式词表归 backup 唯一权威，无第二判定）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 敏感同义词额外键本身（`api_key` / `connection_string` /
   `jwt` / `dsn` / `database_url` 带普通值）照骑演练记录、
   证据顶层/check/嵌套、chaos evidence，只判 secret 形状值
   漏掉键本身。现委托 event `_sensitive_key` 拒绝；
   `author` / `token_count` 保留。
2. 演练记录 `encryption_format` 任意标签（`garbage` /
   `aes-256`）照骑，metadata 面早已只认已知格式。现
   backup 唯一权威 `judged_encryption_format`
   （age/legacy-lhbak/plain，编码拼写读真词）同判。
3. 证据大小写影子键（check 内 `Ok`=False、顶层 `Ok` /
   `STATUS`=failed、check 名 `a`/`A` 双生）照读通过。现
   casefold 影子/重复一律拒绝。
4. 古 stamp（year 0001/1999）照读演练通过/入台账，chaos
   报告早已 year>=2000。现记录/证据/台账同判。
5. chaos 填充字形（Hangul/Braille blank 等）照骑 detail/
   evidence 文本与键、error 文本。现委托 principal
   填充集拒绝/剥离；`fish & chips` 散文保留。
6. chaos evidence 变体标点键（`a。b` / `a‐b` / `a·b` /
   `a．b`）第二身份照骑；passed evidence 小型大写/全角
   `error` 影子键读通过。现变体标点拒绝，影子折叠委托
   principal 同判 error（报告面同口径）。

## 验证
守卫 `tests/test_drill_check_e_20261228.py` 先红 6 后绿 6；
窄回归 drill a-e + chaos-c + simulation-d + backup-h +
restore-i 49 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：敏感
同义词额外键、大小写影子键、古 stamp、填充文本、变体
标点 evidence 键今后拒绝，未知加密格式读 None。未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号
恢复。
