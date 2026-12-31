# pytimeparse2 真装真跑登记 2026-12-29（线6唯一审计改正版）

认账三问：1 成熟代码直接用——pytimeparse2 1.7.1 MIT（wheel 内
pytimeparse2.py 头部 MIT LICENSE 原文实读，Copyright (c) 2021
Sergey Klyuykov），未改上游 wheel，没自研时长文本解析。
2 真接通证据——隔离 venv 真装真跑：1h30m=5400、2 days=172800、
90min=5400、1:30:00=5400、garbage=None、-5m 上游给 -300 出口拒负；
单出口 src/common/duration_parse.py，pyproject 直接依赖
pytimeparse2>=1.7.1，NOTICE.md 在册。锁/requirements/SBOM 再生归
合并协调员（本批未再生，如实标）。
3 判定冒充——否，本批零判定；真接通层=库层，日常入口（提醒/
排程输入）未接如实标。数值边界判定仍归 duration_value，不双权威。

守卫 tests/test_pytimeparse_realrun_guard.py 先红（collection
error）后绿，--noconftest 标注，终态以 CI 为准。未验：CI 终态、
全量 conftest、Windows 真机、Hughes 目检、日常入口接线。
贸易只是其中要干的活，不单列核心。
