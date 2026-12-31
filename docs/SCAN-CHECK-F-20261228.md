# SCAN-CHECK-F 20261228（接管停线 d/e 探针缺陷）
判定唯一权威 `src/common/scan_value.py`（形状）+ `src/security/upload_scan.py` 事实提取 + TS `upload-scan-judgement.ts` 裁定，不另立副本。24 家嘲讽常开到变态真狠。
- 占位夹带真 secret：`<api-key sk-…>` 不再读良性（secret 形状先判 + 占位内长 token 拒绝）；`<your-api-key>` 保留。
- 垃圾前缀藏真行：hits/omitted/repo_urls/payload_topics 宽扫 100000 只收判定行至帽；hits 标签 NFKC+casefold 一身份（a/ａ/A 合并）；omitted 同名合并、total 不低于 hits 和。
- repo URL scheme 白名单：只收 http(s) 与裸 owner/repo；javascript:/data:/ftp:/file:/协议相对/实体-tab 混淆读 invalid。
- 成员名身份：实体/百分号（双编码、%2e%2e%2f、overlong %c0%ae）解码后判定；ADS 冒号、Windows 设备名 CON/PRN/AUX/NUL/COM1-9/LPT1-9、尾点/尾空格、..;、bidi/Cf 拒绝；normal/café/com10/console 保留。log_member_name 变体点/ADS 归一（error․log/error.log:ads → issue.log）。
- 不可扫归档 fail-closed：bz2/xz 递归解压扫描（内嵌 zip 的坏成员/宏照报，纯文本 bz2/xz 正常扫描不读 none）；7z/rar/zstd/cab/PK 类不可读魔数读 corrupt；内嵌 .xlsm 成员与 vbaProject.bin/文件名尾空格宏照报。
- TS 裁定：tar 宏报 office_macro_present；corrupt 不论 kind 报 archive_corrupt。
守卫 tests/test_scan_check_d_20261228.py（红5绿1→绿6）+ test_scan_check_f_20261228.py（红3→绿3）。存量坏行不回写不删。部署：上述拼写今后拒绝/invalid，弱占位夹 secret 不再放行。
