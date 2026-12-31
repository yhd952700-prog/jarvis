# TABLE-CHECK 20261227
范围：双引擎 text_table 适配 envelope/build/unwrap/client/sidecar/judge + text_table verdict 回填（table/widths/rule/record 四阶段）；csv/airtable/document 已判定未重做，探针只临时目录实证。
判定唯一权威 src/common/table_value.py，信封委托 failure_value。
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space 照收 → 有界单 token，垃圾读 global_legacy，垃圾 build Space 仍拒。
2. unhashable method 崩、未知 method 回吐、裸串 params 崩、secret 键 params 骑行 → 全判定 fail-closed，secret 键丢弃。
3. 非映射 response/error 崩 unwrap、容器 error repr 回吐、refusal params secret 骑行 → 中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射 outcome 照收 → 只留类型名，垃圾零触达，malformed fail-closed。
5. verdict 回填未判定：非映射崩、未知 action KeyError、ragged/selected 负 index 回绕、head/body actions 形状、widths/rule_width 垃圾 → 只认 TS 核真发形状（动作集/键集/动作串与类码等长 KSR/index 界内/宽度有界真 int），垃圾中性 TextTableError。
验证：守卫先红 5 后绿 5 passed；窄回归守卫+dual text_table+rich equivalence 13 passed/14 红为本机缺 rich 既有环境（stash 对照同红，--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 rich 渲染、真账号。
