# 真活第67件：dae to-csv（2026-12-29）

后端+CLI 真接通，判定 0 篇；半成品标欠账——前端入口未接、API runner 未接、Hughes 点不到，不算还账。

- `.dae`（COLLADA 3D）文件夹转 CSV 清单：geometry/material/animation/node 计数 + has_visual_scene + manifest sha256。
- 几何/材质/动画/节点名、作者与坐标永不导出；坏文件记 failed 不崩；输出在源内拒绝。
- 复用既有 `src.common.xml_parse.parse_xml`（lxml BSD-3 已声明，DOCTYPE 拒绝），不自研解析器、零新增依赖。
- CLI `dae to-csv` 三处登记，catalog 65→66 同批配套。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、公开同步。
