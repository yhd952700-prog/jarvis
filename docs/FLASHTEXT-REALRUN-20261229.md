# flashtext 真装真跑登记（2026-12-29 线6巡逻改正版 q）

认账三问：①成熟代码能否直接用？能——flashtext 2.7 MIT（wheel 内
licenses/LICENSE 原文实读，Copyright (c) 2017 Vikash Singh），未改
上游 wheel 直接用，没自研子串循环/正则交替。首选 jieba 隔离构建
因 /tmp 空间不足失败，如实换 flashtext，不硬撑。platformdirs/
barcode/psutil/more-itertools 仓内已有权威弃选，防第二权威。
②真接通证据？隔离 venv 真装真跑：中文关键词+英文别名抽取
['JARVIS','工作台','NYC','JARVIS']、替换「产品名和产品名」、
大小写不敏感、盲抽 seed20261229 随机三词全中；单出口
src/common/keyword_extract.py（extract_keywords/replace_keywords，
垃圾/空关键词集读 None），守卫先红（ModuleNotFound）后绿 3 passed
（--noconftest 标注，终态以 CI 为准）。
③判定冒充？否，本批零判定。真接通层=库层，日常入口未接如实标。

登记：pyproject 直接依赖 flashtext>=2.7，NOTICE.md 在册；
锁/requirements/SBOM 再生归合并协调员（如实标未在本批再生）。
未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、日常入口接线。
贸易只是其中要干的活，不单列核心。
