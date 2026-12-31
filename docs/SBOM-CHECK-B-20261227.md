# SBOM-CHECK-B 20261227

范围：SBOM 残留 exact/secret/无界形状；首批（垃圾组件/空许可证/容器名/哈希续行/漏洞垃圾行/generate 重复 pin）、diagnostics 呈现、license-c 清单漂移已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/sbom_value.py`（secret 形委托 `session_value.secret_shaped_text`），`scripts/generate_sbom.py` 委托其 `judged_sbom_text`。

真缺陷与修复：
1. secret/bidi 文本骑行：secret 形组件名/许可证表达式、bidi 名原样上屏且许可证照判 ok；巨填充 strip 无界扫描。现 `_text` 原始长度先判、拒 Cc/Cf/Cs/Zl/Zp 与 secret 形。
2. 无名/无版本组件照 ok、重复组件名照 ok、evil str bomFormat 跑 `__eq__` 钩子、licenses 列表无界。现 name+version 必判定、重复名点名 duplicates、exact 类型先于相等、licenses 封顶 1000。
3. 锁文件内联选项照过：pin 行 `--extra-index-url=` 不报 unsafe；`===` 任意相等、secret 版本照钉；`--hash=sha256:<64hex>garbage` 照算哈希；续行合并平方耗时（4000 行约 1.9s）。现内联非 hash 选项点名（只报选项名）、版本判定、哈希精确形且 malformed hash 计 missing、续行 parts 线性合并。
4. 漏洞报告嵌套无界：20 万空 packages 无界扫描照 pass；secret id 骑行照 pass；无包名低危照 pass；evil source 先跑 eq 钩子。现嵌套扫描封顶、id/package/fixed 判定、exact source 先行。
5. generate_sbom 静默丢行：未钉/直链 URL/选项行被跳过，漂移检查比的是更小的锁；空格名/`===`/secret 名与版本照收；SBOM 重复 JSON 键 last-wins、空组件表/空版本照收、secret 名照收；uv.lock 重复包静默覆盖。现非钉行 fail-closed、名/版本判定、严格 JSON（重复键/非有限常量拒）、空表拒、文件有界、uv.lock 重复冲突拒。真实 requirements.txt（277 pin）/uv.lock（498）/committed SBOM（1040 组件）仍可解析。

验证：守卫 `tests/test_sbom_check_b_20261227.py` 先红 5 后绿 5；窄回归守卫+首批+supply 19 passed、generation parse 子集 2 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；首批守卫 fixture 同步新契约（组件须 version），tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
