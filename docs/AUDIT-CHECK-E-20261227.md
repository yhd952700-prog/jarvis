# AUDIT-CHECK-E 20261227

审计残留影子/隐形/一致性形状；audit a/b/c/d、chain/trail/
reconciliation/separation 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/audit_value.py`（影子折叠委托
`principal_names.shadow_fold_text`，secret 判定委托
`session_value.secret_shaped_text`）。

## 真缺陷与修复
1. 影子身份分裂：全角 token 是第二身份，西里尔同形、盲文空白/
   韩文填充后缀、非字符、纯标点照作 token。现 token NFKC 规范
   一拼写，同形/填充/非字符/无实质拒绝（`*`、café 保留），
   原始扫描有界 4096；hash_chain 影子重复拒绝。
2. 文本/消息隐形与拆分 secret：NBSP 是影子空格，非字符照骑
   text/message，`sk- <token>` 照进审计链。现 text NFC+Zs 折叠，
   非字符/填充全拒（`_unsafe`），secret 形 message 脱敏、
   脱不掉读占位符，良性消息逐字保留。
3. details 影子键：全角 `action` 绕 reserved 伪造、全角与规范键
   双字段、非字符键、-0.0 非规范。现键 NFKC 规范、影子重复
   拒绝、reserved 按影子折叠弹出、-0.0 归一。
4. export/projection 拆分 secret：空格/分隔拆分 secret 照骑导出
   与投影。现脱敏后复判 secret 形整值掩码，-0.0 归一。
5. 数字崩/evil 键/影子字段：duration 巨 int 崩 `float()`，
   coverage/verdict evil 键钩子崩，影子 separation fact 被当
   缺席、影子 session_id 被当未知键，stats breakdown 影子双行。
   现界先判、exact 键视图、影子字段读真值且冲突拒绝、
   breakdown 影子行合并计数、epoch/ratio -0.0 归一、
   report/db 路径非字符拒绝。

## 验证
守卫 `tests/test_audit_check_e_20261227.py` 先红 5 后绿 5；
窄回归 audit 五批+chain 32 passed、separation/stats/trail
13 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
