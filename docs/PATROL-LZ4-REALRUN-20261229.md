# PATROL lz4 真装真跑 2026-12-29（线6巡逻接管40）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：lz4 4.4.5，BSD-3-Clause（隔离 venv wheel 内
  LICENSE 原文已读，Copyright (c) 2012-2013, Steeve Morin）。
  此前零直接依赖、src 零 lz4、无 LZ4 帧压缩权威；zstd 帧仍
  zstd_compress，不双权威。弃选 docutils 0.23.2（COPYING 公共
  领域+BSD-2 例外但混排 GPL 文本易误报）、pathspec（与
  path_glob glob 权威重叠）。
- 单出口 `src/common/lz4_compress.py`：LZ4 帧压缩/解压，
  fail-closed（非 bytes/等级越界 0-12/坏帧/超封顶回 None，
  不抛不猜；库本身对 level=99 静默接受，出口先拦；解压封顶
  读 cap+1 不无界膨胀）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注），+tinycss2 邻居共 6 passed；盲抽 seed20261229 随机
  50 组数据×等级往返与库直出一致、超封顶全拒、坏帧全回
  None；ruff F,E9 净。
- 同批带锁：uv lock Added lz4 v4.4.5、uv lock --check 绿；
  requirements 按文件头命令再生，包层面只加 lz4==4.4.5。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
