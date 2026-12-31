# CODE-CHECK-B 20261228 验证码核查续批

范围：验证码残留新形状。code-check 首批（影子/分组呈现、
死重复配对行、备用码重复花两次、未来 last_used_step）、
invite a–f、totp a–b、pairing a–d、mfa 已判定面不重做，
探针只临时目录先实证。判定归唯一权威
`src/common/totp_value.py`（呈现码）、`invite_value`
（存储码哈希/解码）、`device_value`（设备/配对哈希）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
影子验证码在验证面被 CI40/42 ascii_only 回退、编码
呈现码永不匹配、存储哈希拼写永不匹配。

真缺陷与修复：
1. **影子码验证面回退**：CI40/42 为旧断言加 ascii_only，
   全角 TOTP/配对码在 verify/claim 面永不匹配，
   code-check 守卫在 integration 红 2，旧
   pyotp-equivalence/pairing-b 影子拒绝断言与 code-check
   定版矛盾。现删 ascii_only 第二判定，影子折叠恢复；
   旧断言配套改折叠（pyotp 仍算 OTP 本体，呈现码判定
   归 totp_value；折叠数字脚本不增猜测面）。
2. **编码呈现码永不匹配**：实体/百分/QP 拼写的数字码
   与备用码被拒，invite 面早已解码。现呈现码判定先
   解码（委托 invite 解码权威），垃圾仍拒绝。
3. **存储哈希拼写永不匹配**：配对/设备 secret_hash 的
   大写/全角/编码/填充拼写原文比对永不中；一次性/
   备用码存储哈希编码冒号读死，网关备用码大写/填充/
   编码行不匹配且余量把垃圾行计张数、重复拼写计多张。
   现存储哈希规范化到生产拼写，备用码全拼写行同烧、
   余量只计判定去重哈希。
4. **MFA 备用码垃圾前缀藏真行**：10001 条垃圾行吃光
   10000 切片，真备用码 verify/get 读无。现宽扫
   100000 只认判定行；失败戳同宽扫。

验证：守卫 `tests/test_code_check_b_20261228.py` 先红 5
后绿 5；code-check 首批同跑 12 passed；窄回归
pairing-b/d+invite-e/f+totp-b+mfa+device-d 39 passed /
3 红（pairing-b 上标影子配套改后、pairing-d peer_url
2 红为 integration 基线红，非本批引入，旧树同测绿
证明后于 code-check 的 url_parse 变化）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除
（旧影子拒绝断言配套改折叠，非删测降标）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单
+CI 绿轮，本线未删数据）。部署注意：影子/编码呈现码
今后匹配已发码；存储哈希异拼写今后同判一码。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真验证器 App（本机缺 pyotp，OTP 计算 stub，
判定面守卫覆盖）。
