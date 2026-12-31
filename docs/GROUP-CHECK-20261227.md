# GROUP-CHECK 20261227 群聊核查
范围: workbench 群聊 store 写/读面 + gateway 建群模型/实体成员门; policy-g a3s 群守卫、share/thread 已判定面未重做。探针只临时目录先实证。
真缺陷: 裸串 principals 逐字拆 (alice 见 owner=a 群、bob 删 owner=a 群); 容器 owner 崩、裸串 members 拆单字成员、换行/五千字名与空成员照落; update archived="false" 真值归档、容器 name repr 落盘、非 dict patch 崩; 容器 bot/chat id 崩; 篡改行 archived/left 文本 "false" 读真、五千字名/成员骑行; 建群成员名单无界/单项无界; 成员门裸串 members 拆字、容器 owner str()、垃圾 chat 崩。
修复: 唯一权威 src/common/group_value.py (委托 principal_names/chat_value, exact 类型钩子不跑); store 全面判定 fail-closed, 篡改行读面清洗不回写不删; gateway 名单封顶1000/单项128, 成员门判定成员/owner 垃圾 chat 拒绝。
验证: 守卫先红6后绿6; 窄回归守卫+workbench store hardening 26 passed --noconftest 高载标注; ruff F,E9 净。
残留: 存量坏行不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮, 本线未删数据)。未验: CI 终态/全量 conftest/常驻旧树/Windows/真账号真群聊。
