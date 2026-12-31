# DRILL-CHECK-C 20261227

演练残留 exact/secret/隐形/无界/一致性形状；drill a/b、restore a–e、
chaos/simulation 已判定面未重做。探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/restore_value.py` + `src/common/simulation_value.py`
（secret 形委托 session/redaction 既有判定，无第二判定）。

## 真缺陷与修复
1. 缓存巨 int 戳崩 `math.isfinite` OverflowError，现 exact 有界读 miss。
2. ok 演练记录无备份/零文件/计数缺失/天文文件数照读通过，现与生产者
   形状对账（有戳、命名备份、>0 文件、字节在场，文件封 1M 扫描界）。
3. 台账重复重放灌数、乱序呈现，现去重 + 按戳排序最新在后。
4. 证据 checks 外额外字段整段忽略，secret detail/token 骑行通过；
   规范化重复 check 名双计；未来/垃圾 at 照过。现额外字段有界 plain
   判定（secret/隐形拒）、规范重复拒、at 须真实过去戳。
5. chaos 文本 bidi/CGJ/ZWSP/非字符/Zl 照收，垃圾 limit 崩、天文
   limit 扩宽；evidence 规范重复键覆盖、1e308 float 照收；error
   文本无界 secret 整段骑行。现文本 canonical+隐形拒、limit exact
   有界、键规范去重、float 封 1e9、error 有界脱敏封 512。
6. chaos 报告未来戳钉死 ready、场景时长总和超报告窗照收。现戳须
   过去（300s 容差）、时长总和与窗口对账（5s 舍入余量）。
7. drill 状态扫描文件封顶只停计数不停 walk，空目录树/data_dir glob
   无界物化。现扫描封 100k 条目、.db 候选 scandir 有界。

## 验证
守卫 `tests/test_drill_check_c_20261227.py` 先红 6 后绿 6；窄回归
守卫+drill a/b+chaos-b+simulation-b+restore-e+backend-suggest-a
35 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号恢复。
