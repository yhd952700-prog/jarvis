# POLICY-CHECK-D 20261227 策略核查残留面

判定扩入既有唯一权威 `src/common/policy_value.py`
（judged_policy_space/method/params、policy_error_parts，委托
failure_value 不另立副本）。policy-check a/b/c 已覆盖
policy_value 形状、kernel/enforcement/retention verdict/selfmod
路径、网关 pending/写门、update_policy 契约；member-check-d
已覆盖 member policy 契约。本批查 retention policy 双引擎
契约、authority_mode、网关审批 scope/authority owner 门、
audit_policy 条目 hash 形状。探针先实证。

真缺陷与修复：
1. **retention 契约形状**：容器 space `str()` repr（含 secret）
   进 IPC 信封桶名、天文长度照收；unhashable method/裸串
   params 崩、secret 键 params 原样进请求；unwrap 非映射
   response/error 崩、容器 error repr 回吐；transport/sidecar
   异常原文（含 secret）回吐、非映射 sidecar outcome 崩、
   容器 space/method/params 骑行 sidecar。现全判定
   fail-closed，垃圾 space 读 global_legacy，错误中性兜底，
   异常只留类型名，垃圾信封零触达 sidecar。
2. **authority_mode 形状**：容器 mode `parse_mode`/
   `set_stored_mode` AttributeError 崩；存量垃圾键
   （api_key/十万字 junk）随重写骑行落盘；容器 updated_by
   repr 进设置文件、换行伪造。现容器读 standard、重写只写
   判定字段、updated_by 单行有界；revoke reason 单行判定，
   describe source 白名单。
3. **网关审批 scope/owner 门**：`_approval_read_scope`
   is_root="false" 读 root_view、裸串 principals 原样上屏
   （下游 set() 逐字拆单字主体可见）；list/get/revoke 同面
   裸串拆字+容器 principal repr 匹配；create 去重裸串
   actions 逐字拆、容器 principal/target repr 匹配；
   set_authority_mode `bool(is_root)`——is_root="false" 假
   Owner 可开全权、垃圾 verdict `.get` 崩。现旗标只认真
   True、主体/动作判定条目、垃圾 verdict 403。
4. **audit_policy 条目**：hash_alg 容器入条目、compute_hash
   unhashable TypeError 崩、未知算法错误回吐声明值；
   canon_version 容器/十万字原样进哈希链。现两者 token
   判定（alg 须已知算法），未知算法中性报错不回吐。

验证：守卫先红 5 后绿 **5 passed**；回归 policy a/b/b2/c/d
+ authority_mode **40 passed**，retention 契约子集+
policy approval api **22 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar
retention 判定、Windows 真机、真账号。
