# 计量核查续批 b 2026-12-27

范围：计量残留 exact/secret/无界形状；metering 首批、
billing a/b/c、savings 已判定面未重做，探针只临时目录
先实证。判定仍归唯一权威 `src/common/billing_value.py`。

真缺陷与修复：
1. surrogate bot/model/space 身份照收（usage 判定不拒
   Cs），进账本/信封。现身份/space 拒 Cc/Cf/Cs/Zl/Zp。
2. refusal/error 文本 bidi/surrogate 骑行，evil int
   limit 钩子放行超长文本。现 limit exact 有界、文本
   拒不安全字符，error name/message/reason 中性化。
3. params 良性键下 bidi/surrogate 值骑行 IPC。现
   `_drop_secret_values` 同步丢弃不安全键/值。
4. `record_usage` evil `__bool__` 造 recorded=True；
   Space resolver secret 容器原样进账本。现 recorded
   只认 exact True，space 判定或读 global_legacy。

验证：守卫先红 4 后绿 4；窄回归见 journal
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
