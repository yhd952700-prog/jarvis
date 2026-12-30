# PATROL webcolors 真装真跑 2026-12-29（线6巡逻接管53）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：webcolors 26.12.1，BSD-3-Clause（隔离 target wheel
  内 LICENSE 原文已读，Copyright (c) James Bennett, and
  contributors）。此前零直接依赖、src 零 webcolors、无 CSS 颜色
  名/十六进制/RGB 互转权威；样式表解析仍 tinycss2（css_parse），
  不双权威。本轮弃选 textstat（seo_check 已有 readability 面）、
  sqlglot（与 sql_summary 的 SQL 文本面相邻易双权威）。
- 单出口 `src/common/css_color.py`：CSS4 颜色名/#rgb/#rrggbb/
  整数 RGB 三元组互转（name/hex/rgb/rgb_percent），fail-closed
  （非 str/tuple/list、空、首尾空白、未定义名、坏 hex、通道
  bool/非 int/越界全回 None）；不暴露 HTML5 legacy 解析猜色
  （chucknorris 不冒充红色），无名色 name=None 不猜最近名。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注），+langcodes 邻居共 6 passed；盲抽 seed20261229 随机
  50 组 RGB 与库直出一致；ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
