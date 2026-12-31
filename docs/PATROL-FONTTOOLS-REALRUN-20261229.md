# PATROL fontTools 真装真跑 2026-12-29（线6巡逻接管47）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：fontTools 4.69.1，MIT（隔离 target wheel 内 LICENSE
  原文已读，Copyright (c) 2017 Just van Rossum）。此前零直接
  依赖、src 零 fontTools、无字体解析权威；图片 EXIF 仍 Pillow
  （image_job），不双权威。本轮弃选 mutagen/eyeD3（GPL，仓内
  music/metadata 已登记冲突）、croniter（已有权威）。
- 单出口 `src/common/font_info.py`：字体摘要元数据（family/
  subfamily/full/postscript 名、units_per_em、glyph 与 cmap
  映射计数、表标签、flavor），fail-closed（非 bytes、空、
  >32MiB、截断/坏文件、.ttc 集合全回 None 不抛）；字形轮廓
  永不导出。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注）；盲抽 seed20261229 系统字体 50 个与库直出一致、
  随机垃圾 50 组全拒；ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
