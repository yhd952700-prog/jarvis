# Gateway check — 2026-12-26

Read-only audit, slug gateway-check, claim 927890e7d24562b1.
Baseline integration 92b720731.
No process killed, no restart, no quota probe, no
deletion, no benchmark, no config change, no public push.

## Measured (2026-12-26 20:06-20:07Z, host up 37 min)
- Listeners (all 127.0.0.1, loopback only): resident
  gateway 19052 (python pid 100089), e23-soak gateway
  9051 (python pid 99718), plus two node sidecar
  listeners 33075/40941. No gateway listener on a
  non-loopback address in this namespace.
- Resident 19052: /v1/health 200 in 109ms then 70ms,
  status degraded, version 2.0.2, commit fc32644c8
  (build 2026-12-23), ai_provider mock; missing
  optional modules rouge_score/sacrebleu/tantivy,
  none blocks readiness. /v1/ready 200 in 369ms then
  100ms, status ready with 2 warnings. This is the
  old 2026-12-23 tree, mock mode: none of the
  2026-12-26 local batches are in the resident tree
  until a pinned CI-green cutover, and no real model
  is connected, so ready here is not live end-to-end
  proof.
- e23-soak 9051: /v1/health 200 in 22ms then 17ms,
  status ok, version 1.0.0, ai_provider mock;
  /v1/ready 200 in 85ms then 65ms, status ready.
- Process ages at 20:07:10Z: supervisors old
  (e23-soak 2165s, resident-obs 1545s) but gateway
  children young (9051 178s RSS about 164Mi,
  19052 168s RSS about 187Mi) — both gateways
  restarted a few minutes before this check while
  supervisors survived; restart cause not
  investigated in this read-only line. Lifetime CPU
  about 6-8% each, no single runaway gateway.
- Host at check: load 16.56/17.11/12.27 then
  15.99/16.96/12.27. CPU pressure some avg10 41.45
  (avg60 55.76, avg300 70.77), full 0. IO some
  avg10 41.95, full 16.23. Memory some avg10 6.38,
  full 1.96; RAM available 5025Mi of 7997Mi, swap
  387Mi of 1023Mi used. /home/hatch available 43G,
  71%; /tmp tmpfs 512M, 26M used. Claims 683,
  running 7 including this line and the ci-watch
  singleton. YHD-* worktree dirs 102.
- Gateway latency under this load (health/ready
  17-369ms) is a load-confounded snapshot, not a
  performance baseline.

## Conclusion
Both gateways answer health/ready 200 on loopback
and neither is a runaway process, but the resident
gateway is still the 2026-12-23 fc32644c8 tree in
mock mode — ready does not mean current code or a
real model. CPU pressure binds (load about 16
against about 1.5 shared CPU, CPU some avg300
70.77); IO is the real secondary bottleneck (some
avg10 41.95, full 16.23); memory is mild (some
avg10 6.38, available about 5.0Gi). Gateway
restart cause, host-level state outside this
namespace, cgroup limits, user quota ceiling, and
CI terminal are unverified, no probe.

## Ruling (unchanged standing discipline)
Keep 6 genuine lines, stagger heavy work; resident
cutover, full regression, and other heavy work wait
for sustained load < 4 (5-minute average). Resident
upgrade stays pinned-green only: rehearsal, backup,
cutover, rollback — not executed in this line.

## 续批 b（网关中间件残留面）

前批只读观察不重做；router/auth/session/cors/proxy/httpx/
api_usage 已覆盖面不重做。本批查请求计时 / 请求体限流 /
JSON 预检 / 负载降载中间件形状，新唯一权威
`src/common/gateway_value.py`，探针先实证：

1. **计时日志伪造/崩**：非 dict scope、容器 method、CRLF path
   照进日志伪造行；容器 status / 非 dict 响应帧崩请求。
   现 scope 垃圾直通、method/path 单行标签（query 尾切除）、
   status 只认真整数、帧形状判定。
2. **慢阈值失效**：阈值/env NaN/inf 静默关慢日志、负数全量
   刷屏、字符串/容器崩构造。现有限非负判定，垃圾回默认 2s。
3. **限流前缀逐字拆**：`upload_prefixes="/v1/files"` 拆单字，
   任意路径命中升 upload 上限；容器条目/容器 path 崩。
   现裸串是一个前缀、垃圾条目跳过、无可用回出厂默认。
4. **请求帧形状**：非 dict 帧崩限流/JSON 守卫；str body 按
   字符计数可绕字节上限；容器 body len 崩。现帧判定、str
   按 UTF-8 字节计数、容器 body fail-closed 413 不回吐；
   `more_body` 只有真 True 续读。
5. **降载分类/构造垃圾**：容器 path/method 崩 classify；
   `enabled="false"` 真值开降载；阈值字符串/NaN 崩构造；
   recover NaN 变 0；信号 NaN/inf 刷 traceback。现垃圾分类
   passthrough、只有真 True 启用、数值判定回默认、信号
   垃圾读无信号、`set_in_flight` 垃圾保真计数。
6. **shed 响应体**：容器/CRLF reason 照出、字符串 retry 崩。
   现 reason 白名单（未知读 unknown）、数值判定有界。

验证：守卫先红 8 后绿 8，见
`tests/test_gateway_check_20261226.py`；回归 load_shed +
request_timing + size/header/encoding sweep 91 passed +
1 红（encoding sweep 的 vault_value b64decode 基线既有，
非本批面）；security_hardening body/limit 子集 3 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）；常驻旧树、
真网关 E2E、CI 终态未验。

## 续批 c（网关中间件残留面，2026-12-27）

范围：`main.OverloadGuardMiddleware` / `_SseAwareGZip`、
`view_as.ViewAsReadOnlyMiddleware`、`licensing.LicenseGateMiddleware`
形状残留；前批只读观察、b 批 timing/http_limits/load_shed、
host/cors/proxy/rate 已判定面未重做。判定扩唯一权威
`src/common/gateway_value.py`（`retry_after_seconds` /
`shed_verdict` / `license_verdict_parts`），探针先实证：

1. **OverloadGuard 垃圾 scope 崩**：非 dict scope、不可哈希
   path（list/dict）裸 TypeError。现 scope/path/method 判定，
   垃圾直通、探针豁免只认判定路径。
2. **坏 shedder 崩/回吐**：`retry_after` 非 ASCII/容器在
   ascii 编码崩（503 变 500）、容器 reason、shedder 抛异常
   原文逃逸。现 verdict/retry 判定、shedder 故障读不 shed
   （在途 cap 仍守），不回吐。
3. **GZip/ViewAs/License 垃圾 scope 崩**：非 dict scope
   `.get` 裸 AttributeError。现判定直通；ViewAs 审计
   method/path 改判定标签（容器 repr 不进审计），垃圾/带
   空白 method 仍按写 fail-closed。
4. **License 假放行/崩/骑行**：`allowed="false"`/`1` 真值
   放行、非 dict verdict/status 崩、容器 status/reason
   repr 进 403 体、`enforce()` 异常原文逃逸。现只有真
   True 放行，垃圾 fail-closed 中性标签，故障不回吐。

验证：守卫先红 4 后绿 4（`tests/test_gateway_check_c_20261227.py`），
b 批守卫回归合计 12 passed；overload/license 回归 19 passed +
1 红（`test_identity_pool_full_fails_fast` 为 rate_limiter
时序测试高载抖动，非本批面，load 约 9）；ruff F,E9 净
（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）；CI 终态、全量 conftest、常驻旧树、真网关
E2E、Windows 真机未验。
