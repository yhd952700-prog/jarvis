# DURATION-CHECK 2026-12-28

范围：时长残留新形状；duration 首批（信封/verdict）、
duration-sweep、ttl a-e 已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/duration_value.py`
（judged_duration_number/window/default、judged_days），
ttl 本地窗口/default 副本删除委托之，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：影子拼写直走
duration 面、垃圾 default 读 inf、add_days 崩。

真缺陷与修复：

1. **影子/evil 时长直走 duration 面**：全角/阿拉伯数字、
   `1_000`/`+60`/`060`/`6e1`、evil 子类/对象 `__float__`
   钩子经 float() 探针照收，绕过 TTL 形状门的所有直调面
   （cooldown/pump/observe/retention/queue/throttle/warmup/
   oauth/alerts/permission/checkpointer/jwt/scheduler）全中。
   现 exact int/float/Decimal + 规范十进制文本（填充
   `" 60 "` 与 Decimal 既有契约保留，-0.0 符号双引擎
   钉住契约保留）。
2. **垃圾窗口/default**：inf/NaN/str/bool bounds 与
   low>high 照进 TS facts 与 verdict 核对；inf/NaN/huge/
   bool default 在垃圾输入时原样骑出 or_default/clamped
   （永久/崩溃时长）。现窗口垃圾读出厂界、default 判定
   钳入窗口、垃圾 default 读 low。
3. **timeout 同病**：影子文本、evil 钩子、inf high 无界
   放宽等待上限。现委托 duration 判定（文本仍只限
   or_none/judged 面）、垃圾 high 读一天帽。
4. **tray 本地 duration 副本**：NaN low + inf high 读 inf、
   inf default 读 inf。现窗口/default 委托 duration 权威，
   值面 exact 数字不变（字符串仍拒）。
5. **builtin add_days**（2026-12-27 残留）：bool 读 1 天、
   float 移小时、str/huge/inf 崩、evil 钩子造假、结果
   溢出崩。现 judged_days（exact 整数/整值 float、100 年
   帽）判定，垃圾/溢出读中性 ValueError 不回吐原文，
   days_added 回判定整数。

验证：守卫 `tests/test_duration_check_20261228.py` 先红
（judged_days 缺失收集错）后绿 6 passed；窄回归 duration
双引擎/sweep/首批 + ttl d/e + timeout 两批 + tray-b
63 passed（`--noconftest` 高载标注，终态以 CI 为准；
ttl guards 1 红 cachetools 缺失环境基线）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：影子/evil 时长今后
拒绝读 default/None，垃圾窗口读出厂界，垃圾 default
钳入窗口，add_days 非整天数今后报错。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
