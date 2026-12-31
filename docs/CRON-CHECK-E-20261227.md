# CRON-CHECK-E 2026-12-27（定时核查续批 e）

范围：定时残留 exact/secret/无界形状。cron 首批/b/c/d 与
schedule a-f/scheduler 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/cron_value.py`，无第二套。

## 真缺陷与修复

1. Zl/Zp 行段分隔、CGJ、变体选择符是同一视觉时区名/表达式的
   隐形影子拼写，此前照收（Zl/Zp 还被 strip 折叠成规范名）。
   现 `_clean_text` 全拒。
2. 时区路径形状（`../etc/passwd`、绝对路径、`Asia//Shanghai`、
   点段、反斜杠）此前过形状门、进 ZoneInfo/错误面原样回吐。
   现段形状判定（存在性仍归 ZoneInfo）。
3. tick 巨 int interval 在 `math.isfinite` 裸崩 OverflowError，
   verdict interval 巨 int 在 float 转换裸崩，1e308 interval
   照收后在 timedelta 构造溢出。现 `_tick_interval_or_none`
   exact 有界（timedelta 可表示上限），垃圾读 raise_value/None。
4. tick staged error facts 真值判定跑 evil `__bool__` 钩子裸崩。
   现 error fact 只认类型名 str/None，其余 fail-closed。
5. tick verdict 返回调用方 dict 别名，判定后改 verdict 即改
   已接受计划。现返回判定拷贝。
6. 双引擎 routines 客户端：classify evil list 迭代造 crons、
   >1000 crons 被 params 判定静默截断成假完整分类；evil
   Mapping 让 routine_space_id/unwrap_response 裸崩。现 exact
   容器/条目/上限，exact dict 信封。

## 验证

守卫 `tests/test_cron_check_e_residual.py` 先红 7 后绿 7；
窄回归守卫+cron 首批/b/c/d+tick 共 27 passed / 8 红，8 红为
稀疏树缺 sidecar/croniter、stash 基线同红（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
