# PATROL python-barcode 真装真跑 2026-12-30（线6巡逻接管61）

## 当众交代三问
1. 做了什么、判定层还是真接通：**库层真接通**（单出口+直接依赖），
   判定 0 篇；日常入口未接，**半成品不算完成、不算还账**（还账
   第7条本批只清库存一件：条码生成此前只有解码无生成）。贸易只是
   其中要干的活，不单列核心。门槛满分本批未达。
2. 证据在哪：真跑证据在本文件与 journal（守卫红→绿、盲抽、锁/SBOM
   同批再生实测）；**推公开没有、CI 绿没有、前端入口没有、Hughes
   点不到——拿不出，认欠**。
3. 最后一步为什么没闭环、什么时候闭：本批只到合本地，推公开归
   ci-watch 单例且 CI 未绿、前端入口等真后端切换后接。闭环估计
   **2026-12-31 至 2027-01-02**（估计，不是承诺）。

## 猪问/补账/自研清面回答
有开源现成直接用了，没有自研：python-barcode 0.16.1，MIT（隔离
target wheel 内 LICENCE 原文已读，Copyright (c) 2017-2023 Hugo
Osvaldo Barrera et al / 2010-2013 Thorsten Weimann）。此前 src 只有
barcode_decode 解码、零生成权威、零直接依赖；单出口
src/common/barcode_generate.py 只做 fail-closed 校验（上游空
Code128 照收、EAN13 第13字符静默忽略两坑实测后在出口拦），编码表
零自研行。逐家变现：本批补 1 家（python-barcode 直接用）；巡逻
此前几十家库入口 0 仍欠，剩多少以 oss-registry used=yes 且无日常
入口实查为准，不编数。受限许可证没碰、没偷。
错题本：只加钉不 regen 连犯四轮→本批配套同批硬门全项当场验；
判定堆山→直接 MIT 用；合本地不算还、入口 0 照骂。

- 真跑：守卫先红（模块缺失）后绿 2 passed（--noconftest 标注）；
  盲抽 seed20261229 随机 200 组与库直出 fullcode 全一致；
  ean13/upca/code128 命中，错位数/空/控制字符/未知格式 None。
- 同批配套硬门全项：uv lock Added python-barcode v0.16.1 +
  `uv lock --check` 绿；requirements 按文件头命令再生只加
  python-barcode==0.16.1；NOTICE+oss-registry 登记；许可证清单
  同批真再生 338 项未登记 0、`--check` 一致；SBOM 同批真再生
  1101 components / pinned 338、`--check` 一致。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、日常
入口、公开同步。
