# SCAN-CHECK 2026-12-26 扫描核查登记

新唯一权威 `src/common/scan_value.py`（形状判定）；leak_scan 规则本体、
upload_scan TS 判定（security.upload_scan）、intel 编排/预算 TS 判定未重做。
threat-check 已覆盖 skills_guard fail-open/安装决策/缓存，本批不重做。

## 真缺陷与修复（探针先实证）
1. **占位符夹带真秘密绕过导出闸**：`key=***realSecret12345`、
   `key=<realSecret12345>`、`api_key=***abcdef123456` 均零命中
   （正则 `(?!\*\*\*)` 整段放行 + `_is_benign` 见 `***`/`<` 即良性）。
   现值组规则删前瞻交 benign 判定：只认状态词、纯星号、
   `***REDACTED***`、`<redacted>`/占位词形；Bearer/sk-/Authorization
   前导星号不再 evade，完整占位符仍豁免。私钥块大小写不敏感。
2. **scan_text 形状**：bytes 崩 TypeError、list 崩；现 bytes latin-1 扫、
   None/空无命中、其余不可扫描 fail-closed 计「不可扫描」1 处。
   total_hits 负数/字符串/bool 崩或负扣（闸 `>0` 可绕），现清洗计数；
   format_hits 标签换行注入审计行，现单行清洗。
3. **剔除清单形状**：omitted 裸串逐字崩、total/hits 字符串崩、
   name 换行伪造清单行、log_member_name None 崩且路径穿越原样、
   completeness 负数照报。现 omitted_clean 统一清洗（封顶、单行、
   total 由 hits 派生兜底），成员名只取基名，计数非负。
   log_bundle_blocked source/名字单行防审计日志伪造。
4. **upload_scan 事实**：tar 总未压缩量恒 0（炸弹比判定拿假事实），
   现成员 size 求和；盘符/UNC/控制字符成员名不判坏，现判坏；
   非字节 data 崩 TypeError，现 ValueError fail-closed；
   zip/tar 损坏异常面扩（LargeZipFile/RuntimeError/EOF/OSError）。
5. **intel scanner 输入**：repo_urls 裸串逐字拆成 10 个假仓库落库、
   重复无效 URL 重复落库、`write_report_file="false"` 真值写报告文件、
   budget=False 静默换新预算、category list 崩、generated_at list 骑行。
   现裸串是一个 URL、去重保序封顶 1000、只有真 True 写文件、
   budget/category/report_path/repo_root/disclaimer 形状判定。
6. **intel 载荷形状**：full_name/language/description/topics list repr
   骑行、stars bool 读 1/负数、commit_sha/tag/date list 骑行、
   first_seen 非 dict 崩、_record_unavailable 名字/理由换行骑行。
   现 payload_text/stars/topics 清洗有界，坏读 None/回落。

## 验证
守卫 `tests/test_scan_check_20261226.py` 先红（权威缺失）后绿 5；
回归见 journal。`--noconftest` 主机高载如实标注，终态以 CI 为准。

## 残留
存量坏行不回写清洗（删数据待 Hughes 批）；leak_scan 与 scan_value
同为纯标准库，单独打包须两文件同拷；ClamAV 真机、真 GitHub/OSV 未验。
