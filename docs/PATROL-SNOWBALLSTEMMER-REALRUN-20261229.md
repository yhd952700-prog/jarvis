# PATROL snowballstemmer 真装真跑 2026-12-29（线6巡逻接管54）

## 当众交代三问（Hughes「吊死他们 问他们是怎么干活的」）

1. 做了什么、判定层还是真接通：**库层真接通**（单出口+直接
   依赖），判定 0 篇；日常入口未接，**半成品不算完成、不算
   还账**。贸易只是其中要干的活，不单列核心。门槛满分（总评/
   单题/维度 100）本批未达。
2. 证据在哪：真跑证据在本文件与 journal（守卫红→绿、盲抽、
   锁/SBOM 同批再生实测）；**推公开没有、CI 绿没有、前端入口
   没有、Hughes 点不到——拿不出，认欠**。
3. 最后一步为什么没闭环、什么时候闭：本批只到合本地，推公开
   归 ci-watch 单例且 CI 未绿（没绿不进下一步）、前端入口等
   真后端切换后接。闭环估计 **2026-12-31 至 2027-01-02**
   （估计，不是承诺，跟真后端切换估计同窗）。

## 猪问回答（Hughes「问他们是不是这么猪？有开源现成的代码都不用」）

这批有开源现成能直接用，**直接用了，没有自研**：snowballstemmer
3.2.1，BSD-3-Clause（隔离 target wheel 内 COPYING 原文已读，
Copyright (c) 2001, Dr Martin Porter 等四方）。顺序照规矩：
直接用成熟代码（单出口只做 fail-closed 校验+casefold，不重写
任何词干规则）→ 许可证/NOTICE/SBOM 同批 → 自研零行。审计证据：
此前零直接依赖、src 零 snowballstemmer、无词干提取权威（
evaluation/metrics 明确 use_stemmer=False 不是权威）；本轮弃选
segno/qrcode（已是二维码权威、双权威）、isodate（与 dateutil
ISO 时间权威相邻）、wcwidth（显示宽度已有 wcwidth/rich 路径
登记）。许可证受限的没碰，不存在只学设计。反着来的前科认账：
150 判定堆山、库装几十家日常入口 0、SBOM 加库不同批再生靠
闭环线后补——本批锁+SBOM 同批再生改一处，入口 0 还欠着骂。

- 单出口 `src/common/word_stem.py`：36 语言词干提取批量
  （language/stems），fail-closed（未知语言、非 list/tuple、
  空/超 1000 词、非 str、空词、含空白/控制字符、无字母、
  超 128 字符全回 None 整批拒）；casefold 后送库（裸库对
  RUNNING 静默不词干，真跑逮住已堵）；语言识别仍 py3langid、
  分词归调用方，不双权威。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注），+webcolors 邻居共 6 passed（隔离 target 装钉版
  26.12.1；tools-venv 内 webcolors 为旧版、邻居首例红，如实
  记 journal）；盲抽 seed20261229 随机 50 词与库直出一致；
  ruff F,E9 净。
- 同批带锁+SBOM：uv lock Added snowballstemmer v3.2.1、
  `uv lock --check` 绿；requirements 按文件头命令再生，包层
  面只加 snowballstemmer==3.2.1；registry 登记（snowballstemmer+补 webcolors 前科）+
  许可证清单同批真再生（336 项、--check rc0；51 项未登记是旧
  巡逻库库存欠账未清）+ SBOM 同批真再生
  `scripts/generate_sbom.py` 1099 components / pinned 336
  （含上一批 webcolors 漂移一并补齐）、`--check` rc0 精确
  匹配。不再把 SBOM 欠账甩给闭环线。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、公开同步。
