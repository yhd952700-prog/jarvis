# INDEX-CHECK-D 2026-12-27

索引残留 exact/secret/无界/影子/一致性形状续批 d。index-check
20261226、b、c 与 search-check-e 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威 `src/common/index_value.py`
（secret 形委托 `session_value.secret_shaped_text`）。

## 真缺陷与修复

1. **影子身份分裂**：NFD/NFC 与 NBSP/表意空格拼写的 id/scope/
   doc_id 是两个身份（同批重复 doc 双命中）。现 `_canonical`
   NFC+Zs 折叠+空白收敛，重复随之收敛。
2. **非字符/无实质身份**：U+FDD0–FDEF、U+FFFE/FFFF、纯组合
   标记、纯 ZWJ 照进身份。现拒绝；ZWNJ 合法人名与 ZWJ
   emoji 家庭保留。
3. **空格拆分 secret**：`sk- <token>`/NBSP 变体绕 exact 脱敏
   进身份/标题/查询/bounded 文本/meta。现 compact 拼写同判；
   纯空格查询读空。
4. **path_key Windows 别名**：`con .txt`、非法字符 `<>"|?*`、
   >255 字节段照过，NFD/NBSP 影子路径。现全判定拒绝/折叠，
   段内普通空格合法名保留。
5. **假时间戳/meta 不一致**：9999/0001 年与 `+99:99` 偏移的
   recorded_at 照呈现；meta 负 watermark、10^18 documents、
   天文 schema、1e308 float、大小写保留键 `Schema`/`SCOPE_ID`
   影子骑行。现真日期+年份 2000–2100+未来拒绝（300s 容差），
   meta 计数/schema/float 有界、保留键大小写不敏感、-0.0 归一。
6. **指纹无界总量**：10000 段 × 100000 字约 1GB 物化；
   -0.0/0.0 与 NFD/NFC 段指纹分裂；secret 段照进指纹字节。
   现总量封 1MB、-0.0 归一、段 NFC、secret 段拒绝。
   `validated_index_docs` 天文 max_docs 扩宽与正文总量无界，
   现 cap ≤MAX_DOCS、总量封 256M 字符。
7. **hit/path 钩子**：多 doc_id 幽灵行只判首个、1e308 score
   照收；module 冒充 pathlib 的 evil PathLike `__fspath__`
   重定向索引根；evil dict 键 eq 钩子在 doc/meta get 时运行。
   现 doc_id 恰一个、score ≤1e9、path 只认精确 pathlib 类、
   doc/meta 只认 exact str 键。

## 验证

守卫 `tests/test_index_check_d_20261227.py` 先红 6 后绿 6；
窄回归 index 首批/b/c/d + artifact-b 27 passed、search-e/f
9 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；tests 零删除。

## 残留

存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、真 tantivy、Windows 真机、真账号。
