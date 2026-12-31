# UPLOAD-CHECK-B 20261227

范围：上传双引擎三适配（resumable_upload / upload_scan /
multipart_form）envelope/build/unwrap/client/sidecar/judge +
三调用方 verdict 回填。tus 会话（upload-check）、封顶/流式、
Medium upload（medium-check）已判定面未重做。探针假调用、
临时目录，不真发。

真缺陷（探针实证）与修复（判定扩唯一权威
`src/common/upload_value.py`，信封委托 `failure_value`
不另立副本）：

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现有界单 token，垃圾读 `global_legacy`，
   垃圾 build Space 仍拒。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error repr 回吐。
   现中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、非映射
   outcome 崩。现只留类型名，malformed fail-closed。
5. 篡改 verdict 原样回填：垃圾 resumable action 跌穿创建
   会话（负总量/穿越文件名）、负 offset 提交、complete
   跌穿；scan `ok="false"` 读 ok=True、findings 裸串逐字
   拆、scanner 容器骑行；multipart raise source unhashable
   崩、垃圾 check 回吐。现只认 TS 核真发形状（phase 动作
   集、new_offset 与期望一致、findings 枚举+run_clamav
   一致、ok 与 finding_count/append 一致、check/source
   判定），垃圾中性 fail-closed。append_commit 判定移到
   hasher 更新前，垃圾判定不毒化哈希。
6. filename 非 str 探针崩、sid unhashable 崩。现 refuse
   事实/读不存在。

验证：守卫先红 6 后绿 6；窄回归守卫+dual resumable/scan+
upload guards+scan+封顶/流式 39 passed（`--noconftest`
高载标注，终态以 CI 为准）；dual multipart 本机 venv 缺
requests_toolbelt 收集红，stash 对照同红既有环境；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真 ClamAV。
