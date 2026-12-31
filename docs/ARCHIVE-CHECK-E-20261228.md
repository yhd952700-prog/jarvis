# ARCHIVE-CHECK-E 20261228

范围：归档残留新形状；archive 首批/b/d、zip a/b、
restore/backup/scan 已判定面未重做，探针只临时目录先实证
全中。判定仍归唯一权威 `src/common/archive_value.py` +
`src/upgrade/archive.py` 成员形状，不另立副本。24 家嘲讽
常开到变态真狠，本批还账点：加密成员过校验解压裸崩、
marker 换同义词就骑行。

## 真缺陷与修复
1. **加密/不支持压缩成员**：flag_bits 加密位、compress_type
   99 照过校验，解压裸崩 RuntimeError/NotImplementedError
   回吐成员名，后段成员即部分安装。现校验+解压双面先判定
   （加密拒绝、压缩只认本机可解的 stored/deflate/bzip2/
   lzma、external_attr/flag_bits 有界），解压异常中性拒绝。
2. **目录成员带载荷**：目录成员 file_size>0 照被无视。
   现拒绝。
3. **marker 敏感同义词**：`authorization`/`privatekey`/
   `accesskey`/`secretkey`/`clientsecret`/`mnemonic`/
   `seedphrase`/`dsn`/复数形/`passwd2` 键照骑。现拒绝；
   `author` 保留。
4. **实体/包裹第二身份**：`&#115;rc/a.txt` 成员/pattern、
   `vers&#105;on`/`(version)`/`version,`/`.version` marker
   键与裸名并存。现拒绝；café、`100%_done.txt` 保留。
5. **版本非规范数字段**：`01.2.3`/`1.02` 前导零第二身份、
   巨数字段照收。现拒绝；`1.2.3+build`/`2026.12.28` 保留。

## 验证
守卫 `tests/test_archive_check_e_20261228.py` 先红 5 后绿
**5 passed**；窄回归 archive 首批/b/d/e+zip-b **31 passed**，
glob c/d+upgrade version/manifest **13 passed / 5 红**
（稀疏树缺 sidecar 基线，非本批）（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

## 残留
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：加密/不支持压缩成员、
实体拼写成员/marker 键、敏感同义词 marker 键、前导零版本
今后拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真升级包/账号。
