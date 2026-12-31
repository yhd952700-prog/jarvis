# SELFCHECK-CHECK 20261227

范围：升级自检残留面 `src/upgrade/selfcheck.py`（配置/入口/报告/
启动探针与契约校验回包）；redteam 自我安检、upgrade a/b 已覆盖面
未重做，探针先实证。判定扩唯一权威 `src/common/upgrade_value.py`
（busy_timeout/点分模块名/属性名/数据路径/期望表）。

## 真缺陷与修复
1. **配置垃圾照收**：`check_service="false"` 真值照跑服务、
   `busy_timeout_ms` 字符串/容器拼进 PRAGMA f-string 崩或误报
   数据库坏、容器 service_module/attr、垃圾 startup 照收。
   现直构判定拒绝（busy 只认真 int 0..600000、模块点分标识符）。
2. **裸串路径逐字拆**：`data_paths="/tmp/..."` 逐字拆，含 `/`
   时扫整个文件系统；容器 app_root/条目 Path() 裸崩。现裸串/
   单个 Path 是一个路径，垃圾入口人话 ValueError 不回吐。
3. **期望表垃圾崩**：非 dict `.items()` AttributeError、容器表名
   骑行、裸串表名逐字拆。现整单判定，裸串是一个表。
4. **报告/问题骑行崩**：`ok="false"` 原样回吐、NaN 计数、dict
   issue 崩 to_dict、容器 kind（含敏感字段）原样骑行。现直构与
   to_dict 双清洗，旗标只认真 True、计数判定、敏感键剥离。
5. **篡改回包假放行/崩**：启动探针回非 StartupReport 崩
   to_dict、`ok="false"` 真值读服务好、容器 reason 骑行、字符串
   startup_seconds 格式化崩；契约校验回垃圾形状 AttributeError
   崩整个自检。现回包形状判定，垃圾读自检失败不崩不假报。

## 验证
守卫先红后绿 6 passed；upgrade a/b+本批守卫 17 passed；
test_upgrade_selfcheck 子集 19 passed、1 红为 Go 引擎二进制
缺失既有环境（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 残留
存量坏行不回写（删数据待 Hughes 批）；dataguard 内部 sqlite
打开口径归其批次；CI 终态、全量 conftest、常驻旧树、真升级/
Windows 真机未验。
