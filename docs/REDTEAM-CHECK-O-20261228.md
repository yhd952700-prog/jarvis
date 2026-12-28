# REDTEAM-CHECK-O 20261228

Hughes批六块天花板+24家对手嘲讽一直开+红队续批：审批残留/
预算残留/前科复打。探针只临时目录先实证全中；redteam
首批-n 已判定面未重做。

## 打穿的洞与修复（唯一权威）
1. 分隔符/驼峰影子字段第二声明：amount-cap/amountCap/
   amount cap/amount.cap/amount/cap  beside amount_cap（或单独）
   照骑 standing rule，consumed-at/expires-at/session-id/botKey
   照骑 binding，agent-id/space-id 照骑 scope——影子判定只折
   全角（redteam-j），分隔/驼峰拼写静默忽略。现 approval
   _shadow_conflict 规范字母数字折叠（space-check-d 先例），
   单独影子拼写亦整份拒绝；scope_is_valid 同判。
2. binding kind/fingerprint、rule fingerprint 别名路径：
   CON/a/b/../fp/CON.txt/alice:ads 照骑（redteam-m 只判了
   session/space/bot 与 rule_id）。现委托 path component
   判定，desktop.approval/café 保留。
3. decision extra_inputs secret 同义词+分隔保留键：
   pwd/passphrase/totp/seed_phrase/recovery_code/signing_key
   照进 run inputs（memory 剥离表 credential-f 已学，log
   judged_jsonable 表未学）；嵌套 secret 键被静默丢弃执行
   更小 payload；tit-le/opera.tion/rea-son 绕保留键。现 log
   _SECRET_SEGMENTS/_SECRET_PAIRS 补同义词，decision 嵌套
   secret 键整份拒绝（委托 log _secret_key），保留键字母
   数字折叠同判。
4. 预算 release 行分数截断+未来生效：extra_calls=1.9 截成 1
   呈现（release_grant 严格、读面截断）；granted_at 在未来、
   expires 在窗口内的行照呈现并计入 active。现非整数
   calls/tokens 读零，未来 granted 整行拒绝（无预定生效
   功能写此行；granted>expires 旧口径读空保留）。
5. 负数/天文 reserve 金额：amount_or_none(-5/1e308) 照判
   真钱，骑 reserved dict 可在 consume 倒扣桶。现金额带
   [0, MAX_BUDGET_COST]。

## 验证
守卫 tests/test_redteam_check_o_20261228.py 先红 5 后绿 6；
窄回归 redteam 首批-o（无 g/k）+approval-i+budget-h/i
76 passed/3 红（--noconftest 高载标注，3 红 stash 实证基线
同红，非本批；终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。前科复打
human:/null/CON/amount_cap bool 仍闭。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。部署注意：分隔/驼峰影子字段、别名 kind/
fingerprint、secret 同义词 extra 键、未来 granted release
行、负数 reserve 今后拒绝。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
