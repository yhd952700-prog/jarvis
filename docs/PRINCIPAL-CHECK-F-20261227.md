# Principal-check-f 20261227

范围：主体残留面——a2b viewer root/principal 形状（参与者/分派状态/操作日志/通知审计）、org 任职 Space 门 viewer 形状、model_config owner_principal 判定。principal 首批/b/c/d/e、human-check 已判定面未重做，探针只临时目录先实证。

真缺陷与修复：
1. `is_root="false"`/`1` 真值绕门：a2b 四面与 org 任职门用 `getattr(viewer,"is_root")` 真值判定，假 root 读他人参与者/操作日志/通知审计、绕 Space 成员门。现委托唯一权威 `human_value.viewer_is_root`（只认真 True），org standalone 同。
2. viewer principal `str()` 强转不归一：`human:alice` 本人被拒、evil 子类钩子可跑。现 `viewer_principal` + `principal_names.normalize_principal`，记录 owner 同归一；分派 subtree 走 `principals_or_empty`。
3. model owner 用 label 判定：`human:alice`/`role:admin` 照存影子 owner，本人可见集为空。现写面 `principal_or_none`（human: 折叠、role: 拒绝、容器拒绝），读面 `_row_owner` 归一，导出同。

验证：守卫先红 4 后绿 4 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。存量坏行读面归一/跳过不回写不删。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
