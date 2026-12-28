# RELOAD-CHECK-B 20261227 重载核查续批 b

范围：重载残留 exact/secret/无界形状；首批（模型/插件/配置/缓存/
权限快照替换与假成功）已判定面不重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/reload_value.py`（新增
`cache_key_or_none`），严格 JSON 委托 `atomic_value`。

## 真缺陷与修复

1. **巨 int 崩重载**：`clean_model_row` 的 cost/temperature/
   created_at/eval_metrics 填 `10**400` 时 `float()` OverflowError
   崩整批；created_at `1e308`、cost `1e308` 照收。现 `_finite`
   溢出读 None，created 封 2100 前、cost 封 1e6、metrics 封 1e15。
2. **缓存 evil/可变键**：`ReloadableCache` evil `__eq__` 键命中
   他人值、抛错 `__eq__` 崩 get、可变 list 键改后仍命中。现只认
   exact 有界标量/tuple/frozenset 判定键，垃圾键不缓存、篡改
   `_key` 不命中不崩；generation 封顶。
3. **权限 evil 模式/env 回吐**：`parse_mode` evil str 子类
   strip/lower 把 standard 读成 full；`describe()` 原样回吐
   env 值（secret 形骑行）；设置文件符号链接跟随。现 exact str、
   env 只回判定模式、链接读 standard。
4. **插件状态重复键/链接/无界**：`plugin_state.json` 重复键
   last-wins 换 metadata、符号链接跟随到目录外、整文件无界读、
   篡改 disk/memory 行 secret 字段骑行重写。现 1MiB 严格 JSON
   （重复键整拒保 last-known）、拒链接、行封顶 10000、重写只留
   判定字段、`allow_nan=False`。
5. **配置链接跟随**：`.env` 与 `configs/*.json|yml` 符号链接被
   跟随到项目外并当生效配置加载，配置文件数无界。现拒链接、
   文件封顶 256（单文件 1MiB 既有）。

## 验证

守卫 `tests/test_reload_check_b_20261227.py` 先红 5 后绿 5；
窄回归守卫+首批+registry-h+cache-sweep+config-d+plugin-d+
policy-d **39 passed / 1 红 / 1 error**（`--noconftest` 高载标注，
红为 cache-sweep relay 弱密钥夹具、干净基线同红已核，error 为
缺 conftest fixture，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真插件/真配置部署。
