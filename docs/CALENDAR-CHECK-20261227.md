# CALENDAR-CHECK 2026-12-27

范围：本机日历残留形状面（store 入参/存量行/账号集/提醒窗、
.ics/CalDAV 入口、网关 CalDAV 错误回吐）。前批 uid upsert/
全天/空白倒置、写闸、UTC 窗口排序未重做，探针先实证。

真缺陷：裸串 account_ids 逐字拆（"ab" 拆成两账号）、容器账号
元素/标题/地点/账号/id sqlite 绑定崩、标题无界照收、date
start 崩、get/delete 容器 id 崩、due 垃圾分钟崩/负数/天文
溢出、list 垃圾窗口崩、一坏存量行（坏 start）毒化整表、
import 容器 data/source 崩、CalDAV 异常原文（含连接信息）
回吐网关 502、容器 account_id 经 str() 进 IPC 信封。

修复：新唯一权威 src/common/calendar_value.py（有界文本/
账号集裸串一个 principal 垃圾丢弃 fail-closed/datetime-or-date/
due 分钟钳 [1,1440]/路径判定）；store 全字段写前判定中性
ValueError 不回吐，存量坏行跳过、坏 end 读 None 不回写不删，
import 一坏行跳过不毒化整批，网关 CalDAV 502 不回吐原文。

验证：守卫先红 6 后绿 6；回归 calendar 全套 25 passed
2 skipped（icalendar 未装，--noconftest 高载标注，终态 CI）；
ruff F,E9 净。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
icalendar 在场导入、真 CalDAV 服务。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）。
