# INTENT-CHECK 20261228

意图核查：decomposer 否定 compute/code、否定分句、连字符缺席复合、intent_gate TS 判定。execution 首批/b/c、executor a-f、verifier a-c、planner/plan 已判定面未重做。探针只临时目录先实证。

## 真缺陷与修复
1. 否定 compute/code 照执行：`do not calculate 2+3`/`never run python:`/`不要计算` 照造 Compute（否定只管 mentions 与文件动词）。现 `_extract_compute` 走唯一权威 `executor_value.verb_negated`，否定指令/算式不提取，正第二分句保留，否定算式不被正请求收养。
2. 否定跨分句误杀：`do not search, plan it`/`no plan, just search`/`never search but plan` 正指令全灭。现分句分隔与 but 重置否定窗，括号插入语 `do not, under any circumstances, search` 仍否定。
3. 连字符缺席照造任务：`plan-less`/`search-free` 照造 Plan/Search，`no-search plan` 全灭。现 -less/-free 后缀与 no-/non-/never- 前缀判缺席，否定花在复合词头不外溢。
4. intent_gate 子串误报+影子漏高风险：payload/repayment→payment、sender→send、post tomorrow→publish；p4y/全角/零宽/付 款/s3nd/d3lete/publ1sh/双空格短语漏判 unknown，do not pay 照报 payment。现 TS 唯一权威整词（含动词变形）+ NFKD/去标记格式/leet 折叠（1 作 i/l 两读）、CJK 空白 squash、否定分句判定；死码 containsCodepoints 删除。

## 验证
守卫 tests/test_intent_check_20261228.py；TS sidecar intel-recommend-intent 测试；窄回归 execution/executor/verifier（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：否定 compute/code 不再造任务，intent_gate 子串词不再误报、影子高风险拼写今后读真词需审批。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
