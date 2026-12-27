# NETWORK-CHECK-B 20261227
范围：网络残留面——双引擎 remote_value 适配（listen_port/probe_timeout）
envelope/build/unwrap/client/sidecar/judge + 调用方 verdict 回填 + fact 探针；
network 首批（总线路由/适配/history）、egress（net_guard）、remote-check-b
（模式/绑定/LAN 白名单）、lan 已判定面未重做。探针只临时目录、假 secret 实证全中。

真缺陷与修复（判定唯一权威 src/common/remote_value.py
remote_verdict_or_none；适配迁移共享 contract.py CoreContract 唯一权威，
删本地拷贝信封逻辑，不另立副本，TS 核不动）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space 照收、垃圾信封
   触达 sidecar。现有界单 token，垃圾读 global_legacy，垃圾 build Space
   拒绝，垃圾信封零触达 sidecar。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、secret 键
   params 原样进请求。现全判定 fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap、容器 error repr 回吐、refusal secret
   params 骑行。现中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗为空。
4. transport/sidecar 异常原文（含 secret）回吐、非映射 outcome 崩。
   现只留类型名，malformed fail-closed。
5. verdict 回填未判定：篡改 port 99999/0/-5 照收、timeout nan/inf/9999
   照收、abc 崩 int()/float()、额外 secret 键、ok="false"。现只认 TS 核
   真发精确形状（{ok,value}、port 1..65535、timeout 0.1..30 有限、
   ok 须与 fact kind 一致），垃圾中性拒绝（port 读 None、timeout 回默认）。
6. fact 探针 evil str/int 子类钩子崩且 secret 外抛。现 exact 类型判定，
   子类读 invalid，钩子不跑。

验证：守卫先红 5 后绿 5 passed；窄回归守卫+dual remote（真 TS resident）
+remote-check-b+egress+network 首批 27 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Tailscale/账号。
