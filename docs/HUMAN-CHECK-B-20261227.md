# HUMAN-CHECK-B 20261227

范围：人员残留面 a2b 参与者 `record_turn`/`session_participants`、
操作日志 `list_operation_log`、通知审计 `audit_result_only_notices`、
human_wait person 归一、viewer 属性钩子、等待列表无界。
human 首批等待面、principal-check-f、evaluator/metrics/profile
已判定面未重做。探针只临时目录先实证全中。

## 真缺陷与修复（判定唯一权威 `src/common/human_value.py`）

1. **本人读不到自己的等待**：存量 `person="human:alice"` 时
   alice 本人读 `not_waiting`、列表为空（principal-f 已修其他面，
   此面漏归一）。现 person/principal/owner 全经
   `normalize_principal` 对账，他人仍读中性空形。
2. **参与者垃圾崩/回吐**：字符串记录/垃圾人 `AttributeError`、
   容器 session_id 把 secret repr 回吐、said 裸串计数、responsible
   裸串拆字、超长发言/容器分工骑行。现白名单行判定
   （`clean_participant_rows`），垃圾跳过、发言 ≤4000、分工逐项判定。
3. **record_turn 容器 `str()`**：session/speaker/text/owner 容器
   repr 进记录、responsible 裸串拆字、文本无界、垃圾存量记录崩。
   现写面全判定中性 ValueError、文本 ≤4000、续记门 owner 归一。
4. **操作日志原样骑行**：垃圾行/额外 secret 键原样返回、
   limit 字符串崩、kind 容器崩。现白名单字段判定
   （`clean_op_log`）、limit exact 钳制、垃圾 kind 读空。
5. **通知审计垃圾崩**：垃圾行/字符串 items `AttributeError`、
   违规标题无界、额外键骑行。现 `clean_notice_audit` 判定，
   标题 ≤200、垃圾行跳过不计。
6. **viewer property 钩子**崩并回吐 secret。现安全属性读，
   钩子抛错读非 root/空 principal。
7. 等待列表无界（探针 3000 全列）。现扫描/返回封顶 1000。

## 验证

守卫先红 6 后绿 6 passed；窄回归守卫+human 首批+
principal-check-f 15 passed、backend-five21 空间负测 5 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
