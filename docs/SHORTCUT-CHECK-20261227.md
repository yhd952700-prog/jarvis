# SHORTCUT-CHECK 20261227 快捷方式核查

范围：桌面快捷方式残留面（desktop_shortcut 路径/runner
判定/PowerShell 脚本）；图标字节判定（icon-check-b）、
键盘快捷键界面面（workbench-ui 单例）未重做，探针先实证。

## 真缺陷与修复
判定唯一权威 `src/common/shortcut_value.py`：
1. 垃圾 app_root/desktop 崩 Path 拼接（违「永不抛异常」），
   str 桌面也崩、桌面是文件照样拼路径。现只认有界真路径，
   垃圾 skipped、桌面非目录 skipped。
2. runner 垃圾 stdout / None,None 盖在旧 .lnk 上读假
   updated 成功；容器 stdout 崩、容器/原文 error（含
   secret）骑 reason 与日志。现只认 saved/foreign 真判定，
   其余 failed 中性标签，异常只留类型名。
3. 无图标时脚本不清除旧 IconLocation（坏图标引用残留），
   旧 Arguments 也不清。现 else 清空图标、Arguments 清空。

## 验证
守卫 tests/test_shortcut_check_20261227.py 先红 3 后绿
3 passed；回归 shortcut/icon 9 passed / 2 红为稀疏树缺
sidecar 既有环境（--noconftest 高载标注，终态 CI 为准）；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。

未验：CI 终态、全量 conftest、Windows 真机 .lnk、
常驻旧树。
