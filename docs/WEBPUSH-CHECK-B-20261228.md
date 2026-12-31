# WEBPUSH-CHECK-B 2026-12-28

范围：WebPush 发送/存库残留新形状。vapid a/b、push a-d、endpoint a-c、
notify 已判定面不重做；webpush 首批 20261227 拦停未做，本批续。
探针只临时目录先实证。判定常量仍归 `src/common/notify_value.py`
（每账号上限、存库行/字节上限），pywebpush/py-vapid 仍是加密/签名权威。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：坏 punycode 崩 500、
篡改存量行放大发送、垃圾行无界扫描、登记成功把订阅库写坏全丢。

## 真缺陷与修复

1. **坏 punycode 端点崩溃**：`xn--a.push.apple.com` 等标签让
   `validate_push_endpoint` 抛 `UnicodeError`，越过网关的 ValueError
   处理成 500。现解析与规范化两处都收成中性 ValueError 拒绝。
2. **发送放大**：登记每账号封顶 20 台设备，但篡改存量库 60 行同账号
   一次发送打出 60 个带 VAPID 签名的 POST。现发送尝试同封顶 20，
   超额计失败、不加密不发出。
3. **垃圾行无界扫描**：20000 行垃圾存量行让一次发送扫描/计数无界
   （实测约 13 秒，多为逐行账号判定）。现发送行扫描封顶判定读面
   同一候选上限 10000；账号匹配 exact 拼写直认、影子拼写按 distinct
   原文缓存判定，登记/注销/失效清理共用同一 matcher。
4. **存库写坏自毁**：近 1MiB 上限的存量库登记一行成功、写出超读上限
   的库，此后全部订阅读损坏丢失、开关拒绝覆盖。现紧凑序列化且
   写前判定字节数，超限拒绝写入、盘上可读库原样保留；失效清理
   写失败不崩已完成发送（expired_removed 如实 0）；注销路由
   ValueError 收成 409。

## 验证

守卫 `tests/test_webpush_check_b_20261228.py` 先红 4 后绿 6。
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
DNS 解析与实际连接之间的 rebinding TOCTOU 未动（连接层钉 IP 是
另一面）；本机缺 pywebpush/http_ece，真加密/真推送未验。
部署注意：超每账号上限的存量行今后只发前 20 台、余计失败；
订阅库满时登记明确报错须先注销旧设备。
