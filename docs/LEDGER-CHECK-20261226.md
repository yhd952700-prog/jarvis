# 账本核查 2026-12-26

范围：财务复式账本 `src/ai/finance_ledger.py` 全面
（科目/入账/期间读/试算/税表/导出/存量行），及唯一
生产消费方 household 月报的月末界。已查安全未重做：
借贷必平 Decimal、Space 隔离、币种三字母与单分录
单币种（currency 扫查）、备忘界（memo 核查）、跨进程
锁、损坏 JSON fail-closed。

## 核查结论（真缺陷）

- 科目名/space_id 被 str() 化：list 落成 repr、十万字
  科目名全落盘，科目名换行注入 Beancount 导出假
  分录行（memo 面已界，科目名面未界）；list space_id
  变成一个自有 Space。
- lines 形状不判：dict/str 分录以 AttributeError 崩，
  不是 FinanceError 拒入账；行数无界。
- 期间界 raw 字符串比较：since="garbage" 静默读空账、
  反转期间静默零税表、非字符串 TypeError 崩；
  entry_date 整数 20261201 被 str() 化接受。
- 存量行只查根形状：行垃圾时各读面以
  AttributeError/KeyError/InvalidOperation 崩，不是
  承诺的 FinanceError fail-closed；存量重名科目在
  币种/类型 dict 后写覆盖静默选一。
- 税表跨币种相加：700 CNY + 100 USD 收入汇总成
  800 total_income/net（currency 扫查登记残留）；
  试算 total 同样跨币种相加；导出分录行不带币种。
- household 月报月末界拼 "-31"，2/4/6/9/11 月是
  非法日期（旧字符串比较掩盖）。

## 修复

新唯一权威 `src/common/ledger_value.py`：科目名
（100 字内单行）、space_id（128 字内单行）、账本
日期（严格 YYYY-MM-DD 真日期）、分录行数上限 1000、
导出名清洗。入账 lines 形状/科目名先判，拒入账不
截断不 str() 化。期间界严格判定、反转拒读。
`_load` 存量行结构校验，坏行 FinanceError 原文件
保留；memo/type/currency 存量坏值沿既有宽容面不
砖账。存量重名科目入账/汇总拒歧义。试算与税表分
币种汇总（totals_by_currency/by_currency），多币种
时 total/total_income/net 为 None 不冒充一个数；
单币种口径不变。导出科目名/币种清洗防注入，分录
行带币种。household 月末界改真月末。

登记残留：存量超长/控制字符科目名不回写清洗，只
导出面防注入且不可再入账；无科目删除/分录冲销面
（既有设计，未动）；任务账本/日历账本不在本批。

## 验证

新测 `tests/test_ledger_check_20261226.py` 先红
（权威缺失）后绿（见 JOURNAL-ledger-check-20261226.md）。
主机高载 --noconftest 轻测，终态以 CI 为准。

未验：CI 终态、常驻旧树未含修复、真模型。
