# Webhook 核查续批 c（2026-12-28）

范围：webhook/callback 影子/隐形/evil 残留；首批与 b 批已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/callback_value.py`，身份委托 `usage_value.usage_label_or_none`。

真缺陷与修复：
1. evil str 子类 strip 钩子崩 id/标签/正文/审批/Telegram secret/URL 判定 → exact str，钩子不跑；evil dict 容器照骑 → exact dict 平副本。
2. 全角 id/审批 id 第二身份、bidi 骑行、同形 `admin` 标签照收 → NFKC 一身份，隐形/同形拒绝，café/电话保留。
3. 正文 bidi 控制符骑进显示 → Cc/Cf/Cs/Zl/Zp 剥除，换行/tab/ZWNJ/ZWJ 保留。
4. payload 影子重复键双骑、bidi 键照收 → 键 NFKC 一身份、冲突/隐形拒绝。
5. 表单影子重复字段（Body/Ｂｏｄｙ）双骑 → 键规范一身份，重复拒绝；hook 名全角读垃圾 → 规范读真名，evil 合法集拒绝。
6. counts 全角 status 读零 → 规范读真计数；签名 secret bidi 骑行 → 拒绝。
7. evil float/int 子类钩子崩 epoch/status 判定 → exact 类型探针。

验证：守卫 `tests/test_webhook_check_c_20261228.py` 先红 5 后绿 5；窄回归 49 passed / 5 红为 stash 基线同红（本地缺 tenacity，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：全角身份今后规范为一身份，同形/隐形身份拒绝，含 bidi 的存量 secret 读无效须轮换。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真平台推送。
