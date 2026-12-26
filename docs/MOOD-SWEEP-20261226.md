# MOOD-SWEEP 2026-12-26 心情判定扫查登记

新唯一权威 `src/common/mood_value.py`：Bot 心情是
100 字内单行标签（网关 cap 同口径），非字符串/超长/
换行制表控制字符/孤立代理/双向格式字符拒绝不截断，
None/空白读未设。同步/迁移面坏行读空不拖垮整批；
提示词面存量坏行单行化+封顶。情绪/情感判定仍归
emotion_value/sentiment_value，本批只判心情字段本身。

## 真缺陷与修复
1. 创建面无 unsafe-text 闸：网关 patch 面清洗心情，
   create 只靠 pydantic max_length，NUL/控制字符可落库。
   现 store 创建先过权威（RegistryFieldError，网关
   转 422），在头像 TS 判定之前拒绝、不建半成品。
2. 内部 store str() 化无界：create/update 对 list
   心情存 repr、超长无界落盘。现两面同走权威拒绝，
   合法值去空白；update 拒绝时原值不变。
3. 同步/迁移整行 verbatim：对端/快照坏心情（换行、
   list、超长）原样落库。现 mood_or_empty 宽容清坏
   值读未设，合法值去空白，不拖垮同步/迁移整批。
4. 提示词伪造行：心情直拼 system prompt
   `心情：<mood>`，换行心情可伪造【系统】行、存量
   超长行无界进上下文。现 chat 提示词面走
   mood_for_prompt 单行化+100 封顶。

## 已查安全未重做
网关 BotCreate/BotPatch mood max_length=100、patch
面 _clean_optional_text unsafe 闸；备份表 bots 全列
带 mood（account_backup 列清单）；吉祥物状态是工作
状态非心情判定；情绪词典/分诊归 emotion sweep。

## 登记残留
- 相邻档案字段残留已由 profile sweep 清（见
  PROFILE-SWEEP-20261226.md），单行判定同走
  profile_value 权威。
- 存量坏心情行不回写清洗，读面/提示词面已防伪造，
  下次编辑/同步时清掉。
- 心情无枚举口径（自由标签），枚举化属产品决策。

验证：新测先红（权威缺失）后绿；`--noconftest`
主机高载如实标注，终态以 CI 为准。
