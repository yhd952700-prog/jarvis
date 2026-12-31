# 双引擎核查登记（2026-12-27）

范围：双引擎残留面 protocol + client（签名/信封/回环/端口/token/
超时/Node 版本/错误形状）；双引擎 parity、方法 schema、wrapper
判定已覆盖面未重做，TS 判定核心不动。探针先实证。

真缺陷与修复（新唯一权威 `src/common/dual_engine_value.py`，
protocol/client 委托；与 common.loopback 语义区别不变）：

1. int host 读回环：`is_loopback_host(2130706433)` 为 True，
   client 收 int host 后 `":" in host` 崩；bytes/名字/简写形/
   空白/zone 一律不读回环，现只认字面回环 IP 字符串。
2. client 身份垃圾：bool port 读 1、float port 照存、str port
   裸 TypeError、bytes token 照收、容器 host/token 错误回吐
   repr、天文超时照存。现全判定，错误不回吐垃圾值，
   超时封顶 3600s，cancel_event 形状判定。
3. SidecarError 骑行：容器 code 裸 ValueError 回吐、容器
   message 照存、`retryable="false"` 照存、容器 status 照存。
   现 code/message/retryable/status 全判定，message 有界截断，
   错误路径本身不崩。
4. Node 版本崩：容器 `.strip()` AttributeError、天文数字
   int 转换上限裸 ValueError、前导零/尾换行照过。现形状判定
   fail-closed，不回吐不可信文本。
5. 签名输入骑行/崩：容器 nonce/request_id 以 repr 进签名
   材料、str body 裸 TypeError、bool/负 timestamp 照签、
   短 token 照签。现 body/timestamp/nonce/id/token 全判定，
   verify 垃圾读 False 不崩。
6. 响应信封：`protocol: true` 因 True==1 照过、垃圾
   status/expected_id/method 照收或崩、str body 裸崩。
   现入口判定 + protocol 真 int。

验证：守卫先红 7 后绿 7；回归 protocol equivalence +
governance registry + 守卫 25 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 sidecar 进程全流程、Windows 真机。
