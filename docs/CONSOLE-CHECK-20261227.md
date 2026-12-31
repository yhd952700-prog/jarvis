# CONSOLE-CHECK 2026-12-27

范围：ops 控制台残留面（`src/ai/ops_console.py` OpsStateStore 状态
存储/余额/自愈/暂停接管/control_bot + `src/gateway/ops_console.py`
路由体/错误面）；gateway-e 已判定 console_static、gate 已判定
ops guard verdict 回填，未重做。探针只临时目录先实证全中。判定
唯一权威 `src/common/console_value.py`，严格 JSON/路径委托
atomic_value。

## 真缺陷与修复
1. **重复键翻锁**：状态文件 `{"locked":true,"locked":false}` 后键
   胜出读未锁；损坏文件读空状态静默重置。现严格解析（重复键/
   NaN/超 16MiB 拒绝），损坏在场 fail-closed 读锁定，写拒绝且
   不覆盖原文件。
2. **provider 容器/evil 骑行**：dict provider 的 repr（含 secret）
   进账本与回吐，空/换行/五千字照收。现 exact 有界单行判定，
   垃圾中性拒绝零回吐；读面垃圾 provider 回空名。
3. **存量余额 extras 存活**：更新一字段保留 secret 键与垃圾值。
   现只保留判定过的 alert_ratio/spend_cap/auto_recharge。
4. **自愈事故原样存取**：secret/十万字落盘回吐、非 dict 裸崩、
   篡改存量原样回吐、计数无界。现 exact 发射形状判定（键子集/
   枚举/有界），读面清洗封顶 50。
5. **空格 bot id 绕过**：set 时 strip、查时不 strip，暂停/接管
   检查漏判；存量垃圾键回吐、takeover at=inf 照回。现统一
   bot_key 判定，名单判定封顶，at 有限 epoch。
6. **垃圾 store 路径读 cwd**：空串/点读 `.`、容器裸崩。现
   exact 路径判定中性拒绝。
7. **control 动作/金额回吐**：未知动作原文进错误与审计名、
   容器金额骑审计。现动作枚举判定、金额有限正数判定，错误
   中性。路由体 amount/spend_cap 拒 inf/NaN，auto_recharge
   StrictBool；余额 PUT 垃圾 provider 中性 400（原 500/回吐）。

## 验证
守卫 `tests/test_console_check_20261227.py` 先红 7 后绿 7；
窄回归守卫+s34 ops+fault_selfheal+gateway-e 22 passed / 15 红，
stash 对照同 15 红为稀疏树缺 sidecar 既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
