# SUPERVISOR-CHECK 2026-12-27

范围：`src/workers/process_supervisor.py` 进程监管残留面（sidecar-check 已覆盖 dual_engine supervisor，不重做）。探针先实证，新唯一权威 `src/common/supervisor_value.py`。

## 真缺陷与修复
1. name 穿越/容器：`../escape` 状态文件写出 state_dir 外、容器 name repr 骑行。现单段名判定，`read_status` 穿越/容器/非 dict/超大文件读 None。
2. 裸串 command 逐字拆成单字母 argv、容器 argv repr 进命令。现只认 list/tuple 真文本 argv。
3. 计数垃圾：`max_consecutive_failures` 字符串裸 TypeError、True 读 1、浮点截断。现真 int 有界。
4. NaN/Inf 时长：stable/stop/rss 采样间隔 NaN/Inf 照收（比较恒假、永不超时）。现有限有界判定；`next_delay_seconds` 纯函数巨值封顶口径不变，垃圾 failures 人话拒绝。
5. rss 垃圾：字符串/负数照存。现正 int 或 None。
6. 存量恢复垃圾：计数/时长垃圾崩 `_resume_consecutive`、dead 行容器计数崩与容器 reason 骑行、非 dict 状态文件崩。现读面判定，垃圾计数读 0、文本/退出码清洗不骑行，坏行不回写（删数据待 Hughes 批）。
7. env 垃圾：`_env_float/_env_int` 垃圾裸崩 CLI、NaN 照过。现解析判定回默认并记 warning，RSS env 垃圾回无上限；构造判定失败走 parser 人话报错不抛 traceback。
8. 附带：state/death/log 路径容器裸崩、process_kind/audit_sink 形状判定归一。

## 验证
- 守卫 `tests/test_supervisor_check_guards.py` 先红 6 后绿 6。
- 回归 workers supervisor + death_report + retry sweep：本批面全绿；conf 两例 sparse 树缺 `config/supervisor.conf`、retry 两例缺模块，均为既有环境红（--noconftest 高载标注，终态以 CI 为准）。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
