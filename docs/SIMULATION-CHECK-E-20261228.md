# SIMULATION-CHECK-E 20261228

模拟残留新形状；simulation a/b/c/d、chaos a/b/c、drill a–e 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/simulation_value.py`（填充集/身份形状委托 principal_names、secret 形状委托 distill，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. **填充字形全隐形文本假成功**：Hangul/Braille blank、对象替换、Khmer filler 等照骑 prompt/content/texts，纯填充读成功模拟回声/embedding。现委托 principal 填充集拒绝；emoji ZWJ、café 保留。
2. **message name 第二身份/secret**：实体/注入/表意句点/Unicode 连字符/QP/全角 name 与裸名并存，plain/QP secret 照作 name。现拒绝；alice.bob、llama3:8b 保留。
3. **Space 第二拼写**：实体/注入/表意句点/Unicode 连字符/QP Space 照作第二 Space。现拒绝；alice.bob、global_legacy 保留。
4. **QP secret 照骑 params**：failure params 丢 plain/entity secret 值，QP secret 照进 chaos envelope 与 error params（嵌套 dict/list 同）。现委托 distill secret 形状 scrub；`a=20b` 散文保留。
5. **elapsed 非规范拼写**：`1e3`/`+1000`/`01000`/`1000.` 照读 verdict。现只认 producer repr(float) 与规范整数拼写（chaos-b 已判定面 `5` 保留）。
6. **垃圾后缀藏真行**：100001 条垃圾后缀行藏掉真 drill（last-100000 窗口）。现全表反向宽扫收集判定行至帽。

## 验证
守卫 `tests/test_simulation_check_e_20261228.py` 先红 6 后绿 6；窄回归 simulation/chaos/drill 全批 74 passed + 1 红（chaos-b elapsed `5` 已判定面，修正后复跑相关 16 passed；`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：填充文本、实体/注入/QP name 与 Space、QP secret params、非规范 elapsed 今后拒绝/丢弃。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。
