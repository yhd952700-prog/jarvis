# SCOPE-CHECK-B 2026-12-27（范围核查续批 b）

范围：scope 残留影子/隐形/拆分 secret/无界/一致性形状；scope 首批
（admin 闩/terminal/runtime 篡改）、session/owner/flag 已判定面未重做，
探针只临时目录先实证。判定仍归唯一权威 `src/common/scope_value.py`
（route 委托 catalog 标签权威、secret 委托 session 权威、env 委托
env_parse/bool 权威）。

真缺陷与修复：
1. route 影子/隐形/secret：NBSP/NFD 拼写双闩、ZWSP/非字符/纯标点照闩、
   secret 及空格/组合标记拆分 secret 照闩、evil str 子类 strip 崩、
   兆填充整段扫描。现规范折叠一身份、隐形/无实质/拆分 secret 拒绝、
   exact str、原始长度先判；真实 tray route（URL+hash）保留。
2. refusal 短语影子：NBSP/ZWSP/全角拼写漏判（不闩、每轮重问），
   evil msg 照判。现 NFKC+Zs/Cf 分隔折叠同判，exact str。
3. expiry 无界：巨 int 崩 float()、1e308 篡改永闩、-0.0 非规范。
   现 exact 有界、判定天花板（now+3600s）外拒绝、-0.0 归一。
4. 闩表前缀遮蔽：600 垃圾行遮住其后有效行、影子重复双行。
   现越过廉价垃圾扫描（封 65536）、规范键首行胜、evil mapping
   钩子不跑（dict.items 绕过）。
5. runtime/terminal evil property：子类 property 崩 push/resolve/bind。
   现形状判定 try fail-closed，resolve 篡改节点不归属。
6. global 管理权一致性：bind_space_scope 全局桶显式
   can_administer=False 被改 True、owner_id 被忽略。现显式值 honoured，
   省略仍本地管理默认；非全局省略仍 False。
7. env 影子：`true`+ZWSP/全角拼写禁用闩。现 truthy_in 同判，
   未设默认开、垃圾禁用不变。

验证：守卫 tests/test_scope_check_b_20261227.py 先红 6 后绿 6；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
