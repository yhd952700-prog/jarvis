# SEARCH-CHECK-G 2026-12-27

搜索残留 exact/secret/影子/一致性形状续批 g。判定仍归唯一权威
`src/common/search_value.py`（secret 形委托 `session_value.secret_shaped_text`）。
b/c/d/e/f 已判定面未重做，探针只临时目录先实证全中。

## 真缺陷与修复
1. 影子身份分裂：NFD/NFC 与 NBSP/表意空格/多空格拼写是两个身份，
   known_principals 双行。现 `_canonical` NFC+Zs 折叠+空格收敛，
   ZWNJ/ZWJ 合法人名与 emoji 查询保留；Zl/Zp 仍拒绝。
2. 非字符/无实质：U+FDD0–FDEF、U+FFFE/FFFF（各平面）、纯组合
   标记/纯连接符照进身份/查询/display。现拒绝/读空。
3. 空格拆分 secret：`sk- <token>`/NBSP 变体绕 exact 脱敏进
   身份/标签/display。现 compact 拼写同判；主人 query 正文保留。
4. 未来 epoch：9999 年 created_at 钉死篡改行永鲜置顶。现未来
   （>now+300s）读 0，-0.0 归一 0.0。
5. evil 键钩子：hit row evil str 子类键 lookup 跑 eq 钩子崩合并。
   现 exact str 键先判。
6. 垃圾 limit 界：垃圾 default 崩 int()、天文 default/high 返回
   超 cap 页大小。现界 exact 有界判定，垃圾读常量/钳制。

## 验证
守卫 `tests/test_search_check_g_20261227.py` 先红 5 后绿 5；
窄回归 search b/c/e/f/g 20 passed / 4 红为稀疏树缺模块，
stash 基线同红（`--noconftest` 高载标注，终态以 CI 为准）；
search-d 稀疏树缺 error_types 无法收集。tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 tantivy、Windows 真机、真账号。
