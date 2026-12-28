# PARTICIPANT-CHECK 20261227

范围：参与者残留面——a2b 参与者行判定/record_turn 续记门与
规模、共享话题参与者名判定/空间门名单。human-check-b、
principal-check-f、share-check 已判定面未重做；探针只临时
目录先实证全中。另：integration 主链曾丢 principal-check-f
与 human-check-b 两提交（与 audit-check-d 同基线竞合），
本线 cherry-pick 恢复后在其上续做，合并时一并带回。

## 真缺陷与修复（唯一权威 human_value / chat_value）

1. **secret 形参与者骑行**：secret 形名字/responsible/last_said
   照进参与者行回吐，共享话题 secret 形 Bot 名照入名单/空间门。
   现 judged_id/judged_text/judged_question/judged_context 与
   chat_label 拒 secret 形（委托 redaction.contains_secret）。
2. **bidi 伪造名字**：U+202E 等 bidi/format 字符在参与者名/
   发言里照显。现 human 判定全拒 bidi/format 字符。
3. **一人两行**：存量 "alice"/" alice " 清洗后同名却列两行。
   现 clean_participant_rows 按清洗名合并（计数/分工并集封顶），
   exact dict/list 判定、islice 有界扫描不物化全表。
4. **无 owner 污染/认领**：有主会话无 owner 调用照续记注入
   参与者；无主存量会话被具名调用方续记即认领旧发言。
   现有主只认 owner 本人/root、无主只认进程内无 owner 口径，
   中性报错同形。
5. **规模无界**：说话人/会话数写面无上限。现每会话参与者
   100、会话 1000 封顶（存量超限只读不删，已有参与者照记）。
6. **空间门名单膨胀**：共享参与者门名单重复不折、1000 名
   照扫。现去重且 distinct 超 20 读 None fail-closed。

## 验证

守卫先红 3 后绿 3；窄回归守卫+human-b+principal-f 13 passed、
share+chat-c+human 首批 15 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

存量坏行读面跳过/合并，不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
