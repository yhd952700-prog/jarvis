# RECEIPT-CHECK-B 2026-12-28

收据字段残留影子/隐形形状核查。首批 receipt-check（2026-12-26，
empty/blank/non-string/overlong/control/gateway cap/persistence）
已判定面未重做。判定仍归唯一权威 `src/common/receipt_value.py`，
Stripe 六个 parse 点与 payment_value 委托不变，不另立副本。

## 真缺陷与修复（探针只临时目录先实证全中）
1. evil str 子类 strip/lower 钩子崩判定 → exact str 才过，钩子不跑；
   原始文本有界 8192，兆级填充不再全量扫描。
2. 全角影子拼写（邮箱/收据号/URL）读空、与真值成第二身份 →
   NFKC 规范一拼写，Zs 填充读普通空格；隐形/bidi/填充/非字符
   任一出现整字段拒绝。URL scheme/host 规范小写，路径大小写保留。
3. 邮箱点垃圾 `a..b@c.com`/`.a@c.com`/`a.@c.com` 照收 → 拒绝。
4. 保留拼写 `null`/`undefined`/`none`/`n/a`（含全角）当真收据号
   呈现 → 拒绝。
5. URL 带账号密码（secret 骑行）、bidi/零宽、下划线 host、
   loopback/私网 IP、localhost 照收 → 拒绝；公网 host/全局 IP 保留。

## 验证
守卫 `tests/test_receipt_check_b_20261228.py` 先红 5 后绿 5 passed；
窄回归 stripe+receipt 两批 15 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：带账号密码/私网的存量收据
URL 今后读空，全角拼写今后规范为一身份。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真 Stripe 账号。
