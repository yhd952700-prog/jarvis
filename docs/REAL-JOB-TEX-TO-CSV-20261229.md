# 真活 tex to-csv（wiring91，catalog 83→84）

后端+CLI 真接通，判定 0 篇。`.tex`（LaTeX）文件夹转 CSV 清单（section/subsection/figure/table/equation/citation 计数+has_title/has_author）+manifest sha256，标题/作者/章节名/引用键/正文永不导出，注释先剥不虚增，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）结构计数，不自研解析器冒充成熟、零新依赖。CLI `tex to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
