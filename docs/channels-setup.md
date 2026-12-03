# 渠道接通步骤

> 本文档是 `src/ai/channels.py` 引用“接通步骤”的出处；2026-12-02
> 之前它只被引用、并不存在，本轮新建写实。各渠道的最后几步也写在
> 各自的 `setup_steps` 里（`src/ai/channels.py`），两处口径一致，
> 以本文档为准。

## 通用说明

- **所有渠道默认关闭**，由主人逐个开；接通最后一步（填 Token、
  扫码、绑账号）留给主人。**没有注册任何账号、没有花钱**，直到主人动手。
- 凭证只填部署环境变量，不进代码、不进仓库、不打进日志。
- 渠道开关与白名单走网关管理 API（Owner 登录后调用）：
  - 查状态：`GET /v1/channels`
  - 打开：`POST /v1/channels/{name}/enable`（没配凭证时 409，不假装连上了）
  - 关闭：`POST /v1/channels/{name}/disable`
  - 查白名单：`GET /v1/channels/{name}/whitelist`
  - 加白名单：`POST /v1/channels/{name}/whitelist`（body `{"sender_id": "..."}`）
  - 删白名单：`POST /v1/channels/{name}/whitelist/remove`
- 渠道目前没有设置页（console 里没有“渠道”页）：开/关/白名单一律
  走上面这些 API；设置页是第二步操作台的一部分。

## Telegram

1. 在 Telegram 里找 `@BotFather`，`/newbot` 建一个 Bot，拿到 Bot Token（只显示一次）。
2. 把 Token 填进部署环境的 `LIUHAO_TELEGRAM_BOT_TOKEN`（不要发给任何人、不要写进代码）。
3. （建议）在 `@BotFather` 里给 webhook 设一个 Secret Token，填进 `LIUHAO_TELEGRAM_WEBHOOK_SECRET`；Jarvis 只认带这个 Secret 的推送（没配 Secret 时拒绝一切推送）。
4. 在 Telegram 里给 Bot 发一句话，从收到的更新里找到自己的 chat id，填进 `LIUHAO_TELEGRAM_OWNER_CHAT_ID`——只有这个 id 能点审批、能让 Jarvis 干活。
5. 把 Jarvis 的公网地址告诉 Telegram：`POST https://api.telegram.org/bot<Token>/setWebhook`，url 填 `https://<你的 Jarvis 地址>/v1/channels/webhook/telegram`。
6. Owner 登录后调用 `POST /v1/channels/telegram/enable` 打开 Telegram。

## WhatsApp（Twilio 路）

1. 注册一个 Twilio 账号（https://www.twilio.com），在控制台开通 WhatsApp 沙箱（先免费试）或正式的 WhatsApp 号码。
2. 把 Account SID、Auth Token、WhatsApp 发信号码（如 `whatsapp:+14155238886` 沙箱号）分别填进 `LIUHAO_TWILIO_ACCOUNT_SID`、`LIUHAO_TWILIO_AUTH_TOKEN`、`LIUHAO_TWILIO_WHATSAPP_NUMBER`。
3. 把自己的手机号（`whatsapp:+86...` 形态）填进 `LIUHAO_WHATSAPP_OWNER_NUMBER`——只有这个号码能点审批、能让 Jarvis 干活。
4. 沙箱试用：用自己的手机给沙箱号发 Twilio 给的那句加入口令（如 `join <口令>`），加入后再发消息才收得到。
5. 在 Twilio 控制台把 WhatsApp 号码的收消息 webhook 指向 `https://<你的 Jarvis 地址>/v1/channels/webhook/whatsapp`（Twilio 用签名验推送，不用另外设 Secret；反向代理 Host 头须与 Twilio 配的地址一致，否则签名对不上）。
6. Owner 登录后调用 `POST /v1/channels/whatsapp/enable` 打开 WhatsApp。正式商用要另外走 WhatsApp 模板消息审核，见 `docs/channels-whatsapp-decision.md`。
7. 接通后按核验记录 `closing/gap-closing/step1-whatsapp-verification.md` 的 §冒烟测试方案跑（状态、出站、入站、审批一次与拒绝、待办草稿、模板诚实、反向签名、重启持久化共 8 项）。

## 微信

个人微信接不上 Bot：不要信任何“个人号机器人”教程（会被封号）。
合规路只有两条，见 `docs/wechat-channels-research.md`：微信公众号
（需注册公众号）或企业微信（需注册企业微信并建应用）。先定用哪条路，
再按那篇文档里的步骤注册、拿 Token。没定之前微信保持关闭。
