# BOOT-CHECK 20261227 — 开机自启面核查

startup-check（桌面启动门/profile//v1/startup）、observe-check
（boot_report）、journal-check（bootstrap.log）已覆盖面未重做。
本线探针实证开机自启残留面 `src/desktop/autostart.py`
（HKCU Run 登记/读取/关闭/按安装根批量清理），新唯一权威
`src/common/boot_value.py`。

## 真缺陷与修复
1. **宽根/兄弟前缀误删别家自启**：`_delete_values_pointing_to`
   裸子串匹配，root=`\`/`C:`/`C:\` 删光所有含反斜杠的 Run 值，
   root=`C:\Jarvis` 连 `C:\JarvisEvil` 一起删，相对根 `Jarvis`
   也匹配。现判定绝对根（宽根/相对/单组件拒绝、删零）+
   路径边界匹配，兄弟前缀不删。
2. **旧标志假阳性/崩**：`open_browser_enabled` 容器/bytes/int
   崩或读真，路径里 `--open-browser.exe`、长标志
   `--open-browser-evil` 子串读真。现只认有界文本里整词标志。
3. **垃圾根崩/假回落**：`build_command` 容器/int/bool 根裸崩，
   空串静默回落仓库根（登记到错误目录）。现垃圾根中性拒绝，
   只有 `None` 用默认根。
4. **垃圾值名骑行**：`read`/`disable` 容器值名（含 secret）
   原样进结果。现判定有界文本，垃圾读未启用、零删除、不骑行。
5. **注册表垃圾命令假启用**：非文本命令（REG_BINARY bytes /
   REG_MULTI_SZ list）此前读 enabled 且标志检查崩；读取错误
   异常原文骑行。现垃圾命令读未启用+中性错误码，异常只留类型名。
6. **批量清理垃圾行**：容器值名被删且骑行 removed 列表。
   现垃圾行跳过，只删判定名+判定命令指向根的行。

## 验证
守卫先红 6 后绿 **6 passed**；回归 autostart/boot 子集
**11 passed 2 skipped**（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏注册项只读面清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机
HKCU 登记/卸载清理。
