# 同意核查续批 2026-12-27

范围：JSON 确认门残留面。首批 consent-check 已判定
a3m/GDPR/网关 consent 体未重做。探针先实证：桌面动作
confirmed、员工导入 confirm、回收站彻底删除 confirm、
MCP 外部调用 confirm、Key 重发 confirm_key_resend、
全权模式 confirm、通配授权 confirm_wildcard、例行
confirm_duplicate 传 1/"true"/"yes"/"on" 全被 pydantic
强转成同意。

修复：九处字段改 StrictBool，只认 JSON true/false
（与首批及 simulation/host allowlist/permission center
先例一致）。org_export 已 strict 配置、cross_device
Query 与 skills Form 为字符串传输面，未改。

验证：守卫 tests/test_consent_check_b_20261227.py
先红 30 后绿 45；回归 consent 首批+本批+grant+
policy approval 75 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。
存量坏行不删；CI 终态/全量 conftest/常驻旧树/
Windows/真账号未验。
