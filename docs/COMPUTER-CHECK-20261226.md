# COMPUTER-CHECK 2026-12-26 电脑控制核查

范围：电脑控制残留面 `src/computer/guard.py`（统一守卫）+
后端工厂/agent-desktop/browser/fake
（`src/computer/backends/{__init__,agent_desktop,browser,fake}.py`）。
windows-check（Win32 观察器/定位/键鼠）、lease/fence、
sandbox、terminal、action-check 已覆盖面不重做。探针先实证。

唯一形状权威 `src/common/computer_value.py`（标签/旗标/时间
委托 `action_value`，限速仍归 `rate_value`）；守卫与后端判定
本身不移位。

## 真缺陷与修复
1. **裸串逐字放行**：`Guard(allowlist="notepad")` 拆成单字
   清单，目标 `n` 照放行；规则 targets、forbidden_markers
   同病（`p` 成禁区标记）。容器 allowlist `str()` repr 成
   身份，None 崩，`allow_unknown_params="false"` 读 True，
   `GuardDecision(allowed="false")` 真值骑行。现裸串是一个
   标签、容器丢弃、旗标只认真 True、变异字段使用时复判。
2. **熔断/新鲜度 NaN 失效**：`failure_limit=NaN` 永不跳闸、
   字符串崩、bool 变 1；`max_observation_age=NaN/inf` 旧观察
   照放行、字符串崩；NaN captured_at 读新鲜；垃圾 clock/
   record_attempt 崩或毒化限速队列。现限额落出厂默认、
   垃圾时间戳/时钟读过期、队列清洗。
3. **参数约束绕过**：number NaN/inf 过 min/max（比较恒假）、
   约束 min=NaN 不拦、max_length=2.5 照过、
   `allowed_values="abc"` 子串匹配放行 `a`、
   `required="false"` 读必填。现有限数判定、约束形状不符
   拒绝、allowed 裸串是一个值、类型严格相等。
4. **页面/审批面**：`check_page_state` 非 dict 崩、容器标题
   repr 扫出 captcha；`check_url` 容器崩且错误回吐整条 URL
   （查询串 token 照出）；`requires_approval` 裸串 params 崩、
   循环 params RecursionError、容器 kind 读不需批准。现
   fail-closed、错误不回吐、循环安全有界扫描、垃圾 kind 必问。
5. **fake 工厂门**：`allow_fake="false"`/1 照造 fake 后端，
   容器 kind repr 进错误。现只有真 True 可造 fake，错误不回吐。
6. **agent-desktop 面**：容器 binary 路径崩、容器 space/
   employee repr 哈希撞 session、timeout NaN 照存、循环
   params 让 forbidden 扫描挂死、set 内嵌 clipboard 漏检、
   scroll dy 字符串崩出 execute/bool 变 1/2.9 截断、type
   容器文本 `str()` repr 进 stdin、急停回调抛错崩出、
   runner 垃圾形状崩、`result.ok="false"` 读可回滚。现全
   判定 fail-closed，写命令不发出。
7. **browser 适配面**：`started="false"` 读已启动、容器
   url/title/text 骑行、垃圾 session 崩、type_text 回读错误
   回吐 selector+明文（凭据面）。现旗标只认真 True、读面
   清洗、错误不回吐、垃圾 headless 落无头。
8. **fake 后端面**：宽高垃圾照存、pages 垃圾崩、key_press
   裸串逐字拆、坐标 bool/float 截断、button=middle 照记、
   key_text 容器崩且明文进 log 与 screenshot 帧。现形状
   判定拒绝，明文只记长度+哈希，帧只带 typed_len/sha256。

## 验证
守卫 `tests/test_computer_check_guards.py` 先红 8 后绿 8；
回归 computer guards/backends-unify/agent-desktop/estop/
click-verify/negatives/automation-batch2/action-check
104 passed（`--noconftest` 高载标注，CI 终态为准）；
automation-groundwork/rate-sweep 9 红在父树同红
（sidecar 环境既有，非本批）。ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真机电脑控制
（Windows 真机/真账号，Hughes 安装后自己接通）。
