# SENTIMENT-SWEEP 2026-12-26 情感判定扫查登记

新唯一权威 `src/common/sentiment_value.py`：否定奇偶与
作用域（同句、同分句，转折词截断，双重否定抵消）、
证据份额判定（中性质量 1.0，无证据/平局中性置信 0.5，
复合分 (pos-neg)/(pos+neg+1)）、情绪证据分摊（双表词
最强权重只计一次均分）、分句切分（句界+转折分句）、
整词极性计数（子串不计、否定翻转）。词典表仍归各
所有者（插件表、舆情探针表），输入界仍归
dictionary_value；舆情评分/分档判定仍归 TS core，
Python 只探针命中计数。

## 真缺陷与修复
1. 插件分数饱和：归一 pos/(词数×0.5) 双侧封顶 1.0，
   `good good good bad` 判中性置信 0.0，单 `good`
   置信 1.0。现证据份额判定，重复证据压过对侧。
2. 修饰词双计：no/never/cannot 既是否定词又是负面
   词条、highly 既是强化词又是正面词条，`no bad`
   判中性、`not never good` 判混合。现修饰词移出
   词典，只作修饰。
3. 双重否定按单次计（词典扫查登记残留），否定泄漏
   过转折（`not good, but great` 中 great 被否定）。
   现奇偶+转折截断。
4. 情绪否定造对立：`not angry`→joy 1.0、
   `not happy`→sadness 1.0。现否定情绪零证据，
   对立情绪发明代码删除。
5. 情绪双表双计：disgusted/disgust 同在 anger 与
   disgust 表（主情绪按字典序误判 anger），amazing
   同在 joy/surprise 双倍计。现 disgust 只归 disgust
   表，双表词最强权重均分，平局置信 0.5 如实。
6. 方面整句归因：`quality is great but price is
   terrible` 两方面都判中性。现按分句归因，方面
   分析不再虚增调用计数（内部核心与公开入口分离）。
7. 无命中假确定：无词典命中文本（含中文/emoji，
   插件只认英文词形）判中性置信 1.0。现置信 0.5。
8. 舆情探针忽略否定：`not good`/`no growth` 计正、
   `不满意`/`没有增长`/`未盈利` 计正。现英/中否定
   翻转（中文标记须紧贴词首，`不断增长` 仍计正），
   词形变体计数（failed/losses/profits），子串不计
   （goodness/badge），不同词计一次的既有口径保留。
9. 舆情输入形状：非字符串文本被 str() 化扫描，
   entries/keywords 裸字符串逐字迭代、非对象条目
   崩 AttributeError。现 OpinionError fail-closed，
   文本/条目/关键词有界；add_rule 关键词同门。
10. 零售反馈子串情感：badge 含 bad、whatever 含
    hate、goodness 含 good 均误判，`not good` 判正。
    现整词极性计数+否定翻转走同一权威。

## 已查安全未重做
情感插件输入/批量界与同句否定域、多词弱化语、方面
整词关键词（dictionary_value）；舆情评分分档/突增
判定（TS core 唯一权威）；情绪分诊 sentiment_score
有限值+区间门（recommend_intent）；翻译语种/缓存界
（translate_value）。

## 登记残留
- 插件词典只认英文词形，中文情感走舆情面；无命中
  中性置信 0.5 不冒充中文判定。扩表/中文插件词典
  属产品内容。
- 否定作用域窗口 3 词：`not in any way good` 中
  good 距否定 4 词不翻转；`not only good` 仍翻转。
  作用域精化须样本准确率证据，不在本批猜。
- 大写/感叹强调、emoji 情感、反讽未判定（无命中
  如实低置信）。
- 舆情词典表小（英 12+12、中 8+9），VADER/SnowNLP
  升级触发口径不变（样本准确率过线后替换删旧）。

验证：新测先红 10 failed 后绿 10 passed；回归
dictionary+dual-opinion+translate 18 passed；
`--noconftest` 主机高载如实标注，终态以 CI 为准。
