# send2trash 真装真跑登记（2026-12-29 巡逻改正版 p，线6唯一审计）

认账三问：1 成熟代码能否直接用？能——send2trash 2.2.0
BSD-3-Clause（wheel 内 LICENSE 原文实读，Copyright (c) 2017
Virgil Dupras），未改上游 wheel 直接用，没自研各 OS 回收站协议。
2 真接通证据？隔离 venv 真装真跑：隔离 HOME/XDG 下中文名文件
报告2026.txt 与文件夹旧文件夹真移入 Trash/files 并生成
.trashinfo；单出口 src/common/os_trash.py:send_to_trash，
守卫先红（collection error）后绿 3 passed（--noconftest 标注）。
3 判定冒充？否，本批零判定；trash_value 只判形状不真移，
非第二权威。真接通层=库层，日常入口未接如实标。

登记：pyproject 直接依赖 send2trash>=2.2.0，NOTICE.md 在册；
锁/requirements/SBOM 再生归合并协调员（如实标未在本批再生）。
未验：CI 终态、全量 conftest、Windows/macOS 真机回收站、
Hughes 目检、日常入口接线。
