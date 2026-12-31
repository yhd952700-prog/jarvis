# ADMIN-CHECK-B 2026-12-27

范围：管理面残留影子/隐形/一致性形状；admin 首批、egress a-d、
owner/scope/allowlist 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/admin_value.py`，消费面 net_guard 与
net_guard_admin 端点。

## 真缺陷与修复
1. **NAT64 本地用 /48 嵌入提取错位**：RFC 6052 /48 把 IPv4 放在
   bits 48..79，旧低 32 位提取把嵌入元数据/回环读成全局后缀
   C 类。现按位提取，well-known /96 不变；discovery 同源受益。
2. **特殊 IPv6 段读全局**：fec0::/10 站点本地、2001:20::/28
   ORCHIDv2、3fff::/20 文档段 is_global 为真读 C。现站点本地
   A 类、后两段 B 类。
3. **evil 键/无界填充**：条目 evil str 子类键在 .get() 跑 eq 钩子
   崩管理端点；host/expires_at 兆字节填充先 strip 拷贝扫描。
   现 exact-str-key 视图、原始长度先判，过期读面同判。
4. **label 影子/分隔 secret**：NFD/NBSP 拼写双呈现，`sk-/ token`
   分隔拆分绕 exact 脱敏（整文 compact 拼回丢词界读良性）。
   现 NFC+Zs 规范呈现（控制/隐形检查在折叠前），相邻 token
   窗口拼回扫描。
5. **load 前缀遮蔽**：前 50 条过期/无效存量行遮住其后全部有效
   条目。现有界扫描至有效上限真正达到。
6. **端点模型无界**：entries/label 等无上限，兆字节先物化才
   判定。现宽松封顶， merely-over-limit 仍走 handler 错误码。
7. **权威一致性**：hostname_shape_ok 下划线标签照过、
   internal_hostname_shape 大小写/尾点读非内网、pin/info
   zone-id 与 secret sockaddr 文本照骑。现全判定。

## 验证
守卫 `tests/test_admin_check_b_20261227.py` 先红 6 后绿 6；
窄回归 admin a/b+egress a-d+allowlist+scope 45 passed，
discovery d/e 9 passed/1 红为 stash 基线同红（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号/真 NAT64 翻译器。
