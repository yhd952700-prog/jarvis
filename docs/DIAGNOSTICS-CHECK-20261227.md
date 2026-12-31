# DIAGNOSTICS-CHECK 20261227

范围：诊断残留面——desktop `create_bundle` 输入/日志收集/端口/
就绪探测/URL 清洗/模型行/环境提示/依赖/服务快照/端点探测，
gateway 诊断包 summary/health/readiness/selfcheck/日志/保留
报告/文件名/blocked-omitted 形状、SBOM 与 about 呈现。
firewall-check 已判定面（诊断包 firewall.json 块）、zip-check
verify_bundle 成员判定、leak_scan/redaction 本体未重做。
探针只临时目录先实证。

判定唯一权威 `src/common/diagnostics_value.py`（secret 形状
委托 redaction、端口委托 desktop_value）。

## 真缺陷与修复

1. **日志符号链接逃逸**：`evil.log -> 包外文件` 两包照读入包。
   现 resolved 须在日志目录内（目录本身是链接仍可用），
   license 条目同口径。
2. **尾读无界**：`read_bytes()[-200000:]` 整文件入内存。
   现 seek 只读尾窗；SBOM/license/notices 有界读。
3. **URL 清洗漏凭据**：query/fragment token 照留、容器/坏
   端口崩、非 http(s) 照收。现只认 http(s) 有界 URL 并去
   userinfo/query/fragment，垃圾读 None；端点探测/取端口
   同判定。
4. **端口形状**：裸串 `"8080"` 逐字拆四端口、容器崩、
   ready 探测 repr 拼 URL。现 judged_ports 去重封顶，
   owners 行判定；check_priority evil `__str__` 不再冒充。
5. **网关载荷形状**：safe_mapping 列表崩/裸串拆键/容器
   secret 骑行；health/readiness/summary/retention 垃圾
   崩或骑行；selfcheck `ok="false"` 读通过、计数容器崩、
   findings 无界。现全判定，ok 须真 True 且零严重项，
   findings 封顶 100。
6. **文件名/blocked 形状**：evil strftime 穿越文件名、
   hits 垃圾 total 崩、omitted 非 mapping 崩、member 容器
   骑行、omitted_names 缺 name 崩。现 stamp/member/hits/
   omitted 全判定、total 重算。
7. **SBOM/about 形状**：payload/metadata 容器崩、components
   裸串计数字符、parse_error 原文骑行；`is_root="false"`
   真值下发绝对路径。现全判定，root 只认真 True，license
   条目封顶+有界+ containment，network providers 判定。
8. **create_bundle/build_bundle 输入**：out_path/root/
   log_dir 容器崩、`ports="8080"` 拆字、`probe_network=
   "false"` 照探外网。现中性 ValueError 拒绝零副作用；
   模型行封顶 500、enabled/is_default 只认真值、环境
   提示/依赖行判定、异常只留类型名。

## 验证

守卫 `tests/test_diagnostics_check_20261227.py` 先红 6 后绿
（见 JOURNAL 实测数）；窄回归 `--noconftest` 高载标注，
终态以 CI 为准；ruff F,E9 净；premerge 见 JOURNAL。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
