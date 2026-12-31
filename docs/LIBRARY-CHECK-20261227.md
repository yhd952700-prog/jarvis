# LIBRARY-CHECK 2026-12-27

范围：媒体库（音乐歌单/曲目/音频元数据）残留
exact/secret/无界形状；audio-check-b、playlist-check、
track-check 已判定面未重做。探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/audio_value.py`。

真缺陷与修复：
1. AudioMetadata 可变：判定后改 title/format 为 secret 形、
   channels 为垃圾照进呈现；format/title 填充空格与
   Playlist/Track 口径不一。现 frozen + 规范 strip。
2. 身份内嵌换行/制表/空格照收，与 token 形消费面身份分裂。
   现 audio_id 判定/读清洗拒内嵌空白。
3. 存量带空格身份行 list 呈现 stripped id，却 get/delete/
   add/list_tracks 全取不到（身份分裂，含带空格 space 行
   整 Space 不可见）。现全部查询 TRIM+typeof(text) 匹配
   规范身份，跨 Space 仍关闭，存量行不回写不删。
4. 篡改列类型亲和（INTEGER space_id / TEXT position）照过
   只查列名的模式门：create/add 报成功，值被亲和转换后
   行永远不可见（假成功+无界增长）。现列序/类型/NOT NULL/
   默认/PK 与发射模式精确一致才开库。

验证：守卫先红 4 后绿 4 passed；窄回归守卫+audio b/guards+
playlist+track+music-midi+music guards+dual playlists/metadata
47 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；list 封顶截断呈现
无分页。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号歌单。
