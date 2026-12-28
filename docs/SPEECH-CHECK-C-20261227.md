# SPEECH-CHECK-C 2026-12-27

语音残留 exact/secret/无界形状核查。speech-check（adapters）、
speech-check-b（synthesis budget/result）、voice-check b/c/d、
subtitle-check-b 已判定面未重做。判定仍归唯一权威
`src/common/voice_shape_value.py` + `src/common/speech_value.py`，
secret 形委托 `session_value.secret_shaped_text`。

## 真缺陷与修复

1. **evil 容器造形**：evil list 迭代造相似度、evil dict
   `items()` 造 provider 表。现 similarities/providers/status/
   evaluations/voice_names/enroll 全 exact 容器，相似度只留
   有限真数字 -1..1，状态分节只留判定标量叶子（封深 6）。
2. **secret/bidi/巨型文本骑行**：principal、wake 文本、结果
   标签、来源标签、转写正文、语言、音色原样照收。现统一
   `_bad_text`（secret 形/Cf/Cs/控制符）拒绝，principal 封
   256、wake 封 10000、标签有界。
3. **文件名钩子**：evil PathLike `__fspath__`、secret/巨型/
   bidi 文件名照进解码器。现只认 exact str/Path、有界、
   secret/bidi 拒绝；注册 clips 文件名同判定。
4. **evil 数值造假**：evil float `__float__` 把成本/预估造
   999。现 cost/budget/timing 全 exact int/float。
5. **字节无界/子类**：录音字节无界整段、bytes 子类照收。
   现 exact bytes/bytearray/memoryview，录音封 25MiB
   （对齐 stt 上限），合成 wav 同 exact 有界。
6. **数值探针造假/崩**：speech `_num_fact` evil int
   `__str__` 把 secret 塞进 IPC fact、evil float 造数、
   巨 int `str()` 崩。现 exact 类型、int 封 1e15；裁定
   exact dict/list/str 有界有限，setting 默认 exact。
7. **voice_tools 消费面**：结果 property 钩子爆炸回吐
   secret、录音文件无界整读、合成文本/音色无判定、wav
   子类无界、Piper 回退 evil dict 假成功。现结果字段只读
   存储值（`result_field_or_none`，描述符永不跑）、录音
   限读 25MiB、文本封 200000、语言/音色入口判定、wav
   exact 有界、回退 exact dict + exact True。

## 验证

守卫 `tests/test_speech_check_c_20261227.py` 先红 5 后绿
6 passed；窄回归 speech a/b/c+sweep+voice b/c/d+subtitle-b
77 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真麦克风/真合成。
