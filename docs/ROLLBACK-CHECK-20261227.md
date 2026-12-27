# rollback-check 2026-12-27

范围：回滚残留面——a3s 开机自动回滚（自检形状/dry_run/监听端口/
存量记录）+ selfupgrade known-good 回滚。version_registry 回滚
（registry-check-b）、selfmod/patch/upgrade/backup/restore 已覆盖面
不重做。探针先实证。

真缺陷与修复（新唯一权威 `src/common/rollback_value.py`）：
1. 垃圾自检崩/假通过：裸串/容器项/dict checks 崩 AttributeError，
   容器 status 读通过。现 judged_checks 判定，垃圾 fail-closed
   不回滚也不当通过。
2. `dry_run="false"` 真值读演练（真回滚被吞）。现只有真 True。
3. 垃圾监听端口（bool/串/浮点/负数）造无意义端口项。现判定，
   垃圾保留原自检项。
4. 篡改回滚记录原样回吐（额外字段、容器、"false" 读真）。
   现白名单清洗，旗标只认真 True。
5. known-good 非 dict 崩、容器 installer repr 回吐、空 sha256
   跳过哈希校验、垃圾端口直传。现 dict+文本路径+真 64hex 哈希
   必填+真端口，垃圾中性拒绝、不停实例不安装。

验证：守卫先红 6 后绿 6；回归 rollback-records 面 + selfupgrade
18 passed 2 skipped，apply-rollback 7 红为 Go 引擎二进制缺失
既有环境（stash 前后同证）。`--noconftest` 高载标注，CI 终态为准。
残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机真回滚。
