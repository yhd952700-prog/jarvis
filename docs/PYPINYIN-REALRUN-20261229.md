# pypinyin 真装真跑登记 2026-12-29（线6唯一审计改正版 r）

认账三问：1成熟代码能否直接用？能——pypinyin 0.56.0 MIT（wheel 内
licenses/LICENSE.txt 原文实读，Copyright (c) 2016 mozillazg, 闲耘），
未改上游 wheel 直接用，没自研汉字拼音表；仓内此前零命中，
cachetools 等已有权威弃选防第二权威。2真接通证据？隔离 venv 真装
真跑：贾维斯工作台→jia wei si gong zuo tai、重庆银行→chong qing
yin hang（多音字）、中文带调 zhōng wén、首字母 jwsgzt；单出口
src/common/pinyin_convert.py（to_pinyin/pinyin_initials，垃圾读
None），守卫先红 collection error 后绿 3 passed --noconftest 标注。
3判定冒充？否，本批零判定。真接通层=库层，日常入口（搜索/排序）
未接如实标，不算老四条还账。

登记：pyproject 直接依赖 pypinyin>=0.56.0，NOTICE.md 在册；
锁/requirements/SBOM 再生归合并协调员。未验：CI 终态、全量
conftest、Windows 真机、Hughes 目检、日常入口接线、锁/SBOM 再生。
贸易只是其中要干的活，不单列核心。
