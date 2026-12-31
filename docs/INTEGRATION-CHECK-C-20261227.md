# INTEGRATION-CHECK-C 2026-12-27

范围：connect_apps/storage 本体 + integration_value exact/secret 残留；
首批、integration-check-b 已判定面不重做。探针只临时目录先实证。

真缺陷与修复（判定归唯一权威 src/common/integration_value.py）：
1. evil 子类钩子造 secret 名、evil-eq 冒充连接状态、evil list 造
   scopes；现全 exact 类型，secret 形名/scopes/display 拒绝或回退，
   存量 scopes 严格 JSON（重复键拒绝）。
2. Slack/Telegram 上游 ok="false"/重复键 ok 假 connected；现严格
   JSON 且 ok 只认 exact True，service/key exact 判定。
3. _material_from_stored 容器 repr/重复键换令牌材料；现严格 JSON、
   只认 exact str 字段，容器材料不骑行。
4. 账号读面 _out：篡改 status/scopes/label/owner/health secret 骑行、
   scopes 坏 JSON 崩整表；现九状态判定、scopes 清洗、字段判定呈现、
   列表封顶、审计封顶。
5. create/connect：容器/secret service 造账号、validator/verifier
   返回 "false" 假 connected、容器 api_key/scopes 裸串照收、
   is_root="false" 扩可见性；现 exact 判定、verdict 只认 True/False/None、
   probe 只认 exact True，多字段凭据 exact。
6. token/迁移/slack 凭据：重复键 JSON 换 token、容器 token str()、
   visible_bots 裸串/容器 bot；现严格 JSON、exact credential、
   stored_string_list。

验证：守卫 tests/test_integration_check_c_20261227.py 先红 5 后绿 5；
窄回归首批+b+connect_apps_backend 23 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真上游。
