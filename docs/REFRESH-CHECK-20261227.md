# REFRESH-CHECK 2026-12-27

刷新残留面核查。auth-refresh/oauth-refresh/token/renewal/
snapshot(云备份)/approval 台账重读已覆盖面不重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/refresh_value.py`）

1. **健康快照假新鲜/崩/单飞卡死**：provider `snapshot_at=inf`
   读新鲜永不刷新、容器 stamp 崩、`in_flight="false"` 真值
   永久挡刷新、非 dict 快照/回包崩且单飞卡 True。现 stamp
   判定（有限过去 epoch，未来/垃圾读无快照）、旗标只认真
   True、快照只认 dict，垃圾回未知不卡死。
2. **依赖/构建信息退避永不结束**：`failed_at=inf` 退避窗恒真
   永不重试，容器 stamp/snapshot 崩 memory/peek，`missing`
   垃圾行崩整表，非 dict 回包崩且单飞卡死。现退避只认判定
   过去 stamp 窗内，check 清洗（missing 只留 dict 行），
   非 dict 回包读未知+退避。
3. **刷新超时垃圾**：`_run_refresh` 串/容器超时崩 wait_for，
   NaN/inf 读无超时，负数假超时。现判定有限正数，垃圾回
   默认 2s，天文钳 3600s（探针/控制池同口径）。
4. **白名单刷新缓存裸串拆字**：缓存 hosts 为裸串时逐字拆成
   单字主机集、entries 裸串拆字。现缓存形状判定，垃圾重读
   文件 fail-closed，绝不拆字。
5. **外部请求标红刷新崩/骑行**：容器 floor/qty/margin/catalog
   行崩整面，容器 target_currency（含 secret 字段）repr 进
   flags。现 floor/catalog/lines/qty/moq/margin 全判定，
   无法复核标红 fail-closed，文案不回吐垃圾。

## 验证

守卫 `tests/test_refresh_check_guards.py` 先红 6 后绿 6；
回归 external-requests 53 passed 5 skipped、net-guard
residual 18 passed、system-health-degrade 6 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
