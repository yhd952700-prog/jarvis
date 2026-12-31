# PATROL brotli 真装真跑 2026-12-29（线6巡逻接管41）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：brotli 1.2.1，MIT（隔离 venv wheel 内 LICENSE
  原文已读，Copyright (c) 2009, 2010, 2013-2016 by the Brotli
  Authors）。此前零直接依赖、src 零 brotli、无 Brotli 压缩
  权威；LZ4 帧仍 lz4_compress、zstd 帧仍 zstd_compress，
  不双权威。
- 单出口 `src/common/brotli_compress.py`：Brotli 压缩/解压，
  fail-closed（非 bytes/quality 越界 0-11/坏流/截断流/超封顶
  回 None，不抛不猜；解压增量有界块排空、超封顶即拒，
  不无界膨胀；尾随垃圾拒）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注）；盲抽 seed20261229 随机 50 组数据×quality 与库直出
  逐字一致、超封顶全拒；ruff F,E9 净。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
