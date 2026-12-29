# MUTEX-CHECK-D 20261228

互斥残留新形状（mutex a/b/c、lock、lease、semaphore a-d、atomic
已判定面未重做）。判定仍归唯一权威 `src/common/mutex_value.py`，
secret 委托 distill 权威（QP/编码副本）、entity 委托 grant 权威，
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：
表意句点就是第二把锁、QP secret 进锁文件名、NBSP 边缘文件并锁。

## 真缺陷与修复
1. **变体标点第二把锁**：`alice。bob`/`alice｡bob`/`alice‐bob`/
   `alice−bob`/`human∶alice` 与 ASCII 拼写各一把锁/租约文件/
   会话键，排他静默失效。现折叠 ASCII 同一身份；折叠在 grant
   判定前，`agent∶alice` 仍被保留命名空间拒绝，不走私。
   café/llama3:8b/AT&T 保留。
2. **QP secret 照骑**：`=73k-...`/`sk=2D...` 原样进租约锁文件
   名 stem 与会话复合键，实体/百分拼写早已拒绝。现 secret
   判定委托 distill 权威（QP/解码副本同判）；`a=20b` 散文保留。
3. **实体身份照骑**：`alice&ampbob`/`alice&copybob`/`caf&eacute;`
   照作租约名/会话键与裸名并存。现委托 grant entity 判定拒绝；
   `AT&T`/`fish & chips` 保留。
4. **租约名空白拼写分裂**：` alice `/`alice  bob` 与裸名各一
   锁文件。现空白折叠后摘要，一租约一 stem。
5. **单实例摘要拼写分裂**：全角分隔符/冒号 `C:／Users／...`、
   表意点段 `/tmp/。/data` 各一个命名互斥，两壳同驱一份数据。
   现全角分隔符/冒号与表意点段折叠同一摘要。
6. **Unicode 空白边缘并锁**：路径键/单实例摘要 strip 吃掉
   NBSP 边缘，把 NBSP 边缘的 distinct 文件/目录并进裸名锁。
   现只折 OWS 填充，NBSP 边缘保持 distinct。

## 验证
守卫 `tests/test_mutex_check_d_20261228.py` 先红 5 后绿 5；
窄回归 mutex c+d+semaphore-d 17 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）。部署注意：变体标点今后读 ASCII 同一锁，QP/entity
secret 与实体租约名/会话键今后拒绝，NBSP 边缘路径今后
distinct。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机命名互斥。
