# EXAM-CHECK-E 20261228

考试残留新形状（exam b/c/d、job 判定/确切率/phase、training 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/distill_value.py`（exam_fold QP 字母解码+变体标点折叠，
身份判定委托 catalog 编码变体 + principal 包裹保留权威，不另立副本），
类别洗白在评测面堵，证据面归 `job_value.exam_report_or_none`。
24 家嘲讽常开到变态真狠，本批还账点：QP/变体灌题数、类别洗白、纯标点过考试。

真缺陷与修复：
1. QP 第二身份：alph=61 题与 alpha 题在评测面各算一题灌 total，证据面却解码为一题
   （评测 passed 报告证据面拒绝）；QP 要点永不命中规范答案，QP 类别读无类别。
   现 exam_fold 解码 =XX ASCII 字母/数字拼写，评测/证据/要点/类别同口径；
   a=20b 方程散文、100% coverage 保留。
2. 变体标点第二身份：well‐known / alpha。 与 well-known / alpha. 各算一题；
   alice‐bob / alice⁄bob / agent∶alice / alice•bob / alice·bob / =61lice /
   %61lice / alice\bob / «null» / [null] 照作 source 第二身份与裸名并存。
   现 exam_fold 变体标点折规范标记，身份面委托 catalog/principal 权威拒绝
   编码/变体/包裹保留拼写（catalog 变体表补 •）；s1/alice.bob/mary-ann/café/
   llama3:8b/alice/bob/AT&T/a=b 保留。
3. 类别洗白：nonsense / 中文标签类别在无类别过滤时被洗成 None 照过考试，
   证据面却拒 nonsense 类别。现类别在场但判定不了即非考试题；缺类别保留，
   QP 类别 summ=61ry 折规范 summary。
4. 纯标点过考试：? 题 + ! 要点、纯标点 source 照存照考，含 ! 的回答即过要点。
   现 exam_text 拒绝无字母/数字/emoji 的文本；CJK/数字/emoji 要点保留。
5. 双向/行间字形照骑：LRM/RLM 与 U+FFF9–FFFB 照进题面，payload/guard 面早已拒绝。
   现 exam_text 同判拒绝；café/中文保留。
配套：节省账 light。 尾标经 exam_fold 折为 light.，剥离集补规范点，job-f 守卫复绿。

验证：守卫 tests/test_exam_check_e_20261228.py 先红 5 后绿 5；窄回归 exam b–e +
job 全批 + training + distill + catalog-i 85 过 1 红（job-f 节省账配套修后单跑绿，
合计 86 绿口径见 journal，--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 本批文件净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
单题考试满分仍可过门——达标线无最少题数成文口径，未自创门槛，登记待 Hughes 定。
要点评分否定句/复述/堆要点是既有确定性口径，未冒充语义评分。
部署注意：QP/变体换拼同题只算一题、编码/变体/包裹 source 拒绝、无判定类别题不计、
纯标点题/要点/source 拒绝、LRM/行间字形题面拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
