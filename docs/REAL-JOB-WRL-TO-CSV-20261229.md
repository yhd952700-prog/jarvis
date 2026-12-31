# 真活 wrl to-csv（wiring80，catalog 75→76）

后端+CLI 真接通，判定 0 篇。`.wrl`（VRML97）文件夹转 CSV 清单（shape/geometry/transform 计数+has_material/has_viewpoint）+manifest sha256，标题/描述/坐标/颜色/尺寸永不导出，注释与字符串先剥不虚增计数，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）头核查+节点计数，不自研解析器冒充成熟、零新依赖。CLI `wrl to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
