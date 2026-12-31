# 冷启动下一刀 2026-12-29（线3第三刀）
认账：真代码改动加隔离真测，非判定；真切换未做，不算还账。成熟代码：既有FastAPI/uvicorn加Python标准importtime/cProfile剖析，portalocker仍是唯一OS文件锁原语，只移导入时机，不自研锁。
根因：src.common.atomic_write顶层import portalocker，portalocker包根连带portalocker.redis到redis.asyncio全链；网关启动经src.brand拖入atomic_write，启动期从不加锁。改前importtime：portalocker累计约1.31s、atomic_write累计1.49s（load约11，导入17.2s冷pycache）；cProfile热缓存导入8.6s。
落地：portalocker移入exclusive_file_lock函数内、参数判定通过后导入；非法路径仍先ValueError且不加载portalocker。锁语义不变。
证据：守卫tests/test_backend_coldstart3_guards.py先红1后绿（导入atomic_write/brand无portalocker/redis；真锁冲突超时、释放后可再锁）；加coldstart2守卫共4 passed，邻居atomic_write/sidecar/pin守卫10 passed，均--noconftest标注终态以CI为准；ruff F,E9净；盲抽seed20261229抽中employee_store导入无redis、非法路径ValueError、atomic_write_text真写读回。改后隔离导入src.gateway.main 6.2s（load约6、pycache热、非低负载窗口如实），portalocker/redis均不在sys.modules，atomic_write累计0.007s。
未验：CI终态、全量conftest、低负载冷启动真测、真切换、Windows真机、Hughes目检。CI未绿不切换，估计2026-12-31至2027-01-02挂墙不变。不动19052不动Hughes数据。
