# GOLDEN-CHECK 20261227
范围: 黄金门残留面 GoldenRegression 构造/run/provider/status 回显 + golden_gate 适配 facts/verdict/decision + 双引擎 golden wrapper; gate-check/golden-gate-wiring 已覆盖面未重做
真缺陷: 容器 store_path/tolerance/max_age 崩、NaN/负 tolerance 回落判定失效、cases 裸串/None 崩、outputs 非 mapping/容器答案照评分、source/model 容器骑行账本、provider 容器答案 str() 后评分 eligible、status 篡改行容器/score/run_at/reasons 原样回吐、adapter detail/state 容器 repr、verdict 非 dict 崩/allowed 字符串假放行/baseline_set="false" 读真、wrapper envelope 容器 repr、method 容器崩、params list 照转、unwrap 非 mapping 崩/错误容器回吐、sidecar outcome 缺失 KeyError
修复: 新唯一权威 src/common/golden_value.py 委托 gate_value; TS 判定核心不动
配套: drift 批 gate status skip->not_verified 后 test_golden_gates 旧断言同轮跟
未验: CI终态/全量conftest/常驻旧树/真模型黄金跑; 存量坏行不回写
