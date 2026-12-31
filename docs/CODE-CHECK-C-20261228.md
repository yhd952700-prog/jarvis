# CODE-CHECK-C 20261228 验证码核查续批

范围：验证码残留新形状。code-check 首批/b（影子/分组/
编码呈现、存储哈希拼写、重复行、垃圾前缀）、invite
a–g、totp a–b、pairing a–d、mfa 已判定面不重做，探针
只临时目录先实证。判定归唯一权威
`src/common/totp_value.py`（呈现码）、`invite_value`
（存储码哈希/身份）、`device_value`（设备哈希）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
一面已折的拼写另一面拒绝、同一已发码永不匹配。

真缺陷与修复：
1. **变体连字符分组照拒**：invite 一次性码面早已折
   ‐/‑/‒/–/—/−/－ 到已发「-」，数字码（TOTP/配对）与
   备用码面拒绝同一复制拼写。现呈现码判定同折；
   连排/首尾分隔仍拒绝（备用码连排此前照剥成匹配，
   现与数字码面同判拒绝）。
2. **隐形填充插入照拒**：invite 面早已剥不可见填充/
   变体选择符插入，数字码面拒绝。现同剥；双向控制符
   仍拒绝，绝不剥成匹配。
3. **存储哈希空白填充读死**：空格/tab 填充的存储哈希
   早已规范化，NBSP/换行填充的同一哈希读无活码
   （一次性/备用与设备 secret_hash 两面）。现同为填充
   规范化；内部空白仍拒绝。
4. **invite 裸邮箱身份被拒（基线红配套）**：principal
   权威保留的裸邮箱被 secret 形状扫描拒绝，invite-check-f
   守卫在 integration 基线红。现委托 principal 判定
   豁免裸邮箱，标注/secret 拼写仍拒绝。

一次性码空格分组与 invite-e 定版（自由文本空格不哈希）
冲突，未改，如实记录。

验证：守卫 `tests/test_code_check_c_20261228.py` 先红 4
后绿 4；code-check 首批/b/c 同跑 15 passed；窄回归
invite e/f/g+totp+pairing-d+mfa+device-d 47 passed /
1 红（invite-f 裸邮箱基线红，本批配套修复后
code-c+invite-f 11 passed；`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单
+CI 绿轮，本线未删数据）。部署注意：变体连字符/填充
插入呈现码今后匹配已发码；NBSP/换行填充存储哈希今后
同判一码；备用码连排分隔今后拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真验证器 App（本机缺 pyotp，判定面守卫覆盖）。
