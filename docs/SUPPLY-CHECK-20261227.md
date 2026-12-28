# SUPPLY-CHECK 20261227

供应残留面（sbom-check 已判定 supply_chain20 三面形状、generate_sbom
parse/components、diagnostics SBOM 呈现未重做）。判定唯一权威
`src/common/sbom_value.py`，网关消费面 `security_cluster._assess` 同判定。

真缺陷与修复：
1. 锁文件选项行全跳过：--index-url/--extra-index-url/--find-links/
   --trusted-host/-e git+/-r/-c 照 ok，代码来源被换看不见。现选项行
   记 unsafe_options（只报选项名不回值）且 ok=False。
2. 短哈希照过：--hash=sha256:16hex 读有哈希。现须恰 64 hex，
   任一哈希形不对读 missing_hash。
3. 注释里的哈希照数：`alpha==1.0 # --hash=...` 读有哈希。现先剥
   行尾注释再判。
4. 通配版本照钉：alpha==* / ==1.* 读 pinned。现通配读 unpinned。
5. 重复钉不同版本照 ok。现规范名去重判定 duplicates 且 ok=False。
6. NOASSERTION/NONE/false/Unknown 许可证照过。现无许可证令牌不计
   许可证，读 missing_license；MIT OR Apache-2.0 等真表达式照过。
7. 漏洞严重度取低不取高：severity=low + database_specific
   critical/CVSS 9.8 读 pass。现三处取最大判定。
8. 锁文件无界文本照判。现 >1,000,000 字符 fail-closed。
9. 网关截断假 ok：lockfile text 超 20000 被截，尾部未钉行看不见；
   容器 text str() repr 进审计；source 容器 str() 强转。现超长诚实
   422 拒绝、exact 形状直传判定、source 缺省才 osv。

守卫 tests/test_supply_check_20261227.py 先红后绿。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
