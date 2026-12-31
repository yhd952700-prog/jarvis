# SIMULATION-CHECK-C 20261227（模拟核查续批 c）

范围：模拟残留 exact/无界/一致性形状；simulation a/b、
chaos a/b、drill a/b/c 已判定面未重做，探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/simulation_value.py`。

真缺陷与修复：
1. **巨 int 温度崩**：`temperature_ok(10**400)` 在
   `math.isfinite` 裸崩 OverflowError。现 exact 有界判定。
2. **代理字符/控制文本骑行**：孤代理/NUL prompt 照回显，
   utf-8/JSON 下游崩。现拒绝（多行空白合法保留）；每条
   message 全判定、content 必须在场（此前垃圾前置消息被
   忽略、缺 content 读空成功）；embedding 输入总量封
   1M 字符、输出 count×dimension 封 1M cells（此前
   256×100k 输入、256×8192 向量无界）。
3. **verdict 别名/evil 钩子**：判定返回调用方 dict，判定
   后回填改已接受 verdict；evil str 子类键/status 跑
   eq/hash 钩子；bool elapsed 读 1.0。现判定拷贝、exact
   键/status、elapsed 只认 exact 数值或生产者 repr(float)
   规范数字串（空格/下划线/nan 拒）。
4. **错误文本非字符整份报告丢失**：非字符/纯组合标记
   错误文本过 `chaos_error_text` 后被证据判定整份拒绝。
   现剥离、无可见实质读 redacted。
5. **历史乱序假最新**：存量行乱序时旧报告读作 last
   drill。现判定历史按 finished_at 排序、最新在后。
6. **空选项假成功**：`SimulateBody(options=[])` 照收。
   现 options 至少 1。

验证：守卫先红 4 后绿 4；窄回归守卫+simulation
20261226/20261227+chaos-b+drill-c **25 passed**，
simulation-b 除 sidecar 稀疏树缺失 3 例外 1 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；tests 零删除。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
