# DICTIONARY-CHECK 2026-12-26 词典残留核查登记

范围：词典残留面 `src/common/dictionary_value.py` 直接入口。
dictionary-sweep（短语查找/覆盖置信/中文分段/否定句界/
多词弱化/整词关键词）与 translate-check（词典表形状）已
覆盖面未重做，探针先实证。

## 真缺陷与修复（判定仍归 dictionary_value 唯一权威）
1. 直接入口垃圾全崩：`lexicon_tokens(None/list)`、
   `lexicon_multiplier` 容器词/垃圾表、
   `dictionary_keyword_in_text(kw, None)` AttributeError/
   TypeError。现垃圾读空/中性 1.0/False。
2. 代理字符照行：词典文本/键/分词/关键词/joiner 带
   surrogate 照收照出。现一律拒绝或回落空格 joiner。
3. 批量条目未判定：`[123, None]` 照过批量门、逐条才崩。
   现批量内每条同走词典文本判定。
4. 无界：normalize 键、词典翻译文本/表条数/值/joiner
   全无上限（百万字值、十万字 joiner 照出）。现有界
   （文本 5000、表 10000、键 500、值 5000、joiner 16）。
5. 空白值冒充译文：`{"hello": "   "}` 回空白置信 0.9。
   现空白值跳过、零覆盖诚实拒绝。
6. 重复规范化键静默覆盖：`Hello`/`hello!` 后值盖前值。
   现首声明胜。
7. 倍率垃圾：NaN/inf/字符串/bool/负/零倍率照回
   （NaN 毒化情感分）。现只认有限正数封顶 10，垃圾
   读中性 1.0；bool/负/越界 index 同读中性。

验证：守卫先红 7 后绿 7；回归 dictionary-sweep/
translate-check/translate-sweep 合计 28 passed，
sentiment/emotion/opinion 19 passed（solutions 稀疏
补齐后；`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）；词典表
扩表属产品内容不造词。如实未验：CI 终态、全量
conftest、常驻旧树、真账号词典。
