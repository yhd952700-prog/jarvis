# REDTEAM-CHECK-N 20261228

Hughes批六块天花板+24家对手+红队续批：机密残留/空间残留/前科复打。
探针只临时目录先实证全中；redteam 首批-m 已判定面未重做。

## 打穿的洞与修复（唯一权威）
1. 布尔键机密声明改走云端：{"confidential": true}、private/
   restricted/internal/secret/classified/pii/phi、is_confidential、
   contains_pii、has_phi、do_not_share 照读不敏感。现 router_value
   布尔键判定（敏感 token/标记键 + 真值，否定键与假值不算，
   internal_notes 文本不误伤）。
2. egress 否定许可漏判：internet_access/network_access=false、
   egress/upload/transfer 拒绝、cloud/external=blocked/restricted
   照读不敏感。现许可键 token 补 egress/upload/transfer/internet/
   network/externally，否定值补 blocked/disallowed/restricted 等；
   deployment/hosting/connectivity 键下 on_premises/self_hosted/
   offline 同判。词表补 air_gapped/on_prem/self_hosted/offline/ssn/
   bank_account/medical_record/salary 与社外秘/대외비/vertraulich/
   confidentiel/个人信息/禁止外传/仅供内部使用；public 仍不敏感。
3. 审计 secret 同义词照骑：session_id/totp/otp_code/cvv/mnemonic/
   seed_phrase/signing_key/authkey/sessionkey 进审计日志。现
   audit_event 委托 memory_value._sensitive_key 唯一剥离权威
   （authkey/sessionkey 补入该表），NaN/inf/巨 int 审计数值读
   None 不骑行。
4. 空间别名残留：Unicode 斜杠（∕⁄⧵⧸）照骑 rel_path；8.3 短名
   PROGRA~1/LONGFI~1.TXT 与 CON .txt/aux .log 照骑（index 面早拒
   CON .txt）。现 rel_path 拒 Unicode 斜杠，path_value 组件/别名
   判定补保留 stem 去尾空格点 + 8.3 别名形，backup~draft 保留。
   Windows 别名/路径 owner（CON/nul/alice./a/b）照铸影子公司，
   现 company_owner 委托 component_or_none 同判。
   同义归属键 {"space":...}/tenant_id/workspace_id/bot_id/
   owner_id 读无 Space 落全局，现 ownership_meta_view 整份拒绝；
   note 等无关键保留。

## 验证
守卫 tests/test_redteam_check_n_20261228.py 先红 4 后绿 5 passed。
窄回归 redteam f/i/l/m/n + router-e + sensitivity-b + space-c/d +
company-c + member-g 48 passed，path-c + credential-f + memory-e
14 passed（--noconftest 高载标注，终态以 CI 为准；首轮大集高载
超时停掉换核心窄集如实）。ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。
前科复打：eyes_only/do_not_share/cloud_allowed=false 仍闭，
public/non_sensitive/insensitive 仍不敏感，%2e%2e/../CON 仍拒。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：布尔键机密声明/egress 否定今后留本机，8.3/Unicode
斜杠路径与别名 owner 今后拒绝，同义归属键整份拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
