# ESIGN-CHECK 20261227

范围：签署残留面——双引擎 office-esign 适配信封
build/unwrap/client/sidecar、ESignStore 路径形状、文档
摘要一致性；office-check 台账行/verdict 回填已判定面
未重做。探针只临时目录先实证全中。判定委托
`src/common/failure_value.py`（信封/params/error）与
`src/common/office_value.py`（路径/摘要），不另立副本。

## 真缺陷与修复
1. **适配信封垃圾崩/回吐**：容器 method unhashable 崩、
   五千字 method 原样回吐、裸串 params 崩、secret params
   骑行进 IPC、容器 space 崩。现 method/space/params 全
   判定，secret/截断清洗整单拒绝，中性报错零回吐。
2. **unwrap 垃圾崩/骑行**：非映射 response AttributeError、
   容器 error name/message repr（含 secret）进异常、
   refusal params secret 骑行。现 failure_error_parts
   判定，垃圾中性文案。
3. **client/sidecar 原文回吐**：transport/sidecar 异常原文
   （含 secret）回吐、缺 outcome KeyError 崩、垃圾
   request 照调 sidecar。现只留异常类型名，request 先
   判定，outcome 形状判定。
4. **摘要双给不一致照选**：document_bytes 与
   document_sha256 不一致时静默用 bytes 摘要，文档身份
   可被偷换；空 bytes 哈希空文档照建单。现不一致拒绝，
   空 bytes 不算 signable（有合法 sha 时用 sha）。
5. **空路径静默改道**：ESignStore("") 静默落默认库，
   空白/NUL/超长路径照收。现 explicit 路径 exact 判定，
   垃圾拒绝零写入，None 才走默认。

## 验证
守卫先红 5 后绿 5 passed；窄回归守卫+office-check+
dual office-esign+office candidates 32 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号/真签署。
