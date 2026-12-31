# SCORE-CHECK-B 20261228 — 反思批判分数判定

范围：分数残留新形状。score-check 20261227 反馈面、job-check-b
考试 verdict 已判定不重做。探针只临时目录先实证全中。判定归
唯一权威 `src/common/score_value.py`（新增 critique 判定），
secret 形状委托 session_value，不另立副本。24 家嘲讽按 Hughes
令一直开到他们嘲我们变态真狠；本批还账点：批判分 999 也能
过关收敛、NaN 能当终分。

## 真缺陷与修复
1. **批判分造假**：overall 999 `passed=True` 且 reflect 一轮
   converged、final_score=999；-5/inf/bool 同。现构造判定
   [0,1] exact int/float，垃圾 ValueError。
2. **NaN/字符串/evil 崩**：NaN 成 final_score 永不收敛，
   字符串分格式化崩，evil float `__format__` 钩子崩。现同判
   拒绝；reflect 对 evaluate 返回再判定干净副本，篡改后
   999/secret fail-closed 不收敛不回吐，`passed` 篡改读 False，
   `to_dict` 篡改拒绝且错误不带 secret。
3. **重复维度/影子文本**：同维度两份矛盾分并存，secret 骑
   summary/feedback/strengths，strengths 字符串被拆成逐字
   列表。现维度已知且唯一，文本 exact 有界、无控制/bidi/
   私用/未分配/行首组合标记、secret 形状拒绝；café/中文保留。
4. **引擎门槛垃圾**：target/threshold NaN/inf/字符串/999/bool
   照收（永不/永远收敛或比较崩）。现判定，垃圾读默认
   0.8/0.05（同 clamped_limit 口径）。
5. **权威自身残留**：`score_or_none(10**400)` OverflowError
   崩唯一权威，-0.0 原样保留。现 int 先范围判定，-0.0 归一
   正零。
6. **日志回吐**：generate 输出 str() 无界/secret/evil `__str__`
   骑 journal。现 exact 有界非 secret 文本才入日志，否则
   占位；final_output 原样返回不动。

## 验证
守卫 `tests/test_score_check_b_20261228.py` 先红 5 后绿 5；
窄回归旧 score 守卫+本批+reasoning tools 反思+cap sweep
23 passed，comprehensive 反思 18 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：范围外/垃圾批判分与
secret 文本今后构造即拒绝，垃圾 target/threshold 读默认。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型 evaluate。
