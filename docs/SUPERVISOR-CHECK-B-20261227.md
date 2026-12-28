# SUPERVISOR-CHECK-B 2026-12-27

范围：`src/workers/process_supervisor.py` 监管残留面（首批形状、sidecar/dual supervisor 已判定面不重做）。探针只临时目录先实证，判定仍归唯一权威 `src/common/supervisor_value.py`（secret 形委托 `redaction.contains_secret`）。

## 真缺陷与修复
1. evil 子类钩子照跑：str `split()` 返回 secret 作判定文本、list `__len__` 谎报 1 迭代 5001 argv、int 比较钩子让巨计数过关、float `__float__` 把 inf 读 1.0、Path 子类 `__str__` 返回 secret 路径。现全 exact 类型，钩子永不跑。
2. secret/bidi 骑行：secret 形/bidi 文本与路径照收；命令 `--api-key <secret>` 原样进状态文件/status/audit/death report。现文本/路径拒 secret 形与 bidi，命令执行 argv 不变、呈现 `judged_command` 脱敏（敏感旗标值/赋值/secret 形参数），reason/spawn_error/audit 同判定。
3. 状态文件重复键翻状态：`{"state":"dead","state":"running"}` 后者胜读 running；NaN/额外 `api_key`/5000 history/容器 pid 原样回吐；状态文件符号链接读界外。现重复键整文件拒绝、NaN/Infinity 字段级清洗保留真计数、白名单 `judged_state` 呈现封顶、符号链接拒绝。
4. env 下划线字面量 `1_0` 照读 10、巨数字串。现 exact 有界拒绝回默认。
5. CLI 子命令内 `--` 全被删：`child -- --flag` 到子进程变 `--flag`。现只剥首个分隔符。

## 验证
- 守卫 `tests/test_supervisor_check_b_guards.py` 先红 5 后绿 5；首批守卫同跑共 11 passed。
- 窄回归守卫两批 + workers supervisor/death_report：32 passed / 3 红，2 红为 sparse 树缺 `config/supervisor.conf` 既有环境，1 例 killed-child 单跑复绿（高载时序，`--noconftest` 标注，终态以 CI 为准）。
- ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
