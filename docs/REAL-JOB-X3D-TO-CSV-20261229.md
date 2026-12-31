# 真活 x3d to-csv（wiring79，catalog 74→75）

后端+CLI 真接通，判定 0 篇。`.x3d` 文件夹转 CSV 清单（shape/geometry/transform 计数+has_scene/has_material）+manifest sha256，标题/描述/坐标/颜色/尺寸永不导出，坏文件记 failed 不崩，输出在源内拒绝。复用既有 `src.common.xml_parse.parse_xml`（lxml BSD-3 已声明，DOCTYPE 拒绝），不自研解析器、零新依赖。CLI `x3d to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
