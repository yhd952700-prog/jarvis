# CAPABILITY-CHECK-E 2026-12-27
能力残留影子/隐形/一致性形状；首批 grant、b exact/metadata/注册表、c 上限/secret/篡改、d text/invisible/日期/seal 已判定面未重做。探针只临时目录先实证。判定仍归唯一权威 `src/common/capability_value.py`。
1. 影子身份分裂：NFD/NFC 与全角拼写是两个 capability/namespace/owner/action/tag 身份，NBSP/多空格 name/target 双行。现 token NFKC 规范一拼写、single_line NFC+Zs 折叠+空格收敛（Zl/Zp 仍拒绝，check d 不推翻）、actions 返回规范 token 去重；填充合法名原始扫描有界 4096 不误杀。
2. 保留拼写冒充：`role:`/`principal:`/`human:`（含全角影子）、`global_legacy`/`__unassigned__` 照作 owner/principal/id。现 shadow_fold squashed 判定拒绝。
3. 无实质：纯标点 `!!!`、纯组合标记照作 id/target。现须字母/数字/符号实质，exact `*` 通配保留。
4. 非字符骑行：U+FDD0–FDEF、U+FFFE/FFFF（各平面）照进 token/single/audit/text/metadata。现全拒绝，café/★/emoji 合法面保留。
5. metadata 拆分 secret：空格拆分 secret 值照骑注册表呈现。现 secret_shaped 同判拒绝（secret 键按既有契约剥离）；metadata/epoch -0.0 归一 0.0。
验证：守卫 tests/test_capability_check_e_20261227.py 先红 5 后绿 6 passed；窄回归 capability 五批 25 passed、grant-g+consent-f 10 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
