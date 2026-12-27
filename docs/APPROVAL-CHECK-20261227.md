# APPROVAL-CHECK 2026-12-27 审批核查

范围：审批中心（`src/gateway/approvals_center.py`）+ 闸门审批
呈现面（`src/gateway/gate_approvals.py`）残留形状。ai-gate 本体
（approval-check-b2）、桌面绑定（approval-check-c）、权限中心/
principal/决定理由不重做。探针先实证，存量坏行不回写不删
（Hughes 已批删坏行，须备份+清单+CI 绿轮，本线未删数据）。

## 真缺陷与修复

判定扩唯一权威 `src/common/approval_value.py`
（`text_or_empty`/`body_or_empty`/`identity_or_invalid`/
`targets_or_none`/`count_or_zero`/`scope_is_valid`/
`rule_record_or_none`）：

1. **作用域身份 repr**：容器 space_id/agent_id 经 `str()` 把
   repr（含 secret）进指纹与规则落盘，repr 形规则可命中。
   现垃圾身份读哨兵，永不等于合法空作用域；作用域形状无效
   的审批不命中常驻规则、不能建规则（422）。
2. **规则文件白名单缺失**：容器 rule_id/fingerprint 照收、
   extra 密钥字段原样回吐列表。现白名单判定，坏行丢弃、
   密钥字段剥离、targets 只留判定文本。
3. **闸门呈现 repr/崩**：篡改 req 的 subject/action/bot/risk/
   space 容器 repr 上屏，status/created_at 垃圾崩列表，试用期
   计数 `int()` 崩。现全判定，垃圾时刻读 None、状态读
   pending、计数只认真 int。
4. **中心聚合 repr/崩**：gate/PC 聚合行容器字段 repr 上屏，
   PC 非 dict 行崩、`reserved="false"` 假保留；`_enrich`
   expires 容器/inf 崩、run 字段容器骑行；汇总 kind 容器
   repr 进分桶、expires 垃圾崩。现全判定。
5. **异常原文骑行**：决定/apply-rules 失败把异常原文（含
   secret）回吐。现只留判定 code/message，状态码钳 400–599。

## 验证

守卫 `tests/test_approval_check_20261227.py` 先红 4 后绿
4 passed；回归 approvals-center + gate-approvals + b2 + c
33 passed（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行只清洗/跳过不回写。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号审批。
