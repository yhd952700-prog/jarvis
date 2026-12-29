# Backend cold-start knife 5 — 2026-12-29 (line3)

认账三问：真代码改动 + 隔离真测，非判定；真切换未做，不算还账。
成熟代码：既有 FastAPI/uvicorn + Python 标准 importtime/PEP 562，
只移导入时机，不自研加载器。贸易只是其中要干的活。

## 根因

`src.gateway.health` 顶层从 `src.security` 根导入三个 getter，
而 security 包根急切导入 encryption/authentication/
input_sanitizer/rate_limit/api_keys/jwt_handler/vault_crypto
全家桶，importtime 累计约 2.1s（load 约 7-9 满载膨胀），
health 累计约 3.2s。启动期并不触 authentication/
input_sanitizer/rate_limit/vault_crypto。

## 落地

security 包根改 PEP 562 懒导出（同 automation/dual_engine
前例）：73 个根名映射到各自子模块，`__all__` 不变，
TokenType 仍是 JWT 的；7 个原子模块名属性访问仍真解析。
子模块导入只加载子模块本身。

## 真跑证据

- 守卫先红 2 后绿 3，加 coldstart2/3/4 共 10 passed
  （`--noconftest` 标注，终态以 CI 为准），ruff F,E9 净。
- 盲抽 seed20261229 五个根名真解析；authority_mode
  子模块导入不误伤。
- 改后隔离导入 `src.gateway.main`（JARVIS_LAZY_ROUTES=true）
  墙钟 5.15s（改前 9.66s，load 约 10.8 非低负载如实），
  security 根累计 2.098s→0.0007s，health 累计
  3.208s→0.657s，authentication/input_sanitizer/
  rate_limit/vault_crypto 不在 sys.modules。

未验：CI 终态、全量 conftest、低负载冷启动真测、真切换、
Windows 真机、Hughes 目检。CI 未绿不切换，不动 19052、
不动 Hughes 数据。估计 2026-12-31 至 2027-01-02 挂墙不变。
