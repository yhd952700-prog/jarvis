# SKILLSTORE-CHECK 20261227

技能库残留 exact/secret/无界形状核查。skill-check a/b
（记录清洗、flags、信封/verdict）与 metadata-check-b
（set/append metadata）已判定面未重做；探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/skill_value.py`
（secret 形委托 `session_value.secret_shaped_text`），
`skill_store` 只做 exact 有界事实提取与身份对账。

## 真缺陷与修复

1. **evil-eq source 过门迟崩**：任意 `__eq__` 恒真对象
   过来源检查，写文档时才崩。现 `skill_source_or_none`
   exact 规范来源，垃圾入口拒绝。
2. **evil 钩子造名/能力**：str 子类 `strip/__str__` 把
   bogus 造 `admin-cap`，list 子类 `__iter__` 造能力；
   secret 形 name/capability/content 原样骑行。现标签/正文
   exact str、原始长度先判、secret 形拒绝；读面清洗
   secret 形字段整段丢弃、exact 容器/行。
3. **无界列表事实**：20 万 capability 全量迭代进事实，
   崩 sidecar body limit 而非干净拒绝。现列表事实封顶
   10000、依赖封顶 1000，条目/依赖名版本走标签判定
   （exact、512、secret/bidi 拒绝）。
4. **身份键不一致**：存量键与 id 不符的行 list 呈现
   重复 id，`get(呈现id)` 找不到、`get(键)` 返回另一
   id、`delete(键)` 删掉 dup 行。现 list/get/变更全做
   键=id 对账，不一致行读面跳过、变更 NotFound，存量
   行不回写不删。
5. **坏行假成功/复活**：篡改行 `set_enabled` 返回
   `{id}` 假成功，`update` 把坏行改名复活。现六处变更
   共用 `_record_or_raise`，坏行/不一致行一律 NotFound。
6. **规范化同名漏检**：存量 `a  b` 与新建 `a b` 不冲突
   重复创建。现冲突与 find 均空白折叠+casefold 对账，
   只认身份对账行。

## 验证

守卫 `tests/test_skillstore_check_20261227.py` 先红 3
后绿 4 passed。窄回归守卫+skill-check+metadata-b+
skills surface/library/dual **35 passed / 21 红**，
21 红为稀疏树缺 go-engine/plugins 既有环境
（`--noconftest` 高载标注，终态以 CI 为准；metadata-b
同口径 21 红）。ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

残留：存量坏行读面跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号技能库。
