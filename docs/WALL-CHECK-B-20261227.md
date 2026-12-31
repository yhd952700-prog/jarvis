# WALL-CHECK-B 2026-12-27 墙面核查续批

范围：墙残留影子/隐形/一致性形状；wall 首批（任务墙/介绍墙
adapter/store 判定、非 dict 崩墙、重复 item_id、迁移回填）与
record-check store 面已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/wall_value.py`（影子折叠委托
`principal_names.shadow_fold_text`，secret 判定委托
`session_value.secret_shaped_text`）。

## 真缺陷与修复

1. **secret/拆分 secret 骑行**：exact/空格/组合标记/分隔拆分
   secret 照进标题/负责人/创建人/介绍，存量标题/介绍照呈现。
   现同判拒绝/读空，café/★ 合法面保留。
2. **非字符/隐形/无实质**：U+FDD0–FDEF、U+FFFE/FFFF、Zl/Zp、
   CGJ、变体选择符/标签、纯标点/纯组合标记照作标题/人/条目。
   现拒绝（介绍正文 emoji 变体选择符保留）。
3. **影子身份分裂**：NBSP/多空格/NFD/全角拼写是第二个人/
   条目身份。现人/条目 NFKC+Zs 折叠+空白收敛一身份，标题
   NFC+Zs 折叠；保留拼写 `role:`/`principal:`/`global_legacy`/
   `__unassigned__`（含全角影子）拒绝作人/条目。
4. **影子状态藏任务**：`done`+零宽/全角/组合标记拼写读
   todo。现影子折叠读真状态。
5. **epoch 崩/钉鲜/不一致**：巨 int 崩 `float()`、未来 epoch
   钉死行永鲜、-0.0 非规范、updated 早于 created。现 exact
   有界判定，未来（>now+300s）读 0，-0.0 归一，updated 不
   早于 created。
6. **evil 钩子/无界扫描**：evil dict get / evil 键 eq 崩读面，
   影子字段键双身份，兆字节填充/存量介绍整段扫描。现
   exact dict/键视图、影子字段键整行拒绝、原始长度先判、
   介绍读面有界窗口。

## 验证

守卫 `tests/test_wall_check_b_20261227.py` 先红 3 后绿 3；
窄回归 wall 首批+record **10 passed**（含守卫）、space/company/
member/share 相关 **22 passed**（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：secret 形/保留名/
纯标点标题与负责人今后拒绝，未来时间戳读 0。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
