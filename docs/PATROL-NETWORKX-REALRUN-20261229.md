# PATROL networkx 真装真跑 2026-12-29（线6巡逻接管37）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：networkx 3.7，BSD-3-Clause（隔离 venv wheel 内
  LICENSE 原文已读，Copyright (c) 2004-2026, NetworkX
  Developers）。此前仅传递依赖在锁（requirements networkx==3.7）、
  src 零 import、无图算法权威；代码图形状判定仍 graph_value、
  模糊匹配仍 jellyfish，不双权威。弃选 toolz/boltons（与
  more-itertools 重叠）、tabulate（与 rich 表格权威重叠）。
- 单出口 `src/common/graph_algo.py`：加权最短路（有向/无向）、
  拓扑序（有环 None）、连通分量，fail-closed（坏边/bool 节点/
  非正权重/超限回 None，不抛不猜）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest 标注）；
  盲抽 seed20261229 随机 50 图最短路成本与库直出最优一致、
  分量划分一致、DAG 拓扑序合法。
- 同批带锁：uv lock + requirements 按文件头命令再生（见 journal）。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
