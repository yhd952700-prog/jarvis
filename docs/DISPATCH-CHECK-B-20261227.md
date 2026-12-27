# DISPATCH-CHECK-B 20261227

派活残留面续批。dispatch-check 20261226（a2a 队列 +
Paperclip 派单写面）/ delegate-check 未重做；本批查
governance dispatch 双引擎契约与派单读面/错误形状，
探针先实证。判定扩唯一权威 `src/common/dispatch_value.py`
（委托 failure_value，不另立副本）。

真缺陷与修复：
1. envelope 容器 space str() repr（含 secret）进 IPC、
   天文长度照收。现只认有界单 token，垃圾读 global_legacy。
2. build_request 容器 method unhashable 崩、裸串 params 崩、
   secret 键 params 原样进请求。现判定 fail-closed 不回吐，
   secret 键丢弃。
3. unwrap 非映射 response/error 崩，容器 error name/message
   repr（含 secret）进抛错。现全判定中性兜底。
4. 非 callable transport、transport/sidecar 异常原文
   （含 secret）回吐、非映射 sidecar outcome 崩、容器
   space/method 骑行。现只留类型名，malformed fail-closed。
5. DispatchError 容器 status/code/message 原样骑行；
   wake/claim 视图篡改行 int() 崩、repr 行（含 secret）
   直达前端；watchdog attempt 同崩。现判定文本/计数，
   repr 行读空，存量坏行不回写不删。

验证：守卫先红 5 后绿 5 passed；回归 dispatch 守卫 +
governance + paperclip 30 passed，2 error 为 --noconftest
缺 conftest 环境（高载标注，终态以 CI 为准）；ruff F,E9 净。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 sidecar 判定。存量坏行不回写（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。
