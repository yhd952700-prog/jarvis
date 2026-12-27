# CHANNEL-CHECK 20261226

渠道核查残留面（chat-connect 16 官方+4 自托管+4 非官方桥框架、
router-check-b ChannelRouter 路由/去重/投递、social 注册已覆盖面未重做）。
探针先实证，判定归新唯一权威 `src/common/channel_value.py`
（enabled-map 委托 chat_connect_value、callback 字段委托
callback_value、sender 身份委托 owner_value）。

## 真缺陷与修复
1. 渠道名容器崩：get/setup/is_configured/is_enabled/make_sender/
   enable/effective_whitelist 对 list/dict 名 AttributeError。
   现 channel_key 只认字符串，垃圾读空/KeyError 有界不回吐 repr。
2. 开关/白名单落盘骑行：`_save_enabled` 把 token 键与容器值原样
   写盘，`_save_stored_whitelist` 裸串/敏感键照存，路径容器崩，
   存量裸串成员读空。现保存只留候选渠道真布尔/已接线渠道判定
   成员，裸串是一个成员，路径判定（读空/写拒绝）。
3. InboundMessage 直构垃圾：容器 channel/sender/text、is_owner
   "false" 真值、approval_action 裸串/一元组/banana 决定、
   received_at NaN。现构造与投递/授权/去重/审计前 rejudge，
   决定只认 approve/reject+判定审批 id，deliver 非消息拒绝。
4. fetch_telegram_updates：容器 token 照联网、timeout NaN 崩、
   allowed_updates 裸串逐字拆、回包非 dict 崩。现凭证/参数判定
   （timeout 0..120、limit 1..100、offset 有界、更新类型白名单），
   回包判定，描述不 repr。
5. 外发器：Telegram/Twilio 凭证容器/空白照收，目标/正文容器
   原样进 payload，审批卡非 dict 崩、容器审批 id repr 进
   callback_data/正文，模板 ContentSid 容器 repr。现凭证/目标/
   正文/审批卡字段判定，垃圾拒绝不发送。
6. chat_adapters.send 平台名大小写/空白读 unknown、代理字符
   正文照过；网关白名单 member 容器 str() repr 成成员。现平台名
   归一、正文判定拒代理字符、member 只认 str/int。

## 验证
守卫先红 5 后绿 5；渠道回归 80 passed（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真渠道账号
（Hughes 安装后自己接通）。

## 续批 b（2026-12-27）
WhatsApp/Discord 残留面，判定扩 channel_value（judged_flag/id/limit/embed/interaction/webhook）。
1. within_24h_window 假值串绕模板门发自由文本，现只认真 True，无模板拒发。
2. handle_owner_task_message is_owner 假值串/正文容器崩，现判定拒。
3. DiscordEmbed 容器 repr 骑行/inline 假值串/embed_type 崩，现 clean_embed_dict。
4. parse_interaction 非 dict/options 垃圾全崩，现 clean_interaction_fields。
5. send_message extra 覆盖 content/allowed_mentions、mention_everyone 假值串、渠道 id 容器，现判定拒/extra 不覆盖。
6. webhook 注册 http/内网/容器名照收，现 https 判定；limit 垃圾崩现钳制；guild 坏行毒化现跳过。
守卫先红5后绿5，回归12 passed --noconftest。残留存量坏行不删，未验CI/真账号/Windows。
