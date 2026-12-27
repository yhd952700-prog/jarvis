# AVATAR-CHECK 2026-12-27 头像核查续批登记

范围：双引擎头像适配残留面 `avatar_id_judgement` +
`avatar_presentation` 的 envelope/build/unwrap/client/
sidecar/judge。首批 avatar-check 20261226（avatar_url/
avatar_id/a3m）、persistence-check、export-check-f 已判定
面未重做，探针先实证两适配全中。

判定扩唯一权威 `src/common/mascot_value.py`：
`judged_avatar_space/method/params`、`avatar_error_parts`，
委托 `failure_value` 不另立副本。

## 真缺陷与修复
1. 容器 space `str()` repr（含 secret）进 IPC 信封
   （presentation `envelope_space_id` 同）、十万字 space
   照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍
   `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃，真 typed 事实
   （items 等）保活；`judge()` params 同判定不裸 dict()。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐、拒绝 params secret 骑行。
   现中性判定，真 TS 拒绝仍 typed 带 reason，params
   清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar、非映射 outcome 崩。现只留类型名，
   垃圾零触达 sidecar，malformed fail-closed。

验证：守卫先红 7 后绿 7；窄回归守卫+首批+dual
avatar 两套 19 passed（`--noconftest` 高载标注，终态
以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar 判定、Windows 真机。
