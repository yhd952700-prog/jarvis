# POLICY-CHECK-G 2026-12-27

范围：群聊守卫策略残留面（`gateway/a3s.py` classify/check/policy）；
policy a–f 已判定面（policy_value 形状、kernel/enforcement/retention/
selfmod、gateway pending/写门/update、budget/email、gateway
confirm/epoch/metadata）未重做。探针只临时目录先实证。

真缺陷与修复（判定扩唯一权威 `src/common/policy_value.py`
`exact_text_or_none`，密钥形态委托 `redaction.contains_secret`
唯一权威，不另立副本）：
1. 垃圾 channel（`[]`/`0`/`False`/`None`）读 `""`→dm，secret 类
   消息绕过群闸照放行。现只有 exact 有界文本判定，`""` 仍为
   文档口径 dm，垃圾读未知通道拒绝。
2. 容器 channel/kind/sender `str()` repr（含 secret）骑行回复，
   evil str 子类 `__str__` 崩闸且 secret 外抛，十万字照收。
   现 exact 有界判定，垃圾读空/未知，钩子不跑。
3. 容器 body 按 repr 扫描照放行。现正文只认 exact 文本
   （≤200000 字），垃圾/超长扫不了即拒绝。
4. 本地正则漏 Bearer 头、零宽/全角规避、`sk_live_`、PEM 私钥块。
   现委托 `contains_secret` 判定，本地中文标签正则保留。
5. `GROUP_BLOCKED_KINDS` 公开 dict 篡改（删 secret、塞 text）
   直接开闸/误拦且策略清单撒谎。现判定与清单读不可变正本。

验证：守卫先红 5 后绿 5；窄回归 policy a/b/b2/c/d/e/f/g +
enum 群守卫 48 passed（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）；`password is X` 无分隔符明文扫描权威亦不判，
未自创规则。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号/真群聊发送。
