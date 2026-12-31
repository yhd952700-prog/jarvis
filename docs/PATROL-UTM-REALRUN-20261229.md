# PATROL utm 真装真跑 2026-12-29（线6巡逻接管45）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：utm 0.9.0，MIT（隔离 venv wheel 内 LICENSE 原文
  已读，Copyright (c) 2012-2017 Tobias Bieniek）。此前零直接
  依赖、src 零 utm、无 UTM 转换权威；WGS84 大地线距离仍
  geo_distance（geographiclib），不双权威。
- 单出口 `src/common/utm_convert.py`：UTM<->WGS84 双向转换，
  fail-closed（非数值/bool/NaN/inf、纬度超 -80..84、经度超
  -180..180、东距/北距/区号/区带字母越界全回 None 不抛；
  结果再核范围，北距顶格投影出荒谬纬度也拒）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注，邻居 snappy 守卫不在 tools-venv 未跑如实）；盲抽
  seed20261229 随机 50 组坐标与库直出一致、往返误差 <1e-6；
  ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
