# ARCHIVE-CHECK-B 20261227

范围：归档残留 exact/secret/无界形状；archive-check 首批
（重复/ADS/保留名/roots/caps/FIFO/解压符号链接/流封顶/
marker 重复键）、restore/backup/scan/sweep 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/archive_value.py`（label 委托 path_value
component、secret 形委托 session_value）。

## 真缺陷与修复
1. **NFC/NFD 重复绕过**：同一视觉名两种拼写在 validate 与
   member_key 是两个身份。现 relpath NFC 规范化，重复判定
   同一身份。
2. **Windows 装不上形状照收**：Zs/空格边缘段、非法字符
   `<>:\"|?*`、>255 字节段、`con .txt` 保留名别名此前过
   校验、解压中途才失败留半成品。现校验期拒绝（段内普通
   空格、合法 Unicode 名保留）。
3. **roots/patterns/caps**：规范化重复 roots/patterns 双计、
   垃圾 `allow_empty` 真值放行、cap ceiling 垃圾崩/天文
   ceiling 扩宽。现去重、exact bool、ceiling exact 有界。
4. **marker 深层形状**：200 深嵌套、90 万字字符串、secret
   键/值、`1e999` inf、巨 int、规范化重复键
   （`Version`/`version`、`version `）照收。现 plain 有界
   判定拷贝（深 8/节点 1000/字符串 4096/敏感键拒）。
5. **zip_value caps/label**：垃圾/天文 cap 崩或扩宽；
   invisible/secret/NFD/Zs label 进备份文件名。现 cap exact
   有界，label NFC + component 唯一权威判定。
6. **文件祖先冲突**：`src/a.txt` + `src/a.txt/b.txt` 过
   validate、解压中途失败。现 validate 判路径冲突；
   `is_under` evil/垃圾 roots 钩子崩，现全判定、垃圾读
   False、裸串是一个根。
7. **解压改名/重复**：relpath 与 ZipInfo 声明名不一致照写
   （内容改名绕过校验）、重复 relpath 覆写。现全表先判定：
   名须一致、重复拒绝、成员表 exact 形状。
8. **marker 失效回落**：marker 版本无效静默改信
   pyproject。现 marker 在场版本必须判定通过，否则拒绝。

## 验证
守卫 `tests/test_archive_check_b_20261227.py` 先红 7 后绿
**7 passed**；窄回归守卫+archive 首批+zip+glob-b+path-b
**33 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

## 残留
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真升级包/账号。
