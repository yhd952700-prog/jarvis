# EXAM-CHECK-D 20261228

考试残留新形状（exam 首批/b/c、job a–e、training 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/distill_value.py`（exam_fold 解码委托 protocol 权威、
影子折叠委托 principal、filler 委托 path 权威；类别常数移入唯一权威，
distill.py 本地副本删除改转出），证据面归 `job_value.exam_report_or_none`，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：编码/空白换拼灌题数、全隐形题过考试、证据第二载荷。

真缺陷与修复：
1. 编码第二身份：实体/百分拼写的同一题（alph&#97; / alph%61）与同一 source
   在评测面各算一题灌 total，证据面却解码为一题，两面不一致；实体要点
   永不命中规范答案。现 exam_fold 先委托 protocol 解码再影子折叠，评测/
   证据/要点匹配同口径；裸 %/& 散文（100% coverage、fish & chips）保留。
2. 空白第二身份：同题多空格/换行拼写各算一题。现 exam_fold 空白折叠，
   证据面同判重复拒绝。
3. 全隐形题过考试：Hangul/Braille filler 题面照存照考，passed=True；
   filler 要点永不命中。现 exam_text_or_none 委托 path filler 判定拒绝，
   折叠为空的文本拒绝；café/中文/emoji 保留。
4. 注入分隔 source 身份：alice;bob / alice|bob 等照作 source id，下游一拆
   为二。现 identity 判定拒绝 ;|?#,<>，评测与证据同口径。
5. 证据第二载荷与假类别：顶层/行内未知键（error 旁 passed=True）、
   nonsense/影子假类别、篡改 thresholds 照骑证据。现确切键集、类别须
   折叠回真类别、thresholds 须等于达标线唯一权威。

验证：守卫 tests/test_exam_check_d_20261228.py 先红 5 后绿 5；窄回归见 journal
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 本批文件净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
单题考试满分仍可过门——达标线无最少题数成文口径，未自创门槛，登记待 Hughes 定。
要点评分否定句/复述/堆要点是既有确定性口径，未冒充语义评分。
部署注意：编码/空白换拼同题只算一题、filler 题面/要点拒绝、注入 source 拒绝、
证据未知键/假类别/篡改 thresholds 拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
