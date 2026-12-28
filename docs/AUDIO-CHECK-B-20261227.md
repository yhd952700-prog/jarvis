# AUDIO-CHECK-B 2026-12-27

范围：音频残留 exact/secret/无界形状；audio-check 首批
（wav 一维、MP3 ID3 有界读、元数据路径、歌单文本/时长）、
voice/speech a–e 已判定面未重做。探针只临时目录先实证。
判定仍归唯一权威 `src/common/audio_value.py`，secret 形
委托 `session_value.secret_shaped_text`，无第二份扫描。

真缺陷与修复：
1. evil 数值子类 `__float__` 把时长造 999999、巨 int
   `float()` OverflowError 崩、垃圾上限照用；channels/
   sample_rate 天文数照收。现 exact 数值、时长/上限封顶、
   声道 ≤1024、采样率 ≤768000。
2. secret/bidi/surrogate/巨型标题、艺人、歌单名、版权
   备注照进库与面板。现文本有界 10000、身份 256、
   secret/bidi/控制符拒绝；读面清洗不回写不删存量行。
3. evil PathLike `__fspath__` 造任意路径、secret/巨型/
   NUL 路径骑行；`read_id3_tag_bytes` 直读任意文件、
   目录漏 IsADirectoryError、FIFO 会挂。现 exact str/Path
   有界判定，ID3 只读普通文件（O_NONBLOCK+fstat）。
   调用方自备符号链接指向普通文件仍是其自有文件，不拒。
4. evil list 迭代/数组 ndim-dtype 钩子造样本、evil float
   样本造值、巨 int 样本崩 float32 转换、样本无界。现
   exact list/tuple 快照或 exact numpy ndarray、exact
   样本、封顶 5000 万。
5. 元数据 facts evil 子类造形、巨 int 无界 hex 过 IPC、
   secret 形类名骑行；篡改 verdict secret/巨型 ID3 文本
   与 evil action 回填。现 facts exact 有界、verdict exact
   dict/action、描述文本读面清洗、时长文本判定。
6. Playlist/Track 直构垃圾照存；存量坏行 blob/secret/
   巨型字段原样骑行；未知 verdict action 落穿写库、
   position 篡改照插、删除 verdict "false" 字符串假删
   假级联。现直构判定、存量行身份垃圾跳过/描述清洗、
   action/position exact 且与执行事实对账，不一致在
   sqlite 事务内拒绝回滚。

验证：守卫先红 5 后绿 5；窄回归守卫+首批+dual 元数据/
歌单+music/rate/volume/voice-e/speech-c 53 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号音频。
