# PATROL hijridate 真装真跑 2026-12-29（线6巡逻接管46）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：hijridate 2.7.0，MIT（隔离 venv wheel 内 LICENSE
  原文已读，Copyright (c) Mohammed Alshehri）。此前零直接依赖、
  src 零 hijri、无 Hijri 转换权威；假期仍 holiday_calendar
  （holidays），不双权威。
- 单出口 `src/common/hijri_calendar.py`：Hijri<->公历双向转换，
  fail-closed（非 int/bool、月/日无效、表范围 Hijri 1343-1500 /
  公历 1924-08-01..2077-11-16 外全回 None 不抛、不外推；
  结果再核范围）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注，邻居 utm 守卫不在 tools-venv 未跑如实）；盲抽
  seed20261229 随机 50 组日期与库直出一致、往返全对；
  ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
