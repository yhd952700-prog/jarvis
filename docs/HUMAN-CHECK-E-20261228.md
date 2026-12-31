# HUMAN-CHECK-E 20261228

人工评估核查续批 e：human a-d、evaluator a-b 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/human_value.py`（第二身份/标注委托 evaluator/mascot
权威，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，
本批还账点：命名空间第二身份、标注照骑、垃圾前缀藏真行。

## 真缺陷与修复
1. 第二身份照骑 id/participant：`account:alice`/`tenant:alice`/
   `human密alice`/`【alice】`/`alice•bob`/`team nu11`/
   `teacher account:alice`/`nu11`/`magiclink<值>`/
   `bank_account-123456`/`my pin is 1234` 照作 id 与参与者，
   与裸名并存双行。现拒绝；`human:alice` 折叠为 alice，
   Alice Smith/read:docs/llama3:8b/café/裸邮箱/docs/guide/
   team.decision/system.status 保留。
2. 标注照骑文本：`my pin is 1234`/credit score/信用分750/
   `teacher account:alice` 照进 question/context/text 与
   participant said、op-log label。现拒绝；token count 5/
   bank account explained/裸邮箱散文保留。
3. wait/participant 面同判：命名空间 person、标注 question 的
   存量 wait 行读缺失，标注 approval_id 不呈现，影子
   participant 行与标注 said 不计数，responsible 影子 id 丢弃。
4. 垃圾前缀藏真行：1000 条 non-dict/shadow participant、
   1000 条垃圾 responsible、10000 条最新垃圾 op 行吃光扫描
   预算藏住真行。现便宜垃圾不吃判定预算（examined 有界）。

## 验证
守卫 `tests/test_human_check_e_20261228.py` 先红 4 后绿 4 passed；
窄回归 human a-e + participant 三批 + evaluator-b 49 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/读缺失，
散文与裸邮箱保留。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
