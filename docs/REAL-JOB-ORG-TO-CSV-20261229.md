# 真活 org to-csv（wiring95，catalog 86→87）

后端+CLI 真接通，判定 0 篇。`.org`（Org-mode）文件夹转 CSV 清单（headline1/2/3plus/todo/done/scheduled/deadline/list_item/table/src_block/link 计数+has_title/has_author）+manifest sha256，标题/作者/章节名/标签/日期/链接目标/代码/正文永不导出，注释行/块先剥不虚增，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）结构计数，不自研解析器冒充成熟、零新依赖。CLI `orgmode to-csv`（`org` 已是组织管理命令，不抢） 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
