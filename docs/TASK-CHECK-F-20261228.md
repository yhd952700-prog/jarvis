# TASK-CHECK-F 2026-12-28
残留新形状（a-e 已判定面未重做，探针只临时目录先实证全中）：
1. 边缘标点/双点任务 id（.alice/-alice/alice..bob/alice-）第二身份，现拒绝；alice-bob_1/llama3:8b/café 保留。
2. 映射大小写影子重复键（Vision/VISION，顶层+嵌套）两份，现首写胜。
3. 映射文本值 PUA/bidi/不可见/行首组合标记照骑，现丢弃；café/中文/emoji ZWJ/多行保留。
4. 映射 csrf/jwt/cookie/session_id 敏感同义词键照骑值，现委托 auth 权威丢弃；author 保留。
5. 映射短拆分 secret（16 字符门漏）+ 数字文本 030 非规范照收，现拒绝；30/0.5 保留。
6. 附带修：secret 错误值清洗成空后错误判定被吞，现仍抛通用错误，绝不读成功。
判定仍归唯一权威 src/common/task_value.py，敏感键委托 auth、拆分 secret/行首标记委托 grant，不另立副本。
守卫 tests/test_task_check_f_guards.py 红5绿5；窄回归 a-f 32 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；任务表六件破坏性未执行。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
