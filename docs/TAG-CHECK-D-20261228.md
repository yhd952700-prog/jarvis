# TAG-CHECK-D 2026-12-28

标记核查续批 d。判定仍归唯一权威 `src/common/tag_value.py`
（非 ASCII 分隔委托 grant、标注 PII 委托 redaction、joined-secret
委托 retention、leet 敏感委托 privacy 明文字段，不另立副本）；
裸邮箱在 catalog registry 尾判豁免 split-secret（label-check-h 定版）。

真缺陷与修复：
1. 包裹/尾变体第二身份：`[alice]`/`«alice»`/`(alice)`/`alice•`/
   `alice。`/`bot:alice。` 与裸名并存。现整 token 包裹/尾变体拒绝；
   `[draft] report` 短语标签保留。
2. 非 ASCII 命名空间与同义词词干：`human密alice`/`role😀alice`/
   `bot:human密alice`、`subject:`/`login:`/`chief:`/`guest:`/
   `viewer:`/`assistant:`/`session:` 照作归属标签。现拒绝；
   `bot:alice`/`human:alice`/`read:docs`/`llama3:8b` 保留。
3. 裸邮箱被拒：`alice@example.com` 被 split-secret 读凭据。现保留。
4. 标注 PII / 同义词 secret 值标签：`身份证号-<号码>`/`取件码-<码>`/
   `magic_link-<值>`/`invite_code-<值>`、leet `passw0rd`/`s3cret`/
   `t0ken` 照骑。现拒绝；裸主题标签 `magic_link`/`token_count` 保留。
5. 垃圾前缀藏真标签：20000 条注入/空/None 行吃光扫描帽。现廉价行
   不吃判定预算，总迭代仍有界。

验证：守卫 `tests/test_tag_check_d_20261228.py` 先红 4 后绿 5；
窄回归 tag b/c/d+guard+label g/h 23 passed，catalog-i/ci38/
knowledge-l/model-k/publish-b 31 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在树内未跑如实；
tests 零删除。存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
