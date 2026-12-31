# REGRESSION-CHECK 20261227
范围: 回归残留面 red_team add/run_regression_test + run_attack 答案/错误面 + GoldenCase 直构/validate_cases 鸭子形状; golden-check(构造/run/provider/status/adapter/wrapper)与 selfupgrade gates 已覆盖面未重做，探针先实证
真缺陷: 裸串 prompt_ids 逐字拆致 0 测试假 passed、未知 prompt 全跳过假 passed/pass_rate 1.0、无登记假 passed、容器 vulnerability/prompt id 崩 unhashable、重复 id 双计、篡改 store 崩、模型容器/None/数字答案崩 evaluate、异常原文(含密钥)进结果存储、容器 model_id 骑行、GoldenCase 容器/NaN/字符串 must_pass 照存、validate_cases 鸭子垃圾进 TS facts
修复: 新唯一权威 src/common/regression_value.py 委托 gate/golden 判定; 裸串是一个 id、未知/缺失计 failed、重复去重封顶、非文本答案读无答案、异常只记类型、GoldenCase __post_init__ 判定、validate 先判形状; TS 判定核心不动
验证: 守卫先红 7 后绿 8; red-team 子集 6 passed; golden guards+regression 24 passed 1 skipped(--noconftest 高载标注，终态以 CI 为准); ruff F,E9 净
未验: CI终态/全量conftest/常驻旧树/真模型红队跑; 存量坏行不回写(删数据待 Hughes 批)
