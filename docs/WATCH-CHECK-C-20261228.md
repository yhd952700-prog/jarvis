# WATCH-CHECK-C 20261228

盯守残留核查。判定仍归唯一权威 `src/common/watch_value.py`，
路径段委托 `path_value.alias_component_or_none`，不另立副本。

## 真缺陷与修复
1. 巨 int 使 `judged_min_free`/`judged_ts_or_none` 的 `float()` 崩
   OverflowError。现 int 先范围判定再转。
2. 探针/标记目录 Windows 别名（CON/ADS/全角分隔符/尾点段）照收，
   Windows 读另一文件。现逐段别名判定拒绝；`probe_write` 别名目录
   抛 ValueError，不再静默回落 data 写错处。
3. 内存看门狗：evil int RSS `__bool__` 钩子崩 check_once；
   on_flush/on_restart 回调抛错崩且 restart 已置位永不重试；
   未来 `_last_flush_at` 使 flush 永久 cooldown；
   status `last_rss_mb` 被 judged_count 封顶恒 1.0；
   secret/evil marker 路径照存照进日志。现全判定/捕获/规范。
4. 父进程 env pid 全角数字/下划线被 `int()` 接受（影子拼写看护
   错 pid、误停网关）。现 ASCII 数字唯一拼写。
5. evil Thread 子类 `is_alive` 钩子崩 stop/status。现 exact
   Thread 判定 `judged_alive`。
6. `disk_status` 兜底错误原文（secret/bidi）照进健康面。
   现经 `judged_error_text` 清洗。

## 验证
守卫 `tests/test_watch_check_c_20261228.py` 先红后绿 9 passed；
窄回归 watch 三批+watchdog+pressure 42 passed / 2 红为 stash
基线同红（稀疏树缺 sidecar，`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真配额。
