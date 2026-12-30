# 真活第70件：stl to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.stl`（3D 网格，ASCII+二进制）文件夹转 CSV 清单：format/facet/vertex 计数 + manifest sha256。
- solid 名、二进制头、坐标与法线永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 只用 stdlib 行前缀+struct 计数（PSF），不自研解析器、零新增依赖。
- CLI `stl to-csv` 三处登记，catalog 68→69 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
