"""清理版入口功能缺口登记（2026-12-18 全量回归 108 红分诊）。

2.0.2 入口 = ui2-clean 逐字副本（936aaa39）。以下用例钉旧
ui2-workbench 入口的内部标识/单接缝纪律，或对应功能面（插件卡、
推送 UI、设备绑定、跨设备配对、pages35 卡、botconsole 抽屉等）
尚未在清理版重接。断言不删不降：登记为 strict xfail，功能重接
后 XPASS(strict) 会逼删登记行。逐项缺口见
JOURNAL-installer-p0-20261218 全量回归节。
"""

# 第二批四组（A/B/C/D）合并后 41 项全部真实现，登记清空。
CLEAN_ENTRY_GAP_NODEIDS = frozenset()
