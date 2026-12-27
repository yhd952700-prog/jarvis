# CONTENT-CHECK 2026-12-27

内容残留面：内容巡检台账数据面 `src/tasks/content_patrol.py`
行/字段解析、JSON/CSV/XLSX 适配器、报告组装与运行记录。
双引擎 content-patrol 契约（patrol-check）未重做，TS 判定
核心不动。

探针实证真缺陷：容器 item/title/status `str()` repr（含
secret）进条目/报告/聊天、容器 status 含 done 假完成；
inf/NaN 计数崩 `int()`、容器计数从 repr 刮数字、负数/天文
计数照收；dict/None/int 行崩快照、裸串 notes 逐字拆、垃圾
declared/source 照收；JSON entries 错形读假空台账（报平安）；
垃圾文件路径 TypeError 崩；XLSX 共享索引 -1 回绕末串、巨列
引用无界分配卡死；天文 stall-days env 照收；容器 unreadable
reason repr 回吐报告；运行记录异常原文回吐、容器 notify
结果读已投递。

修复：唯一权威 `src/common/content_value.py`（委托
failure_value），台账面全面委托 fail-closed：有界真文本、
有界非负计数、真日期、真映射行、错形 JSON 报读不到、
XLSX 索引/列上限、阈值/时区判定、reason 中性、delivered
只认真 True、error 只留类型名。

验证：守卫 `tests/test_content_check_20261227.py` 先红 8
后绿 8；回归 patrol 守卫+本守卫 15 passed（--noconftest
高载标注，终态以 CI 为准）；台账原测试收集红为稀疏树缺
local_scheduler 既有环境（stash 前后同红）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真台账、Windows 真机。
