# CI 红根修复第一根：idna_host Semgrep 抑制（2026-12-29）

- 根：Architecture Gate Semgrep 1 blocking，src/common/idna_host.py
  has_fake_a_label except 返回 True 未加 nosemgrep 结辩（其余同族均已抑制）。
- 语义：True=假 A-label 存在，调用方拒绝（fail-closed），非吞异常谎报成功。
- 修复：try 行加同族定式抑制注释并写明语义，逻辑零改动。
- 守卫：tests/test_ci_red_fix_idna_20261229.py 先红后绿；
  窄回归 + test_host_check_i_20261228 共 6 passed（--noconftest 标注）。
- error_codes 根核对：本地 integration 头 import src.errors.error_codes
  成功，该根本地已修，待 ci-watch 小批同步带走后看 shard 恢复。
- 公开同步归 ci-watch 单例，本线不推公开、不推 tags。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检。
