# 真活 ged to-csv（wiring88，catalog 81→82）

后端+CLI 真接通，判定 0 篇。`.ged`（GEDCOM 家谱）文件夹转 CSV 清单（individual/family/source 计数+has_birth/has_marriage）+manifest sha256，姓名/日期/地点/标题永不导出，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）记录类型计数，不自研解析器冒充成熟、零新依赖。CLI `ged to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
