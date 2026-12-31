# EXAM-CHECK-F 20261228

考试残留新形状（exam 首批/b/c/d/e、job/training/distill 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/distill_value.py`（exam_fold leet/包裹折叠、exam_text
隐形格式字形、exam_item_keys_refused 确切键集），评测面消费，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：leet 换拼灌题数、隐形格式字形照骑、额外载荷被吞。

真缺陷与修复：
1. leet 第二身份：4lpha 题与 alpha 题各算一题灌 total，leet 要点永不命中规范答案，
   leet source 与裸名并存；leet 类别 summ@ry 却早已读真词。现 exam_fold 在含至少
   两字母的 token 内折 leet（@4→a/3→e/0→o/1→i/5→s/7→t/$→s），评测/要点/去重同口径；
   a=20b、100% coverage、version 101 纯数字/方程拼写保留。
2. 隐形格式字形照骑：Cf（U+2064/U+180E/标签字符 U+E0061/U+061C）、Zl/Zp
   （U+2028/U+2029）、CGJ（U+034F）照进题面/要点，sample/payload 面早已拒绝。
   现 exam_text 同判拒绝；ZWNJ/ZWJ（波斯语/emoji 序列）与变体选择符保留。
3. 额外/影子键被吞：考题带 api_key/error 额外载荷或 [question]/question。影子键
   旁 exact 键被评测面静默吞掉照考，job 记录面早已拒绝额外载荷。现确切键集
   {question, expected_keywords, source_example_id, category}，生产考题本就确切四键；
   缺类别/来源保留。
4. 包裹换拼：[alpha?] 与 alpha? 各算一题、alpha ? 空格标点各算一题，[alpha] 要点
   永不命中。现 exam_fold 剥 token 包裹括号、折标点前空格，判断口径一致。

验证：守卫 tests/test_exam_check_f_20261228.py 先红 4 后绿 4；窄回归 exam b–f +
job-g + training c/e + distill-d 49 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 本批文件净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
途中磁盘配额满，清自家 pycache + 关 bytecode 后恢复，未动他人文件。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
单题考试满分仍可过门——达标线无最少题数成文口径，未自创门槛，登记待 Hughes 定。
要点评分否定句/复述/堆要点是既有确定性口径，未冒充语义评分。
部署注意：leet/包裹换拼同题只算一题、隐形格式字形题面拒绝、带额外/影子键考题不计。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
