# REDTEAM-CHECK-F 20261228
红队续批: 机密残留/空间残留/前科复打。探针只临时目录先实证。
- 机密: eyes_only/need_to_know/attorney_client/privileged/embargoed/sealed/for_internal_use/company_confidential/customer_data/health_data/financial_data/ultra_secret/strictly_private + 機密/保密/内部资料/禁止外发/仅限内部等词表缺口读不敏感改走云端; data_residency/security_level/clearance/handling/protection_level键缺口; bytes键照漏; level_3/tier_2等级拼写读不敏感。修复归唯一权威 router_value: 词表/键补齐, bytes键有界解码同判, 等级拼写同数字判。public/low/false/normal仍不敏感。
- 空间: member_space_id 接受 human:/agent: 第二身份、CON/con.txt Windows别名、尾点、ADS冒号、斜杠 id, 直进 store/guard 而 space_id 拒绝。修复: member 唯一权威委托 path component_or_none 同判。member_id/owner 包围标记(Me)影子与 human:/agent:/bot:/user:/owner: 前缀第二身份照骑, 现拒绝; café/中文保留。
- 前科复打: redteam首批-e + member-g/f + space-c + sensitivity-b + router-e 共44 passed --noconftest标注 (稀疏树抽临时目录跑, 终态以CI为准)。
- 守卫 tests/test_redteam_check_f_20261228.py 先红4后绿4; ruff F,E9净; premerge脚本不在稀疏树未跑如实; tests零删除。
- 存量坏行不回写不删 (Hughes已批删, 须备份+清单+CI绿轮)。部署: 上述机密声明今后留本机; human:/别名空间与前缀成员身份今后拒绝。
- 未验: CI终态/全量conftest/常驻旧树/Windows真机/真账号。
