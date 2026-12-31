# 支付核查 2026-12-26

范围：Stripe 适配器全解析面（customer/charge/
subscription/invoice/product/price/payment-intent/
refund）+ webhook 验签 + 写面金额/币种。已查安全
未重做：currency 判定（currency-sweep）、receipt
字段判定（receipt-check）、路径段引用、中央审批门
（写方法先过审批、fail-closed）、egress 登记。

## 核查结论（真缺陷）

1. **未知/null 状态崩整表**：subscription/invoice/
   payment-intent/refund 状态直构枚举，Stripe 新增
   状态或发 null 即 ValueError，整表读崩（与 currency
   当年同一陷阱）。现未知读中性成员（incomplete/
   draft/requires_payment_method/pending），永不读
   成功态。
2. **金额/布尔/文本形状透传**：`amount: true` 入 int
   字段、负金额、`paid: "false"` 真值字符串冒充已付、
   null description、list metadata、数字 customer、
   字符串 balance 全原样落 DTO。现新唯一权威
   `src/common/payment_value.py` 统一判定：金额非负
   整数 minor units（bool/负/小数/字符串/巨值读 0；
   余额/贷记类有符号）、布尔只认真 JSON bool、文本
   有界、id 无空白、metadata str->str ≤50 键、时间戳
   有界、容器形状先判。
3. **嵌套形状崩溃**：`lines: [...]`/`items: "junk"`
   （非 `{data: [...]}`）AttributeError 崩。现形状
   先判、坏行过滤。
4. **发票/产品 URL 透传**：`javascript:` hosted
   invoice URL、invoice_pdf、product url/images 原样
   呈现。现走 receipt URL 判定，只收 http/https。
5. **webhook 密钥轮换误拒**：签名头多个 v1（轮换期
   Stripe 双发）被 dict 覆盖只剩最后一个，有效事件
   被拒；且 v0 也被接受。现保留全部 v1 任一匹配、
   只认 v1、tolerance 须非负数（bool 拒绝）。
6. **写面金额/币种无判定**：create charge/PI/price、
   capture、refund 的 bool/负/0/小数/字符串金额与
   垃圾币种直达 Stripe（币种传字符串还 AttributeError
   崩 `.value`）。现审批后、API 前拒绝（ValueError）；
   price 允许 0（免费价合法），charge/PI 须 ≥1。

登记残留：`extra` 仍保留原始 payload（既有设计）；
list limit 未钳制（Stripe 自行报错）；`_api_call`
非 dict JSON 响应仍由调用方 `.get` 崩（未在本批）；
真 Stripe 账号未验。

## 验证

新测 `tests/test_stripe_check_20261226.py` 先红
（权威缺失）后绿 6 passed。`--noconftest` 主机高载
轻测，终态以 CI 为准。
