# INTEGRATION-CHECK-B 2026-12-27

范围：connection_center 残留面（首批 integration-check
20261226 登记另批；expiry/pkce/notion 已判定面不重做）。
判定扩唯一权威 `src/common/integration_value.py`。探针先实证：

1. **名单子串借道**：upsert scopes/visible_bots 裸串照存，
   篡改 visible_bots 为 JSON 字符串时 bot 子串冒充名单成员
   通过 assert_bot_can_use；set_visible_bots 裸串逐字拆、
   容器条目 join 崩。现 string_list 只认 list/tuple 无空白
   文字条目去重封顶，存量读面 stored_string_list 坏 JSON/
   非 list/垃圾条目丢弃，一坏行不崩整表。
2. **篡改行骑行**：scopes 坏 JSON 崩 list、dict scopes 秘密
   骑行、status 垃圾、connected_at 文本、display 巨型、
   credential_ref 带空格照回、env_fallback_revoked 文本
   "false" 读已撤销。现 _out 全判定：状态只认四态否则
   invalid、时刻有限、display/auth 有界、ref 判定、
   revoked 只认真 1/True。
3. **令牌 repr 骑行**：access/refresh 容器 str() 化当令牌
   返回/发送、refresh 换新容器 access 照存、异常原文回吐、
   slack 双凭据容器照回。现 token_text_or_none 只认真文字，
   换新失败中性报错。
4. **OAuth 形状**：begin scopes 裸串逐字拼、redirect/client
   容器 repr 进 URL、state_ttl inf 永不过期；callback
   state/code 容器崩、token 非 dict 崩、容器 access 照存。
   现全判定，TTL 钳 [1,3600] 垃圾回 600。
5. **校验假成功**：notion validator 返回 "false" 真值置
   connected、slack auth.test ok="false" 读健康、notion/
   slack/wordpress 容器参数崩。现 verdict 只认真 True
   （wordpress/slack 无法确认仍 saved_unverified）。
6. **审计/身份崩面**：service_id 容器崩 oauth_available/
   vault_id_for/get/audit，actor/detail 秘密无界进审计，
   status assert 垃圾回吐（-O 可绕）。现 service 判定、
   审计脱敏有界、status 中性 ValueError。

登记残留：存量坏行只读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）；connect_apps/storage 本体另批。

验证：守卫先红 7 后绿 7 passed；首批守卫+本批 14 passed；
connection_center/notion/slack/github 回归 41 passed /
17 红为稀疏树缺 sidecar 既有环境（stash 对照同红，
--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
