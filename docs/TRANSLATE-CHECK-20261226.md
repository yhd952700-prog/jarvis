# TRANSLATE-CHECK 2026-12-26 翻译残留面核查登记

范围：translate-sweep（目标 auto/词典插件语种/批量缓存判定）与
subtitle-check（字幕形状）已覆盖面不重做；本批查语音翻译文本/
译文/模型/段形状、Argos 离线工具语种、词典表形状、插件翻译
请求上限。探针先实证，判定仍归 `src/common/translate_value.py`
唯一权威（新增 `translate_text_or_none`/`translated_text_or_none`，
译文上限 50000、段批量上限 1000）。

## 真缺陷与修复
1. 语音翻译文本容器/数字/bool 被 `str()` 成 repr 进模型提示词
   （`['SECRET']` 当原文译），代理字符原文照发。现只认真文字，
   垃圾在调用 provider 前拒绝；目标/源容器不再 repr。
2. provider 回复容器/数字被 repr 成译文回吐（token 字段骑行），
   无界回复照出；model 容器 repr 回吐。现回复只认真文字有界，
   垃圾读无译文诚实报错，model 垃圾回落空。
3. `TranslateResult` 直构垃圾照存。现 post-init 判定译文/语种/
   档位/模型。
4. `translate_segments` 裸字符串逐字崩、段垃圾时间/说话人/文本
   照进结果、批量无界 provider 调用。现列表判定+上限，段形状
   调用前全判，垃圾说话人读诚实未知 None。
5. Argos 语种旧正则拒 `ZH`/`zh_cn`（他面都规范化），放行
   `zh-CN`/`en-US` 后与已装 `zh`/`en` 精确匹配失败假报语言包
   未装，同语种恒等可读作译文，代理字符照发。现走
   translate_value 规范化+已装码解析，同语种拒绝，回复有界判定。
6. 词典表 list 崩 `.items`、容器/数字值崩后缀拼接。现表/值/
   joiner 形状判定，垃圾条目跳过不冒充译文。
7. 插件翻译请求文本/语种无上限。现与语音面同界 5000/50/50。

残留：存量坏行不回写（删数据待 Hughes 批）；general-translate
技能独立脚本语种无界仍留技能批（SkillSpector 指纹同轮）；
词典逐词回落置信分档、插件默认语种配置未消费为既有登记。
未验：CI 终态、全量 conftest、常驻旧树、真 Argos 语言包/
真模型翻译（Hughes 安装后自己接通）。

验证：守卫先红 7 后绿 7（`--noconftest` 高载如实标注）。
