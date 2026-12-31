# BACKEND-HEALTH-NEXT11 2026-12-29（线3 health下一刀11）

认账三问：判定不算完成，本批真代码改动+隔离真测；能用开源就用既有
FastAPI/uvicorn，只移导入时机不自研加载器；真跑证据如下。真切换未做，
不算还账。贸易只是其中要干的活，不单列核心。

## 探针（改前，隔离 19053，/tmp 数据，lazy 开，load~9-12）
health 12.67s，ready 打点 9.19s，入口模块导入→入口 main() 段 1.91s。
段内绑端口前 `from .remote_access import effective_bind_host,
resolve_remote_mode` 连带顶层 fastapi/pydantic 与
`.policy.require_admin_principal`（kernels 执法链）。隔离计时：
remote_access 导入 0.93s、policy 1.08s、fastapi 0.68s；解析
off/tailscale 本身不需要 Web 栈。常驻 19052 开工 200、盲抽时 000
（看门狗域，本线全程未碰）。

## 落地
`src/gateway/remote_access.py`：设置页 router 改 PEP 562 懒构建
（`_build_router` 首次取 router 时才导入 fastapi/pydantic/policy 并
注册端点，管理员门不变）；`router`/`RemoteModeRequest`/两端点名
经模块 `__getattr__` 对外不变（main.py 路由注册、既有测试照常）。
桌面 `_runner` 同受益。围栏/认证核心保持同步，守卫钉死。

## 验证
守卫先红 2 后绿，next11+next10+next9 共 10 passed
（`--noconftest` 标注，终态以 CI 为准）；远程邻居
tailscale/remote check 10 passed、1 failed 为 sparse 缺
`scripts.gen_local_cert`（补检出撞配额 Errno 122，如实记录，
非本批改动）；ruff F,E9 净。盲抽 seed20261229 新数据
health 17.9s@load~10（main 顶层导入段 3.56s 拖累，绝对值不吹
改善），入口段 1.91s→1.53s；隔离导入后 fastapi/policy 均不在
sys.modules，段移除为证据。

未验：CI 终态、全量 conftest、低负载冷启动、真切换、Windows
真机、Hughes 目检、全树 routes_loading=false。
