# 真活第70件：ply to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.ply`（多边形，ASCII+二进制头）文件夹转 CSV 清单：format/vertex/face/property 计数 + manifest sha256。
- 注释、属性名与坐标永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 只用 stdlib 头解析计数（PSF），不自研解析器、零新增依赖。
- CLI `ply to-csv` 三处登记，catalog 69→70 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
