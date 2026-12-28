# VOICE-CHECK-E 2026-12-27

范围：声音残留面——`voice_value` fact/verdict/default 形状、
`voice_shape_value` evil-eq 身份与录音文件名类名冒充；
voice-check 声纹/字幕/分离、b 唤醒/工具、c 网关 HTTP、
d 引擎入口、speech-check a/b/c 已覆盖面不重做。
探针只临时目录先实证全中。

真缺陷与修复（判定仍归唯一权威 `src/common/voice_value.py`
与 `src/common/voice_shape_value.py`，数值裁定仍归 TS 核）：
1. evil float/int/str 子类钩子造 fact（999999 预算数）、
   10 万位数字串整段 float()、巨 int 溢出。现 fact 全
   exact 类型、文本封 64、int 封 1e15，垃圾读 invalid。
2. 篡改 verdict 回填：inf 让预算 int() 崩、负 spend/
   chars/timing 照骑行、巨预算扩宽、evil dict get 造
   verdict。现 verdict exact dict、值 exact 有界文本且
   按 TS 口径逐面封顶（预算/转写 1..600000 整数、
   spend 0..1e15、chars 0..10000000 整数、timing
   0..3600000），垃圾 fail-closed 读默认/0/无。
3. 垃圾 default 原样回吐（evil 对象/-5/天文数照当预算）。
   现 default 判定 exact int 1..600000，否则 2000。
4. evil `__eq__` 造空身份：gateway space 读未绑 ""、
   语言读 zh、录音文件名读默认名。现先 exact str 再比
   空/global，垃圾中性拒绝/读 None。
5. 类名冒充 PosixPath 的 evil PathLike 把 /etc/passwd
   当录音文件名。现只认 exact pathlib Posix/WindowsPath
   与 exact str；voice_path 同 exact 门。

验证：守卫先红 5 后绿 5 passed；窄回归守卫+voice
a/b/c/d+speech a/b/c+dual voice value+voice sweep
67 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真麦克风/
真引擎/真账号。
