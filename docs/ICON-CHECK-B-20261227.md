# ICON-CHECK-B 20261227 图标核查续批

范围：纯 Python 图标残留面（桌面快捷方式图标选择）。
首批打包拒绝出包/必备清单十件、托盘与窗口 TS 判定
（tray.icons / window.icon）未重做，界面 maskable/
favicon 残留仍待 workbench-ui 单例负责人。

## 真缺陷与修复
`desktop_shortcut.icon_path` 只查 `is_file()`：截断/
损坏的 xiaotie.ico（拷贝中断、坏升级）照样被选中，
桌面快捷方式指向坏图标，不退回品牌 ICO；两件都坏
也照样给坏路径。现判定唯一权威
`src/common/icon_value.py`（ICO 容器形状：reserved/
type/帧数/帧偏移有界，文件有界读取），损坏小铁退回
品牌、都坏返回 None 建无图标快捷方式（不留坏引用）。

## 验证
守卫 tests/test_icon_check_b_20261227.py 先红
（icon_value 不存在）后绿 3 passed；回归
test_tray_zero_account 15 passed / 2 failed，2 红为
稀疏树缺 sidecar/ 的既有环境面（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

未验：CI 终态、全量 conftest、Windows 真机快捷方式、
常驻旧树。
