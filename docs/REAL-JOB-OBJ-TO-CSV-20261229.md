# 真活第69件：obj to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.obj`（Wavefront 文本 3D）文件夹转 CSV 清单：vertex/texcoord/normal/face 计数 + has_material + manifest sha256。
- 对象/组/材质名、材质库、注释与顶点坐标永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 只用 stdlib 行前缀计数（PSF），不自研解析器、零新增依赖。
- CLI `obj to-csv` 三处登记，catalog 67→68 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
