# SANDBOX-CHECK-B 20261227 沙箱核查续批 b

范围：双引擎 security 适配层（envelope/build/unwrap/client/sidecar）
+ sandbox_policy verdict 回填。sandbox-check 首批形状门、policy-check
binds/roots、plugin-check-c sandbox models/store、TS 安全核判定未重做，
探针先实证。判定扩唯一权威 `src/common/sandbox_value.py`
（judged_sandbox_space/method/params、sandbox_error_parts 委托
failure_value、parsed/blocked/mounts/env/refusal-reason 判定）。

真缺陷与修复：
1. space 100k 照收、method unhashable 崩、未知 method 回吐 secret、
   params 裸串崩且 secret 键骑行。现全判定，垃圾 space 读 missing、
   未知 method 中性拒、secret 键丢弃。
2. unwrap 非映射崩、容器 error repr 回吐、拒绝 reason secret 骑行。
   现中性判定，真 TS 拒绝仍 typed 带蛇形 reason。
3. transport 异常原文 secret 回吐、sandbox_validate 裸 config 崩、
   sidecar 垃圾信封触达、outcome 非映射崩。现只留类型名，垃圾零
   触达 sidecar，malformed fail-closed。
4. verdict 回填 fail-open：split parsed 长度 2/5 照收；blocked
   reason 垃圾/缺失读 None=安全；mounts 空 host 照收；env secret
   名 allowed 骑行；validate 垃圾 result 读空 mounts/env 假通过、
   非映射崩。现 parsed 恰 3、reason 垃圾读 invalid_verdict 阻断、
   mounts/env 形状判定、secret env 名丢弃、垃圾 verdict 中性拒。

验证：守卫先红 5 后绿 5 passed；回归 sandbox 首批+本批+policy
23 passed、dual security 真 sidecar 4 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 gVisor/Docker。
