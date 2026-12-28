# PRIVACY-CHECK-H 20261228
范围：隐私残留命名空间/别名身份、明文字段变体、影子重复键、分隔拆分 secret；首批/20261227/b/c/e/f/g、gdpr/pii/redaction/leak/sensitivity 已判定不重做。探针只临时目录假值实证。判定归唯一权威 src/common/privacy_value.py，身份委托 approval/path、影子折叠委托 principal_names，不另立副本。
真缺陷：agent:/space:/human/ 前缀与 CON/con.txt/alice./alice:ads/a/b/../alice 别名路径、包围标记照骑 Space/key 第二身份，现拒绝（café/中文/空格名保留）；明文字段叠拼 secret_value2/token2value/api_key_value2、bearer_token、繁体密碼/密鑰/私鑰/憑證漏判，现拒绝（token_count/secretary 保留）；审计记录同形/大小写/包围标记影子重复键双骑，现整份拒绝；分隔拆分 secret（s.k-/sk/-）照进审计链，现拒绝。
验证：守卫 tests/test_privacy_check_h_20261228.py 先红4后绿4；隐私窄回归 41 passed/1 skipped（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；premerge 脚本不在树内未跑如实；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间/别名 Space/key 身份、叠拼明文字段、影子重复键记录今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
