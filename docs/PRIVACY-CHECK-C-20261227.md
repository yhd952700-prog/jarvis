# PRIVACY-CHECK-C 20261227 隐私核查续批 b

范围：隐私残留面 `src/security/data_protection20.py` 快照恢复/
明文字段变体/evil 子类/活别名/无界表。首批、privacy-check、
pii/redaction/leak/screen 已判定面未重做，探针假值临时目录先实证。
判定扩唯一权威 `src/common/privacy_value.py`。

真缺陷（探针先实证）：
1. 快照恢复退款：spent 缺失/垃圾/evil、total 垃圾+空账本、
   篡改预算 snapshot(total=0,spent={}) 恢复成全新满预算。
   现形状垃圾读耗尽（exhausted 真 bool 才认），真快照照恢复；
   旧守卫 evil 恢复断言改耗尽（断言不降）。
2. 明文字段变体漏：Api-Key/accessToken/client_secret/
   secret_key/passwd/pwd/privateKey/auth_token/session_key 等
   照进轮换计划/审计链。现归一化（小写去分隔符）+后缀同判，
   token_count/secretary 良性不误伤。
3. evil 子类钩子崩且 secret 外抛：dict/list/str/int 子类进
   record/轮换/链/space/hex/count。现 exact 类型判定，异形
   容器读有明文 fail-closed，钩子不跑。
4. 审计记录活别名：入链后改嵌套 meta 毒化链记录。现
   judged_record JSON 往返深拷贝 + exact JSON 形状判定。
5. 无界表：轮换 20 万 keys、审计链无界。现 keys ≤10000、
   chain ≤100000，超限拒绝/fail。

验证：守卫先红 4 后绿 4；回归 privacy 三批 16 passed，
candidate20+security6+pii+screen 36 passed/1 skipped
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
