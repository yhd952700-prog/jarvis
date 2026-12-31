# PATROL sqlparse 真装真跑 2026-12-29（线6巡逻接管49）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：sqlparse 0.6.1，BSD-3-Clause（隔离 target wheel 内
  LICENSE 原文已读，Copyright (c) 2016, Andi Albrecht）。此前零
  直接依赖、src 零 sqlparse、无 SQL 文本拆分/分类权威；执行 SQL
  仍 sqlite3（sqlite_store），不双权威。本轮弃选 semver（已有
  TS 判定权威）、phonenumbers（已有 phonenumberslite 权威）。
- 单出口 `src/common/sql_summary.py`：SQL 摘要（statement_count/
  types/token_count/comment_count/string_literal_count），
  fail-closed（非 str、空/纯注释/纯标点、>1MiB 全回 None 不抛）；
  字面量与标识符值永不导出，UNKNOWN 如实不猜（PRAGMA 等）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注）；盲抽 seed20261229 随机 50 组与库直出一致（注释无换行
  吞后续语句为 SQL 语义，摘要如实回 None）；ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
