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

## 续批 c 20261227
范围: ops_guard/automation_gate/canary_gate_judgement 三双引擎门禁适配信封/build/unwrap/client/sidecar + 调用方 verdict 回填 (ops_console owner/export/batch, automation gate/observe, canary_gate); gate a/b 已判定未重做; TS 核不动
真缺陷: 容器 space repr 进 IPC/十万字照收; unhashable method/裸串 params/非映射 response 崩; secret params 骑行; 容器 error repr 回吐; transport/sidecar 异常原文回吐; 垃圾信封触达 sidecar; forbidden_entry=-1 回绕无辜键/bool/越界崩/容器 error 崩; flush/empty/ok="false" 真值; 篡改 automation allowed=True 四闸全关照开; observe bool("false") 放行容器 reason 骑行; canary bypasses_release_gate=True/容器 decision/垃圾 action 落 decision; owner encode 无界递归 evil 子类钩子
修复: 判定扩唯一权威 gate_value (judged_gate_space/method/params 委托 failure_value, 清洗截断/成环/过深 fail-closed; ops/automation/observation/canary verdict_or_none 只认 TS 真形状且与 staged facts 精确对账)
验证: 守卫先红6后绿6; 窄回归 gate a/b/c+dual automation/canary 26 passed, dual ops+observe+automation-check 33 passed/1 skipped (--noconftest高载标注); 真 TS oneshot 合法 owner/export/batch/gate/observe/canary 全通判定; ruff F,E9 净
未验: CI终态/全量conftest/常驻旧树/Windows真机/真账号; 存量坏行不回写不删

## 续批 d 20261228
范围: 门禁残留新形状; gate a/b/c、intent已判定面未重做; 探针只临时目录先实证
真缺陷: 空格token/斜杠点管道命名空间/包裹/变体第二身份照骑gate身份/文本/Space/阻断/路径段; evil dict/str/set钩子崩clean_block/clean_only/gate_path; 影子only名零门空表假pass; 标注行骑clean_tail; bank/pin/ssh敏感键、影子键、标注值骑gate IPC params; 影子重复verdict facts被忽略
修复: 判定扩唯一权威gate_value委托evaluator/participant/metrics/report/mascot/retention; run_gates无匹配明确fail; 深层staged facts不截断
验证: 守卫先红6后绿6; 窄回归gate a/b/c 17 passed、dual automation/canary 9 passed (--noconftest高载标注, 终态以CI为准); ruff F,E9净
未验: CI终态/全量conftest/常驻旧树/Windows真机/真账号; 存量坏行不回写不删
