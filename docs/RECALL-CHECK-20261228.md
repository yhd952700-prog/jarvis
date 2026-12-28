# RECALL-CHECK 2026-12-28

召回残留新形状核查。memory a–g 已判定面未重做；探针只临时目录
先实证全中。判定归唯一权威 `src/common/memory_value.py`
（recall_fold / judged_recall_limit / judged_recall_query /
judged_recall_owners / judged_recall_moment，影子折叠委托
principal 权威），不另立副本。24 家嘲讽按 Hughes 令常开到
他们嘲我们变态真狠；本批还账点：影子拼写召回不到、垃圾
limit/query/owner 崩、篡改行崩召回、tier/owner 过滤被绕。

## 真缺陷与修复

1. **kernel 影子 key/tag 召回不到**：全角 key、大小写/全角/
   组合字形 tag 与裸拼写各一份，recall 够不着。现影子折叠
   匹配，精确 key 拼写仍优先于影子拼写。
2. **kernel 篡改行崩/造假胜出**：evil tier_filter 迭代钩子、
   篡改 created/expires（str、naive/aware 混比）崩 recall，
   未来 created 戳赢下全部召回，dict 行崩。现 exact 容器、
   判定时刻、垃圾/未来戳读 epoch、篡改行跳过。
3. **knowledge filters 忽略/骑行**：内存后端忽略 filters
   无过滤召回；mem0 调用方 space/tier/user 键骑进上游
   filters。现 filters 判定后应用，space/tier 与判定作用域
   不一致 fail-closed 空，user_id 判定作用域覆盖（既有契约），
   敏感键不骑。
4. **mem0 tier/owner 绕过与重复**：上游忽略 tier 过滤的行
   照召回、重复行双份、无 owner 行在 get 读成他人记忆
   （默认 user）。现后过滤 tier/user/space、id 去重、
   ownerless get 拒绝。影子 query（全角/组合）现折叠匹配，
   limit=0/负数召回空、垃圾 limit 读默认不崩，
   tier="semantic" 拼写判定、垃圾 tier 空。
5. **account/a2a/a3s 垃圾崩与 str() 身份**：容器 owner/query
   被 str() 成身份或崩 strip、垃圾 limit 崩 int()、垃圾
   space 崩 sqlite 绑定、裸串 owners 逐字拆。现判定
   owners/query/limit/min_score/space，影子 query 匹配，
   重复 query token 不刷分，superseded/correction 影子
   标记判定，条目去重有界扫描。
6. **graph recall_facts 判定**：垃圾 limit/as_of 崩、
   include_invalidated="false" 真值读含失效事实、重复边
   双份、重复 node uuid 后写胜改 subject（mallory）、
   secret fact/篡改 valid 骑行、影子 subject 够不着。
   现全部判定：exact True 才含失效，首写胜，secret/
   篡改行跳过，影子 subject/relation 折叠匹配。

## 验证

守卫 `tests/test_recall_check_20261228.py` 先红 6 后绿 6。
窄回归与 ruff 结果见 journal（`--noconftest` 高载标注，
终态以 CI 为准）。tests 零删除。

## 残留/部署注意

- 存量坏行读面跳过，不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- recall limit=0/负数今后召回空（旧口径读 1 条）；
  垃圾 limit 读默认。filters space/tier 与判定作用域不一致
  今后空召回，user_id 判定作用域覆盖。影子 key/tag/query/subject 今后折叠匹配，
  精确 key 优先。
- 未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
  真 mem0/Graphiti 后端、真账号。
