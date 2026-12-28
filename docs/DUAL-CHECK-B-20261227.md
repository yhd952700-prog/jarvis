# DUAL-CHECK-B 2026-12-27 双引擎核查续批 b

范围：双引擎残留 exact/secret/bidi 形状——唯一权威
`src/common/dual_engine_value.py` 本体 + protocol/client/supervisor/
runtime 消费面。dual-engine-check（protocol/client 形状）、dual-check
（runtime/host_callback）、engine-check-f 已判定面未重做。探针只临时
目录先实证。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复
1. evil 子类钩子照跑：evil float inf 超时读 1.0、evil len 令十万字
   身份过关、evil encode 消息变 secret、evil int 端口 format 变
   secret、evil PathLike 返 secret 路径。现唯一权威全 exact 类型，
   路径只认 exact str/具体 Path，钩子永不跑。
2. secret/bidi 骑行：secret 形 space/op/nonce/request_id/消息/路径
   照进 IPC/错误面/状态。现 secret 形（委托 redaction.contains_secret）
   与 bidi 控制符一律拒绝；secret op 读 op_unknown 不回吐。
3. 签名绕过：evil header strip() 返回正确签名照验过。现 header
   exact str。method evil eq 冒充已知方法、未知方法回吐 secret，
   现 exact 且不回吐；SidecarError code/retryable exact。
4. build_request 身份照信：secret request_id/nonce/space_id 进签名
   body、天文 timestamp 照签、evil dict params。现全判定，
   timestamp 封 2100，params exact dict。
5. parse_response 非严格 JSON：重复键 last-wins、NaN、深嵌套崩、
   secret 错误消息骑行。现严格 JSON（重复键/常量拒、RecursionError
   中性），secret 消息读中性 sidecar error。
6. client cancel 钩子崩回吐 secret、"false" 读取消、超时回吐 method。
   现委托 judged_cancelled 唯一权威（垃圾取消态 fail-closed 取消，
   property 钩子不崩），超时文案不回吐 method。
7. supervisor 配置 evil 比较钩子绕 backoff 对账、evil 时长/路径照存。
   现时长走 clean_timeout_s 唯一权威并存判定 float，路径/可执行
   exact 判定。

## 验证
守卫先红 7 后绿 7 passed；窄回归守卫+dual-check+dual-engine-check+
restart 两批+sidecar 52 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净。未验：CI 终态、全量 conftest、常驻旧树、
真 sidecar 进程、Windows 真机、真账号。
