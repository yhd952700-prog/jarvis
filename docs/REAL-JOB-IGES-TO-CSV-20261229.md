# 真活第73件：iges to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.iges`/`.igs`（IGES CAD 交换）文件夹转 CSV 清单：entity/type/line_entity/spline_entity 计数 + has_terminate + manifest sha256。
- 起始/全局值、名称与坐标永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 只用 stdlib 固定列计数（PSF），不自研解析器、零新增依赖。
- CLI `iges to-csv` 三处登记，catalog 72→73 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
