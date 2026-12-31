# LICENSE-CHECK-C 20261227

许可证残留核查续批 c：首批/b（verify_oss/inventory/scancode 判定、
唯一权威 `src/common/license_value.py`）、supply/sbom、notice a/b
已判定面未重做，探针只临时目录先实证。

## 真缺陷与修复
1. secret/bidi/巨填充文本骑行：`exact_text` 原始长度先判、拒
   Cc/Cf/Cs/Zl/Zp 与 secret 形（委托 `session_value`）；登记册
   组件名、SBOM 版本、ScanCode 路径同判，`license_family(secret)`
   读空、secret 自兼容读 False。
2. ScanCode 分类子串误判 + evil bool 崩：改 token/短语边界
   （`xagplx`/`gplish` 不再误 block/warn，`agpl-3.0`/`cc-by-nc`
   仍 block），垃圾值 block、缺失/空白 ok，无 truthiness 钩子。
3. 登记册别名回吐：`judged_registry` 只回判定拷贝
   （name/license/acknowledged），额外字段不骑行、原行篡改不影响。
4. 清单漂移形状：items/pins 封顶判定、重复行首行胜、
   unregistered exact 规范名去重、count exact int（bool 不算 1）、
   registry 形状判定、漂移去重。
5. 豁免/扫描无界：allowlist 路径须 repo 相对（拒穿越/绝对/
   通配/重复路径）；findings 去重封顶；scan errors 总量封 10000。
6. 离线签名许可证：载荷判定归 `license_value.judged_licence_*`
   （exact dict、拒额外键、secret/unsafe licensee/edition/features、
   features 封 64 去重、issued_at 真日期且不未来、签名形状）；
   签发同判定拒绝垃圾（expires 既有契约保留：垃圾到期签发但
   永不验过）；evil dict/evil path 不崩不回吐；许可证/吊销文件
   有界读 + 严格 JSON（重复键/NaN 拒绝）；吊销名单 exact 条目
   封 10000、垃圾条目不 str() 骑行；revoked 参数 exact set。

## 验证
守卫 `tests/test_license_check_c_guard.py` 先红 6 后绿 6；窄回归
守卫+b/首批/scancode/oss/upgrade-u6/expiry 52 passed / 1 红为稀疏树
缺 nginx.conf 既有环境（`--noconftest` 高载标注，终态以 CI 为准）；
verify_oss --env GREEN；inventory --check 报既有漂移 2 项
（numpy/prometheus-client 登记册许可证已更新、清单未重生成，
与本批无关，未擅自重生成）；ruff F,E9 见 journal。

残留：存量坏行读面拒绝/清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 ScanCode 全仓、真账号/正式公钥。
