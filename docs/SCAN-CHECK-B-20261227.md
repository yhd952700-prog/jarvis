# SCAN-CHECK-B 2026-12-27 扫描核查续批登记

范围：扫描残留面。scan-check 20261226（占位夹带/scan_text 形状/剔除清单/
upload_scan 事实/intel 输入载荷）、upload-check-b（scan 适配 verdict 回填）、
threat skills_guard 已判定面未重做。探针假调用、临时目录。判定扩唯一权威
`src/common/scan_value.py`，不另立副本；TS 判定核心不动，只修事实提取。

## 真缺陷与修复（探针先实证）
1. **假空绕过导出闸**：evil 对象 `__eq__` 恒真，`scan_text` 读空返回零命中。
   现先 exact 类型判定，非 str/bytes 一律「不可扫描」fail-closed。
2. **evil 子类钩子崩且 secret 外抛**：str 子类 strip、dict 子类 items、
   list 子类 iter、int 子类比较。现 scan_value 全 exact 类型判定，钩子不跑；
   repo_urls 非字符串项读 `invalid`，容器 repr（含 secret）不再骑行落库。
3. **凭据字段零命中**：password/passwd/client_secret/access_token/
   refresh_token/auth_token/secret/token 的 KV 与 JSON 形、Authorization
   ApiKey 方案此前全漏。现新增凭据字段规则（值过良性词过滤，
   `password=configured`/`token=none`/`token_count=` 不误伤），同标签计数合并。
4. **规避视图**：零宽字符插入（`sk-<ZWSP>...`）、全角等号此前零命中。
   现扫描前 NFKC 折全角 + 剥零宽字符（只影响扫描，不回吐原文）。
5. **嵌套压缩包全绕过**：zip 内 zip 的穿越成员/宏/EICAR、zip 符号链接成员、
   gzip 压缩 EICAR、宏启用扩展名（.xlsm 等）此前事实全干净。
   现有界递归提取事实（深度 3、累计读 64MiB，超限/加密成员/深嵌套读
   corrupt fail-closed），条目/总量/穿越/宏/EICAR/OLE 聚合进同一事实集交
   TS 判定；zip 符号链接判坏成员；容器 filename 不信任不崩。
6. **intel 假预算**：ScanBudget 子类覆写 reserve 恒真可绕配额。
   现只认 exact ScanBudget。

## 验证
守卫 `tests/test_scan_check_20261227.py` 先红 4 后绿 4；窄回归
scan 两批+leak+dual upload_scan+be_suggest 22 passed，
upload-check-b+upload guards+diagnostics leak gate 22 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 ClamAV、真账号。
