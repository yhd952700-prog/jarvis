# RECOVERY-CHECK-B 2026-12-28

恢复残留新形状（首批双消费/竞态/evil source-status/重复哈希/
删除复活/限次已判定不重做）。判定仍归唯一权威
`src/common/recovery_value.py`，影子/secret 委托 grant/org 权威。

真缺陷与修复（探针只临时目录先实证）：
1. evil-eq kind 冒充 root 过 issue/use/rotate 判定。现 exact kind。
2. `alice:ads`/`alice::$DATA`/`alice%3aads`/边缘双冒号/行首组合
   标记身份与裸名并存持码。现拒绝；café/中文/llama3:8b 保留。
3. 自我父级（exact/大小写/全角影子）成员读 self_service，
   depth 10**9 照骑。现拒绝，depth 封顶 64。
4. secret 与分隔拆分 secret discard reason 骑审计链。现读空。
5. 恢复钥匙解析 evil str 崩、重复 JSON 键后写胜、文本/blob
   无界。现 exact 有界文本、strict JSON、salt/blob 封顶。

验证：守卫 tests/test_recovery_check_b_20261228.py 红 5 后绿 5；
窄回归本批+首批+backup recovery key 17 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。存量坏行不回写不删。未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
