# TRANSLATE-SWEEP 2026-12-26 翻译判定扫查登记

新唯一权威 `src/common/translate_value.py`（标签形式仍归
`locale_value`，不建第二标签判定）：`translate_target_or_none`
（auto 只许作源语种）、`translate_source_or_none`（auto 规范化）、
`supported_translate_language_or_none`（ZH_cn→zh-CN、en-US→en、
zh→zh-CN、zh-HK→zh-TW）、`translate_cache_size_or_default`
（严格 int 1..10000，垃圾落默认）、文本上限 5000 / 批量上限 100。

## 真缺陷与修复
1. 目标 `auto` 原样进模型翻译提示词与同传链。现语音翻译与同传
   目标走权威拒绝；源 ` AUTO ` 规范化为 auto。
2. 词典插件目标精确匹配：`ZH_cn`/`EN`/`en-US`/`zh` 全被拒；
   源语种零校验，垃圾源与不支持语对返回 `[target] 原文`
   冒充译文（置信 0.8–0.9），未知检测源同样假译。现目标/源
   规范化到支持码，垃圾源、不支持语对、未知源诚实 ValueError
   （网关映射 400）；zh-TW 源读 zh-CN 词表，反向不冒充。
3. 空文本在目标校验前返回，垃圾目标原样回显置信 1.0。现先验目标。
4. 非字符串文本崩溃、无文本上限（语音面 5000、插件面无界进缓存）。
   现非字符串/超长拒绝；detect_language 非字符串读 unknown/0.0。
5. `cache_size` 垃圾配置崩淘汰比较或无界缓存。现走权威界。
6. `batch_translate` 裸字符串逐字翻译、批量无界。现须列表且 ≤100。

## 已查安全未重做
语音翻译空门/5000 上限/provider 门（TS 核）、同传门（TS 核）、
STT 语言与标签形式（locale_value）、知识库支持语言展示表
（无消费判定）、网关语音翻译请求上限。

## 登记残留
- general-translate 技能脚本独立运行（python -I、纯标准库），
  target/source 语种仍只验非空、无界回显；改它须同轮刷
  SkillSpector 指纹，留技能批，不在本批造第二标签判定。
- 词典逐词回落未知词原样保留（词典档既有口径），置信 0.9
  不按命中率分档。
- 插件 initialize 的 default_source/default_target 配置仍未消费
  （文档承诺面），未在本批新造默认语种行为。

验证：新测先红 7 failed/1 passed 后绿 8 passed；回归
locale+language+插件冒烟绿（guard 待本文档落盘后复跑）；
`--noconftest` 主机高载如实标注，终态以 CI 为准。
