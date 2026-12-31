# WhatsApp 接入决策（Twilio 路）

> 状态：已决策、代码已就绪、待主人开通 Twilio 账号后接通。
> 本文档是 `src/ai/channels.py` 引用“Twilio 路决策”的出处；2026-12-02
> 之前它只被引用、并不存在，本轮新建写实。

## 决策：走 Twilio，不走 Meta 企业号（第一步）

- WhatsApp 接入走 **Twilio**（Twilio WhatsApp API）：收发框架、审批、
  白名单、模板诚实拒绝的代码都在 `src/ai/channels.py` 与
  `src/gateway/channels.py` 里；发信号码用 Twilio 自己的号码
  （沙箱 `whatsapp:+14155238886` 或自有生产号）。
- **不走 Hughes 自己的个人 WhatsApp 号**（号码不入仓）：那是个人号；Twilio 路
  不动用它。该号码只作为 Owner 身份绑定出现
  （`JARVIS_WHATSAPP_OWNER_NUMBER`，`whatsapp:+86...` 形态）。
- Meta 企业号路（转企业号、用自己号码）是另一条路，代码要新写，
  排在后续项，不在第一步做。

## 关键修复（2026-12-02，Step 1 小建造）

- 入站 webhook 曾被挂死：整组渠道路由挂在
  `dependencies=[Depends(_require_human)]` 下，Twilio 签名推送
  不带 bearer token，先被挡成 401，端点内签名校验没机会跑。
  修复：整组路由不挂全局人类鉴权，鉴权在各端点内做（与 routines
  路由同一做法）——管理面走 viewer + `_require_root`，webhook
  只认平台签名。回归测试见
  `tests/gateway/test_channels_webhook_mount_s3.py`。

## 红线（不动）

- 白名单：无白名单不开渠道；生效白名单 = 落盘存储 ∪ 环境变量
  Owner 种子（`JARVIS_WHATSAPP_OWNER_NUMBER`，恒在场、删不掉、
  开着时不许删到零）。非 Owner 的消息只进聊天当参考，不建任务、
  不点审批；白名单外点审批拒绝并记 `whitelist_denied` 审计。
- 审批：渠道里的审批与审批中心同一套
  `apply_approval_decision`，不留两套；危险动作在哪个渠道说都
  一样要弹卡、等主人点。
- 模板诚实拒绝：24 小时窗口外且无模板 SID 时如实返回
  `sent: false` + `template_required`，不假装发出。正式商用要
  另外走 WhatsApp 模板消息审核（配
  `JARVIS_TWILIO_WHATSAPP_TEMPLATE_SID` 并过审）。
- 凭证只认环境变量，不进代码、不进仓库、不打进日志。

## 还差主人哪几步

1. 注册 Twilio 账号，在控制台开通 WhatsApp 沙箱（先免费试）
   或正式的 WhatsApp 号码。
2. 把 Account SID、Auth Token、WhatsApp 发信号码分别填进部署环境的
   `JARVIS_TWILIO_ACCOUNT_SID`、`JARVIS_TWILIO_AUTH_TOKEN`、
   `JARVIS_TWILIO_WHATSAPP_NUMBER`（不要发进聊天、不要写进代码）。
3. 把自己的手机号（`whatsapp:+86...` 形态）填进
   `JARVIS_WHATSAPP_OWNER_NUMBER`。
4. 沙箱试用：用自己的手机给沙箱号发 Twilio 给的那句加入口令
   （如 `join <口令>`），加入后再发消息才收得到。
5. 在 Twilio 控制台把 WhatsApp 号码的收消息 webhook 指向
   `https://<Jarvis 公网地址>/v1/channels/webhook/whatsapp`；
   反向代理 Host 头须与 Twilio 配的地址一致，否则签名对不上。
6. Owner 登录后调用 `POST /v1/channels/whatsapp/enable` 打开渠道
   （步骤见 `docs/channels-setup.md`），再按核验记录
   `closing/gap-closing/step1-whatsapp-verification.md` 的 §冒烟测试方案跑。
