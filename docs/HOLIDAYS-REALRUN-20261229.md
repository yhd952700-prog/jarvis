# holidays 真装真跑登记 2026-12-29（线6唯一审计改正版）
认账三问：判定不算完成；能用开源就直接用；做不到停产不交判定。
对象：holidays 0.111，MIT（wheel LICENSE 原文实读，Vacanza Team and
individual contributors），未改上游 wheel 直接集成。依赖
python-dateutil>=2.9.0.post0 已在树内（树内钉 <3.0.0 兼容）。
tabulate 因 rich text_table 已是唯一权威弃选，防第二权威。
单出口：src/common/holiday_calendar.py（holiday_name/holidays_in_year，
垃圾/未知国家读 None fail-closed）。pyproject 直接依赖
holidays>=0.111，NOTICE 在册，锁/requirements/SBOM 再生归合并协调员。
真跑证据：隔离 venv 真装真跑 CN 2026-02-17 春节、2026-01-01 元旦、
HK 一月一日、US Independence Day；盲抽 MY Hari Kebangsaan、
SG National Day、cn 小写国庆节、CN 2026 共 22 条、垃圾全 None。
守卫先红（collection error）后绿 3 passed --noconftest 标注。
未验：CI 终态/全量 conftest/Windows 真机/Hughes 目检/日常入口接线/
锁 SBOM 再生。真接通层=库层，日常入口未接如实标，不算老四条还账。
