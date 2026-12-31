# 真活 rst to-csv（wiring94，catalog 85→86）

后端+CLI 真接通，判定 0 篇。`.rst`（reStructuredText）文件夹转 CSV 清单（title/section/subsection/directive/list_item/table/code_block/link/image 计数+has_toc）+manifest sha256，标题/章节名/链接目标/图片路径/指令参数/正文永不导出，注释块先剥不虚增，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）结构计数，不自研解析器冒充成熟、零新依赖。CLI `rst to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
