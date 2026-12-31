# REDTEAM-CHECK-P 20261228

Hughes批六块天花板+24家对手嘲讽一直开到变态真狠+红队续批：
机密残留/空间残留/前科复打。探针只临时目录先实证全中；
redteam 首批-o 已判定面未重做。

## 打穿的洞与修复（唯一权威）
1. 留本地动词声明改走云端：must_stay_local/keep_local/
   do_not_send/never_share/local_processing_only=true 读不敏感。
   现 router _bool_key_sensitive 留本地动词判定（local/device/
   machine/premises + must/keep/stay/only/retain/processing，
   或 never/do-not + send/share/upload/export/distribute/
   disclose）；假值仍不敏感。
2. 离开设备否定漏判：data_leaves_device=false、off_device=false
   读不敏感，cloud="local" 亦然。现 _permission_key 补
   leaves/off-device 拼写，_PERMISSION_DENIED 补 local/
   ondevice/onpremises/onprem/localonly；cloud="allowed"、
   data_leaves_device=true 仍不敏感。
3. TLP/protected/work-product 标记漏判：classification=
   TLP:RED/tlp_amber/PROTECTED/protected_b/
   attorney_work_product/work_product 读不敏感。现词表补
   protected/work-product，_compound_mark_sensitive 判
   tlp+red/amber；TLP:CLEAR/GREEN 可分享不误判，public
   仍不敏感。
4. 同义归属键落全局：org_id/team_id/project_id/namespace/
   scope_id/organisation_id/organization_id/group_id/
   account_id 照骑 ownership meta 读作无 Space。现
   _OWNERSHIP_SYNONYMS 补齐整份拒绝；无关键与真 space_id
   保留。
5. ~user 路径穿越：~root/x、~alice/docs 照骑 rel_path/
   manifest（shell home 展开影子）。现 rel_path_or_none
   拒绝 ~ 开头；docs/~draft.txt、café/中文路径保留。
6. 审计 seed 键照骑：{"seed": ...} 原样进审计日志
   （seed_phrase 早已剥离）。现 audit_event 精确 seed 键
   丢弃，seedling 保留。

## 验证
守卫 tests/test_redteam_check_p_20261228.py 先红 6 后绿
7 passed；窄回归 redteam 首批/b/c/f/i/l/n/p + router-e +
sensitivity-b + space-c/d + member-g 59 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。前科复打：
深埋 eyes_only、do_not_share、bool-key confidential、
cloud_allowed=false、CON/../ 路径仍闭。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：留本地动词声明、TLP RED/AMBER、
同义归属键、~user 路径今后留本机/拒绝。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
