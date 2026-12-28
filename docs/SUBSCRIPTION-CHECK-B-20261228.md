# SUBSCRIPTION-CHECK-B 2026-12-28

订阅残留新形状；subscription 首批 20261227、push a–d、endpoint a–c、
vapid a/b、webpush b 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/notify_value.py`，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：过期字段被网关
静默丢弃成永生订阅、影子顶层字段保存时被抹、损坏库注销谎报 0。

## 真缺陷与修复

1. **网关 extra 字段静默丢弃**：`expiration_time`（snake）被
   SubscriptionRequest 忽略，登记成永生订阅；影子 endpoint/account
   extra 与 exact 字段并存未判定骑行；Enabled/Unsubscribe 同病。
   现三模型 `extra="forbid"`，浏览器 exact 形状不变。
2. **存量库顶层影子/未知字段保存抹除**：`ｅｎａｂｌｅｄ`/
   `ｓｕｂｓｃｒｉｐｔｉｏｎｓ`/未知字段读健康库，下一次保存全抹，
   影子 subscriptions 下的行一并消失。现唯一权威
   `judged_push_store_or_none` 只认 exact `enabled`/`subscriptions`，
   其余读损坏，所有写面 fail-closed 拒绝覆盖存量文件。
3. **非 dict 存量行保存删除**：load 过滤非 dict 行，toggle/add/
   remove 保存即删。现原样保留穿过保存，判定行面照旧跳过。
4. **损坏库注销谎报 0**：remove 读空库回 `removed=0`，toggle/add
   却明说损坏；符号链接库同病。现 remove 同口径抛 ValueError
   （网关 409），链接目标不动。
5. **FIFO 库挂死读面**：subscriptions.json 是 FIFO 时阻塞 open
   挂住 status/list（持锁）。现 lstat+fstat 只认普通文件、
   O_NONBLOCK，拒读损坏口径。
6. **存量库权限不收紧**：含 auth 密钥的 0644 库经 status/list
   读仍 world-readable（VAPID 私钥读时已收紧）。现读时收紧 0600。

## 验证

守卫 `tests/test_subscription_check_b_20261228.py` 先红 6 后绿 6；
窄回归 subscription 首批+b 10 passed、webpush-b+push-d+endpoint-c
18 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/部署

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删
数据）。部署注意：带影子/未知顶层字段的订阅库今后读损坏、写面拒绝
覆盖，须先备份修复为 exact 两字段；网关请求带 extra 字段今后 422。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真订阅/真推送。
