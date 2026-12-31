# STARTUP-CHECK-B 20261228 — 启动残留新形状核查

已覆盖面不重做：桌面启动门/profile//v1/startup（20261226）、
LifecycleManager+启动清扫（20261227）、alembic/migration/compat。
本线探针只临时目录实证，判定仍归唯一权威
`src/common/startup_value.py`（secret 委托 distill
`secret_shaped`、影子键委托 catalog `squashed_key`，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. **巨 int 崩判定**：seconds/millis/epoch/age_limit 对
   10**400 float() OverflowError 崩启动判定。现先界后转换，
   exact 类型，-0.0 归一。
2. **影子敏感/保留键照骑**：apiKey/全角 TOKEN/填充 token/
   csrf_token/jwt 照进 stage extra 与 /v1/startup 载荷，
   全角 elapsed_ms 第二耗时。现影子拼写同键拒绝，影子 host
   不冒充 exact，敏感条目不吃判定帽。
3. **拆分/编码 secret 照骑**：s,k-…/&#115;k-… 照进错误行、
   阶段 extra、状态 detail。现委托 distill 拆分 secret 权威
   拒绝；100% coverage/fish & chips 保留。
4. **垃圾前缀藏真行**：50 条垃圾吃光 errors/failures 帽、
   20 条垃圾 extra 藏真项。现有界扫描 100000 收集判定行至帽。
5. **插件计数不一致**：total=1 beside activated+failed+pending=10
   照骑，failures 行数大于 failed 照骑。现向上对账。
6. **目录剥离合并/evil 崩**：换行/bidi 目录照收、填充路径
   剥成第二目录、evil getattr 崩生命周期。现拒绝不剥，
   getattr 异常读 None。evil str/PUA/VS 文字拒绝。

验证：守卫先红 6 后绿 6；窄回归 startup 四批+status+migration
47 passed / 5 skipped（alembic extra 缺，--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：secret 形/不可见装饰启动文字今后读空，影子敏感键拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
