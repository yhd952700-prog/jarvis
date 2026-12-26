# 收据核查 2026-12-26

范围：全仓 receipt 面。已查安全未重做：审计 receipt
（event_id+hash fail-closed）、渠道投递 receipt（无
receipt 读 unknown 不冒充 delivered）、锚定 receipt
验证、import receipts、拍照记账 OCR（草稿须人工确认
才入账）。真缺陷在 Stripe 收据字段。

## 核查结论（真缺陷）

Stripe charge/invoice/payment-intent/refund 的
receipt_email/receipt_number/receipt_url 六个解析点
用 `data.get(k, "")` 原样入 str 型 DTO：Stripe 缺席时
发 null，null/数字/list/垃圾字符串全落进字段；
`javascript:` receipt_url、带空格/控制字符的邮箱、
超长编号都被当真收据呈现。与 currency 判定（垃圾
读 "" 不猜、不崩整表）口径不一致。

## 修复

新唯一权威 `src/common/receipt_value.py`：邮箱规范化
小写、单 @、域名带点、≤254；编号 ≤64、字母数字
-/_；URL 只收 http/https、须有 host、无空白控制
字符、≤2048。无效/null/非字符串读 ""（未知），
不崩整表、不猜。六解析点同走权威。

登记残留：Stripe DTO 其余 str 字段（description 等）
仍透传非判定，未在本批归一；收据字段无写面（创建
charge 未收 receipt_email 参数），只有读面。

## 验证

新测 `tests/test_receipt_check_20261226.py` 先红
（权威缺失）后绿；回归见 journal。`--noconftest`
主机高载轻测，终态以 CI 为准。
