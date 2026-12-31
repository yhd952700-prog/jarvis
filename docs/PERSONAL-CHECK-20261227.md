# PERSONAL-CHECK 20261227

范围：个人画像残留影子/隐形/一致性；context a–e 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/context_value.py`（影子折叠委托 `principal_names.shadow_fold_text`，secret 形委托 `session_value`），画像面在 `src/ai/personal_context.py`。

## 真缺陷与修复
1. 保留身份照存：`role:`/`principal:`/`human:`/`global_legacy`/`__unassigned__`（含全角影子）照作 key/who/display name。现 identity 面判定拒绝；描述面 item/relation 提及保留词仍保留。
2. joiner/填充影子：尾缀 ZWJ/ZWNJ 与 Mongolian VS 后缀是第二 principal/text 身份。现 joiner 只许在字母/符号之间（Persian ZWNJ、emoji ZWJ 保留），填充集补 Mongolian VS。
3. 分隔拆分 secret：`s-k-<token>` 照作 key。现前缀内分隔同判拒绝。
4. 冒号跨主体删除：principal `alice:bob` 旁 `alice` 的 clear 前缀删掉前者 kernel 副本。现 kernel key 段引用编码（普通 id 历史拼写不变），精确删兼试历史拼写；clear 只删编码前缀。
5. 存量影子行：全角 key/kind/status/id 行不可见、不可批、不可删；规范重复 facts/relationships 后者胜、lists 重复并 suggest 重复。现按主体有界扫描规范匹配、首行胜、列表去重，影子行可读可批可删。
6. 垃圾前缀遮蔽：1000+ 垃圾行遮住其后真实条目（LIMIT 1000）。现扫描越过廉价垃圾（有界 100000），输出上限 1000 不变。
7. 一致性：source 垃圾照作来源（现词表 explicit/inferred/assistant/confirmed，影子拼写读真值、垃圾落默认）；summarize(max_items=0) 空标题（现无空段、已有画像读空串）；兆字节空格填充 item 无界 strip 照收（现原始长度先判）；stats 计垃圾/重复行（现只计判定有效的规范条目，有界扫描）。

## 验证
- 守卫 `tests/test_personal_check_20261227.py` 先红 6 后绿 6 passed。
- 窄回归 personal + context a–e **59 passed / 3 红**为 AUDIT_DB_PATH noconftest 环境；设临时 AUDIT_DB_PATH 后该 3 例所在类 6 passed（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；历史 kernel 副本在冒号/空格 principal 下 clear 只清编码前缀，单条精确删兼清历史拼写。部署注意：保留名 key/who/display 今后拒绝，source 只收词表。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
