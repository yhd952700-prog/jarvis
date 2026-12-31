# MUTEX-CHECK-C 20261228

互斥残留新形状（mutex/lock/lease/semaphore/atomic 已判定面未重做）。
判定归唯一权威 `src/common/mutex_value.py`，身份委托 grant 权威、
拆分 secret 委托 grant、影子字形委托 approval/grant，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：全角拼写就是
第二把锁、secret 进锁文件名、淘汰竞态分裂两把锁同时写。

## 真缺陷与修复
1. **键第二身份**：全角/human: 拼写与裸名各一把锁（排他静默失效），
   namespace/ADS/百分号编码/PUA/不可见/行首标记/secret/拆分
   secret/Windows 设备/边缘标点/双点/穿越照作 bot/run/principal
   锁身份。现委托 grant 身份权威折叠/拒绝，café/llama3:8b 保留。
2. **secret 进锁文件名**：secret/拆分 secret stem 与租约名原样进
   `.lock` 文件名；全角租约名第二锁文件。现拒绝，租约名 NFKC
   折叠后摘要，一身份一 stem。
3. **复合键段**：NUL 被剥离合并 `a\0b`/`ab` 且可伪造 owner 段；
   影子/编码/secret session 拼写分裂历史。现拒绝，全角折叠。
4. **文件写锁路径身份**：`/tmp/x/a.txt` 与 `/tmp/x/./a.txt`、相对
   与绝对拼写各一把锁并发覆盖；超长路径截断撞锁。现 mutex
   权威规范绝对路径，超长拒绝不截断。
5. **锁表淘汰竞态**：FileWriteQueue/tus/chat 会话构造/工具构造
   四处，条目在新等待者已取锁未等待时被淘汰/丢弃，第三线程
   铸第二把锁并发写/构造。现全部引用计数，条目随最后引用消亡。
6. **单实例名拼写分裂**：`C:\Users\Alice\Data` 与正斜杠/尾斜杠/
   点段拼写各一个命名互斥，两壳同驱一份数据；垃圾目录摘要
   repr（含地址）。现 mutex 权威规范摘要，垃圾拒绝。

## 验证
守卫 `tests/test_mutex_check_c_20261228.py` 先红后绿 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 如实记录于 journal；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）。部署注意：namespace/ADS/编码/影子/secret 锁身份今后
拒绝，全角/human: 折叠为一锁，文件锁路径规范化。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机命名互斥。
