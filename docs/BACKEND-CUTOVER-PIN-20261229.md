# 真后端切换钉版清单（2026-12-29，线3）

认账三问：判定不算完成；能用开源就用；真接通才还账。本文件是切换
钉版（判定层），真切换未做、CI 未绿不切换、不算还账。

## 钉什么
- 代码：integration/jarvis-2.0 的 CI 全绿头（切换当天实查 sha 写入
  切换 journal，不在此预填假 sha）。
- Python：3.12（本机实测 3.12.3）。
- 依赖：仓库根 requirements.txt，uv pip compile 生成，277 个包全部
  `==` 钉版 + sha256 hash。2026-12-29 实测文件 sha256：
  ca4ed023dc54a38138513183a802a698722382ff266ef84468897b01348a4d0b
  关键钉版：fastapi==0.162.5、uvicorn==0.54.0、tenacity==9.1.4。
- venv：切换 venv 必须由 requirements.txt 带 hash 安装
  （`uv pip install --require-hashes -r requirements.txt` 或 pip 同等），
  禁用 tools-venv（2026-12-29 演练实测缺 tenacity，后台接线崩）。
  安装后必验：`python -c "import tenacity, fastapi, uvicorn"` 成功。
- 启动开关：JARVIS_LAZY_ROUTES=true（health 先活、路由与回填后台补齐；
  /v1/health 暴露 routes_loading，false 前不算补齐）。
- sparse/打包须含：根 *.py、src、sidecar、ui2-workbench、config。

## 切换门（全过才切）
1. CI 全绿链接在手（ci-watch 单例回报）。
2. 隔离演练：health 200、routes_loading=false、根工作台 200、
   /v1/startup 200、/v1/system/health 401 路由在。
3. 备份常驻树与数据，旧树保留不删；失败判据 health>300s 未 200
   或根非 200 即回滚旧树。
4. 常驻 19052 切换窗口按冷启动实测留足（228s 量级，改进后复测）。

## 冷启动根因与改进（2026-12-29）
- 228s 健康根因：138 router 同步注册（已 lazy）之外，lifespan yield
  前五组幂等回填/清扫同步跑堵 health；1.5 核满载放大墙钟。
- 改进：JARVIS_LAZY_ROUTES 开时回填移后台线程；health 暴露
  routes_loading 且补齐前 status=degraded。默认关行为不变。
- 真测见 JOURNAL-backend-pin-coldstart-20261229.md。

未验：CI 终态、真切换、Windows 真机、Hughes 目检。
承诺估计 2026-12-31 至 2027-01-02 挂墙不变。
