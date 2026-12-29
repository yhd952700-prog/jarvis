# ROUTER-CHECK-H 2026-12-28

范围：路由残留第三方/供应商/跨境复合、政府专用与缩略/CJK
标记、opt-out/do-not-sell 与训练/跨境否定、否定/肯定同义词、
allowed_regions 驻留、设备影子 active、能力/模型/headers
影子重复、审计 PII 键、包裹 scope/task 拼写。router a–g、
sensitivity、classification、route 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/router_value.py`，不另立副本。24 家嘲讽按
Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 第三方/供应商/跨境复合照走云端：no_third_party/
   third_party_forbidden/vendor_forbidden/
   no_cross_border_transfer/air_gapped_only/
   china_data_localization/dual_use_data/
   minimum_necessary_data/for_law_enforcement_use_only/
   government_use_only/federal_use_only/agency_use_only/
   official_use 读不敏感。现留本机；third_party/vendor_id/
   cross_border/government_news/federal_reserve/agency_news/
   official_statement/software_localization/dual_use_research/
   board_game/executive_summary/public 仍不敏感。
2. 缩略/CJK 标记漏判：ephi/spii/ouo/les/ssi/ucni、
   nur_fuer_den_dienstgebrauch/uso_oficial、商密/マル秘/
   厳秘/극비/비밀/仅限授权人员/授权人员专用/指定人员可见/
   不得拍照/严禁拍照/禁止录音/不得截屏/禁止截屏 读不敏感。
   现留本机；tlp_clear/training_data 仍不敏感。
3. opt-out/权限否定漏判：data_training=false、
   cross_border=false、opt_out/opted_out=true、
   do_not_sell=true、cloud_allowed=nope/forbid/prohibit/
   disallow、confidential=yep/"2"、local_only/sensitive=
   enabled、allowed_regions=[eu_only] 读放行。现留本机；
   cross_border_count=0、opt_out/do_not_sell=false、
   confidential=false/no、cloud_allowed=yes、
   allowed_regions=[eu,us]、region=eu-west、share_count=0
   仍不敏感。
4. 设备影子 active=false 照响铃：[active]/act1ve=false 旁
   active=true 仍读 active。现影子同判静默。
5. 影子重复双身份：capability Vision/v1sion/【vision】/
   vision•、model Qwen/qw3n/【qwen】、headers X-Route/
   X-R0ute 异值、attachment a.txt/【a.txt】/a.txt• 并存。
   现一身份（headers 异值拒绝）。
6. 审计 PII 键照骑：cvc/card_number/iban/ssn/
   social_security_number/drivers_license/routing_number/
   tax_id/ein/date_of_birth/mother_maiden_name/
   security_answer 照进日志。现同 secret 键丢弃（ein 精确
   匹配）；author/country_code 保留。
7. 包裹 scope/task 读未知/第二身份：【L3】/《L3》读 None、
   【chat】/chat。 与 chat 并存。现读真词；L9 仍读 None，
   data3 尾数字保留。

## 验证
守卫 tests/test_router_check_h_20261228.py 先红 7 后绿 7；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 见 journal；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述声明今后留本机，
影子 active=false 今后静默，影子重复今后一身份，审计
PII 键今后丢弃。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真模型/账号。
