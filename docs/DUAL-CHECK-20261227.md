# 双引擎核查续批登记（2026-12-27）

范围：双引擎残留面 runtime.agent 镜像守卫 + host_callback
分发器；protocol/client（dual-engine-check）、contract 本体
（contract-check-b）、manifest、TS 判定核心未重做。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/dual_engine_value.py`：
`clean_identity` 有界单 token 身份 + payload 字符串/键上限；
runtime/host_callback 委托，不另立副本）：

1. 身份垃圾照收：十万字/空白垫/控制字符/代理字符 space 照过，
   超长 approval 照收，host 构造器控制/代理身份照收。现
   space/envelope/op/approval/bot/approver/employee/frame id
   全判定 fail-closed。
2. 回吐骑行：未知 op 原样进错误消息（secret/十万字），敏感
   category 原样回吐。现消息只用判定后的规范名/固定文本，
   RuntimeContractError 本身 reason/message/status 全判定，
   容器不 repr 骑行。
3. 扫描绕过/崩：bytes `api_key` 键绕过凭证扫描、evil
   `__str__` 键裸崩、int 键照收、5MB 字符串照收、容器
   bot_id 照收。现非文本/超长键 payload_invalid，字符串
   超上限 payload_too_large，run/bot 身份判定，set 同走扫描。
4. host handle 裸崩：kind 为 list/dict 时 unhashable TypeError
   违 never-raises，handlers 垃圾裸 TypeError。现 kind 先判
   文本，handlers 须映射到 callable，构造垃圾走
   RuntimeContractError；审计回吐控制/代理字符读 None，
   超长文本仍有界截断。

验证：守卫先红 6 后绿 6；回归守卫+runtime contract+
host_callback+host_model_stream+tool_execute 54 passed /
1 skipped（`--noconftest` 高载标注，终态以 CI 为准）；
真子进程 1 例因稀疏树缺 sidecar/ 入口 deselect，为既有
环境面。ruff F,E9 净（见 journal）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真账号。
