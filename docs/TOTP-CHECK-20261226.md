# TOTP-CHECK 20261226 动态码核查

唯一残留形状权威 `src/common/totp_value.py`。totp_core 壳判定
（密钥形/digits/period/counter/码形，TS 核心 security.totp）
与 pyotp 计算权威不重做；vault/oauth/pkce 已覆盖面不重做，
本批查动态码残留面，探针先实证。

真缺陷与修复：
1. `verify_code_at(now=垃圾/NaN/inf)` 抛 ValueError 而非拒绝，
   `now=True` 读成 epoch 1。现 moment 判定（有限非 bool
   epoch、0..2100），坏时刻回 None。
2. otpauth 标签容器/None/空 principal/issuer 以 str() repr
   骑进 URI。现 label 判定（干净文本、≤128、无控制/双向
   控制符），坏标签 ValueError，半启用状态不再落。
3. 备用码张数垃圾崩溃、负数铸零张、bool 铸一张、巨大张数
   铸造 DoS。现 1..32 判定，坏张数 ValueError。
4. 备用码 canonical 剥任意垃圾，`!!CODE!!` 照样匹配存量
   哈希。现只认字母数字+横线/空格分组、canonical 恰 16 位；
   哈希表非字符串行跳过不骑行。
5. 记录 `enabled="false"`/`1` 按真值读成已开启，
   `backup_hashes=123` 让恢复关闭崩溃，余量把非字符串行
   计入。现 enabled 恰好 True/False，畸形 TotpStoreError
   fail-closed（登录面 503）；余量只计字符串哈希行。
6. MfaManager 无重放防护（同码窗口内反复可用）、无限流
   （无限猜测）、unhashable user_id 崩溃、空 id 可启用、
   未知 method 静默、备用码 32-bit 明文比对且垃圾包裹可
   剥。现步单次使用、5 次/5 分钟限流（网关口径）、
   user_id/method 判定、备用码 64-bit canonical 比对
   一次性消费。备用码仍内存明文（enable 后唯一取码面），
   生产路径是网关哈希存储，如实登记。

残留：存量坏记录不回写（删数据待 Hughes 批）；fwire venv
缺 pyotp，dual_engine_totp 2 红父提交同红（环境面），
CI 终态、全量 conftest、常驻旧树、真验证器 App 未验。
