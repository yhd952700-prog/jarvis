# TRAINING-CHECK-F 20261228

培训残留新形状（training 首批/c/e、exam a–g、distill 已判定面未重做，
探针只临时目录假值先实证全中）。判定仍归唯一权威
`src/common/distill_value.py`（标注委托 compliance 窗口化权威、
命名空间委托 compliance、leet 保留委托 mascot，不另立副本）。
24 家嘲讽常开到变态真狠，本批还账点：标注 bank/pin 照骑答案/meta、
裸邮箱被拒、点斜杠词表读未知、影子键照骑、source_id 第二身份。

真缺陷与修复：
1. 标注 bank/pin/PII/点斜杠 secret（bank_account-<数字>/pin code 1234/
   my pin is 1234/credit-score-750/信用分 750/magic.link.<值>/
   magic/link/<值>/passw0rd-<值>/身份证号-<号码>）照骑答案进
   split/exam/export、照骑 teacher meta 与 served row，题面 exam-g
   早已拒绝。现委托 compliance 标注权威拒绝/整份 hold，sanitize
   同判命中；bank account explained/pin count/password manager
   散文保留，seed-1-summary 生产标识与 seed:teacher-claude
   命名空间干净后缀保留，training 答案 split-secret 既有契约
   （export 复扫/要点过滤）保留不整份拒。
2. 裸邮箱 alice@example.com 作答案/meta/teacher 被 PII 扫描读空，
   与 principal 保留定版矛盾。现确切裸邮箱保留，标注邮箱仍拒绝；
   sanitize 正文邮箱脱敏是既有 PII 设计，未改。
3. 点/斜杠/中文括号词表读未知：top.secret/top/secret/【敏感】等级、
   email.draft/email/draft/【summary】类别、【user】角色。现读真词，
   垃圾仍拒绝。
4. 斜杠/空格影子键 classification/、classificatio n、example/id、
   created at 照骑 exact 键旁第二 payload。现 squash 同判拒绝，
   普通 extra 键保留。
5. 同义词/非 ASCII 命名空间与 leet 保留 source_id（account:alice/
   person:alice/human密alice/role😀alice/nu11/gl0bal_legacy）照骑
   served row 与入库。现委托 compliance/mascot 拒绝；
   seed-1-summary/turn-3/chat:123/alice/bob/裸邮箱保留。

验证：守卫 tests/test_training_check_f_20261228.py 先红 5 后绿 5；
窄回归 training/distill/exam 全批 75 passed（--noconftest 高载标注，
稀疏树补 sidecar 后全绿，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。途中三红配套修正：
seed 标注误伤生产标识、meta 命名空间、split-secret 答案契约。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：上述标注拼写今后拒绝/hold，裸邮箱保留，
点斜杠/中文括号词表今后读真词，影子键与命名空间 source_id 拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真付费通道/真账号。
