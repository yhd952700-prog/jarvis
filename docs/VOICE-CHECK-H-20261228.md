# VOICE-CHECK-H 2026-12-28

语音残留新形状（voice a-g、speech a-e、audio a-d 已判定面不重做）。
探针只临时目录先实证，判定仍归唯一权威 `src/common/voice_shape_value.py`，
拆分 secret 委托 grant、影子字形委托 approval、敏感键委托 memory/auth，
不另立副本。24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠。

## 真缺陷与修复
1. 巨 int `10**400` 让 similarities/cost/budget/turn/segment 判定
   `float()` OverflowError 崩。现 exact 数字先范围判定后转换。
2. 拆分 secret（`s.k-…`/`ghp/…`）、行首组合标记、CGJ、隐形填充字
   照骑唤醒/转写/合成文本。现拒绝；café/中文/emoji ZWJ/多行保留。
3. 大小写影子键（`tts`/`TTS`、`ready`/`Ready`）是第二个
   provider/状态/判定键；音色大小写是第二个音色；大写
   `STT_PROVIDER` 被忽略读本地默认。现冲突丢弃/首写胜/规范小写键。
4. 百分号编码身份（`alice%2fbob`、`team%2fother`）是第二身份。
   现拒绝；裸 `%`（`100% sure`）保留。
5. 状态分节敏感同义词 csrf/jwt/signature 照骑。现剥离，
   `author` 保留；状态/判定 float 封顶 1e15。
6. 字幕段文本无界，500k 字符烧 secret 扫描挂死。现 20000 封顶后扫描。

## 验证
守卫 `tests/test_voice_check_h_20261228.py` 先红 5 后绿 5；
窄回归 voice a-h + speech a-e 84 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
CI 终态、全量 conftest、常驻旧树、Windows 真机、真麦克风/引擎/账号未验。
部署注意：拆分 secret/影子文本、编码身份今后拒绝，
大小写影子键冲突丢弃，超长字幕段拒绝。
