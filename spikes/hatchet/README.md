# Hatchet spike (P0线4, 2026-12-17) — 默认关，不进生产路径

隔离 spike：不在任何生产 import 路径上，无 flag 接入点，未建第二权威。
锁版：Hatchet engine v0.123.4 / hatchet-sdk (Python) 2.1.1，MIT。

## 实测形态
本机无 Docker，compose.release 与 hatchet-lite 镜像均不可跑；改用官方 embedded mode
（`Hatchet.from_embedded()`，sidecar 二进制 + bundled Postgres，定位 dev/CI）。
生产形态仍应是 compose/Helm + 外部 Postgres，本 spike 不证明生产部署。

## 复现（本机沙箱注意）
1. `python3 -m venv venv && pip install hatchet-sdk==2.1.1`
2. root 下 initdb 拒绝运行：以非特权用户跑（setpriv --reuid=nobody ...）。
3. 本机网络拦截 AF_INET6 v4-mapped 连接，gRPC dual-stack socket 被改写到网关代理；
   编译 v4shim.c 并 LD_PRELOAD（仅本机沙箱需要，普通机器不需要）。
4. 环境变量：HATCHET_CLIENT_EMBEDDED_VERSION=v0.123.4、
   HATCHET_CLIENT_EMBEDDED_POSTGRES_DATA_DIR=<持久目录>、
   HATCHET_CLIENT_EMBEDDED_GRPC_PORT=19077、HATCHET_CLIENT_EMBEDDED_API_PORT=19080；
   清 proxy 变量，HOME 指向可写目录（sidecar 缓存 ~/.hatchet）。
5. `python spike.py phase1`（重试/dead-letter/cron/审批等待/长任务）→ kill -9 全进程组
   → `phase2`（审批跨重启 + 再触发长任务）→ kill -9 → `phase3`（reassignment 恢复）。

证据与裁定见 ~/workspace/jarvis-2.0-programme/JOURNAL-p0-hatchet.md。
