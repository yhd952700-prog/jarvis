# PATROL filetype 真装真跑 2026-12-30（线6巡逻接管59）

## 当众交代三问

1. 做了什么、判定层还是真接通：**库层真接通**（单出口+直接
   依赖），判定 0 篇；日常入口未接，**半成品不算完成、不算
   还账**（还账第7条本批只清前任库存一件）。贸易只是其中要干
   的活，不单列核心。门槛满分本批未达。
2. 证据在哪：真跑证据在本文件与 journal（守卫红→绿、盲抽、
   锁/SBOM 同批再生实测）；**推公开没有、CI 绿没有、前端入口
   没有、Hughes 点不到——拿不出，认欠**。
3. 最后一步为什么没闭环、什么时候闭：本批只到合本地，推公开
   归 ci-watch 单例且 CI 未绿、前端入口等真后端切换后接。
   闭环估计 **2026-12-31 至 2027-01-02**（估计，不是承诺）。

## 猪问回答

这批有开源现成能直接用，**直接用了，没有自研**：filetype
1.2.0，MIT（隔离 target wheel 内 LICENSE 原文已读，Copyright
(c) 2016 Tomas Aparicio）。顺序照规矩：直接用成熟代码（单出口
只做 fail-closed 校验，不重写任何魔数表）→ 许可证/NOTICE/SBOM
同批 → 自研零行。审计证据：此前零直接依赖、src 零 filetype、
无魔数识别权威（src/common 零 magic/mimetypes 路径）。许可证
受限的没碰。前科认账：只加钉不 regen 连犯四轮、判定堆山——
本批配套同批硬门全项当场验，入口 0 还欠着骂。

- 单出口 `src/common/file_sniff.py`：魔数识别 extension/mime，
  fail-closed（非 bytes、空、超 1MiB、未知格式全回 None 不猜）；
  扩展名猜测归调用方，不双权威。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注）；盲抽 seed20261229 随机 200 组与库直出一致；
  png/jpg/pdf/zip 命中、纯文本/空/短串 None。
- 同批配套硬门全项：uv lock Added filetype v1.2.0 +
  `uv lock --check` 绿；requirements 按文件头命令再生只加
  filetype==1.2.0；NOTICE+oss-registry 登记；许可证清单同批
  真再生 337 项未登记 0、`--check` rc0；SBOM 同批真再生
  1100 components / pinned 337、`--check` rc0。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、公开同步。
