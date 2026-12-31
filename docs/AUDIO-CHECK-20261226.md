# AUDIO-CHECK 2026-12-26

范围：音频残留面 `src/voice/wav_codec.py`（样本编码）+
`src/music/metadata.py`（WAV/MP3 元数据）+
`src/music/playlists.py`（歌单/曲目）；voice/speech/timbre/
volume/rate sweep 与 media image/video 已覆盖面不重做，
`audio_decode` 入参形状已由 TS 核人话拒绝不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/audio_value.py`；
业务判定——扩展名分派/ID3 帧选取/Space 门/位置——仍归 TS 核）：
1. wav 二维立体声样本静默交织成单声道（100 帧变 200 帧），
   None/标量变一帧，bool 照收，str/object/参差漏 numpy 原始
   报错。现一维真数字才过，其余 ValueError。
2. MP3 元数据全文件 `read_bytes` + IPC 数字列表：真实 MP3
   必超 1MB IPC 体上限报 sidecar 不可用，且全量入内存。现只
   读 ID3 头 + 声明标签有界 200KB（TS 只走标签帧，裁定等价；
   超限标签尾帧按截断口径不赋值）。
3. 元数据路径容器/bytes/数字漏 TypeError；`AudioMetadata`
   直构垃圾照存。现路径/字段形状判定 ValueError。
4. 歌单 space/name/title 容器漏 AttributeError，artist/
   playlist_id 容器漏 sqlite ProgrammingError，店路径是目录/
   容器漏 OperationalError/TypeError。现真文本/真路径判定。
5. 曲目时长 NaN/inf/负/字符串/bool 照存（NaN 落库变 NULL
   与返回不一致、字符串以 TEXT 存进 REAL 列）。现有限非负
   封顶判定；存量坏行读面清洗为 None 不回写。

验证：守卫先红 5 后绿 5；回归 music/dual 元数据/dual 歌单/
rate 23 passed（`--noconftest` 高载标注，CI 终态为准）；
ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）；ID3 标签超
200KB 尾帧不赋值（如上）；Playlist/Track 直构不判（DB 读
路径构造，写入口已判）。
未验：CI 终态、全量 conftest、常驻旧树、真账号音频。
