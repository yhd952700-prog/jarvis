# SIGNAL-CHECK-D 2026-12-28

信号核查续批 d。signal a/b/c、envelope-b 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/signal_value.py`（secret 委托 distill
`secret_shaped`、身份形状/边缘与影子折叠委托
principal_names、影子键委托 catalog，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 巨 int 崩 float 转换（judged_timestamp/epoch/created_at），
   现先界后转换、exact 类型；未来时间戳（>2100）拒绝；
   epoch 负数读 invalid；-0.0 归一。
2. evil 子类钩子：evil str strip 伪造 kind、evil dict get 崩、
   evil event getattr 崩、evil int eq 伪造 epoch 缺席、
   evil int signum/timeout。现 exact 形状，钩子不跑。
3. 明文/拆分/编码 secret 照骑 label/file_path/reason/plan/
   detail/path_list/goal verdict/log 文本。现委托 distill
   权威拒绝/丢弃；100% coverage/café ★ 散文保留。
4. bidi/PUA/不可见文本照骑。现拒绝（ZWJ/ZWNJ 保留）。
5. space 第二拼写 (alice)/%61lice/human:alice/../alice/
   .alice/alice;rm/conin$ 照作第二身份。现委托 principal
   形状/边缘拒绝；s1/global_legacy/café/sp-a 保留。
6. log 表无界（5000 条照收）。现有界扫描 100000、输出帽
   1000，secret 日志条目丢弃。
7. 重复 signal id 三计、垃圾前缀藏真行。现有界扫描收集
   判定行至帽、一 id 一行。
8. 影子词汇 kind/verdict/favorable/goal verdict 读垃圾。
   现影子拼写读真词，垃圾仍拒绝/down。
9. 影子已知键 beside exact 键第二载荷、detail 影子重复键。
   现整行拒绝/detail 首个胜。

验证：守卫 tests/test_signal_check_d_20261228.py 先红 6
后绿 6；窄回归 signal a/b/c/d+radar a/b+envelope-b
44 passed（--noconftest 高载标注，终态以 CI 为准）；
opportunity_radar 7 passed / 1 红（tools venv 缺
watchfiles 基线，非本批）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。部署注意：secret/不可见信号文字
今后读空，边缘/编码 space 拒绝，重复 id 只计一。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
