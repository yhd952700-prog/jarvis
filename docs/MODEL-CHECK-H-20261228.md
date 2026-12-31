# MODEL-CHECK-H 20261228
范围：model 残留影子/穿越/一致性形状；a–g 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/model_value.py`，注册表时间戳回判同一 datetime 权威。
真缺陷与修复：
1. tags/benchmarks 大小写影子重复（Vision/VISION、MMLU/mmlu）各带一份。现 casefold 去重保首形。
2. params 分隔拆 secret（s.k-/s@k-/sk_-/ghp/.）照骑 IPC、影子重复键 a/A 并存、行首组合标记值照骑。现分隔紧缩/折叠同判、影子键拒绝、行首标记拒绝；docs/guide: intro 保留。
3. model/owner id 穿越（../alice、a\../a//b、首尾斜杠）照骑。现拒绝；openai/gpt-4、meta-llama/Llama-3、邮箱保留。
4. 注册表篡改未来/远古/seen<created/naive 时间戳 to_dict 照呈而 from_dict 拒绝。现 _cleaned 回判 datetime 权威，垃圾读 invalid。
5. discovery timeout 负数/零照读。现只认正数封顶 20。
验证：守卫 tests/test_model_check_h_20261228.py 先红5后绿5；窄回归 model a–h 57 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：穿越 model/owner id、影子 params 键今后拒绝，存量此类行读面跳过。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider。
