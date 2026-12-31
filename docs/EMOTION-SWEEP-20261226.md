# EMOTION-SWEEP 2026-12-26 情绪判定扫查登记

新唯一权威 `src/common/emotion_value.py`：情绪证据份额
（六情绪+neutral 稳定形状，中性质量沿 sentiment_value
的 NEUTRAL_MASS，无证据中性置信 0.5）、中文情绪词与
emoji 情绪证据（中文否定紧贴词首为缺席、绝不造对立
情绪，`非常` 是强化不是否定；同一 emoji 重复封顶 3 次）、
机主主体判定（strip+casefold 规范化）。英文词典表仍归
插件，否定奇偶/作用域仍归 sentiment_value，情绪分诊
优先带/队列序仍归 TS core，Python 只探针。

## 真缺陷与修复
1. 单个弱情绪词置信 1.0：`fun`→joy 1.0，份额只在命中
   间归一、无中性质量；且 emotions 字典形状随结果变
   （中性时只有 neutral、命中时六情绪无 neutral）。
   现份额对中性质量判定，字典恒为六情绪+neutral 且
   和为 1，强证据置信高于弱证据。
2. 弱化语在情绪路径被丢弃：`slightly angry` 与
   `angry` 同分（情感路径有弱化、情绪路径传空表）。
   现两路同走 lexicon_multiplier 弱化表。
3. 中文情绪词与 emoji 零证据：`我很开心`/`😡` 判中性。
   现中文最长优先不重叠扫描（`不开心`/`没有生气`/
   `别难过` 否定为缺席，`非常生气` 正常计怒）+ emoji
   表（重复封顶），与英文证据同池判定。
4. 情绪分诊机主画像拒绝可绕过：subject_kind 大小写/
   空白变体（`Owner`/` owner `/`HUGHES`）不命中精确
   匹配，机主消息进分诊队列。现规范化判定同拒。
5. 分诊重复 message id 双入队：同一 id 两条不同分数
   各占一队位、人工处理两次。现重复 id 拒绝。

## 已查安全未重做
情绪否定造对立、双表词分摊（sentiment_value）；插件
输入/批量界（dictionary_value）；分诊 sentiment_score
有限值+区间门、优先带 -0.6/0 与队列稳定序、auto_replied
恒 False（TS core）；Bot mood 字段网关 cap+清洗
（workbench 面，内部 store str() 化属档案字段面非情绪
判定）；吉祥物状态是工作状态非情绪判定；语音情感无
许可干净成品、观察口径不变（recommend_intent 登记）。

## 登记残留
- 英文情绪词形变体（happiness/angrily/sadly）未入表，
  扩表属产品内容；中文表为常用词小表，同理。
- 大写/感叹强调、反讽未判定（tokenizer casefold 丢
  大写信息），无命中如实低置信口径不变。
- 同词重复英文证据不衰减（重复即强调，中性质量已
  封顶置信 <1）；衰减须样本证据。
- subject_kind 缺失仍按客户分诊（既有口径，网关面
  messages 为自由 dict）；枚举化属 API 契约批。

验证：新测先红 5 failed 后绿 5 passed；回归
sentiment+dictionary+emotion 21 passed（amazing 平局
置信按新份额口径配套改 0.375）；`--noconftest` 主机
高载如实标注，终态以 CI 为准。
