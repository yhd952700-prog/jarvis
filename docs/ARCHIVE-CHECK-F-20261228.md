# ARCHIVE-CHECK-F 20261228

范围：归档残留新形状；archive 首批/b/d/e、zip a/b、
restore/backup/scan 已判定面未重做，探针只临时目录先实证
全中。判定仍归唯一权威 `src/common/archive_value.py`
（变体委托 catalog、覆盖线委托 principal、敏感键委托
privacy、PII 委托 redaction，不另立副本）。24 家嘲讽
常开到变态真狠，本批还账点：变体/包裹成员第二身份、
同义词/leet 敏感键照骑 marker。

## 真缺陷与修复
1. **变体/包裹/覆盖线成员第二身份**：`alice•bob.txt`/
   `[alice].txt`/`«alice».txt`/组合覆盖线/`human•alice.txt`/
   `src/[a].txt`/`src/a•.txt` 照作归档成员与裸名并存，
   pattern 同。现拒绝；alice.txt/mary-ann/café/alice.bob
   保留。
2. **同义词/leet 敏感 marker 键照骑**：`magic_link`/
   `invite_code`/`reset_code`/`verification_code`/
   `p@ssword`/`passw0rd`/`s3cret`/`t0ken` 照骑，
   `token_count` 反被误拒。现委托 privacy 明文字段判定
   拒绝前者、保留 token_count/author/country_code。
3. **leet 影子重复 marker 键**：`4uthor` 旁 `author`、
   `v3rsion` 旁 `version` 双存第二身份。现一身份拒绝。
4. **标注 PII 成员名照骑**：`src/身份证号-<号码>.txt`
   分隔符藏住标签照骑。现分隔折叠副本委托 PII 权威拒绝；
   notes.txt 保留。

## 验证
守卫 `tests/test_archive_check_f_20261228.py` 先红 5 后绿
**5 passed**；窄回归 archive 首批/b/d/e/f+zip-b
**29 passed**，glob-d **12 passed**（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

## 残留
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：变体/包裹/覆盖线
成员与 pattern、同义词/leet 敏感 marker 键、leet 影子
重复键、标注 PII 成员名今后拒绝，token_count 保留。
如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真升级包/账号。
