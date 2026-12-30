# 真活 bib to-csv（wiring81，catalog 76→77）

后端+CLI 真接通，判定 0 篇。`.bib`（BibTeX）文件夹转 CSV 清单（entry/article/book/inproceedings 计数+has_doi/has_url）+manifest sha256，引用键/作者/标题/会议/DOI 与 URL 值永不导出，% 注释行先剥不虚增计数，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）条目类型计数，不自研解析器冒充成熟、零新依赖。CLI `bib to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
