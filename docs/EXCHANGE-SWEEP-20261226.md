# EXCHANGE-SWEEP 2026-12-26 汇率判定扫查登记

汇率换算判定唯一权威仍是 TS 核
`sidecar/src/money-time-judgement.ts`（IPC money.time），
Python `src/common/money_time.py` 只探针 typed facts，
不建第二权威。生产调用方：网关 tech_cluster_api
money-time/convert。

## 真缺陷与修复
1. 同币种快照汇率非 1 静默造钱/毁钱（USD→USD rate 2
   金额翻倍）。现 TS 核拒绝，同币种汇率须恰为 1。
2. 汇率量级无界：`1e10000`/`1e-10000`/五千位数字串直进
   精确 BigInt 运算。现汇率须在 [1e-9, 1e9]（指数集真实
   币对远在此内），十进制串长 ≤64、指数绝对值 ≤30。
3. float 汇率被接受，违「绝不用浮点」；`Decimal(str())`
   把容器/垃圾强制转换，巨 int 撞 int→str 位数上限崩溃。
   现探针只接受 str/int/Decimal 精确类型（bool/float 拒），
   串长与 int 量级有界，NaN/Infinity/下划线拒绝。
4. 非 dict 快照 AttributeError 崩；非文本 source/from/to/
   as_of 靠 str() 强制通过（source=123 也算有来源）。
   现探针报空 facts，TS 核 fail-closed 拒绝。
5. max_age_seconds 只在网关字段有界，内部调用方 float/
   负数/31 天可过。现 TS 核判 int [0, 2592000]。

## 已查安全未重做
快照来源必填、币对一致、过期/未来拒绝、半偶舍入精确
有理数、未知币种指数拒绝（TS 核）；非 USD 目标价不猜
汇率（external_requests）；财务混币拒入账（currency
扫查）；life 费用按币种分组不编造汇率。

## 登记残留
- 币种码大小写严格（`usd` 拒 unknown_currency），与
  locale_value 规范化口径不一致；属 money 判定面，
  未在本批改存储口径。
- Money minor 巨 int 在构造探针 str() 仍可撞位数上限；
  网关 JSON 数字面另有解析上限，内部面登记。
- 实时汇率数据源仍须 Hughes 批准（既有裁定），本批
  只修快照判定，不引数据源。

验证：新测先红 5 failed 后绿；回归 money-time 双引擎测
绿；TS node test 绿；`--noconftest` 主机高载如实标注，
终态以 CI 为准。
