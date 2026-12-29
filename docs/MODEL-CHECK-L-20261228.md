# MODEL-CHECK-L 20261228

模型核查残留新形状；model a-k 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/model_value.py`（标注 PII 委托 redaction、
joined-secret 委托 retention、Space 委托 space_value，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 标注 PII / 同义词 secret 值照骑 label/id/tags：
   `身份证号-<号码>`/`magic_link-<值>`/`取件码-<码>`/`信用分-750`
   照骑，tag 面早已拒绝；现分隔折叠副本委托 redaction /
   retention 拒绝，裸主题词 magic_link/token_count、裸邮箱保留。
2. Space 包裹/变体/命名空间/leet 哨兵照骑：`[alice]`/`alice•bob`/
   `subject:alice`/`gl0bal_legacy`/`human密alice` 与裸 Space 并存；
   现委托 space_id 权威拒绝，global_legacy 哨兵与裸邮箱 Space 保留。
3. params 标注 PII 照骑、裸邮箱被拒：`author=身份证号-<号码>`
   照骑，`author=alice@example.com` 被 secret 形状读 None 且
   failure_params 丢行；现标注值整份拒绝、裸邮箱保留
   （failure_value 裸邮箱豁免同判）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：上述拼写今后拒绝，裸邮箱身份/params 值保留。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider。
