# 冷启动下一刀 2026-12-29（线3）
认账：真代码改动+隔离真测，非判定；真切换未做，不算还账。成熟代码：既有FastAPI/uvicorn+Python PEP562标准懒加载，不自研。
根因：src.automation包根急切导入全部子模块，estop导入（双引擎每次判定ensure走）连带audit->kernels.audit->reliability.metrics->portalocker->redis，importtime累计约19s（load20，167.7s导入那轮）。
落地：包根PEP562懒导出47名，__all__不变，子模块导入只加载子模块。
证据：守卫先红1后绿，+sidecar守卫共4 passed --noconftest标注；盲抽5名真解析；ruff F,E9净；隔离导入src.gateway.main 28.4s（load~8-12非低负载，redis仍经其他路径入，automation.audit未入）。低负载真测仍欠，CI未绿不切换，估计2026-12-31至2027-01-02挂墙。
