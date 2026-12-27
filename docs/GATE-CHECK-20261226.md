# GATE-CHECK 20261226
范围: 门禁残留面 takeover 派工闸 + selfupgrade 门禁编排; automation/terminal/shell/canary/selfmod 闸已覆盖未重做
真缺陷: 容器身份 repr 进查询/日志; paused="false" 误阻断; DispatchBlockedError 垃圾崩/回吐;
include_frontend="false" 照跑前端门; only 裸串子串匹配空表; GateSpec 直构垃圾;
golden allowed="false" 假 pass; golden 判定异常崩
修复: 新唯一权威 src/common/gate_value.py 委托 automation_value/dispatch_value
未验: CI终态/全量conftest/常驻旧树/真机自升级; 存量坏行不回写
