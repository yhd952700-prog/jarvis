# 回呼核查 2026-12-26

范围：入站 webhook（Telegram/Twilio 归一化与验签、
审批关键词）+ 出站 Webhook 投递（enqueue/deliver/
replay/签名/真实发送）。webhook-check 线被执行风险
检查拦下未做，本线接续。已查安全未重做：Stripe
webhook 验签（stripe-check）、例程 webhook 密钥哈希
存储/常时比较/吊销轮换、渠道白名单与 Owner 判定、
投递退避重试上限（retry-sweep）、net_guard/
redirect_guard 既有权威。

## 核查结论（真缺陷）

1. **入站嵌套形状崩 500**：callback_query.message/
   message.chat/from 非 dict 时 `.get` AttributeError；
   非字符串正文被 `str()` 化成 repr 消息进聊天；
   inf 日期原样落 received_at；审批 id 无界。现新
   唯一权威 `src/common/callback_value.py` 统一判定：
   容器形状先判、id/标签/正文只认字符串（id 另认
   int）有界单行、拒绝不截断不 repr、正文超界读
   None（截断可能拼出假审批指令）、审批 id 单
   token ≤128、epoch 有限有界 bool 拒绝。
2. **空白 Secret 可验过**：Telegram Secret 配成
   `" "` 时攻击者带空格头即通过；headers 非 dict
   崩。现按官方字符集判定，空白/含空格配置读未配
   fail-closed。Twilio 参数 None/list 此前被 str()
   化拼进签名串，现键值只认字符串、空白 token
   拒绝。
3. **出站 enqueue 任意 URL 落盘**：回环管理面、
   169.254.169.254、file://、userinfo URL 与非
   dict/不可序列化/超大 payload、垃圾 space_id
   全原样入队待投递（SSRF 写面）。现入队即拒绝：
   http/https、无 userinfo/fragment、≤2048、字面
   IP 必须公网（与 RSS 本机源拒绝口径一致）、
   payload dict 且 JSON 可序列化 ≤256KiB。存量行
   投递前复检，坏行如实死信不发送不崩；非字符串
   secret 不崩。
4. **302/bool 状态冒充送达**：`status>=400` 才
   失败，302（不跟随）与 `status_code=True` 都读
   delivered。现只有 2xx 算送达，3xx/垃圾状态
   重试至死信如实记录。
5. **已投递可重放重复发送**：replay 不看状态，
   delivered 重放再发一次。现只有 dead 可重放。
6. **真实发送无 SSRF 复检**：默认 httpx 直发，
   域名解析到私网/rebinding 无防。现发送前走
   net_guard 全验（DNS 分类+解析固定，签名头在场
   时 http 明文拒绝），且不跟随重定向、签名头不
   随 302 外送。注入 sender 的调用方自持传输层，
   形状/字面地址判定已在 enqueue/deliver 执行。

登记残留：例程 webhook 不存在例程 404 与密钥错
401 可区分（例程 id 随机不可猜，未改口径）；
入站 body 整体大小由网关层管，本批只判字段；
出站投递尚无生产调用方（status_counts 除外），
接线时审批链仍归调用方。

## 验证

新测 `tests/test_callback_check_20261226.py` 先红
（权威缺失）后绿。`--noconftest` 主机高载轻测，
终态以 CI 为准。
