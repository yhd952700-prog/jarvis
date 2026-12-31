# GOOGLE-CHECK 2026-12-26

Google Workspace（Gmail/Calendar）+ Sheets 残留面核查。
Drive 只读面归 gdrive-check、OAuth/PKCE 归既有权威，未重做。
判定唯一权威 `src/common/google_value.py`（token 委托
gdrive_value、数字 id 委托 crm_value）。守卫
`tests/test_google_check_20261226.py`，离线 mock，探针先实证、
先红 8 后绿 8。

## 真缺陷与修复

1. **token/calendar_id 形状崩/注入**：list token/calendar_id
   AttributeError 崩，含 CRLF/空格 token 照进 Authorization 头。
   现单行无空白判定，垃圾读未接通拒绝；中心/env token 同清洗。
2. **Gmail 写面/读面**：query 容器 repr 照发；list 行 id 容器骑行；
   get_message 头值/snippet/id 容器 str() repr（含 token 字段）。
   现 query/max 判定零调用拒绝，行只留干净文字字段，头清洗。
3. **邮件规则裸串逐字拆**：match_subject_contains 裸串按单字
   命中（"待"即命中"待办"规则），kw 数字 TypeError、message
   list 崩。现裸串是一个关键词，垃圾规则/消息读无命中。
4. **Calendar 写面/读面**：max_results 字符串崩、title/start
   容器/空照发、update 空字段/未知字段照发假成功；读面 start
   字符串、conferenceData 垃圾崩整表，字段容器 repr。现全判定
   零调用拒绝，读面清洗跳坏行，Meet 链接保留。
5. **Sheets 写面/读面**：id/range 容器 quote 崩、values 裸串
   逐字拆/坏行崩整表、cell 容器 repr、updates 垃圾崩、
   updatedRows 字符串崩；形状垃圾在审批门之后才发现会烧审批。
   现形状先判定再过审批门，value_input_option 只认
   USER_ENTERED/RAW，读面清洗，计数有界。

## 残留

- 存量坏行不回写（删数据待 Hughes 批）。
- CI 终态、全量 conftest、常驻旧树、Google 真账号
  （Hughes 安装后自己接通）未验，终局证明仍是 CI。
