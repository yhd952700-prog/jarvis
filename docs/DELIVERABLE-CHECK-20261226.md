# DELIVERABLE-CHECK 2026-12-26（交付物核查）

范围：任务成果统一投影（task_outcome）、验证结论交付证据
（verification_conclusion/_artifact_keys）、产物报表 journal
事实与状态标签。产物索引归 index_value、投递渠道归
delivery_value、报表聚合判定归 TS artifact-report 核心。
新唯一权威 src/common/deliverable_value.py 只判交付物形状。

## 真缺陷与修复
1. 假交付证据：nan/inf 浮点被读成交付物身份。现只认有限数/
   有界单行文字/合法 dict 身份，垃圾读无交付物。
2. dict 兜底崩投影：混合键 sort_keys TypeError、循环 dict
   ValueError、set 值 repr 冒充。现只认 JSON 原生有界 dict。
3. 无界骑行：二十万字键/result_text 原样进投影。现键≤4096、
   result≤20000、error≤2000、键数封顶 1000。
4. 审查标记大小写漏判：Peer_Review 产物计入交付物。现
   token 归一 strip+casefold。
5. attempt_count 垃圾崩/负扣：现只认真整数 0..1e9，垃圾读 0。
6. 非 dict task/list status 崩或 repr：现读 unknown。
7. 报表 journal 事实崩/假失败：events 字符串逐字迭代崩、
   failed=True 读成失败数。现逐项判定、failed 只认真整数。
8. status_label 不可哈希崩：现读「未知」。

## 验证
守卫先红（权威缺失）后绿 4 passed；回归 outcome+
verification+artifact_report+本批 27 passed（--noconftest
主机高载如实标注，终态以 CI 为准）；flake8 净。
残留：存量坏行不回写；result 投影截断不改存储。
未验：CI 终态、全量 conftest、常驻旧树未含。
