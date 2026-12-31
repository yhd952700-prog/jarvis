# LICENSE-CHECK-D 20261227

许可残留 exact/secret/无界与一致性形状；首批/b/c、notice a-d、
supply/sbom 已判定面未重做，探针只临时目录先实证。判定仍归
唯一权威 `src/common/license_value.py`（路径别名委托
`path_value.alias_component_or_none`，secret 形委托
`session_value.secret_shaped_text`）。

## 真缺陷与修复

1. **影子身份**：CGJ/变体选择符/非字符后缀、NFC/NFD 与 NBSP
   拼写把同一组件拆成两个身份，绕过登记册/SBOM 重复检查；
   纯组合标记名照收。现 `exact_text` NFC+Zs 折叠、隐形拒绝、
   须可见字符，`norm_name` 空格折叠。
2. **未知 AND 项被掩盖**：`MIT AND SomeCustomLicense` /
   Commons-Clause / EPL / CC-BY-SA 此前与登记 MIT 读兼容，
   ScanCode 分类读 plain ok。现表达式判定（AND 全绑、OR
   选择、WITH 绑例外、嵌套括号），未知项不兼容/分类 warn；
   登记自定义许可逐字相等仍兼容，classifier 散文
   （LGPLv2+、The Unlicense）合法面保留。
3. **弱 copyleft 静默**：MPL/EPL/CDDL/EUPL/CC-BY-SA/GFDL 此前
   分类 ok 不列出。现 warn 逐条列出（不硬挡，MPL 登记
   allow 口径不变）；GPLv3/LGPLv2 变体拼写同族判定。
4. **Boost 误 block**：SPDX BSL-1.0（Boost）此前读 Business
   Source block。现 BSL-1.0 判 boost 宽松，BSL/BSL-1.1/BUSL
   仍 block。
5. **allow/restricted 重叠**：同一族同时在两名单此前照过，
   现登记册判定拒绝。
6. **路径别名/穿越**：allowlist 与 ScanCode findings 此前收
   `CON.txt`、ADS 冒号、尾点、`../etc/passwd`、绝对/反斜杠
   路径。现 repo 相对路径判定、段别名委托 path 权威、
   `./` 前缀规范化。
7. **签名许可证日期**：垃圾/基本格式到期日、到期早于签发
   此前照判。现签发/到期须严格 `YYYY-MM-DD` 真日期且到期
   不早于签发；过去到期仍判形（调用方报 expired）。

## 验证

守卫 `tests/test_license_check_d_guard.py` 先红 6 后绿 6；
窄回归守卫+首批/b/c+oss+notice-d 36 passed（`--noconftest`
高载标注，终态以 CI 为准）；c 守卫 substring 断言同步
warn 口径（只加强）；`verify_oss_licenses.py` 实跑 GREEN
（158 分发）；scancode shard 测试 1 红为稀疏树缺目录，
inventory --check 稀疏树缺输入文件，均如实；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 ScanCode 全仓、正式公钥。
