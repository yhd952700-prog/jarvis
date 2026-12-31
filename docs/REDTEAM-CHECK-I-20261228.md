# REDTEAM-CHECK-I 20261228

红队续批：机密残留 / 空间残留 / 前科复打。探针只临时目录先实证。

## 打穿的洞与修复（唯一权威）
1. 复合机密标记读不敏感改走云端：very_confidential /
   confidential_internal / sensitive_personal_data /
   top_secret_data / company_private / restricted_access /
   level_high / tier_iii 等。router_value 复合 token 判定：
   敏感 token 在复合标记内即敏感，否定 token 前置
   (non_sensitive) 仍不敏感，粘连词 (insensitive) 不子串误判；
   CJK 标记子串同判。词表补 do_not_distribute /
   not_for_public_release / export_controlled。
2. 复合敏感键读不敏感：isSensitiveData /
   data_sensitivity_level / classification_label / visibility /
   disclosure / distribution / sharing_level / export_control。
   键 token 判定同权威；值 public 仍不敏感。
3. 审计 secret 形值在无辜键下逐字进日志：audit_event 字符串值
   委托 audit_value.export_redact_or_none 脱敏，不另立副本。
4. 空间残留：company owner 命名空间前缀 (agent:/bot:/user:/
   owner:/space:/principal:/role:) 铸第二 owner 影子公司。
   space_value.company_owner_or_none 委托 approval
   _reserved_identity + space:/company: 拒绝；human: 规范为
   裸名同一身份保留，café/中文保留。

## 验证
- 守卫 tests/test_redteam_check_i_20261228.py 先红 4 后绿 6。
- 窄回归 redteam 首批-h+i + router-e + sensitivity-b +
  member-g + space-c：53 passed (--noconftest 高载标注，
  终态以 CI 为准)。ruff F,E9 净。tests 零删除。
- 前科复打：深埋/eyes_only/do_not_share/CON 空间/null owner 仍闭。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：复合敏感声明今后留本机；命名空间前缀 owner 拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
