# DICTIONARY-CHECK-B 2026-12-28 词典残留核查续批登记

范围：词典残留新形状 `src/common/dictionary_value.py`。
20261226 首批（垃圾入口/代理字符/批量判定/无界/空白值/
重复键首胜/倍率垃圾）已判定面未重做，探针只临时目录
先实证全中。24 家嘲讽按 Hughes 令常开到变态真狠，
本批还账点：secret/影子骑译文、全角键第二身份、
全角词分词消失、否定跨分号。

## 真缺陷与修复（判定仍归 dictionary_value 唯一权威，
影子/拆分 secret 委托 org 权威、影子折叠委托
principal 权威，不另立副本）
1. 影子/secret/控制文本照骑：PUA/bidi/行首组合标记/
   NUL 文本、secret 与拆分 secret 值、未知词原样保留
   的 secret、secret joiner 全照出。现文本/批量/值
   拒绝、joiner 回落空格；café/中文/emoji 保留。
2. 全角键第二身份：`ｈｅｌｌｏ` 与 `hello` 并存且
   查不到裸键。现 NFKC 折叠为一键、首声明胜；混排
   同形异义/格式字符键读空不作第二条；`sí`/`si`
   重音区别保留。
3. 分词丢词/截词：全角 `ｇｏｏｄ` 分词消失、`café`
   截成 `caf`、`don’t` 拆两半、否定跨分号/冒号/
   换行。现全角折叠、重音词整词、弯撇号连缩写、
   分号/冒号/换行同句界。
4. evil 容器崩：evil list 子类崩批量/倍率判定。
   现容器/index/倍率值 exact 类型，巨 int 不进
   float()，垃圾读空/中性。
5. 倍率拼写漏认：`Very` 词、`ｖｅｒｙ` 表键、
   `kind  of` 双空格表键全读中性。现词与表键同走
   键规范化判定、首声明胜、表有界。
6. 关键词漏认：NBSP/全角文本查不到关键词。现文本
   同折叠、Unicode 字母数字边界（`xcafé`/`caféx`
   不误中）。

验证：守卫 `tests/test_dictionary_check_b_20261228.py`
先红 6 后绿 6；窄回归 dictionary 首批/b/sweep +
translate 首批/c/e/sweep + sentiment sweep
56 passed / 1 基线红（稀疏树缺 solutions 模块，
`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：影子/
secret 词典文本与值今后拒绝，全角拼写今后折叠
命中。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号词典。
