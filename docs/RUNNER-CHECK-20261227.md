# runner-check 20261227

Hughes令收尾不许挂：旧 runner-check claim
`3d11a8904bba4413` 心跳停滞 3 小时以上、journal 与
worktree 均不在，判定 stale 释放转移，本线重新 claim
同 key bind 收尾。

范围：双引擎 code-runner judgement 适配残留面
envelope/build/unwrap/client/sidecar/judge；桌面网关
_runner（shutdown-check 已判定）、沙箱执行、TS 判定
核心未重做，探针先实证。

真缺陷与修复（判定唯一权威 `src/common/runner_value.py`，
委托 `failure_value`）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍
   `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃，真 typed 事实
   （phase/int value 行）保活。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐、拒绝 params secret 骑行。
   现中性判定，真 TS 拒绝仍 typed 带 reason，params
   清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar 构造、非映射 outcome 崩。现只留
   类型名，垃圾零触达 sidecar，malformed fail-closed。
5. `judge()` 裸串 params 崩、非映射 verdict 回调用方
   崩。现 params 同判定不裸 `dict()`，verdict 须映射。

验证：守卫先红 4 后绿 4 passed；回归 runner+dual
code-runner+anomaly 13 passed（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。

## 续批 d（20261227）

范围：runner 残留 exact/secret/无界与 verdict 对账形状；
首批 envelope/build/unwrap/client/sidecar/judge 容器与
secret 键已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/runner_value.py`（secret
形委托 `session_value.secret_shaped_text`），TS 核心仍是
判定权威，本批只对账回填不重做判定。

真缺陷与修复：
1. params 只删 secret 命名键：无辜键下 secret 形值、
   bidi、未知额外键照进 IPC，phase/error_source secret
   形照骑，巨 int value 串无界进 TS BigInt。现只留已知
   typed-fact 键、exact 类型、secret/unsafe 拒绝、int
   fact 有界十进制；space secret/bidi 拒绝。
2. verdict 只查映射：evil dict 钩子、浅拷贝别名、
   secret 额外键、巨 action 照回，且不与 staged facts
   对账——篡改可把不可用读 proceed、失败读成功、
   clamp 编造、raise source secret 回吐。现 exact 有界
   且与 staged facts 逐项对账，judge() 必传 facts。
3. unwrap evil dict get 造 ok、error message secret
   原样进拒绝、sidecar 异常 message secret 骑行、
   message property 钩子可跑。现 exact dict、error
   parts secret 中性化、只读存储字段。
4. TS facts 无界/回吐：巨 digit 串进 BigInt、任意
   error_source/phase/method 原样回吐、巨 space 照收、
   非对象 request 崩。现有界判定、中性报错。

验证：守卫 `tests/test_runner_check_d_20261227.py`
先红 4 后绿 4；窄回归守卫+首批+dual code-runner
13 passed（`--noconftest` 高载标注，终态以 CI 为准）；
TS sidecar node 6 pass；旧守卫 fixture 同步新契约
（真 phase/facts），tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 sidecar 账号。
