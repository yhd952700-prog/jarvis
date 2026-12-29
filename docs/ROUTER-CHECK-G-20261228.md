# ROUTER-CHECK-G 2026-12-28

范围：路由残留主权/驻留、外国禁止分发、JP/KR/CJK 禁带出/
截图、SCI/HIPAA、no-copy/download 复合、share_data 否定、
审计 pin_code、headers 影子重复、saved-model 影子 enabled、
grade/delivery/scope 包裹拼写。router a–f、sensitivity a–e、
classification a–b、route 已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/router_value.py`
（影子词委托 retention，不另立副本）。24 家嘲讽按 Hughes 令
常开到变态真狠。

## 真缺陷与修复
1. 主权/驻留照走云端：sovereign_data/data_sovereignty/
   in_country_only/domestic_only/data_localization 及
   data_residency=eu_only、residency=china_only、
   location=in_country_only、jurisdiction=domestic_only
   读不敏感。现留本机；region/data_residency=eu-west、
   public 仍不敏感。
2. 外国/CJK 禁止分发照骑：diffusion_restreinte/
   ne_pas_diffuser/nicht_weitergeben/no_distribuir/
   non_divulgare/niet_verspreiden、厳重注意/持出禁止/
   複写禁止/転送禁止/閲覧注意、반출금지/복사금지/
   전달금지/사외비、禁止带出/禁止截图/禁止录屏/未公开/
   未发布/内幕信息/员工名单/工资单 读不敏感。现留本机；
   tlp_clear/local_news/board_game/training_data/
   distribution_statement_a/amber_alert 仍不敏感。
3. SCI/HIPAA 与 no-copy/download 复合漏判：sci/ts_sci/
   codeword_protected/protectively_marked/hipaa/gdpr_data/
   ccpa_data、no_copying/no_printing/no_download(s)/
   downloads_forbidden/copying_prohibited/
   process_on_device 读不敏感。现留本机。
4. share_data=false 读放行。现 share 限定键补 data/
   information/record；share_count=0、share_data=true
   仍不敏感。
5. 审计 pin_code 照骑日志。现 pin/pass/otp/recovery/
   verification/auth/login code 键同 secret 键丢弃；
   author 保留。
6. headers 包裹/斜杠双身份：[X-Route]/X/Route/«X-Route»
   与 X-Route 异值并存。现影子 squash 一身份异值拒绝。
7. saved-model 影子 enabled=false 复活：[enabled]/
   en4bled/enabled•=false 时记录照进路由。现影子词
   委托 retention 同判禁用。
8. grade/delivery/scope 包裹/leet 存量拼写读未知：
   [pinned]/p1nned/pinned。、[failed]/f41led、[L3]/l3/
   L3。现读真词；garbage/L9 仍拒绝/读 None。

## 验证
守卫 tests/test_router_check_g_20261228.py 先红 6 后绿 6；
窄回归 router a–g + route + sensitivity b–e +
classification a–b 75 passed/1 红（router-c savings
atomic_write 拒 /tmp/pytest-of-root 环境基线，非本批
引入；--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述声明今后留本机，
headers 影子异值重复今后拒绝，影子 enabled=false 今后
禁用。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真模型/账号。
