# ARCHIVE-CHECK 20261227

范围：发布包归档残留面（`src/upgrade/archive.py`
validate/extract/read_package_version + 备份恢复 zip 流）；
restore a/b/c、backup a/b/c、scan 嵌套归档、archive-sweep、
upgrade a–d 已判定面未重做，探针只临时目录先实证。
判定唯一权威 `src/common/archive_value.py`，exact 文本委托
path_value，不另立副本。

## 真缺陷与修复
1. **重复绕过**：`src/./a.txt` 与 `src/a.txt` 同文件不判重复、
   大小写重复（Windows 同文件）照收。现 `.`/空段归一后
   casefold 判重复。
2. **Windows 形状照收**：ADS `src/x.txt:evil`、保留名
   CON/nul.txt/com1、尾点/尾空格段照收；容器/None 名崩且
   原文（含 secret 形状）回吐、NUL/换行/十万字照收。现
   exact 有界判定，中性报错零回吐。
3. **裸串 roots 逐字拆**：`install_roots="src"` 拆 s/r/c，
   `s/evil.txt` 放行；NaN 字节上限关掉 zip-bomb 帽、bool/
   负数/字符串上限照收。现裸串是一个根，roots/patterns/
   caps 全判定，垃圾整包拒绝。
4. **非普通文件/越界目录**：FIFO 成员当普通文件放行、
   `data/` 目录条目越界照收。现只认普通文件（mode 0 兼容
   无 unix mode 的 zip），目录同样须在 roots 内。
5. **解压信任调用方**：`extract_zip_members` 不复判定，
   `../evil.txt` 写出根外、父目录符号链接把写入重定向到
   根外。现全表先判定再写、逐文件写时复查父目录符号
   链接、根符号链接拒绝。
6. **流无界/损坏回吐**：拷贝流不按声明大小封顶，损坏成员
   BadZipFile 回吐文件名。现流按声明 file_size 封顶
   （备份恢复 zip 流同），损坏中性拒绝。
7. **版本标记**：重复 JSON 键后者胜（`9.9-evil`）、十万字
   带换行版本照回、容器目录崩、标记无界读/符号链接跟随。
   现 1MiB 有界读、重复键/常量拒绝、版本单 token 有界
   判定、符号链接标记不读。

## 验证
守卫先红 7 后绿 **7 passed**；窄回归守卫+upgrade a/b/c/d+
installer+wcmatch 等价+restore-c+backup-c+dual file-manifest
**100 passed / 12 红**为稀疏树缺 installer 文件既有环境
（stash 对照同红）（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真升级包。
