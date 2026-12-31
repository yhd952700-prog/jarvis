# NOTICE-CHECK 2026-12-26 声明核查

## 真缺陷（已修）
- 打包模板 `packaging/third-party-notices.template.txt` 前端节停在 8 个依赖，
  docs 生成版已是 32 个（Monaco/xterm/React Flow/FullCalendar/pdfjs 等懒加载
  chunk）。构建现算声明只替换占位符，前端节是模板硬编码——随包声明会漏报
  24 个前端依赖。现模板摘要行、第 4 节 32 行表、第 6 节索引与 docs 同步，
  两处表按序号排序。
- 随包 `licenses/` 只拷 `packaging/licenses`（23 件），前端文本
  （Workbox-MIT、Monaco-MIT 等 25 件）只在 `docs/compliance/licenses`（42 件），
  声明表引用的 `licenses/Workbox-MIT.txt` 随包缺失。现
  `stage_payload._copy_licenses` 取两目录并集（同名逐字一致，守卫钉住），
  `build_release` Linux 树同走此路；`third_party_notices.REQUIRED_LICENSE_FILES`
  补 20 件前端文本，缺失构建失败。

## 已查一致
- 根 NOTICE.md、sidecar/NOTICE.md、skills/NOTICE.md 在位；五家 NOTICE/LICENSE
  引用在模板第 7 节；两许可证目录同名文件逐字一致。
- 模板 licenses/ 引用全集在两目录并集内（vendor/licenses 引用为仓内路径）。

## 未验
- Windows 真机 payload 实装、CI 终态、常驻旧树未含本批。
