# Babel 真装真跑登记 2026-12-29（线6唯一审计改正版）

认账三问：1 成熟代码直接用——Babel 2.19.0 BSD-3-Clause（wheel 内
LICENSE 原文实读，Copyright (c) 2013-2026 by the Babel Team），
未改上游 wheel，没自研本地化格式表。markdownify 因撞 html_text
唯一权威弃选。2 真接通证据——隔离 venv 真装真跑：zh_CN 全日期
2026年12月29日星期二、en_US Tuesday, December 29, 2026、
¥1,234.50/$1,234.50/HK$1,234.50、盲抽 HKD/JPY/EUR/GBP 全对；
单出口 src/common/locale_format.py，pyproject 直接依赖
babel>=2.19.0，NOTICE.md 在册。锁/requirements/SBOM 再生归合并
协调员（本批未再生，如实标）。3 判定冒充——否，本批零判定；
真接通层=库层，日常入口（日程/账目显示）未接如实标。相对时间/
大小仍 humanize、语言货币代码判定仍 locale_value、金额边界仍
money_amount，不双权威。

守卫 tests/test_babel_realrun_guard.py 先红（collection error）
后绿 3 passed，--noconftest 标注，终态以 CI 为准。未验：CI
终态、全量 conftest、Windows 真机、Hughes 目检、日常入口接线。
贸易只是其中要干的活，不单列核心。
