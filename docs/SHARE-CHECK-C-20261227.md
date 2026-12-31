# SHARE-CHECK-C 2026-12-27

范围：共享话题残留影子/一致性形状；首批 shared_threads 路由+store、
thread a–c、chat a–e、participant a–c、human a–d 已判定面未重做，
skill_share 包面 market-check 已判定。探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/chat_value.py`。

## 真缺陷与修复

1. **list/get 影子 owner 不一致**：存量 owner NFD 拼写与 em/thin/
   narrow/ogham/medium 等 Zs 空格拼写 get 可见、list 不见（候选扫描
   谓词只枚举 NBSP/表意空格）。现非规范 owner 行全为候选（有界
   10000），可见性仍只由复判决定。
2. **纯标点身份**：`!!!` 照作参与者/active_bot，`!!!` owner 照作
   身份。现共享面须字母/数字/符号实质（★/emoji 保留）；垃圾 owner
   落隔离区为 thread-b 已判定契约，保留不推翻。
3. **超 cap 创建误 404**：21–1000 名创建被 Space 门 cap 判 None
   回 404，store 的人数 400 永不到。现创建面门按原始 cap 全查，
   人数由 store 拒绝；存量/交接/发言门 cap 不变。

## 验证

守卫 `tests/test_share_check_c_20261227.py` 先红 4 后绿 4 passed
（垃圾 owner 项按 thread-b 契约改断言后复跑）；窄回归 share 首批+
thread a/b/c+chat-e+participant-c+本批 **40 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；v10/e11 两文件稀疏树
缺 error_types 收集错未跑如实；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
