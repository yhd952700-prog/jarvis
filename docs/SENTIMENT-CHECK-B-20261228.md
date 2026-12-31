# SENTIMENT-CHECK-B 2026-12-28 情感核查续批登记

范围：情感残留新形状；sentiment-sweep 20261226、emotion-sweep、
dictionary-check-b 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/sentiment_value.py`
（evidence_or_zero / fold_identity / shadow_stripped_text），
emotion_value 与 opinion_monitor 委托它，不另立副本。
24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠；本批还账点：
inf 证据造 NaN 置信、影子拼写第二身份、否定泄漏过逗号、
barely bad 读正面、中文否定被不可见字形绕过。

## 真缺陷与修复
1. 垃圾证据：inf 造 NaN confidence/scores/compound，巨 int 崩
   float()，evil float 钩子骑行，str/bool 照收，负情绪权重照骑。
   现 exact 有界有限判定，垃圾读零证据。
2. 影子第二身份：全角/大小写情绪键读无证据，全角词/表键查不到，
   全角极性/否定表拼写不命中，词同在正负两表静默读正面，全角/
   同形异义/不可见 owner 绕过分诊拒绝。现影子折叠归一，双表词
   两边都不计，owner 折叠后拒绝。
3. 否定泄漏过逗号：`not good, great` 中 great 被否定。现逗号
   分句标记截断否定域（lexicon_tokens 保留 ","）。
4. barely/hardly/scarcely 双计：既否定又弱化，`barely bad` 读
   正面。现只作弱化词（修饰词排除同 sweep 规则）。
5. 方面分句：though 转折与无空格句界（`;`/`.`）不分句，两方面
   都读中性。现分句，小数不误分。
6. 中文否定影子绕过：不+ZWSP/PUA/全角空格+开心/满意读正面；
   中文情绪词重复无帽（开心x100 证据 300 饱和）。现判定扫描剥
   不可见/PUA、Zs 归空格，重复封顶 3 次同 emoji。

验证：守卫 tests/test_sentiment_check_b_20261228.py 先红 6 后绿
6 passed；窄回归 sentiment/emotion/dictionary/opinion/mood
48 passed / 1 基线红（稀疏树缺 solutions 模块，--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：垃圾证据读零、影子拼写折叠命中、
逗号后不再被前文否定、barely 类只弱化不翻转。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号。
