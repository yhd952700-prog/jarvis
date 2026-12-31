# repay4-next4 原子写自研副本真删（2026-12-29）

Hughes还账第4条逐面真删 + 「自研的东西怎么不用成熟的代码」逐面换。
实查：src/documents 85 个真活 job 各手写一份完全相同的
`_atomic_write`（mkstemp+write+os.replace，无 fsync），与唯一权威
`src.common.atomic_write.atomic_write_bytes`（建父目录、fsync 文件+
目录、保留既有权限、符号链接整体替换、StorageWriteError=OSError
子类）重复。85 份副本全删，调用方全迁权威别名
`atomic_write_bytes as _atomic_write`，166 处随之无用的 os/tempfile
导入同删。净删约 1099 行。判定不算还，真删才算。

C44 自研面本批换 1 面（原子写副本面）；其余 C44 承重语义面
（semaphore/mlops/installer/preview/resilience 等判定壳，底层已是
tenacity/pybreaker/limits/prometheus_client 等成熟库）本批未换，
剩 43 面待逐面拿证据，不报假零。legacy spaces/team/employees
本体活调用方仍在，迁完才删，认欠。

守卫 tests/test_repay4_next4_atomic_authority.py 先红2后绿3
（--noconftest 标注）+ adoc 既有真活测试 2 绿；ruff F,E9 净。
未推公开、CI 未验，半成品不算还账闭环，老四条全欠。
