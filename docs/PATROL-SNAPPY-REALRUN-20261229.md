# PATROL python-snappy 真装真跑 2026-12-29（线6巡逻接管42）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：python-snappy 0.7.3，BSD-3-Clause（隔离 venv wheel
  内 LICENSE 原文已读，Copyright (c) 2011-2017, Andres
  Moreira）。此前零直接依赖、src 零 snappy、无 Snappy 压缩
  权威；LZ4 帧仍 lz4_compress、zstd 帧仍 zstd_compress、
  Brotli 仍 brotli_compress，不双权威。本出口只管原始块格式，
  不冒充 framing 格式。
- 单出口 `src/common/snappy_compress.py`：Snappy 原始块压缩/
  解压，fail-closed（非 bytes/坏流/截断流/超封顶回 None，
  不抛不猜；解压先核 varint 声明长度对封顶、再核实际长度，
  不无界膨胀）。
- 真跑：守卫先红（模块缺失）后绿 3 passed，+brotli 邻居共
  6 passed（--noconftest 标注）；盲抽 seed20261229 随机 50 组
  数据与库直出逐字一致、超封顶全拒；ruff F,E9 净。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
