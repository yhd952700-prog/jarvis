# FRONTMATTER-CHECK 20261227

范围：技能 frontmatter 双引擎适配层残留面
（envelope/build/unwrap/client/sidecar/judge）；TS 判定核心、
skill_frontmatter 硬ened YAML 解析、metadata-check 已判定
metadata/raw_frontmatter 记录形状未重做，探针先实证。

真缺陷与修复（判定唯一权威 `src/common/frontmatter_value.py`，
委托 `failure_value` 不另立副本）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃，真 typed 事实（phase/runs/旗标）
   保活；`judge()` params 同判定不裸 `dict()`。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现中性判定，真 TS
   拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达，malformed fail-closed。

验证：守卫先红 3 后绿 3 passed；回归 metadata+verdict+
本批 12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
dual frontmatter/pyyaml 等价套件红为稀疏树 tools venv 缺
`frontmatter` 包既有环境（import 即 ModuleNotFoundError，
与本批无关）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
