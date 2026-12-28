# CRON-CHECK-D 2026-12-27（定时核查续批 d）

范围：`src/common/cron_value.py` 本体 exact/secret/bidi/无界残留。
首批（写面/tick/enqueue）、b（routines.schedule 信封）、c
（TickTrigger verdict 回填）已判定面未重做，探针只临时目录先实证。

## 真缺陷与修复

1. evil str 子类 `split()`/`strip()` 钩子把表达式/时区读成
   secret 形照收照存、错误面回吐。现 exact str，钩子永不跑。
2. secret 形/bidi 控制符/代理字符表达式与时区名照收。现
   `_clean_text` 统一拒绝（secret 形委托 `redaction.contains_secret`，
   Cc/Cs/Cf 非空白拒绝），合法空白折叠不变。
3. 巨输入先全量 split/strip 再查长度（200 万空格照折叠成合法
   表达式）。现原始输入封顶 1000 字先行拒绝。
4. `flag_or_none` evil int `__eq__` 恒真，999 读 True（存量
   "关"读开同类）。现 exact bool/int。
5. `judged_epoch_ms` evil float `is_integer` 谎报，5.5 截断读 5；
   evil int 比较钩子让 10^30 过界。现 exact float/int。
6. `epoch_or_none` evil float/int 子类照进判定。现 exact 类型
   先行，再委托 `timestamp_value.judged_epoch`。

判定仍归唯一权威 `src/common/cron_value.py`，无第二套。

## 验证

守卫 `tests/test_cron_check_d_residual.py` 先红 6 后绿 6；
窄回归守卫+cron 首批/b/c 共 20 passed / 4 红，4 红为 venv 缺
croniter、stash 基线同红（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
