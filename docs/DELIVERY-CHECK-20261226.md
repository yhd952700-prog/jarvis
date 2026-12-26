# 投递核查登记（delivery-check 2026-12-26）

范围：系统告警 Apprise 投递（`notify_channels`）+ WhatsApp 外发回执。
出站 webhook 投递归 callback-check、渠道投递 receipt 读面归
receipt-check，已查安全未重做：告警先落盘后投递、未配置诚实不启用、
状态面计数-only、Bot 无入口借系统告警通道发送、WhatsApp 窗口外
模板门。

新唯一权威 `src/common/delivery_value.py`：超时有界、严重级别/
标题/正文形状、渠道去重、渠道秘密部件、服务商回执判定。

## 真缺陷与修复

1. **渠道不被接受也报成功**：`apobj.add()` 返回 False（未知
   scheme 等）被忽略，零接受仍调 notify、部分接受仍记 success。
   现计数接受数，零接受不投递记失败，部分接受不算全成功。
2. **重复渠道重复投递**：同一 URL 配两遍投递两遍、计数虚高。
   现去重保序（legacy 迁移原本已去重）。
3. **超时无界/崩溃**：`1e308` 有限巨值放行挂死渠道、bool 读成
   1 秒、字符串直传在 `isfinite` 崩。现判定 (0,60]、巨值钳 60、
   垃圾回默认 5。
4. **坏告警形状在 try 外崩且不计数**：存量字符串 severity 的
   `.name` 崩 send、投递计数不记；标题换行伪造行、正文无界。
   现严重级别规范化（未知 UNKNOWN）、标题单行 200、正文 8000
   截断明示（落盘全文不变）。
5. **TypeError 重试重复投递**：notify 抛 TypeError 时退回最小
   签名再调一次，部分渠道已送达时会重复。现只调一次，失败计数。
6. **脱敏只抹整串**：Apprise 日志带 legacy 迁移前原始 https URL、
   主机或令牌片段时漏抹。现抹整串+主机+密码+查询值，legacy
   原始 URL 一并入脱敏表。
7. **WhatsApp 假送达**：Twilio 回执空 sid/失败状态仍报
   `sent=True`。现回执判定（非空 sid + 状态非失败档），未确认
   报 `sent=False, reason=delivery_unconfirmed`。

## 登记残留

- 渠道 scheme 合法性仍由 Apprise add 判定（不维护第二份 scheme
  表）；状态面 channel_count 是配置数，接受数只在投递时判定。
- 告警正文截断口径 8000 为投递面统一界，各渠道更小限制由
  Apprise 上游处理。
- WhatsApp `to` 号码形状仍归 Twilio 拒绝（raise），未在本批加
  本地号码判定。
