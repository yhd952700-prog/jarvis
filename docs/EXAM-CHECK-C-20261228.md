# EXAM-CHECK-C 20261228

考试残留新形状（exam 首批/b、job a–d、training 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/distill_value.py`（exam_fold 委托 principal 影子折叠、
达标线常数唯一权威），报告证据归 `job_value.exam_report_or_none`，不另立副本；
登记门 `PASS_*` 本地常数副本删除改委托。
24 家嘲讽常开到变态真狠，本批还账点：同题换源灌满分、篡改达标线零分上岗、垃圾前缀藏题。

真缺陷与修复：
1. 同题异源灌水：同一题换 20 个 source id total=20 passed（证据面早已拒绝，
   评测面与证据面不一致）；同形字/零宽拼写亦各算一题。现 source 身份与
   question 身份各计一次，exam_fold 委托影子折叠，证据面同口径。
2. 篡改达标线：实例属性 MIN_STUDENT_RATE=0/MAX_GAP=1 时零分学生 passed。
   现达标线只读 distill_value 唯一权威，评测与登记共用。
3. 垃圾前缀藏题：20 条无效题/10000 条垃圾在前，limit 被吃光 total=0，
   真题全藏。现扫描封顶 100000、收集判定题至 limit，重复题不吃名额。
4. 子串误过：要点 "a" 在 "banana"、"x" 在 "extra" 照过。现拉丁/数字要点
   须独立成词，中文要点保留子串匹配，同形字要点匹配规范答案。
5. 影子类别消失：全角 category 结果读 None、按类别筛选漏题。现
   category_or_none 影子折叠回规范类别，筛选与结果同口径。
6. 留出影子要点：PUA 短语照作 expected_keywords（评测时整题被拒），
   垃圾前缀藏留出行。现要点走 exam_text 判定+折叠去重，扫描封顶收集。
7. -0.0 成本原样骑报告。现 cost_or_none 归一 +0.0。

验证：守卫 tests/test_exam_check_c_20261228.py 先红 7 后绿 7；窄回归
exam b/c + training + job a–d + distill + ai distill_finetune 61 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 本批文件净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
要点评分本身的否定句/复述题目/堆要点是既有确定性口径，未冒充语义评分。
部署注意：同题异源只算一题、达标线固定（改线须新证据登记）、拉丁要点须独立成词。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
