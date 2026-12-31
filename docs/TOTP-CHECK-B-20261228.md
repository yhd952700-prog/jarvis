# TOTP-CHECK-B 20261228 双重验证核查续批

范围：TOTP/双重验证残留新形状。首批 20261226（时刻/
标签/备用码张数与 canonical、记录 enabled、MFA 用户/
方法）与 code-check 20261228（影子/分组呈现码、备用码
重复行、未来 last_used_step）已判定面不重做，探针只
临时目录先实证。判定归唯一权威
`src/common/totp_value.py`，用户身份委托 principal
权威、标签委托 catalog 标签权威，本地弱文本副本删除。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
巨数时刻崩、影子用户第二账号、垃圾方法花备用码、
密钥文件链接照读。

真缺陷与修复：
1. **巨/evil 时刻**：`10**400` 崩 `float()` 而非拒绝，
   evil int/float 子类造假验证时刻。现 exact 类型、
   先界后转换；备用码张数同 exact。
2. **影子用户/secret 标签**：全角/`human:` 用户与规范
   用户并存第二账号，secret 形标签照进 otpauth
   URI/二维码。现用户委托 principal 权威折叠一身份、
   保留/secret 拒绝，标签委托 catalog 权威。
3. **secret/int facts**：evil str 子类 strip/upper 钩子
   在垃圾存储上造假合法密钥，兆级密钥整扫整解码，
   evil int 比较钩子造假 digits fact。现 exact 有界
   文本（1024 字）、exact int。
4. **网关密钥文件**：symlink 照读穿、FIFO 挂死登录面、
   存量 0644 密钥不收紧、巨文件整读。现 lstat 只认
   普通文件、有界读、读时收紧 0600。
5. **限流影子桶/铸码重复/解密**：记录查找折叠影子
   拼写而限流原文分桶，换拼写即新桶绕 5 次上限；
   限流表随主体无界长；铸出的备用码可重复一对；
   存量 secret_enc 容器靠 str() repr 进解码器、超大
   整解码。现桶身份与记录同口径、过期桶清扫、铸码
   批内唯一、解密 exact 有界文本。
6. **MFA 方法/篡改内部**：垃圾/evil-`__eq__` 方法在
   方法判定前就花掉备用码，全角方法读未知，
   backup_code 方法照验 TOTP；篡改失败戳崩减法、
   未来戳永久钉死，篡改备用码表崩迭代，无 step 面
   的 provider 靠 verify_code 无重放记账永久接受同码。
   现方法先判定（exact 枚举/影子折叠文本）、
   backup_code 只花备用码、失败戳 exact 有限窗内才计、
   备用码表 exact 有界、无 step 面拒绝。

验证：守卫 `tests/test_totp_check_b_20261228.py` 先红
6 后绿 6 passed；窄回归 totp-b+首批+code-check+
dual totp 21 passed / 2 红（本机 tools venv 缺 pyotp
环境基线，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：影子/
`human:` MFA 用户今后折叠为规范用户，secret 形
otpauth 标签今后拒绝，密钥文件 symlink/FIFO 今后
读损坏须换普通文件，垃圾 MFA 方法今后不花备用码。
如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真验证器 App（本机缺 pyotp，TOTP
活体计算未跑，判定面守卫覆盖）。
