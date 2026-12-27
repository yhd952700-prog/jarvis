# MUSIC-CHECK 2026-12-26

范围：音乐残留面 `src/music/midi.py`（MIDI 解析/移调/统计）；
audio-check（wav/MP3 元数据/歌单）与 pitch/tempo/melody/
rhythm/harmony sweep 已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/music_value.py`，
时长形状委托 audio_value；SMF 判定仍归 TS 核）：
1. `MidiNote`/`MidiInfo` 直构垃圾照存（容器 pitch、velocity
   999、channel 99、负 tick、notes 字符串、NaN/负时长），
   统计时 `str(pitch)` 爆炸对象漏原文。现 post-init 判定
   （pitch/velocity 0..127、channel 0..15、tick 非负、
   format 0..2、track_count/ticks 真范围、notes 真列表、
   时长有限非负），统计前复判防构造后篡改。
2. memoryview 合法 MIDI 被当 other 误报缺 MThd；爆炸对象
   `bool(data)` 漏原文。现 bytes-like 全接受，其余只送
   空/非空类别不调用任意对象方法，旧空/缺头文案保留。
3. bool semitones 直调照 +1 移调（pitch-sweep 只修网关）；
   爆炸/容器 semitones `==`/`str()` 漏原文；天文整数
   `str()` 撞 int 转字符串上限崩。现 bool 拒绝、容器只送
   类型名、天文整数送哨兵+有界 huge 文案（仍 TS 裁定
   越界，100 等寻常值文案不变）。

验证：守卫先红 5 后绿 5；回归 music/dual midi/pitch/audio
27 passed（`--noconftest` 高载标注，CI 终态为准）；
ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）；大 MIDI 全量
字节 list 过 IPC 未封顶（网关 b64 上限在，合法大文件不
任意拒）。未验：CI 终态、全量 conftest、常驻旧树、真账号
音乐（Hughes 安装后自己接通）。
