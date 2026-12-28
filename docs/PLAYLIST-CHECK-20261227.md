# PLAYLIST-CHECK 2026-12-27

歌单残留 exact/secret/无界形状核查。audio-check-b 已判定面
（Playlist/Track 直构、存量行清洗、verdict action/position/
delete 对账）未重做；探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/audio_value.py`（secret/bidi 委托
session_value、params 委托 failure_value），TS 核业务判定不变。

## 真缺陷与修复

1. **契约信封 evil/secret**：`envelope_space_id` 把 evil
   `__str__`/`strip` 钩子与 secret 形 space 原样进 IPC；
   `build_request` 收 evil method、secret 形/无界 params、
   evil params 钩子并回吐未知 method。现 exact 有界判定，
   垃圾读 global_legacy 或中性拒绝，secret 名键拒绝不静默丢。
2. **unwrap/transport/sidecar evil 与回吐**：evil Mapping
   造 ok/result、非映射应答裸崩、error name/message/reason/
   params secret 原文回吐、transport/sidecar 异常原文回吐、
   非映射 outcome 裸崩。现 exact 信封/outcome、error 中性化、
   异常只报判定类型名、refusal 只读存储字段。
3. **跨 Space position**：`add_track` 的 MAX(position) 未带
   space_id，他 Space 篡改曲目把本 Space 位置抬到上限；
   exists/max 探针与 insert 分属两连接，并发删/加造孤儿
   曲目或重复位置。现 MAX 带 space、insert 前 BEGIN
   IMMEDIATE 复核 exists/max，漂移拒绝。
4. **id 空格分裂**：space 入口 strip 而 playlist_id 不 strip，
   带空格 id 读不到自己的歌单；直构 id 同。现入口与直构
   身份统一 strip。
5. **存储路径/模式篡改**：符号链接 DB 跟随到 victim 文件、
   FIFO/垃圾文件漏原始 sqlite 错误；存量 DB 的 AFTER
   INSERT trigger 可跨 Space 删行，view/缺列漏原始错误。
   现只认普通文件、trigger/view/缺列中性拒绝，存量行不删。
6. **list 无界**：list_playlists/list_tracks fetchall 无界
   物化。现各封顶 10000 行（MAX_PLAYLISTS_PER_SPACE /
   MAX_TRACKS_PER_PLAYLIST）。

## 验证

守卫 `tests/test_playlist_check_20261227.py` 先红 5 后绿
5 passed；窄回归守卫+audio-check-b+music-midi-playlist+
dual-engine-music-playlists 22 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；list 封顶为截断呈现，
超限歌单/曲目不分页（登记残留）；路径判定与打开之间
TOCTOU 仍在（本机单用户口径）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号歌单。
