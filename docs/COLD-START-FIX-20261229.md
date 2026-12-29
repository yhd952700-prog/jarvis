# 后端冷启动修复（2026-12-29，还账第一批）

## 根因（实测）
- 预演 19053：一跑 407s 被宿主重启 SIGTERM，二跑 8 分钟未监听、/v1/health 未 200。
- 本线隔离复测 `import src.gateway.main`：墙钟 235.3s、user CPU 57.1s（load 约 12/1.5 核）。
  uvicorn 以字符串导入 app，get_app 同步导入/注册 138 个 router 后才绑定端口，
  健康端点被全量路由导入堵在门外。阶段表最大块：models 路由段墙钟约 150s（满载放大）。
- fastapi+uvicorn 导入仅 0.6s CPU，src/common+main 编译 2.6s CPU：字节码不是主因，
  主因是 138 router 模块导入执行 + 473 个 common *_value 模块的导入图。
- get_app 内 avatar 适配 attach 同步 ensure sidecar，亦在监听前同步等待。
- 坑：env_flag 的 bool 判定走 dual-engine sidecar，sidecar 缺席时 fail-closed
  读默认，=true 实测仍 False。冷启动开关直读环境变量显式词表（1/true/yes/on）。

## 修复
- `JARVIS_LAZY_ROUTES=true`：health 路由先注册，其余路由注册移后台线程
  （jarvis-lazy-routes），`app.state.routes_loading` 如实标记补齐状态，
  失败 logger.exception 响亮。默认关，同步行为与从前一致。
- avatar 适配 attach 移后台线程（失败不阻断是既有语义）。
- 预演/切换命令加 `JARVIS_LAZY_ROUTES=true`；watchdog 窗口仍须按实测留足：
  路由补齐完成前非 health 路由 404，检查表逐项在 routes_loading=false 后跑。

## 验证
- 守卫 tests/test_cold_start_lazy_routes_guard.py 先红 3 后绿 3（--noconftest 标注）。
- lazy 实测：import 18.6s 墙钟 routes_loading=True 仅 health 路由；
  路由补齐 191.7s routes=139（load 波动大，CPU 总量不变，健康先活）。
  对照同步 import 185-235s 墙钟。未验：CI 终态、全量 conftest、19053 真监听健康、
  lifespan 段耗时、Windows 真机、Hughes 目检。

## 七帽自审+自嘲清单
主人分身：Hughes 要健康先活，不是阶段表。证据法官：数字全实测，lazy 默认关不冒充已生效，
预演命令不加开关等于没修。对手作者：人家装上秒开，我们导入一分钟 CPU。
一年后维护者：开关词表坑写死在本文件。红队：延后路由期间写路由 404 是 fail-closed，
不绕审批。付费客户：8 分钟打不开会退钱。路边野狗：打开没反应就是坏。
自嘲：判定堆山把导入图堆到 473 个 value 模块，冷启动账是自己欠的；
本修复只让健康先活，路由补齐总耗时没变，CI 红/真后端没接/Windows 没验/正式包没有老四条全欠。
贸易只是其中要干的活，与订机票陪聊天同级，哪件都没真接通。
承诺挂墙不变：工作台连真后端估计 2026-12-31 至 2027-01-02。
