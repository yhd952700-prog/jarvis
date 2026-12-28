# TRACK-CHECK 2026-12-27

曲目残留 exact/secret/无界形状核查。audio-check-b 与
playlist-check 已判定面（直构判定、存量行清洗、契约信封、
跨 Space position、list 封顶）未重做；探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/audio_value.py`，
TS 核业务判定不变。

## 真缺陷与修复

1. **超上限假成功**：歌单已有 10000 首时 `add_track` 照样
   成功落库，但 list 封顶 10000、新曲永远看不见，无界增长；
   `create_playlist` 超 10000 同理。现写锁内计数，达上限
   中性拒绝。
2. **篡改 position 乱序**：负数/文本/浮点 position 照进
   list 排序并吃掉封顶名额，MAX(position) 被文本值毒化
   拒加。现 list 与 MAX 只认判定过的整数 position
   （typeof integer 且 0..上限），存量坏行保留不删。
3. **带空格身份重复呈现**：存量 ` x ` 与 `x` 两行同呈 id
   `x` 重复。现身份读面清洗 strip 规范化，list 按 id 去重
   （首行胜）。
4. **模式篡改漏原始 sqlite 错**：额外列使位置 INSERT 漏
   OperationalError，篡改 UNIQUE 索引漏 IntegrityError，
   CHECK 约束同。现列集合须恰等、只认自有两索引与 PK
   自动索引，读写 sqlite 错误一律中性 ValueError。
5. **判定后篡改骑行**：Playlist/Track 可变，判定后改
   title 为 secret 形照进呈现；artist/album/source_path/
   license_note 保留填充空格与 title/name 口径不一。现
   frozen dataclass，文本字段统一 strip 规范化。

## 验证

守卫 `tests/test_track_check_20261227.py` 先红 5 后绿
5 passed；窄回归守卫+playlist+audio-b+audio-guards+
music-midi+dual-playlists 32 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；list 封顶截断呈现
无分页（playlist-check 登记不变）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号歌单。
