# PATROL tinycss2 真装真跑 2026-12-29（线6巡逻接管38）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：tinycss2 1.5.1，BSD-3-Clause（隔离 venv wheel 内
  LICENSE 原文已读，Copyright (c) 2013-2020, Simon Sapin and
  contributors）。此前零直接依赖、src 零 CSS 解析、无 CSS 解析
  权威；HTML 解析仍 lxml、净化仍 nh3，不双权威。弃选 shapely
  2.2.0（BSD-3 但捆绑 GEOS LGPLv2.1 二进制）、nameparser 3.2.2
  （LGPL-2.1-or-later LICENSE 原文已读）、docutils 延后（RST
  类别更窄）。
- 单出口 `src/common/css_parse.py`：样式表（qualified/at 规则、
  @media/@keyframes 嵌套、@font-face 声明）与声明清单解析，
  fail-closed（非文本/超限/ParseError 回 None，不抛不猜；
  CSS 规范 EOF 恢复跟随 tinycss2）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest 标注）；
  盲抽 seed20261229 随机 50 组样式表规则数与库直出一致、声明
  往返一致，坏输入全回 None。
- 同批带锁：uv lock Added tinycss2 v1.5.1 + webencodings v0.6.1、
  uv lock --check 绿；requirements 按文件头命令再生，包层面只
  加 tinycss2==1.5.1 与 webencodings==0.6.1。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
