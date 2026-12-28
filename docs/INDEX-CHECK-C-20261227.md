# INDEX-CHECK-C 2026-12-27

索引残留 exact/secret/无界形状核查（index-check 20261226、index-check-b、search-check-e 已判定面不重做）。判定仍归唯一权威 `src/common/index_value.py`（secret 形委托 `session_value.secret_shaped_text`），`fulltext_search` 只做消费一致性。

## 真缺陷与修复（探针只临时目录先实证全中）

1. **secret/隐形身份骑行**：secret 形 identity/task_name/source/scope/doc_id/group_id 原样进索引与呈现，bidi（U+202E）/零宽/孤 surrogate 身份照收；巨填充 strip 无界扫描。现 `_judged_text` 原始长度先判、拒 secret 形与 Cc/Cf/Cs/Zl/Zp/CGJ/ASCII 间变体选择符（ZWJ/ZWNJ 保留）；sha256 同原始长度先判；bounded/query/fingerprint/meta 文本同判。
2. **scope 拼写分裂**：`" alice"` 与 `"alice"` 是两个隔离桶。现 scope 判定 strip 折叠（legacy `''` 保留），同一主人一个桶；派生索引目录随之重建（账本为真相）。
3. **文档标题/正文**：secret 形标题照进呈现、surrogate 正文崩编码器。现标题拒 secret/unsafe，正文保留主人 secret 形内容、拒 unsafe（换行/制表合法）。
4. **假时间戳**：`2026-99-99T99:99:99Z`、`0000-00-00` 照呈现。现 recorded_at 真日历判定。
5. **path_key 绕过**：百分编码穿越 `%2e%2e/…`、`a/b:c`（ADS）、`CON`、尾点/尾空格段照收。现全拒绝，合法相对路径不变。
6. **命中分数崩/假**：score=`10**400` 裸崩 OverflowError、负分照收。现 exact 有界非负；search 面去重 doc_id、按分降序、total 有界对账。
7. **meta 一致性**：upsert/add 后 `documents` 旧计数照呈现、add 调用方自报 documents。现增量写面清 documents（未知不编造），rebuild 仍写真计数；meta_extra 不再整表物化后截断（islice）。
8. **符号链接写穿**：预埋 symlink scope 目录/meta 文件被写穿到索引根外。现拒绝；tantivy 异常只报类型名不回吐原文。

## 验证

守卫 `tests/test_index_check_c_20261227.py` 先红 5 后绿 5；窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、真 tantivy（本机不可用时降级面）、Windows 真机、真账号。
