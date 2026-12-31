# 预算核查续批 c 2026-12-27

范围：预算残留面——economy BudgetEngine 适配面
（预留/消费/释放/判定回吐形状）。
已查安全未重做：首批 policy/放行、续批身份/容量、
b 批 context_budget 适配、TS 判定核心、BillingEngine
定价（cost-check 已覆盖）。

## 核查结论（真缺陷，探针实证）

- bool 是钱：reserve(True) 编码 1.0 fact，TS 核看到
  真金额，预留 $1；total=True 同类。
- 垃圾预留 id 裸崩：consume/release 不可哈希 id
  TypeError 裸崩。
- 假接受：判定 accepted="false" 真值照样预留；
  垃圾判定/总额形状 AttributeError/TypeError 裸崩，
  不 fail-closed。

## 修复

判定扩唯一权威 `src/common/budget_value.py`
（`amount_or_none`/`reservation_id_or_none`/
`verdict_accepted`/`decoded_number_or_none`）：
bool 金额读 other 形 TS 拒绝、预留只认判定金额、
id 判定后查表、accepted 只认真 True、垃圾判定/
数字中性 RuntimeError fail-closed 零回吐；
usage blocked 只认真 True。

## 验证

守卫先红 4 后绿 4；回归 budget 四批 19 passed
（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 残留

存量坏行只清洗读面不回写不删（Hughes 已批删坏行，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型结算。
