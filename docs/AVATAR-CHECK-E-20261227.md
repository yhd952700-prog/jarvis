# AVATAR-CHECK-E 2026-12-27

范围：头像残留影子/隐形/一致性形状。首批/b 双引擎/c
mascot_value/d NFC 影子+非字符+有界+Windows 别名、
mascot-check-b、profile-d 已判定面未重做。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/mascot_value.py`
（影子折叠委托 `principal_names.shadow_fold_text`），
avatar URL 段在 `src/common/profile_value.py` 同判。

## 真缺陷与修复

1. **影子身份分裂**：全角拼写是第二个 agent/avatar 身份，
   多空格拼写双行；西里尔同形、盲文空白/韩文填充/对象
   替换符、纯标点照作 id。现 id NFKC 规范一拼写、空格
   收敛，同形/填充/无实质拒绝；café/中文/★ 保留。
   payload 全角键与判定键双存，现同一键。
2. **保留拼写冒充**：`role:`/`principal:`/`human:`（含
   全角与空格拆分影子）、`global_legacy`/`__unassigned__`
   照作 agent/avatar id 与 avatar URL 段。现拒绝。
3. **detail 无实质/填充**：纯标点、纯填充、填充后缀的
   等待提示照呈现。现读空；★/café 正文保留。
4. **数值一致性**：epoch/payload -0.0 非规范，payload
   1e308 照进日志。现 -0.0 归一 0.0，payload float 封 1e15。
5. **前缀遮蔽**：collaborators 前 1000 垃圾行、seen 前
   100000 垃圾行、detail 前 1000 坏键遮住其后真实条目。
   现扫描越过廉价垃圾行（有界），输出上限不变。
6. **activity/verdict evil 键与影子词**：evil str 子类键
   在 activity 查找跑 eq 钩子并伪造 type；影子
   `collaborating` 拼写藏住真协作；verdict/badge/activity
   键未 exact 判定，纯标点 icon/tone/static 照收。现
   exact-str 键视图、影子词读真值、徽标须实质无填充。
7. **persist/avatar URL 影子段**：全角/NFD/同形/填充/
   纯标点路径段是同一 db 的第二拼写；全角 avatar 段与
   Bot 对不上、影子段照收。现路径段影子拒绝，avatar
   段 NFKC 同 Bot（存量拼写返回不变，d 契约）。

## 验证

守卫 `tests/test_avatar_check_e_20261227.py` 先红 6 后绿
6 passed。窄回归与 ruff/premerge 结果见 journal
（`--noconftest` 高载标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：同形/
保留/纯标点 agent id 与 payload 键今后拒绝，payload
float >1e15 拒绝，全角/NFD persist 路径段拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
