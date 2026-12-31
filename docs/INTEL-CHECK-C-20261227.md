# INTEL-CHECK-C 20261227

范围：intel 残留 exact/secret/无界形状。intel-check 首批
（client/budget）、intel-check-b（changes/capabilities/scheduling
verdict + intel_value）、store/licenses/proposals、report intel
已判定面未重做。探针只临时目录，先实证全中。

## 真缺陷与修复

1. **secret 骑行判定面**：secret 形 capability title/evidence、
   gap capability/note、change reason、OSV clean_text 原样进
   verdict/存储/报告。现 `intel_value.display_text` 唯一权威
   （secret 形委托 `session_value.secret_shaped_text`，拒
   Cf/Cs/Zl/Zp）；`exact_text` 保持形状判定（GitHub token /
   manifest 是合法 secret 形输入，不误杀）。file_paths 拒
   绝对/穿越/反斜杠/盘符。
2. **evil-eq 造形**：`__eq__` 恒真对象造 budget raise verdict、
   judged_action、summary branch；evil count 崩 judged_indices；
   evil allowed_hosts 容器放行任意 base_url；巨 int timeout
   OverflowError。现全 exact 类型/容器/计数判定。
3. **URL/包名**：https_url 带 secret query、空格、非法端口照收；
   package_name `@a/../../etc`、`a//b`、`a/@b` 照收。现拒
   secret 形/secret 参数名/空格/非 443 端口；包名逐段判定，
   npm `@scope/name` 与 Go 多段合法形状保留。
4. **scan_value 展示面**：single_line secret/bidi 原样、巨串全量
   正则扫描后截断、evil limit 崩；payload_topics secret+重复；
   repo_urls_clean secret 原样且重复 invalid 逐条落库、evil cap
   崩；path_or_none secret 路径照收。现窗口化有界、secret 读空、
   Cf/Cs/Zl/Zp 剥离、topics 去重、invalid 去重单条、cap/limit
   判定。
5. **报告判定回填未判定**：allowed_code=-1 回绕成相反许可证
   显示、99 崩、行列表短缺静默丢行、counts/flags 与 staged
   记录矛盾照收、adoptable/rejected 双计。现 `_judged_plan`
   行形状/代码域/长度 + counts/relevant/adoptable/rejected/
   flags 与 staged facts 逐项对账，垃圾 fail-closed 不产报告。
6. **报告注入**：generated_at/category/quota_notes/proposal/
   unfetched/history 文本换行伪造 markdown 标题、secret 原样
   落盘；表格巨 int 崩、secret 单元格骑行；unhashable repo_url
   崩 token 去重；evil truthiness 事实。现全单行清洗（secret
   读空）、表格 exact 有界、token 只认 exact 文本、事实 exact
   类型。
7. **ScanBudget**：evil int 子类比较钩子与天文 cap 造无限配额，
   as_dict 篡改巨值骑行。现 exact int 有界 1e12，consume/as_dict
   同判定。

## 验证

守卫 `tests/test_intel_check_c_20261227.py` 先红 5 后绿 5。
窄回归（`--noconftest` 高载标注，终态以 CI 为准）：
intel-check 首批/b + leak-c 15 passed；intel flow/osv/gap/
dual-report 27 passed（稀疏树临时补 capability-map 与既有
测试文件跑后撤回，零删除）。ruff F,E9 净。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 GitHub/OSV 账号。
