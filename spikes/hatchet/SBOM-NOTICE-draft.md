# SBOM / NOTICE 草案（Hatchet spike，未进生产，登记待合并时入正式 SBOM）

| 组件 | 版本（锁） | 许可 | 来源 | 形态 |
|---|---|---|---|---|
| Hatchet engine (hatchet-embedded sidecar) | v0.123.4 | MIT (Hatchet Technologies Inc.) | github.com/hatchet-dev/hatchet-embedded release，checksum 校验 | 二进制 sidecar（spike）；生产应为官方镜像 |
| hatchet-sdk (Python) | 2.1.1 | MIT | PyPI | venv 依赖，未入生产 requirements |
| Hatchet CLI | 0.123.4 | MIT | github.com/hatchet-dev/hatchet release，sha256 9dcb66af… 与 checksums.txt 一致 | 仅核查，未保留 |
| bundled Postgres (embedded 内置) | 随 sidecar | PostgreSQL License | sidecar 运行时解包 | 仅 dev/CI embedded |

NOTICE：上游无 NOTICE 文件。MIT 版权声明须随分发保留：
"Copyright (c) Hatchet Technologies Inc."（以 LICENSE 原文为准，合并进生产前逐字核对并入正式 NOTICE/SBOM；release 附带 .sbom.json 可作生成输入）。
未核：sidecar 二进制内嵌 Go 依赖的逐项许可（生产接入前须以 release SBOM + 源码 go.mod 复核）。
