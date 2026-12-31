# 真活 lrc to-csv（wiring90，catalog 82→83）

后端+CLI 真接通，判定 0 篇。`.lrc`（LRC 歌词）文件夹转 CSV 清单（timed_line/timestamp 计数+has_title/has_artist）+manifest sha256，歌词/标题/歌手/专辑永不导出，坏文件记 failed 不崩，输出在源内拒绝。stdlib（PSF）时间戳计数，不自研解析器冒充成熟、零新依赖。CLI `lrc to-csv` 三处登记，catalog 同批配套。

半成品标欠账：前端入口未接、API runner 未接、Hughes 点不到，不算还账。未验 CI 终态/全量 conftest/Windows/Hughes 目检/公开同步。
