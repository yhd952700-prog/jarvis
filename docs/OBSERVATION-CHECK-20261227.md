# OBSERVATION-CHECK 20261227 观察残留面核查

范围：只读观察残留面——ObservationPolicy 开关/节流、
ObservationGate/Decision、ObservationService、FakeWindowObserver
scope/元素旗标、观察工具参数/错误、WindowsObserver backend 形状；
window-check-b 假观察器行形状、observe-check boot/production/
death、gate-check-c verdict 回填已判定面未重做，探针只临时目录
先实证全中。判定扩唯一权威 `src/common/window_value.py`
（observation_flag/scope/rows/backend_text）。

## 真缺陷与修复

1. **管理员硬开关可运行时重开**：configured-off 时
   `policy.enable()` 照开。现 enable 只恢复 configured，
   硬关读 disabled_by_config。
2. env/策略篡改形状：垃圾/evil env 崩、篡改
   `_enabled="false"`/`_events` 字符串/无穷窗口崩 snapshot/
   acquire。现 env 判定读默认，策略状态每次消毒 fail-closed。
3. Service 构造垃圾崩/照收：`max_windows="x"` TypeError、
   垃圾 observer/policy 照收后崩、容器 backend repr（含
   secret）骑行。现构造判定、限额 clamped、backend 有界文本。
4. **篡改 Observation 崩/骑行**：裸串 windows、None elements
   崩截断，secret summary、`truncated="false"` 照回。现按判定
   字段重建（行 exact 类型封顶、summary 清洗、旗标只认真
   True、行重建再清洗），digest/to_dict 不骑行。
5. 工具参数假值串读元素/原文回吐：`include_elements="false"`
   bool() 读真照读元素、容器/evil scope repr 进错误、观察异常
   原文（含 secret）回吐、容器 disable reason 骑行、_json
   default=str。现 scope exact 判定、元素只认真 True、错误只
   留判定文案/类型名、reason exact 文本。
6. Decision/Fake 形状：篡改 decision `allowed="false"` 与容器
   reason/kind 照回 as_dict；Fake 垃圾 scope 读 screen 与实际
   窗口逻辑不一致、`include_elements="false"` 照读元素；垃圾
   gate policy 崩。现 as_dict 全判定，Fake scope 垃圾读
   window、元素只认真 True，构造判定。
7. WindowsObserver 垃圾 backend：`backend=123` 静默读无窗口
   假成功、evil available 属性崩且 secret 外抛。现 available
   时须全方法 callable，诚实 unavailable 仍中性报错，
   available/reason 属性异常中性处理。

## 验证

守卫 `tests/test_observation_check_20261227.py` 先红 7 后绿
7 passed；窄回归守卫+automation-observation+window 两批
**46 passed / 1 skipped**（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
