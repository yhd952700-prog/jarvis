# EXAM-CHECK-B 20261228

考试残留新形状（job a/b/c、training 已判定面未重做；exam 首派被拦停，本批接管续做）。
判定：考试文本/要点归 `src/common/distill_value.py`（exam_text_or_none/keywords_or_none，
影子/拆分 secret 委托 grant、secret 委托 redaction），报告证据归
`src/common/job_value.py::exam_report_or_none`，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：一道题复制 20 遍就是满分考试、没要点的题乱答也过。

真缺陷与修复：
1. 重复题灌水：同一题复制 20 遍 total=20 通过率 1.0；大小写/全角 source id
   亦各算一题。现评测器按折叠身份去重，报告 results 重复 source/question
   不作证据。
2. 空要点必过：expected_keywords=[]/缺失时任何非空乱答都过；留出集短答案
   生成空要点题。现空要点不是考题，生成端跳过。
3. limit=0 读不限：50 题全评。现 limit 须 >=1，否则 not_implemented total=0。
4. runner 抛异常崩 evaluate（异常原文含 secret 亦外抛）。现逐题兜底计失败，
   不回吐异常。
5. 拆分 secret/PUA 题目、要点、source 原样进报告，要点 secret 照过；
   全角要点对 ASCII 答案误判不过。现考试文本判定拒绝影子/拆分 secret，
   匹配全角/大小写折叠，答案封顶。
6. 数据集快照 count=0 照登记上岗。现登记须 count>=1（既有正例配套补 count）。

验证：守卫 tests/test_exam_check_b_20261228.py 先红 6 后绿 6；窄回归
exam/training/job a/b/c/distill/export 41 passed + ai distill_finetune
14 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 本批文件净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
部署注意：重复题只算一题、空要点题不评、limit=0 不评、空快照不登记。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
