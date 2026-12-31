# TRAINING-CHECK-C 20261228

培训残留新形状（training 首批、exam a–d、job a–e、distill a/b 已判定面未重做；
接管停线 training-b）。判定归唯一权威 `src/common/distill_value.py`
（`level_or_none` 分级别名表、`training_example_or_none` 培训行、
`exam_fold` 折叠，实体委托 grant、填充委托 path），
`src/ai/distill.py::normalize_level` 本地别名表删除改委托，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复（探针只临时目录先实证全中）：
1. 敏感/影子敏感行照进切分与考试集、胡编类别照成考题、填充字形问题照考；
   现培训行只收 public/internal（影子拼写折规范级）、规范类别
   （影子折规范）、判定过的 id/问题，敏感与胡编类别整行不服务。
2. 同一问题换 id 跨训练/考试两边（考试泄漏），编码 id 拼写第二身份、
   实体注入 id 照骑；现 id 与问题双折叠去重（首写胜），导出同口径。
3. exclude 集原始上限让 10000 条重复/垃圾条目藏掉真 heldout id，
   考试集泄漏进导出；现有界扫 100000 收集 distinct，超限 fail-closed
   绝不静默截断范围。
4. 登记桩标配真模型名照上岗、缺 version 捏造 "ds"、快照额外 api_key
   照骑；现桩标与桩名严格同判，快照 exact 键集（真导出键保留），
   缺件不捏造。
5. 未登记/跨通道 poll 读 succeeded + 真产出模型（账本从未持有），
   无账本时桩产出配真通道照读；现未登记/跨通道/桩名不一致一律
   unknown，unknown poll 不写账本。
6. 全填充字形问答照入库成全隐形范例；现 body 折叠为空即拒绝，
   存量填充行读面同样不服务。

验证：守卫 tests/test_training_check_c_20261228.py 先红 6 后绿 6；
窄回归 training 首批/c + export-c + exam b/c/d + job 首批/b/c/d/e +
poll + estimate + distill a/b + ai/test_distill_finetune
143 passed（--noconftest 高载标注，终态以 CI 为准）；
旧夹具配套真类别/真快照/桩名/账本 is_stub（契约收紧，不降断言）；
ruff F,E9 本批文件净；tests 零删除。premerge 脚本不在稀疏树未跑如实。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）；单题考试满分仍可过门（exam-d 已登记待 Hughes 定）。
部署注意：敏感/胡编类别行今后不进训练与考试，重复问题只留一条，
exclude 超 100000 条拒绝，桩标必须配桩名，快照未知键拒绝，
未登记 poll 读 unknown，填充字形范例拒绝入库。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
