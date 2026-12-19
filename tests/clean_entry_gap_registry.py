"""清理版入口功能缺口登记（2026-12-18 全量回归 108 红分诊）。

断言不删不降：缺口登记为 strict xfail，功能重接后 XPASS(strict)
会逼删登记行。

2026-12-19 治理分片（governance/xfail-legacy-20261219）核销
F-02 登记的 A 组 19 项 + B 组 5 项，登记清空：
A 组：旧 fork 功能已在 ui2-clean 源 index 内嵌 adapter 重接
（observeBot/files-download、幂等键/confirmBotDraft、跨刷新
pending、?api 回环硬化、?live=0 正式版门控、avatar 00、
waitingTasks、pages35 接线、testConnection、push 映射等），
等强断言全过。
B 组：5 项均为真缺口（顶栏员工资料入口、电脑区未连接文案、
草稿原型文案、连Notion 标签、推送原型标签），已在页面修回，
断言未删未降。
此后新缺口仍按此机制登记，禁止删断言蒙混。
"""

CLEAN_ENTRY_GAP_NODEIDS = frozenset()
