# 真活第68件：gltf to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.gltf`（glTF 2.0 JSON）文件夹转 CSV 清单：mesh/material/node/animation 计数 + has_scene + manifest sha256。
- 网格/材质/节点/动画名、generator 与 buffer/image URI 永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 复用 stdlib `json`（PSF），不自研解析器、零新增依赖。
- CLI `gltf to-csv` 三处登记，catalog 66→67 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
