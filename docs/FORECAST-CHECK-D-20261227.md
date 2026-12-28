# FORECAST-CHECK-D 20261227

范围：forecast 残留 exact/secret/影子/一致性形状；首批适配/verdict、b 步数/样本/Result、c exact/secret/拟合一致性、presentation/metrics 已判定面未重做，探针只临时目录先实证全中。

真缺陷与修复（判定唯一权威 `src/common/forecast_value.py`）：
1. **垃圾 basis 崩溃**：`basis_points="x"`/None/list/dict 在拟合环比较裸崩 TypeError，evil-int `__ge__` 钩子先于类型判定运行。现 exact int 有界判定前置，垃圾读 None。
2. **evil 键钩子**：verdict/信封/outcome 的 `set(value)` 跑 evil str 子类键 hash/eq 钩子。现 exact str 键先判。
3. **隐形插入 secret 骑行**：变体选择符/非字符/CGJ/NBSP 插入的 secret 绕 exact 脱敏进 params/error name/message/reason/params，影子 space 照收。现隐形类全拒 + 去 Zs compact 后 secret 判定，error params 同筛。
4. **类型名骑行**：以 secret 命名的类经 steps/values 类型事实原样进 IPC。现类型名只认有界标识符判定，垃圾读 other。
5. **影子 Space**：NFD/NFC 拼写是两个 Space 身份。现 NFC 单一身份。
6. **信封别名回填 + -0.0**：判定后改调用方 result/outcome 即改已接受信封；-0.0 projected/confidence 非规范。现有界 plain 拷贝、-0.0 归一 0.0。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
