# Participant-check-c 20261227

范围: 参与者残留影子/保留/拆分secret/一致性形状; participant首批/b、human a-d已判定面未重做, 探针只临时目录。判定归唯一权威 human_value.judged_participant_id, chat共享参与者/owner委托同一权威(各自cap保留)。

真缺陷与修复:
1. principal:/global_legacy与空格影子保留拼写(role :admin)照作参与者/responsible, 现squashed保留判定拒绝。
2. chat shared_bot draft-label面NBSP/表意空格/多空格影子双行, 拆分secret/非字符/CGJ/VS/纯组合标记/纯ZWJ照收; 现委托human权威, active_bot影子拼写同认。
3. shared_owner同类影子/拆分secret照收, 现委托同一权威+128 cap, __unassigned__精确标记保留。
4. 填充合法参与者名被原始长度误杀, 现扫描有界4096、canonical封256。
5. 空白存量said计数且覆盖last_said, 现不计数不覆盖。
6. a2b存量owner只normalize_principal: NBSP影子owner锁真owner, principal:存量owner可同名续记/读; 现judged_optional_participant_id同判, 垃圾/保留owner只root。

验证: 守卫 tests/test_participant_check_c_20261227.py 先红7后绿7; 窄回归见journal (--noconftest高载标注, 终态以CI为准); ruff F,E9净; tests零删除。
残留: 存量坏行读面清洗不回写不删(Hughes已批删, 须备份+清单+CI绿轮, 本线未删数据)。未验: CI终态、全量conftest、常驻旧树、Windows真机、真账号。
