# ARGV-CHECK 2026-12-27

范围：argv 残留面——子进程 argv 构造（agent-desktop CLI、jcode、
技能固定参数）；cli-check-c 已判定 16 入口 argv 形状、terminal/
sandbox/supervisor argv 判定不重做。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/cli_value.py`：
`argv_items_or_none`/`argv_text_or_none`）

1. agent-desktop `_run_cli`：裸串 args 逐字拆、int/容器条目原样
   进子进程 argv（subprocess 崩）、dict args KeyError、空 args
   IndexError、stdin 容器直达 runner、超大/NUL 参数照收、调用方
   可塞第二个 `--session` 覆盖 Space 派生会话。现全判定
   fail-closed，`--session`/`--session=` 拒，真实会话只追加一次。
2. jcode `build_argv`：prompt NUL/代理字符/200 万字、binary
   换行/10 万字/代理字符照收，Popen 才崩。现构造期判定拒绝
   （binary ≤4096 无控制字符，prompt 有界真文本）。
   `json_events` 垃圾读关是既有口径（protocol-check），未改。
3. skill_runtime 固定参数 `[str(arg) for arg in entry["args"]]`：
   裸串逐字拆、dict 读键、容器 repr 骑行进子进程 argv、int
   崩。现 `argv_items_or_none` 判定，垃圾拒绝运行如实 error。

验证：守卫 `tests/test_argv_check_guards.py` 先红 4 后绿 4；
回归守卫+jcode+protocol+cli 两批 85 passed（`--noconftest`
高载标注，终态以 CI 为准）；agent-desktop bundling 2 红为稀疏
树缺 `packaging/` 既有环境；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 agent-desktop/jcode 二进制、Windows 真机技能运行。
