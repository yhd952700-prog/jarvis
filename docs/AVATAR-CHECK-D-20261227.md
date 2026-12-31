# AVATAR-CHECK-D 2026-12-27

范围：头像残留 exact/secret/无界形状；首批/b 双引擎信封/c mascot_value/mascot-check-b/profile-d avatar NFC 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/mascot_value.py`（Windows 别名委托 `path_value.alias_component_or_none`）。

真缺陷与修复：
1. NFC/NFD 与 NBSP/表意空格影子身份：mascot id 两拼写是两个协作者/seen id，payload 规范化重复键双存。现 `_canonical` NFC+Zs 折叠，重复键拒绝。
2. 非字符（U+FDD0–FDEF、U+FFFE/FFFF）与纯组合标记/连接符隐形身份照收进 id/detail/static_badge。现拒绝/读空，ZWJ emoji 与带基字标记保留。
3. `detail_or_empty` 先 `list(items())` 整表物化 50 万键才封 1000。现 islice 有界扫描。
4. persist 路径 Windows 别名/保留名（CON.json、ADS 冒号、尾点）照收。现逐段委托 path 别名判定，盘符/根/导航段保留。
5. presentation verdict secret 形 state 照收；avatar URL 段 `CON` 照收。现 state 经 mascot id 判定，头像段经别名判定。

验证：守卫 `tests/test_avatar_check_d_20261227.py` 先红 4 后绿 5 passed；窄回归守卫+profile-d 9 passed（`--noconftest` 高载标注；avatar c/mascot-b 组合高载 OOM 未跑完如实，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
