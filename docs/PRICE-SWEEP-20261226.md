# PRICE-SWEEP 2026-12-26 全仓价格判定扫查

唯一权威 `src/common/price_value.py`：`token_price_or_none`
（严格数值、有限、>=0，bool/NaN/Inf/负/字符串拒绝）、
`model_price_per_1m_or_none`（per-1m 归一、input/output 分维、
同维 per-1m/per-1k 不重复相加、任一已知键垃圾则整价未知）、
`provider_flat_price_or_none`（legacy flat 表单一出处）。

## 真缺陷与修复
1. 模型中心便宜路由价格：bool 当 1、NaN/Inf/负数入选、
   per-1m 与 per-1k 混加（单位错）、pricing 非 dict 崩。
   现走权威，垃圾价读未知不参与选型。
2. legacy CostManager：MOCK/SELF_HOST 按编造云价 0.002/1k
   计费，定价表两处重复。现单一权威表，mock/自托管已知
   免费 0，未知 provider 不计入不编造。
3. 蒸馏训练估价：通道价 NaN/Inf/负/bool 直算。现垃圾价
   读未知返回 None（未核实拒绝口径不变）。
4. 外部报价：目录 unit_cost/list_price 原样存（空白/下划线
   形式进账本与草稿），`_decimal` 接受 `1_0`；定价适配器
   返回 Decimal/float/带空白值未规范化（JSON 落盘可崩）。
   现目录存规范 Decimal 串，下划线拒绝，适配器四字段
   规范化为字符串（价格两位、毛利四位）。

## 已查安全未重做
money_amount TS 权威（有限非负）、模型注册表价文件校验、
gateway models 价校验、provider_normalization Pricing、
life shopping 单价 money gate、economy/auto_pick TS 判定、
currency/exchange 扫查面。

## 登记残留
shopify/stripe DTO price 透传非判定；sre CostManager 按模型
表与 legacy flat 表是两套既有口径（未合并，属产品口径）；
model_hub pricing 写入面仍接受任意 dict（读面已 fail-closed，
写面校验留模型中心批）。
