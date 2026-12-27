# 会话核查 2026-12-27（残留面）

范围：登录会话（`src/security/authentication.py` SessionManager/Session）
+ 桌面会话残留（`src/ai/desktop_control/service.py`）。前批自动化/终端/
设备/语音/ACP/浏览器/聊天登记（SESSION-CHECK-B-20261226）不重做；
Hermes 生命周期 TS 判定核心不动。探针先实证。

## 真缺陷与修复

判定仍委托唯一权威 `src/common/session_value.py`（新增
`session_lookup_key_or_none`：铸造 id 可 `-`/`_` 开头，容器永不进
dict.get/错误 repr）。

1. **登录会话 ttl/idle 垃圾**：字符串 ttl 构造不崩、create 才
   TypeError；NaN ttl 铸永不过期会话；bool ttl 读 1 秒；字符串
   idle get 时崩、NaN idle 永不闲置过期。现构造判定（ttl 钳
   [1,30天]、idle [1,7天]），垃圾 ValueError。注册表封顶 10000
   （先清过期，满则拒绝）。
2. **身份/metadata 垃圾照存**：list user_id、空白 user、`role:admin`
   保留名、list metadata、object metadata（repr 骑行）、list ip、
   换行 user-agent（表头注入形）全部照存。现 `Session.__post_init__`
   同判定（principal 归一、params JSON 原生有界、表头文本清洗），
   直构与 create 同门。
3. **查面崩/假活**：list session_id get/end unhashable 崩；
   `is_active="false"` 真值读活会话；`last_activity_at=inf` 永不
   闲置过期；篡改 dict 行让 get/list/end_all/cleanup 全崩
   AttributeError（一坏行杀整表）。现 lookup 判定、只认真 True、
   epoch 有限判定、坏行读无/清理移除。
4. **桌面会话残留**：approval_timeout bool 读 1 秒、字符串照收
   （终端面已判定、桌面面漏）；lock_root 容器 Path 裸崩；list
   session_id 错误带 repr；list space 过滤静默空；Teach owner
   list str() 化成 repr 主体喂录制钩子；execute 调用方 space/bot
   str() 比较、kind list repr 进错误、params list dict() 崩。
   现逐项判定，错误中性，params 走 session params 权威。

## 验证

守卫 `tests/test_session_check_20261227.py` 先红 5 后绿 5；
回归前轮会话守卫+安全合规 135 passed 4 红（本地 venv 缺 nh3 等
既有环境，`--noconftest` 高载标注）；桌面 s3_4 带 AUDIT_DB_PATH
11 passed；ruff F,E9 净。存量坏行只读面清洗/清理移除，不回写
（删数据待 Hughes 批）。CI 终态、全量 conftest、常驻旧树、
Windows 真机桌面未验。

## 续批 c（双引擎会话生命周期契约）

范围：`src/dual_engine/session_lifecycle_judgement.py`
envelope/build/unwrap/transport/sidecar/judge 形状；前批已判定面
不重做，TS 判定核心不动，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
judged_session_space/method/params、session_error_parts，委托
`failure_value` 不另立副本）：

1. envelope 容器 space `str()` repr（含 secret）进 IPC、天文
   space 照收。现只认有界单 token，垃圾读 `global_legacy`。
2. build unhashable method 崩、未知 method 回吐、裸串 params
   崩、secret 键 params 原样进请求、天文 space 照收。现判定
   fail-closed 中性报错，secret 键丢弃。
3. unwrap 非映射 response 崩、容器 error name/message repr
   回吐、refusal params secret 骑行。现全判定中性兜底，真拒绝
   仍 typed，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、非 callable
   transport、sidecar 容器 space/method/params 骑行或崩、非
   映射 outcome 崩。现只留类型名，malformed fail-closed，垃圾
   信封零触达 sidecar；`judge()` params 同判定。

验证：守卫 `tests/test_session_check_c_20261227.py` 先红 5 后绿
5；回归本批+前批会话守卫+双引擎 lifecycle 17 passed、b/b2
守卫 8 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。CI 终态、全量 conftest、常驻旧树、真 sidecar
判定、Windows 真机未验。

## 续批 d（运行时轮次会话作用域）

范围：`src/ai/runtime_scope.py` Principal/Group/System/Scope/
TurnScope（session/turn/fence）/push-pop/bind/ensure/resolve；
前批登录/桌面/双引擎契约已判定面不重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
`scope_id_or_none`/`scope_reason_or_none`/`fence_counter_or_none`，
principal 委托既有规范化）：

1. Principal 空白/换行 secret/十万字/`role:admin` 照收，Group/
   System 同类。现规范化判定，垃圾拒绝零回吐。
2. Scope space/agent、TurnScope session/turn 无界/含空格换行/
   容器照收，Fence 天文计数照收。现单 token 有界判定，
   fence 封顶 2^63-1。
3. `bind_space_scope(space_id=["SECRET"])` str() 化成 repr
   Space，agent/system_reason 垃圾照收；ensure/resolve 同类
   （resolve 回吐十万字/换行 space）。现全判定，空读
   global_legacy，垃圾 ValueError，resolve 垃圾读 None。
4. `push_state(scope="字符串")` 照装、reset 才崩；未知字段
   TypeError 回吐；`pop_state("x")` AttributeError；跨 Space
   拒绝错误回吐 space/agent。现装入即判定，错误中性零回吐。

验证：守卫 `tests/test_session_check_d_20261227.py` 先红 5 后绿
5；回归本批+runtime_scope+owner+前批会话守卫 33 passed
（`--noconftest` 高载标注，AUDIT_DB_PATH 临时库，终态以 CI
为准）；ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。CI 终态、全量 conftest、常驻旧树、
Windows 真机未验。

## 续批 e（Hermes 生命周期 verdict 回填）

范围：`src/integrations/hermes/session_lifecycle.py` verdict
回填面（enabled/validate/allowed/next_title/clean/component/
raise）；双引擎信封（续批 c）、TS 判定核心不动，探针假 judge
临时目录先实证。

真缺陷与修复（判定扩唯一权威 `src/common/session_value.py`：
`lifecycle_verdict_or_none`，只认 TS 核真发形状）：

1. `enabled="false"`/容器 bool() 读真、缺字段 KeyError；
   `allowed="false"` 同类。现只认真 bool，垃圾中性 RuntimeError。
2. validate 错误回吐 source repr（容器 secret 骑行）、action
   垃圾跌穿。现错误不回吐原值，action 只认 valid/invalid。
3. next_title n 字符串/负/1/bool/天文照收（`Base (-5)`、
   `Base (1)`），action 垃圾跌穿。现 n 只认 0 或 2..10^6 真 int。
4. clean segments 越界/十万段产出十万字、裸串崩、take 负/巨
   切错默认词。现段界/段数/总长 120 判定，take 0..5。
5. component `use_session="false"` 读真、start/end 越界
   IndexError 崩。现真 bool + 界内 + 96 封顶 + use_session
   与空段一致；raise source 容器/未知 KeyError 现中性拒绝。

验证：守卫 `tests/test_session_check_e_20261227.py` 先红 5 后
绿 5；回归本批+前批会话守卫 21 passed，dual lifecycle 6 红
为稀疏树缺 sidecar 既有环境（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。存量坏行不回写不删（Hughes 已
批删，须备份+清单+CI 绿轮）。CI 终态、全量 conftest、常驻
旧树、真 sidecar、Windows 真机未验。
