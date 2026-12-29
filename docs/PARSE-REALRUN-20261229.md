# parse 真装真跑登记 2026-12-29（线6唯一审计改正版）

认账三问：①成熟代码能否直接用？能——parse MIT，未改上游 wheel 直接用，没自研正则抽字段。②真接通证据？隔离 venv 真装 1.22.4 真跑（见下），单出口 `src/common/template_parse.py`（extract_fields/extract_positional，垃圾/无匹配读 None）。③判定冒充？否，本批零判定；真接通层=库层，日常入口未接如实标。

- 许可证：wheel 内 LICENSE 原文实读 MIT，Copyright (c) 2012-2019 Richard Jones；METADATA License-Expression: MIT。零依赖。
- 真跑：`订单 {id:d} 金额 {amt:f} 元` 抽出 id=42、amt=1234.5；`{name} 于 {y:d}-{mo:d}-{d:d}` 抽出贾维斯/2026/12/29；位置字段 hello world；无关文本读 None。
- 方向核对：parse_value 只判形状、duration_parse 只管时长、date_parse 只管日期，均不做模板反向抽取，非第二权威。
- 声明：pyproject 直接依赖 `parse>=1.22.4`，NOTICE.md 在册；锁/requirements/SBOM 再生归合并协调员（如实标未在本批再生）。
- 守卫：tests/test_parse_realrun_guard.py 先红（collection error）后绿 3 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、日常入口接线（日志/文本抽字段入口还没接这个出口）、锁/SBOM 再生。
- 承诺：日常入口随真后端切换复核，估计 2026-12-31 至 2027-01-02 挂墙，本批不算老四条还账。贸易只是其中要干的活，不单列核心。
