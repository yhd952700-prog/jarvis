# GATE-CHECK 20261226
范围: 门禁残留面 takeover 派工闸 + selfupgrade 门禁编排; automation/terminal/shell/canary/selfmod 闸已覆盖未重做
真缺陷: 容器身份 repr 进查询/日志; paused="false" 误阻断; DispatchBlockedError 垃圾崩/回吐;
include_frontend="false" 照跑前端门; only 裸串子串匹配空表; GateSpec 直构垃圾;
golden allowed="false" 假 pass; golden 判定异常崩
修复: 新唯一权威 src/common/gate_value.py 委托 automation_value/dispatch_value
未验: CI终态/全量conftest/常驻旧树/真机自升级; 存量坏行不回写

## 续批 b 20261227
范围: 双引擎 sidecar 安全门 src/dual_engine/gate.py 残留面; takeover/selfupgrade 已判定未重做; TS gate 契约核不动
真缺陷: enforce_space 垃圾(0/""/None/[])关掉 Space 层 fail-open; 容器身份/操作 str() 读成合法放行;
垃圾登记表崩/归属容器 repr; category 容器 repr 扫描; 密钥扫描循环/深嵌 RecursionError 崩、
容器键 repr 进路径、数字密钥值(token=0)漏检; 审计事件原样带容器/密钥形状;
源码扫描垃圾崩、裸串路径逐字迭代; ACP 容器拼写 str() 碰撞判定
修复: 判定扩唯一权威 gate_value(gate_enforce/gate_registry_owner/gate_path_segment), gate.py 全判定 fail-closed
未验: CI终态/全量conftest/常驻旧树/Windows真机/真sidecar; 存量坏行不回写不删
