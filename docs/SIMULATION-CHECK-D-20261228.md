# SIMULATION-CHECK-D 20261228（模拟核查续批 d）

范围：模拟残留新形状；simulation a/b/c、chaos a/b/c、
drill a/b/c 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/simulation_value.py`
（拆分 secret 委托 distill `secret_shaped`，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
空文本假成功、不可见文本照回显、拆分 secret 照骑账本、
垃圾后缀藏真演练。

真缺陷与修复：
1. **空/不可见文本假成功**：空/纯空白 prompt、content、
   embedding 文本照读成功模拟；bidi/ZWSP/PUA/非字符
   装饰照回显。现拒绝；emoji ZWJ/VS、多行散文保留。
2. **消息形状**：垃圾/影子 role、额外 secret 键照被
   无视；256×100k 消息总量无界。现 role 只认已知 exact
   角色（可缺席）、键只认 role/content/name、总量封 1M。
3. **拆分 secret 照骑账本**：标点/实体/百分拆分 secret
   照进 chaos detail/evidence/error。现委托 distill
   权威；`100% coverage` 散文保留。
4. **证据影子重复/-0.0**：`a` 旁全角 a、a+ZWJ 两份
   身份，-0.0 照骑判定副本。现影子重复拒绝、-0.0 归一。
5. **verdict 额外事实**：额外/影子 fact params 照被
   无视。现只认生产者确切事实键集，bool 事实 exact。
6. **垃圾后缀藏真行**：1001 条垃圾后缀行藏掉全部有效
   演练（末 1000 切片）。现有界倒扫收集判定行至帽。

验证：守卫先红 4 后绿 4；窄回归 simulation a/b/c/d+
chaos-c+drill-c **33 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏
树未跑如实；tests 零删除。存量坏行不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。部署
注意：空/不可见模拟文本、未知 role/额外消息键、拆分
secret 形 chaos 文字今后拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
