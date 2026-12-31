# ARCHIVE-CHECK-D 20261228

范围：归档残留编码/拆分 secret/影子形状；archive 首批/b
（重复/ADS/保留名/roots/caps/FIFO/解压符号链接/流封顶/
NFC/Zs/祖先冲突/marker 深层）、zip a/b、restore/backup/scan
已判定面未重做，c/c2 两次拦停未做本批续做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/archive_value.py`，
编码/拆分 secret 委托 grant 权威，secret 形委托 session，
不另立副本。24 家嘲讽常开到变态真狠，本批还账点：归档成员
换个编码拼写就是第二个、secret 换分隔符就进安装树。

## 真缺陷与修复
1. **百分号编码第二身份**：`%73rc/a.txt`、`src/%2e%2e/evil`、
   `a%2fb`、编码 roots/patterns/label/marker 键 `vers%69on`
   与裸名并存。现拒绝；裸 `%` 文件名、café/中文保留。
2. **拆分 secret/secret 版本**：`src/s.k-<token>.txt`、拆分
   secret pattern/marker 值照骑，secret 形版本照回，
   `1.`/`1..0`/`1.0-` 垃圾版本照收。现拒绝，版本须规范
   分段形状；`1.2.3+build` 保留。
3. **Windows 设备别名/影子段**：`CONIN$`/`CONOUT$`/`CLOCK$`、
   PUA 段、行首组合标记段照收。现拒绝；`console.txt` 保留。
4. **marker 敏感同义词**：`jwt`/`csrf`/`signature`/`pass_word`/
   `pass-word` 键照骑。现拒绝；`author` 保留。
5. **marker 在场不可读回落**：marker 是符号链接/目录时静默
   改信 pyproject。现 marker 在场必须判定通过，否则拒绝；
   marker 缺席 pyproject 照常。
6. **解压无帽/目录成员**：`extract_zip_members` 无条目/总量
   帽、目录成员当文件写、evil external_attr 未判定。现
   条目/声明总量封顶（校验默认同帽）、目录/非普通成员
   拒绝、全表先判定再写。

## 验证
守卫 `tests/test_archive_check_d_20261228.py` 先红 6 后绿
**6 passed**；窄回归 archive 首批/b/d+zip a/b+glob c/d
**44 passed**，upgrade 守卫批 **34 passed**（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本
不在树内未跑如实；tests 零删除。

## 残留
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：编码/拆分 secret 成员
与 marker、设备别名今后拒绝，marker 在场不可读不再回落。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真升级包/账号。
